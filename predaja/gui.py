"""GUI (samo tkinter). Pokretanje:  python gui.py"""
import json
import os
from pathlib import Path
from datetime import datetime
import queue
import subprocess
import sys
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox

import engine as E

# IZGLED: ovdje mijenjas boje, velicinu i naslov.
TITLE = "BreakTrough"
CELL = 64
STRIP = 34               # traka za pojedene pjesake iznad i ispod table
PAUSE_MS = 500           # pauza izmedju poteza kad igraju dva agenta
LIMIT = 5.0              # vrijeme po potezu (s)
HERE = os.path.dirname(os.path.abspath(__file__))
OUR_AGENT = os.path.join(HERE, "nas_agent.py")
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


class Player:
    """Agent u zasebnom procesu, pa prozor ne koci dok on razmislja."""

    def __init__(self, path):
        self.proc = subprocess.Popen(
            [sys.executable, "-u", os.path.join(HERE, "most.py"), path],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
            cwd=os.path.dirname(path))
        self.replies = queue.Queue()
        threading.Thread(target=self.read, daemon=True).start()

    def read(self):
        for line in self.proc.stdout:
            self.replies.put((time.perf_counter(), json.loads(line)))
        self.replies.put((time.perf_counter(), {"greska": "agent se ugasio"}))

    def ask(self, st):
        W, B, X = st[:3]
        cells = ["W" if W >> q & 1 else "B" if B >> q & 1 else "X" if X >> q & 1 else "."
                 for q in range(64)]
        data = {"tabla": ["".join(cells[r:r + 8]) for r in range(0, 64, 8)],
                "boja": "crni" if st[7] else "bijeli",
                "povlacenja": {"bijeli": st[3], "crni": st[4]},
                "barikade": {"bijeli": st[5], "crni": st[6]}}
        try:
            self.proc.stdin.write(json.dumps(data) + "\n")
            self.proc.stdin.flush()
        except OSError:
            pass                          # citac ce javiti da je proces ugasen

    def close(self):
        self.proc.kill()
        # Komunikacioni proces zatvara cijevi. Radnik se gasi na kraju zahtjeva.


