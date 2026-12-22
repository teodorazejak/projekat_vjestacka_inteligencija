"""Trening i kontrolni mecevi. Koristi samo standardnu biblioteku."""
import argparse, json, random, time
from multiprocessing import Pool
from pathlib import Path
import engine as E
import engine_v2 as V

def game(job):
    seed, color, weights, opponent, seconds, depth = job
    rng = random.Random(seed)
    st = E.START
    for _ in range(4 + seed % 5):
        st = E.apply(st, rng.choice(E.legal_moves(st)))
    a = V.Agent(seconds, weights=weights, max_depth=depth)
    b = E.Agent(seconds, seed=seed) if opponent is None else V.Agent(seconds, weights=opponent, max_depth=depth)
    players = (b,a) if color else (a,b)
    peak = 0
    for turn in range(256):
        w = E.winner(st)
        if w is not None:
            return int(w == color), turn, peak
        t = time.perf_counter()
        m = players[st[7]].choose(st)
        elapsed = time.perf_counter()-t
        peak = max(peak,elapsed)
        if elapsed >= 4 or m not in E.legal_moves(st):
            raise RuntimeError((seed,color,turn,elapsed,m))
        st = E.apply(st,m)
    raise RuntimeError('Provjeri kraj igre')

def match(pool, start, pairs, a, b, seconds, depth):
    jobs = [(i,c,a,b,seconds,depth) for i in range(start,start+pairs) for c in (0,1)]
    results = pool.map(game,jobs,1)
    wins = sum(x[0] for x in results)
    print(f'{start}: {wins}/{2*pairs}, poteza {sum(x[1] for x in results)}, maksimum {max(x[2] for x in results):.4f} s',flush=True)
    return wins

if __name__ == '__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--pairs',type=int,default=6)
    p.add_argument('--seconds',type=float,default=.05)
    p.add_argument('--workers',type=int,default=1)
    p.add_argument('--train',type=int,default=0,help='broj kandidata')
    p.add_argument('--weights',help='JSON sa tezinama za test')
    p.add_argument('--start',type=int,default=10000)
    p.add_argument('--compare',action='store_true',help='kandidat protiv osnovne verzije')
    p.add_argument('--seed',type=int,default=17)
    args=p.parse_args()
    if not 0 < args.seconds <= 2.5 or args.pairs < 1 or args.train < 0 or args.workers < 1:
        p.error('Provjeri vrijeme i broj parova')
    if args.compare and args.train:
        p.error('Odvoji trening od testa')
    dest=Path(__file__).with_name('kandidat.json')
    if args.compare and not args.weights:
        args.weights=dest
    best={}
    if args.weights:
        if not Path(args.weights).is_file():
            p.error('Nema fajla sa tezinama. Prvo pokreni trening.')
        with open(args.weights) as f:
            best=json.load(f)
    rng=random.Random(args.seed)
    with Pool(args.workers) as pool:
        if args.train:
            for i in range(args.train):
                trial=best.copy()
                for key in rng.sample(['advance','passed','defended','hanging','barricade','home','center','retreat'],3):
                    trial[key]=round(best.get(key,V.WEIGHTS[key])*rng.choice([.7,1.35]),3)
                print('Kandidat',i+1,'od',args.train,trial,flush=True)
                if match(pool,args.start+i*args.pairs,args.pairs,trial,best,args.seconds,14)>args.pairs:
                    best=trial
                    print('Prihvacen',flush=True)
                else:
                    print('Zadrzan prethodni',flush=True)
                tmp=dest.with_suffix('.tmp')
                tmp.write_text(json.dumps(best,indent=2))
                tmp.replace(dest)
            print('Sacuvano u kandidat.json. Prazne zagrade {} znace da su ostale pocetne tezine.')
            print('Kontrola protiv V2 bez treninga',best,flush=True)
            match(pool,500000,args.pairs*2,best,{},args.seconds,14)
        else:
            print('Kandidat protiv osnovne verzije' if args.compare else 'Poredjenje sa originalom')
            match(pool,args.start,args.pairs,best,{} if args.compare else None,args.seconds,14)
