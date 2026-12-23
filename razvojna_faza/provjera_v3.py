from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch
import json, random, time
import engine_v3 as V
import engine as E
import gui, pregled, treniraj


def board(s):
    return sum(1 << (ord(x)-97+8*(int(y)-1)) for x,y in s.split())


def tactics():
    for c in (0,1):
        for src in range(64):
            for t in V.bits(V.attacks(1<<src,c)):
                assert V.SUPPORT[c][t] & (1<<src)
    st = board('d3 a1'),board('f5 h8'),0,0,0,0,0,1
    a = V.Agent(1)
    a.choose(st)
    moves = {V.name(m):m for m in V.legal_moves(st)}
    a.history.clear()
    a.killers[0]=[None,None]
    ordered=a.ordered(st,[moves['f5-e4'],moves['f5-g4']],None,0)
    assert V.name(ordered[0])=='f5-g4'
    st = board('h5 b2'),board('f8 f7'),0,0,0,0,2,1
    assert V.preventive(st)==board('g6 h6')
    assert all(V.BAR+t in a.moves(st) for t in V.bits(V.preventive(st)))
    st = board('b1 b2 e2 f2 h2 f6 g5 h5'),board('b8 c8 f8 g8 f7 g7 c4 d4'),0,1,1,2,2,1
    a = V.Agent(2)
    m = a.choose(st)
    print('Snimak pobjede', V.name(m), a.info)
    assert a.score > V.WIN-1000
    st = board('a1 b1 f1 g1 d2 f3 h7'),board('b8 c8 f8 b7 f7 g6 f4'),0,1,0,2,2,1
    assert all('h7-h8' in map(E.name,E.legal_moves(E.apply(st,m))) for m in E.legal_moves(st))
    print('Odbrana, rizik, barikade i zavrsnice OK')


def logs():
    with TemporaryDirectory() as folder:
        app=gui.App.__new__(gui.App)
        app.record_path=Path(folder)/'test.json'
        app.opponent='covjek'
        app.agent_color=1
        app.records=[]
        app.history=[]
        app.state=E.START
        app.barrier=Mock()
        app.next_turn=Mock()
        app.log=Mock()
        app.auto=False
        app.stop=Mock()
        app.players={}
        rng=random.Random(12)
        def two():
            app.play(rng.choice(E.legal_moves(app.state)))
            app.play(rng.choice(E.legal_moves(app.state)),.23,dict(done=3,score=21))
        two()
        assert pregled.replay(app.record_path,False)==app.state
        assert json.loads(app.record_path.read_text())['potezi'][1]['ocjena']==21
        with patch('gui.Player'):
            app.undo()
        assert pregled.replay(app.record_path,False)==E.START
        while E.winner(app.state) is None:
            app.play(rng.choice(E.legal_moves(app.state)))
        app.save_record(E.winner(app.state))
        assert pregled.replay(app.record_path,False)==app.state
        print('Snimanje, ponistavanje i ponavljanje partije OK')


def activation():
    for colors in ([9,9],[12,7],[11,8]):
        with TemporaryDirectory() as folder:
            p=Path(folder)
            args=Mock(train=1,seed=20,workers=1)
            with patch.object(treniraj,'ACTIVE',p/'aktivne.json'), patch('arena.match',side_effect=[6,(sum(colors),colors)]):
                treniraj.train(args,p)
                assert treniraj.ACTIVE.exists()==(colors==[11,8])
    print('Prag aktivacije OK')


if __name__=='__main__':
    tactics()
    logs()
    activation()
