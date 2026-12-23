"""Provjerava i prikazuje sacuvanu partiju bez pokretanja GUI-ja."""
from pathlib import Path
import argparse
import json
import engine as E


def replay(path, show=True):
    data = json.loads(path.read_text(encoding='utf8'))
    st = E.START
    if show:
        print('Nas agent:', data['nas_agent'], 'Protivnik:', data['protivnik'])
        print('Br. Boja   Potez           Sekunde Dubina Ocjena (iz ugla igraca na potezu)')
    for i, row in enumerate(data['potezi'], 1):
        moves = {E.name(m):m for m in E.legal_moves(st)}
        if row['potez'] not in moves or row['boja'] != ('bijeli','crni')[st[7]]:
            raise ValueError(f'Nepodudaranje na potezu {i}')
        if show:
            dt = '-' if row['sekunde'] is None else format(row['sekunde'],'.3f')
            print(f"{i:3} {row['boja']:6} {row['potez']:15} {dt:7} {str(row['dubina']):6} {row['ocjena']}")
        st = E.apply(st,moves[row['potez']])
    if show:
        print('Pobjednik:',data['pobjednik'] or 'partija nije zavrsena', data['razlog'])
    return st


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('file', nargs='?', type=Path)
    args = p.parse_args()
    path = args.file or max(Path(__file__).with_name('partije').glob('*.json'),default=None)
    if path is None:
        p.error('Nema snimljenih partija.')
    replay(path)
