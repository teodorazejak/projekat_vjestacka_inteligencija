"""Trening sa odvojenom provjerom i sigurnim izborom aktivnih tezina."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from contextlib import nullcontext, redirect_stdout
from datetime import datetime
import json
import os
from pathlib import Path
import random
import sys
import time
import arena
import engine_v3 as V

HERE = Path(__file__).resolve().parent
ACTIVE = HERE / 'aktivne.json'
KEYS = ['advance','passed','defended','hanging','barricade','home','center',
        'retreat','race','finish','wall_pressure','mobility']


class Tee:
    def __init__(self, file):
        self.file = file

    def write(self, value):
        self.file.write(value)
        return sys.__stdout__.write(value)

    def flush(self):
        self.file.flush()
        sys.__stdout__.flush()


def save(path, weights):
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(weights, indent=2), encoding='utf8')
    tmp.replace(path)


def train(args, folder):
    start = time.perf_counter()
    base = json.loads(ACTIVE.read_text(encoding='utf8')) if ACTIVE.exists() else {}
    save(folder / 'prije.json', base)
    best = base.copy()
    rng = random.Random(args.seed)
    opening = rng.randrange(1000000, 100000000)
    print('Seed', args.seed, 'pocetak', opening, 'procesa', args.workers, flush=True)
    print('Aktivne tezine', base, flush=True)
    with (ProcessPoolExecutor(args.workers) if args.workers > 1 else nullcontext()) as pool:
        for i in range(args.train):
            trial = best.copy()
            for key in rng.sample(KEYS, 3):
                trial[key] = round(best.get(key, V.WEIGHTS[key]) * rng.choice([.7, 1.35]), 3)
            print('Kandidat', i+1, 'od', args.train, trial, flush=True)
            wins = arena.match(pool, opening + i*5, 5, trial, best, .15, 14)
            if wins > 5:
                best = trial
            save(folder / 'kandidat.json', best)
            elapsed = time.perf_counter() - start
            left = elapsed/(i+1)*(args.train-i-1 + 3*.35/.15)
            print(f'Proslo {elapsed/60:.1f} min, okvirno jos {left/60:.1f} min sa kontrolom.', flush=True)
        if best == base:
            print('Nema izmjena.')
            return
        print('Nezavisna provjera protiv aktivne verzije, 30 partija.', flush=True)
        wins, colors = arena.match(pool, opening + args.train*5, 15, best, base, .35, 14, split=True)
        if wins >= 19 and min(colors) >= 8:
            save(ACTIVE, best)
            print('Aktiviran kandidat. Pokreni novu partiju.')
        else:
            print('Nije dostignuto 19/30 ukupno i najmanje 8/15 u svakoj boji. Aktivne tezine ostaju iste.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--workers', type=int, default=min(3, os.cpu_count() or 1))
    parser.add_argument('--train', type=int, default=12)
    parser.add_argument('--seed', type=int, default=random.randrange(10**9))
    args = parser.parse_args()
    if args.train < 1 or args.workers < 1:
        parser.error('Broj kandidata i procesa mora biti pozitivan.')
    folder = HERE / 'treninzi' / datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    folder.mkdir(parents=True)
    start = time.perf_counter()
    with (folder / 'izvjestaj.txt').open('w', encoding='utf8') as file, redirect_stdout(Tee(file)):
        try:
            train(args, folder)
        except KeyboardInterrupt:
            print('Prekinuto. Sacuvani su zavrseni krugovi.')
        print(f'Trajanje {(time.perf_counter()-start)/60:.1f} min.')
