import random
import engine as E
from engine_v3 import Agent

def test():
    rng=random.Random(185)
    count=replies=0
    for _ in range(200):
        st=E.START
        while E.winner(st) is None:
            s=st[7]
            moves=E.legal_moves(st)
            m=Agent.breakthrough(st)
            if m is not None and Agent.winning_move(st) is None:
                assert m in moves
                count+=1
                after=E.apply(st,m)
                if E.winner(after)!=s:
                    for reply in E.legal_moves(after):
                        replies+=1
                        child=E.apply(after,reply)
                        assert E.winner(child) is None
                        win=Agent.winning_move(child)
                        assert win in E.legal_moves(child) and E.winner(E.apply(child,win))==s
            st=E.apply(st,rng.choice(moves))
    print(count,'proboja, provjereno odgovora:',replies)
if __name__=='__main__':
    test()
