import engine as E, engine_v2 as V
import random, json, subprocess, sys, time
from pathlib import Path

def bridge():
    p=subprocess.Popen([sys.executable,'-u','most.py','nas_agent.py'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
    d=dict(tabla=['WWWWWWWW']*2+['........']*4+['BBBBBBBB']*2,boja='bijeli',
           povlacenja=dict(bijeli=1,crni=1),barikade=dict(bijeli=2,crni=2))
    t=time.perf_counter()
    out,_=p.communicate(json.dumps(d)+'\n',timeout=6)
    dt=time.perf_counter()-t
    print(out.strip(),round(dt,4),'s')
    assert dt<5 and json.loads(out)['potez'] in [E.name(m) for m in E.legal_moves(E.START)]

def test():
    a=V.Agent(0)
    rng=random.Random(10)
    n=0
    for _ in range(100):
        st=E.START
        while E.winner(st) is None:
            legal=E.legal_moves(st)
            assert V.legal_moves(st)==legal and a.has_move(st)
            assert a.choose(st) in legal
            m=rng.choice(legal)
            st=E.apply(st,m)
            n+=1
    print(n,'legalnih poteza pri 0 s')
    a=V.Agent(.1)
    for s in (0,1):
        st=(1<<48,1<<40,0,1,1,2,2,0) if not s else (1<<24,1<<8,0,1,1,2,2,1)
        assert E.winner(E.apply(st,a.choose(st))) == s
    st=(1<<2, (1<<11)|(1<<44),0,1,1,2,2,0)
    assert E.name(a.choose(st))=='c1-d2'
    assert a.choose((1<<56,1<<40,0,1,1,2,2,1)) is None
    assert not a.has_move((1<<35,1<<54,7<<42,0,0,0,0,0))
    class Interrupted(V.Agent):
        def search(self,child,depth,alpha,beta,ply):
            if depth==1:
                if self.seen:
                    raise V.Timeout
                self.seen=True
                return -400
            return 12
    a=Interrupted()
    a.seen=False
    a.choose(E.START)
    assert (a.done,a.attempt,a.score)==(1,2,-12)
    print('OK')
if __name__=='__main__':
    test()
    bridge()
