"""GUI (samo tkinter). Pokretanje:  python gui.py"""
import gc
import threading
import time
import tkinter as tk

import engine as E

# IZGLED: ovdje mijenjas boje, velicinu i naslov.
TITLE = "Suhozid: Breakthrough"
CELL = 70
FONT = "Georgia"
THEMES = {
    "Kamen i more": dict(bg="#12343b", panel="#1b464f", text="#eef4f2", light="#d9d5c7",
                         dark="#a9a595", white="#fbfaf4", black="#20262b",
                         wall="#6d6457", last="#e0a93b", legal="#1f8a70", back="#c0562f"),
    "Vinograd": dict(bg="#2b1d2f", panel="#3d2a43", text="#f3eaf5", light="#cfd8b4",
                     dark="#8fa274", white="#fff6d8", black="#4a1735",
                     wall="#7a4a2b", last="#f08a4b", legal="#2455a4", back="#c22f4e"),
    "Dan": dict(bg="#e8edf2", panel="#ffffff", text="#17212b", light="#f4f6f8",
                dark="#9fb3c8", white="#ffffff", black="#14213d",
                wall="#8d5b3a", last="#f2b705", legal="#127475", back="#d1495b"),
}


class App:
    def __init__(self, root):
        self.root = root
        root.title(TITLE)
        root.resizable(False, False)
        self.theme = tk.StringVar(value=next(iter(THEMES)))
        self.color = tk.IntVar(value=0)          # boja agenta
        self.barrier = tk.BooleanVar(value=False)
        self.gen = 0
        self.agent = E.Agent()
        self.playing = False
        self.thinking = False

        size = CELL * 8 + 56
        self.canvas = tk.Canvas(root, width=size, height=size, highlightthickness=0)
        self.canvas.pack(side="left")
        self.canvas.bind("<Button-1>", self.click)
        side = self.side = tk.Frame(root, padx=14, pady=14)
        side.pack(side="left", fill="y")

        def label(**kw):
            w = tk.Label(side, anchor="w", justify="left", wraplength=270, **kw)
            w.pack(fill="x", pady=2)
            return w

        label(text=TITLE, font=(FONT, 17, "bold"))
        label(text="Boja agenta (primijeni se na novu partiju):")
        for text, v in (("Bijeli (igra prvi)", 0), ("Crni", 1)):
            tk.Radiobutton(side, text=text, variable=self.color, value=v,
                           anchor="w").pack(fill="x")
        tk.Button(side, text="Nova partija", command=self.new).pack(fill="x", pady=3)
        tk.Button(side, text="Vrati moj zadnji unos", command=self.undo).pack(fill="x")
        tk.Checkbutton(side, text="Postavljam barikadu (tipka B)", variable=self.barrier,
                       indicatoron=False, pady=4, command=self.deselect).pack(fill="x", pady=6)
        root.bind("b", self.toggle_barrier)
        self.status = label(font=(FONT, 13, "bold"), height=2)
        self.last_label = label(font=("Consolas", 15, "bold"), height=2)
        self.clock = label(font=("Consolas", 14))
        self.resources = label(font=("Consolas", 10))
        label(text="Potezi i vrijeme agenta:")
        self.log = tk.Listbox(side, height=5, font=("Consolas", 10))
        self.log.pack(fill="x")
        self.info = label(font=("Consolas", 8))
        tk.OptionMenu(side, self.theme, *THEMES, command=lambda _: self.draw()).pack(fill="x")
        self.reset()
        self.status.config(text="Izaberi boju agenta i klikni „Nova partija“.")
        self.draw()

    # ---- tok partije
    def reset(self):
        self.gen += 1
        self.agent.stop = True
        self.state = E.START
        self.history = []                # (stanje prije poteza, potez, ko)
        self.sel = None
        self.thinking = False
        self.agent_color = self.color.get()
        self.barrier.set(False)
        self.log.delete(0, "end")
        self.clock.config(text="")
        self.info.config(text="")

    def new(self):
        self.agent.stop = True
        self.agent = E.Agent()
        self.reset()
        self.playing = True
        self.next_turn()

    def undo(self):
        """Vraca poslednji unijeti potez protivnika (i odgovor agenta)."""
        human = [i for i, h in enumerate(self.history) if h[0][7] != self.agent_color]
        if not human:
            return
        i = human[-1]
        self.agent.stop = True
        self.agent = E.Agent()
        self.gen += 1
        self.state = self.history[i][0]
        del self.history[i:]
        kept = sum(h[0][7] == self.agent_color for h in self.history)
        self.log.delete(kept, "end")
        self.playing, self.thinking, self.sel = True, False, None
        self.next_turn()

    def next_turn(self):
        won = E.winner(self.state)
        if won is not None:
            self.playing = False
            who = "Bijeli" if won == 0 else "Crni"
            you = "agent" if won == self.agent_color else "protivnik"
            self.status.config(text=f"KRAJ: pobijedio je {who} ({you}).")
        elif self.state[7] == self.agent_color:
            self.think()
        else:
            self.status.config(text="Unesi protivnikov potez.")
        self.draw()

    def think(self):
        self.thinking = True
        self.status.config(text="Agent razmišlja…")
        t0, gen, agent, state = time.perf_counter(), self.gen, self.agent, self.state
        box = []

        def work():
            try:
                box.append(agent.choose(state))
            except Exception as err:          # nikad ne gubimo zbog pada
                print("Greska u agentu:", repr(err))
                box.append(E.legal_moves(state)[0])

        threading.Thread(target=work, daemon=True).start()

        def poll():
            if gen != self.gen:
                return
            spent = time.perf_counter() - t0
            self.clock.config(text=f"Vrijeme: {spent:.2f} s")
            if not box:
                self.root.after(20, poll)
                return
            self.thinking = False
            self.play(box[0])
            self.root.update_idletasks()
            spent = time.perf_counter() - t0
            self.clock.config(text=f"Vrijeme: {spent:.2f} s")
            n = self.log.size() + 1
            self.log.insert("end", f"{n:>3}. {E.name(box[0]):<14}{spent:.2f} s")
            self.log.see("end")
            self.info.config(text=agent.info)

        self.root.after(20, poll)

    def play(self, m):
        self.history.append((self.state, m))
        self.state = E.apply(self.state, m)
        self.sel = None
        self.barrier.set(False)
        self.next_turn()

    # ---- unos
    def deselect(self):
        self.sel = None
        self.draw()

    def toggle_barrier(self, _=None):
        self.barrier.set(not self.barrier.get())
        self.deselect()

    def square(self, x, y):
        col, row = (x - 28) // CELL, (y - 28) // CELL
        if not (0 <= col < 8 and 0 <= row < 8):
            return None
        if self.agent_color == 0:             # protivnik (crni) je dolje
            return row * 8 + 7 - col
        return (7 - row) * 8 + col

    def click(self, ev):
        q = self.square(ev.x, ev.y)
        if q is None or not self.playing or self.thinking:
            return
        legal = E.legal_moves(self.state)
        own = self.state[self.state[7]]
        if self.barrier.get():
            m = E.BAR + q
        elif own >> q & 1:
            self.sel = None if self.sel == q else q
            self.draw()
            return
        elif self.sel is None:
            return
        else:
            m = self.sel << 6 | q
        if m in legal:
            self.play(m)
        else:
            self.status.config(text="Nelegalan potez. Pokušaj ponovo.")
            self.root.bell()

    # ---- crtanje
    def draw(self):
        t = THEMES[self.theme.get()]
        c = self.canvas
        c.delete("all")
        c.config(bg=t["bg"])
        self.root.config(bg=t["bg"])
        self.paint(self.side, t)
        W, B, X = self.state[:3]
        last = self.history[-1][1] if self.history else None
        marked = () if last is None else (
            (last - E.BAR,) if last >= E.BAR else (last >> 6, last & 63))
        targets = {}
        if self.sel is not None:
            for m in E.pawn_moves(self.state):
                if m >> 6 == self.sel:
                    d = (m & 63) - self.sel
                    targets[m & 63] = (d == -8) if self.state[7] == 0 else (d == 8)
        for q in range(64):
            r, col = divmod(q, 8)
            vc, vr = (7 - col, r) if self.agent_color == 0 else (col, 7 - r)
            x, y = 28 + vc * CELL, 28 + vr * CELL
            c.create_rectangle(x, y, x + CELL, y + CELL, width=0,
                               fill=t["light"] if (r + col) % 2 else t["dark"])
            if q in marked:
                c.create_rectangle(x + 3, y + 3, x + CELL - 3, y + CELL - 3,
                                   outline=t["last"], width=5)
            if X >> q & 1:                     # barikada = suhozid
                h = (CELL - 16) / 3
                for i in range(3):
                    cut = [0.55, 0.35, 0.65][i] * (CELL - 16)
                    for a, b in ((0, cut), (cut, CELL - 16)):
                        c.create_rectangle(x + 8 + a, y + 8 + i * h, x + 8 + b,
                                           y + 8 + (i + 1) * h, fill=t["wall"],
                                           outline=t["light"], width=2)
            for bb, fill, edge in ((W, t["white"], t["black"]), (B, t["black"], t["white"])):
                if bb >> q & 1:
                    p = CELL * 0.17
                    c.create_oval(x + p, y + p + 4, x + CELL - p, y + CELL - p + 4,
                                  fill=t["wall"], width=0)
                    c.create_oval(x + p, y + p, x + CELL - p, y + CELL - p,
                                  fill=fill, outline=edge, width=2)
            if q == self.sel:
                c.create_rectangle(x + 2, y + 2, x + CELL - 2, y + CELL - 2,
                                   outline=t["legal"], width=4)
            if q in targets:
                back = targets[q]
                c.create_oval(x + 24, y + 24, x + CELL - 24, y + CELL - 24, width=4,
                              outline=t["back" if back else "legal"],
                              dash=(4, 3) if back else ())
        for i in range(8):
            flip = self.agent_color == 0
            c.create_text(28 + i * CELL + CELL / 2, 28 + 8 * CELL + 14, fill=t["text"],
                          text="abcdefgh"[7 - i if flip else i])
            c.create_text(14, 28 + i * CELL + CELL / 2, fill=t["text"],
                          text=str(i + 1 if flip else 8 - i))
        rows = []
        for i, who in enumerate(("Bijeli", "Crni  ")):
            tag = "agent" if i == self.agent_color else "protivnik"
            rows.append(f"{who} ({tag}): povlačenje {self.state[3 + i]}, "
                        f"barikade {self.state[5 + i]}")
        self.resources.config(text="\n".join(rows))
        if last is not None:
            mover = "Agent" if self.history[-1][0][7] == self.agent_color else "Protivnik"
            self.last_label.config(text=f"{mover}:\n{E.name(last)}")
        else:
            self.last_label.config(text="")

    def paint(self, widget, t):
        opts = {"bg": t["panel"]}
        if isinstance(widget, (tk.Label, tk.Radiobutton, tk.Listbox)):
            opts["fg"] = t["text"]
        if isinstance(widget, tk.Radiobutton):
            opts["selectcolor"] = t["bg"]
        if not isinstance(widget, (tk.Button, tk.Checkbutton, tk.Menubutton, tk.Menu)):
            widget.config(**opts)
        for child in widget.winfo_children():
            self.paint(child, t)


if __name__ == "__main__":
    gc.disable()             # bez pauza sakupljaca smeca usred pretrage
    window = tk.Tk()
    App(window)
    window.mainloop()
