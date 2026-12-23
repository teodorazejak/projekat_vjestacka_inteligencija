"""Adapter naseg agenta. Kolega pravi ovakav fajl za svog agenta.

potez(tabla, boja, povlacenja, barikade) -> "e2-e3" ili "barikada e4"
  tabla      8 stringova, tabla[0] je red 1, tabla[0][0] je a1;
             "W" bijeli, "B" crni, "X" barikada, "." prazno
  boja       "bijeli" ili "crni" (ko je na potezu)
  povlacenja {"bijeli": 1, "crni": 0}
  barikade   {"bijeli": 2, "crni": 1}
"""
import gc

import engine_v3 as E

gc.disable()
import json
from pathlib import Path

active = Path(__file__).with_name("aktivne.json")
params = json.loads(active.read_text(encoding="utf8")) if active.exists() else {}
agent = E.Agent(weights=params)


def potez(tabla, boja, povlacenja, barikade):
    squares = "".join(tabla)
    W, B, X = (sum(1 << i for i, ch in enumerate(squares) if ch == p) for p in "WBX")
    state = (W, B, X, povlacenja["bijeli"], povlacenja["crni"],
             barikade["bijeli"], barikade["crni"], 0 if boja == "bijeli" else 1)
    return E.name(agent.choose(state))
