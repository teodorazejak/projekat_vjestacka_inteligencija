"""Most izmedju GUI-ja i jednog agenta. Svaki agent radi u svom procesu.
Ne pokrece se rucno: GUI ga poziva kao  python most.py putanja/do/agenta.py"""
import importlib.util
import json
import os
import sys

out, sys.stdout = sys.stdout, sys.stderr          # print() agenta ne kvari protokol
path = os.path.abspath(sys.argv[1])
sys.path[0] = os.path.dirname(path)               # agent uvozi fajlove iz SVOG foldera
spec = importlib.util.spec_from_file_location("agent_fajl", path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

for line in sys.stdin:
    d = json.loads(line)
    try:
        reply = {"potez": module.potez(d["tabla"], d["boja"], d["povlacenja"], d["barikade"])}
        obj = getattr(module, "agent", None)
        if hasattr(obj, "done"):
            for key in ("done", "attempt", "score", "nodes", "info"):
                value = getattr(obj, key, None)
                if isinstance(value, (int, float, str)):
                    reply[key] = value
            if hasattr(module, "params") and isinstance(module.params, dict):
                reply["weights"] = module.params
            reply["depth"] = f" d={obj.done}/{obj.attempt}" if obj.attempt else " brzo"
    except Exception as err:
        reply = {"greska": repr(err)}
    out.write(json.dumps(reply) + "\n")
    out.flush()
