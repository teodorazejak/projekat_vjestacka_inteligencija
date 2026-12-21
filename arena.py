"""Turnir dvije verzije agenta, za podesavanje tezina.  python arena.py 10 0.5"""
import sys

import engine as E

# A = trenutni agent, B = kandidat: upisi ovdje tezine koje isprobavas
CANDIDATE = {"advance": 1.4, "barricade": 24}

games = int(sys.argv[1]) if len(sys.argv) > 1 else 10
seconds = float(sys.argv[2]) if len(sys.argv) > 2 else 0.5
score = [0, 0]
for g in range(games):
    agents = [E.Agent(seconds), E.Agent(seconds, CANDIDATE)]
    white = g % 2                      # boje se naizmjenicno mijenjaju
    st, plies = E.START, 0
    while E.winner(st) is None:
        who = white if st[7] == 0 else 1 - white
        st = E.apply(st, agents[who].choose(st))
        plies += 1
    win = white if E.winner(st) == 0 else 1 - white
    score[win] += 1
    print(f"partija {g + 1}: pobijedio {'AB'[win]} kao "
          f"{'bijeli' if E.winner(st) == 0 else 'crni'} ({plies} poteza)  "
          f"A {score[0]} : {score[1]} B", flush=True)
