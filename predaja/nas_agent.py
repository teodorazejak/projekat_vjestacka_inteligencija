"""V4. Ulaz za sudiju je potez(tabla, boja, povlacenja, barikade).
Poseban proces racuna, a pozivalac cuva posljednji zavrseni rezultat.
"""
import atexit
import json
from pathlib import Path
import queue
import subprocess
import sys
import threading
import time
from types import SimpleNamespace
import engine_v4 as E

HARD_SECONDS = 4.25
params = {}  # Kandidat iz treninga nije prosao kontrolu.
agent = SimpleNamespace()
_worker = None


def worker_main():
    import gc
    gc.disable()  # Kao u izvornoj V4, samo u radnom procesu.
    search = E.Agent(weights=params, seed=None)
    def send(move, final=False):
        print(json.dumps([move, final, search.done, search.attempt, search.score,
                          search.nodes, search.info if final else "zavrsena dubina"]), flush=True)
    search.progress = send
    for line in sys.stdin:
        state, deadline = json.loads(line)
        search.time_limit = min(E.MOVE_SECONDS, max(0., deadline-time.perf_counter()))
        send(search.choose(tuple(state)), True)


class Worker:
    def __init__(self):
        self.responses = queue.Queue()
        self.cancel = threading.Event()
        self.proc = None

    def request(self, state, deadline):
        # Pokretanje procesa i blokirajuci ulaz/izlaz ostaju izvan niti sa rokom.
        try:
            if self.proc is None:
                self.proc = subprocess.Popen([sys.executable, "-u", str(Path(__file__).resolve()), "--search"],
                    stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            if self.cancel.is_set():
                self.close()
                return
            self.proc.stdin.write(json.dumps([state,deadline])+"\n")
            self.proc.stdin.flush()
            for line in self.proc.stdout:
                answer = json.loads(line)
                self.responses.put(answer)
                if answer[1]:
                    return
        except (OSError, ValueError, IndexError):
            pass
        self.responses.put(None)

    def close(self):
        self.cancel.set()
        if self.proc is not None:
            try:
                self.proc.kill()
                self.proc.wait(timeout=1)
            except (OSError, subprocess.TimeoutExpired):
                pass


def shutdown():
    if _worker is not None:
        _worker.close()


atexit.register(shutdown)


def potez(tabla, boja, povlacenja, barikade):
    global _worker
    start = time.perf_counter()
    cells = "".join(tabla)
    boards = tuple(sum(1<<i for i,ch in enumerate(cells) if ch==p) for p in "WBX")
    side = int(boja=="crni")
    state = boards+(povlacenja["bijeli"],povlacenja["crni"],barikade["bijeli"],barikade["crni"],side)
    legal = E.legal_moves(state)
    if not legal:
        raise ValueError("Partija je zavrsena")
    agent.done = agent.attempt = agent.nodes = 0
    agent.score = None
    agent.info = "brza odluka"
    best = E.Agent.winning_move(state)
    if best is None:
        best = E.Agent.breakthrough(state)
    if best is not None or len(legal)==1:
        return E.name(legal[0] if best is None else best)
    # Rezervni potez prvo pokusava da zaustavi direktnu pobjedu.
    best = next((m for m in legal if E.Agent.winning_move(E.apply(state,m)) is None),legal[0])
    if _worker is None:
        _worker = Worker()
    w = _worker
    threading.Thread(target=w.request,args=(state,start+E.MOVE_SECONDS),daemon=True).start()
    while True:
        remaining = start+HARD_SECONDS-time.perf_counter()
        if remaining<=0:
            break
        try:
            item = w.responses.get(timeout=remaining)
        except queue.Empty:
            break
        if item is None or item[0] not in legal:
            break
        best, final, agent.done, agent.attempt, agent.score, agent.nodes, agent.info = item
        if final:
            return E.name(best)
    agent.info = "rezerva nakon prekida pretrage"
    _worker = None
    threading.Thread(target=w.close,daemon=True).start()
    return E.name(best)


if __name__=="__main__" and "--search" in sys.argv:
    worker_main()