class App:
    def __init__(self, root):
        self.root = root
        root.title(TITLE)
        root.resizable(False, False)
        root.protocol("WM_DELETE_WINDOW", self.quit)
        self.theme = tk.StringVar(value=next(iter(THEMES)))
        self.color = tk.IntVar(value=0)          # boja naseg agenta
        self.mode = tk.IntVar(value=0)           # 0 covjek, 1 drugi agent
        self.paused = tk.BooleanVar(value=False)
        self.barrier = tk.BooleanVar(value=False)
        self.foe_path = OUR_AGENT
        self.flipped = True
        self.manual_orientation = False
        self.players = {}
        self.job = None
        self.gen = 0
        self.playing = False

        width = CELL * 8 + 56
        self.canvas = tk.Canvas(root, width=width, height=width + 2 * STRIP,
                                highlightthickness=0)
        self.canvas.pack(side="left")
        self.canvas.bind("<Button-1>", self.click)
        side = self.side = tk.Frame(root, padx=12, pady=6)
        side.pack(side="left", fill="y")

        def label(**kw):
            w = tk.Label(side, anchor="w", justify="left", wraplength=280, **kw)
            w.pack(fill="x")
            return w

        def choice(title, var, options):
            row = tk.Frame(side)
            row.pack(fill="x")
            tk.Label(row, text=title).pack(side="left")
            for v, text in enumerate(options):
                tk.Radiobutton(row, text=text, variable=var, value=v).pack(side="left")

        label(text=TITLE, font=(FONT, 14, "bold"))
        choice("Naš agent:", self.color, ("bijeli", "crni"))
        choice("Igra:", self.mode, ("vs čovjek", "vs agent", "2 igrača"))
        tk.Button(side, text="Okreni tablu (R)", command=self.rotate).pack(fill="x")
        root.bind("<KeyPress-r>", self.rotate)
        root.bind("<KeyPress-R>", self.rotate)
        self.file_button = tk.Button(side, command=self.pick,
                                     text="Fajl protivnika: " + os.path.basename(self.foe_path))
        self.file_button.pack(fill="x")
        tk.Button(side, text="Nova partija", command=self.new).pack(fill="x", pady=2)
        tk.Button(side, text="Vrati moj zadnji unos", command=self.undo).pack(fill="x")
        tk.Checkbutton(side, text="Pauza (agent protiv agenta)", variable=self.paused,
                       command=self.resume).pack(fill="x")
        tk.Checkbutton(side, text="Postavljam barikadu (tipka B)", variable=self.barrier,
                       indicatoron=False, pady=3, command=self.deselect).pack(fill="x")
        root.bind("b", self.toggle_barrier)
        self.status = label(font=(FONT, 12, "bold"), height=2)
        self.last_label = label(font=("Consolas", 13, "bold"), height=2)
        self.clock = label(font=("Consolas", 12))
        self.resources = label(font=("Consolas", 9))
        self.log = tk.Listbox(side, width=38, height=5, font=("Consolas", 10))
        self.log.pack(fill="x")
        tk.OptionMenu(side, self.theme, *THEMES, command=lambda _: self.draw()).pack(fill="x")
        self.reset()
        self.status.config(text="Izaberi postavke i klikni „Nova partija“.")
        self.draw()

    # ---- tok partije
    def rotate(self, event=None):
        self.flipped = not self.flipped
        self.manual_orientation = True
        self.draw()

    def pick(self):
        path = filedialog.askopenfilename(initialdir=HERE, filetypes=[("Python", "*.py")])
        if path:
            self.foe_path = path
            self.mode.set(1)
            self.file_button.config(text="Fajl protivnika: " + os.path.basename(path))

    def stop(self):
        """Prekida sve sto je u toku."""
        self.gen += 1
        if self.job:
            self.root.after_cancel(self.job)
            self.job = None
        for p in self.players.values():
            p.close()
        self.players = {}

    def quit(self):
        self.stop()
        self.root.destroy()

    def reset(self):
        self.stop()
        self.record_path = Path(HERE) / "partije" / (datetime.now().strftime("%Y%m%d_%H%M%S_%f") + ".json")
        self.records = []
        self.busy = False
        self.state = E.START
        self.history = []                # (stanje prije poteza, potez)
        self.sel = None
        self.local = self.mode.get() == 2
        self.agent_color = None if self.local else self.color.get()
        if not self.manual_orientation:
            self.flipped = self.agent_color == 0
        self.auto = self.mode.get() == 1
        self.barrier.set(False)
        self.log.delete(0, "end")
        self.clock.config(text="")

    def new(self):
        self.reset()
        self.opponent = os.path.basename(self.foe_path) if self.auto else "covjek"
        if self.local:
            self.opponent = "dva igraca"
        self.playing = True
        self.paused.set(False)
        if not self.local:
            self.players[self.agent_color] = Player(OUR_AGENT)
        if self.auto:
            self.players[self.agent_color ^ 1] = Player(self.foe_path)
        self.next_turn()

    def undo(self):
        """Vraca poslednji unijeti potez protivnika (samo kad unosi covjek)."""
        human = [i for i, h in enumerate(self.history) if h[0][7] != self.agent_color]
        if self.auto or not human:
            return
        i = human[-1]
        self.stop()
        if not self.local:
            self.players[self.agent_color] = Player(OUR_AGENT)
        self.state = self.history[i][0]
        del self.history[i:]
        del self.records[i:]
        self.save_record()
        if self.local:
            self.log.delete(0, "end")
            for row in self.records[-5:]:
                self.log.insert("end", row["boja"]+"  "+row["potez"])
        else:
            self.log.delete(sum(h[0][7] == self.agent_color for h in self.history), "end")
        self.playing, self.sel = True, None
        self.barrier.set(False)
        self.next_turn()

    def next_turn(self):
        won = E.winner(self.state)
        if won is not None:
            self.draw()
            self.end(won)
            return
        if self.state[7] not in self.players:
            self.status.config(text="Na potezu je " + ("bijeli" if self.state[7] == 0 else "crni") + ".")
            self.draw()
            return
        self.status.config(text="Agent razmišlja…")
        self.draw()
        self.root.update_idletasks()     # tabla se iscrta odmah, pa tek onda agent
        self.schedule(PAUSE_MS if self.auto and self.history else 1)

    def schedule(self, ms):
        if self.job:
            self.root.after_cancel(self.job)
        self.job = self.root.after(ms, self.think)

    def resume(self):
        if self.playing and self.auto and not self.paused.get() and not self.busy:
            self.schedule(1)

    def think(self):
        self.job = None
        if self.auto and self.paused.get():
            self.status.config(text="Pauza.")
            return
        self.status.config(text="Agent razmišlja…")
        player = self.players[self.state[7]]
        t0 = time.perf_counter()
        self.busy = True
        player.ask(self.state)
        self.poll(player, t0, self.gen)

    def poll(self, player, t0, gen):
        if gen != self.gen:
            return
        spent = time.perf_counter() - t0
        self.clock.config(text=f"Vrijeme: {spent:.2f} s")
        try:
            received, reply = player.replies.get_nowait()
        except queue.Empty:
            if spent >= LIMIT:
                self.end(self.state[7] ^ 1, f"Prekoračeno vrijeme ({LIMIT:.0f} s).")
            else:
                self.job = self.root.after(20, self.poll, player, t0, gen)
            return
        self.job = None
        self.busy = False
        spent = received - t0
        self.clock.config(text=f"Vrijeme: {spent:.2f} s")
        if spent >= LIMIT:
            self.end(self.state[7] ^ 1, f"Prekoračeno vrijeme ({spent:.2f} s).")
            return
        moves = {E.name(m): m for m in E.legal_moves(self.state)}
        answer = str(reply.get("potez", reply.get("greska"))).strip().lower()
        m = moves.get(answer)
        if m is None:
            print("Greska agenta:", answer)
            if self.auto:
                self.end(self.state[7] ^ 1, "Nelegalan potez ili greška: " + answer[:80])
                return
            m = next(iter(moves.values()))        # protiv covjeka ne gubimo zbog pada
            player.close()
            self.players[self.state[7]] = Player(OUR_AGENT)
        who = "BC"[self.state[7]] if self.auto else " "
        self.log.insert("end", f"{who} {E.name(m):<14}{spent:.2f} s" + reply.get("depth", ""))
        self.log.see("end")
        self.play(m, spent, reply)

    def end(self, won, reason=""):
        self.save_record(won, reason)
        self.playing = False
        color = "Bijeli" if won == 0 else "Crni"
        who = "naš agent" if won == self.agent_color else "protivnik"
        text = f"Pobijedio je {color} ({who}). {reason}".strip()
        if self.local:
            text = f"Pobijedio je {color}."
        self.status.config(text="KRAJ: " + text)
        self.stop()
        gen = self.gen

        def popup():
            if gen == self.gen:
                messagebox.showinfo("Kraj partije", text, parent=self.root)

        self.root.after(100, popup)

    def save_record(self, won=None, reason=""):
        path = self.record_path
        data = dict(verzija=4, nas_agent=None if self.local else ("bijeli", "crni")[self.agent_color],
                    protivnik=self.opponent, potezi=self.records,
                    pobjednik=None if won is None else ("bijeli", "crni")[won],
                    razlog=reason)
        try:
            path.parent.mkdir(exist_ok=True)
            tmp = path.with_suffix(".tmp")
            tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf8")
            tmp.replace(path)
        except OSError as err:
            print("Partija nije sacuvana:", err, file=sys.stderr)

    def play(self, m, spent=None, reply=None):
        if self.local:
            self.log.insert("end", ("bijeli", "crni")[self.state[7]]+"  "+E.name(m))
            self.log.see("end")
        reply = reply or {}
        self.records.append(dict(boja=("bijeli", "crni")[self.state[7]],
            potez=E.name(m), sekunde=spent, dubina=reply.get("done"),
            pokusana=reply.get("attempt"), ocjena=reply.get("score"),
            cvorovi=reply.get("nodes"), info=reply.get("info"),
            tezine=reply.get("weights"), greska=reply.get("greska")))
        self.save_record()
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
        col, row = (x - 28) // CELL, (y - 28 - STRIP) // CELL
        if not (0 <= col < 8 and 0 <= row < 8):
            return None
        if self.flipped:             # protivnik (crni) je dolje
            return row * 8 + 7 - col
        return (7 - row) * 8 + col

    def click(self, ev):
        q = self.square(ev.x, ev.y)
        if q is None or not self.playing or self.state[7] in self.players:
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
            vc, vr = (7 - col, r) if self.flipped else (col, 7 - r)
            x, y = 28 + vc * CELL, 28 + STRIP + vr * CELL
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
                c.create_oval(x + 22, y + 22, x + CELL - 22, y + CELL - 22, width=4,
                              outline=t["back" if back else "legal"],
                              dash=(4, 3) if back else ())
        for i in range(8):
            flip = self.flipped
            c.create_text(28 + i * CELL + CELL / 2, 28 + STRIP + 8 * CELL + 12, fill=t["text"],
                          text="abcdefgh"[7 - i if flip else i])
            c.create_text(14, 28 + STRIP + i * CELL + CELL / 2, fill=t["text"],
                          text=str(i + 1 if flip else 8 - i))
        # pojedeni pjesaci: gore ono sto je pojeo gornji igrac, dolje donji
        bottom = int(self.flipped)
        for color, y in ((bottom ^ 1, 22), (bottom, 28 + STRIP + 8 * CELL + 42)):
            eaten = 16 - E.popcount(self.state[color ^ 1])
            c.create_text(28, y, anchor="w", fill=t["text"], font=(FONT, 11, "bold"),
                          text=f"{('Bijeli', 'Crni')[color]} pojeo: {eaten}")
            fill, edge = (t["black"], t["white"]) if color == 0 else (t["white"], t["black"])
            for i in range(eaten):
                x = 170 + i * 22
                c.create_oval(x, y - 9, x + 18, y + 9, fill=fill, outline=edge)
        rows = []
        for i, who in enumerate(("Bijeli", "Crni  ")):
            tag = "naš" if i == self.agent_color else "protivnik"
            if self.local:
                tag = str(i+1)
            rows.append(f"{who} ({tag}): povlačenje {self.state[3 + i]}, "
                        f"barikade {self.state[5 + i]}")
        self.resources.config(text="\n".join(rows))
        if last is not None:
            mover = "Naš agent" if self.history[-1][0][7] == self.agent_color else "Protivnik"
            if self.local:
                mover = ("Bijeli", "Crni")[self.history[-1][0][7]]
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
    window = tk.Tk()
    App(window)
    window.mainloop()
