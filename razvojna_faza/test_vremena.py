import subprocess,sys,time,json,queue,threading
import engine as E
def test(n):
    peak=0
    for i in range(n):
        st=E.START
        t=time.perf_counter()
        p=subprocess.Popen([sys.executable,'-u','most.py','nas_agent.py'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
        responses=queue.Queue()
        def reader():
            for line in p.stdout:
                responses.put((time.perf_counter(),json.loads(line)))
        threading.Thread(target=reader,daemon=True).start()
        try:
            for j in range(3):
                if j:
                    t=time.perf_counter()
                cells=''.join(next((c for b,c in zip(st[:3],'WBX') if b>>q&1),'.') for q in range(64))
                data=dict(tabla=[cells[q:q+8] for q in range(0,64,8)],boja='crni' if st[7] else 'bijeli',
                          povlacenja=dict(bijeli=st[3],crni=st[4]),barikade=dict(bijeli=st[5],crni=st[6]))
                p.stdin.write(json.dumps(data)+'\n')
                p.stdin.flush()
                arrived,reply=responses.get(timeout=5)
                dt=arrived-t
                peak=max(peak,dt)
                print(i+1,j+1,round(dt,4),'s',reply,flush=True)
                if dt>=4:
                    raise RuntimeError('Premala rezerva, smanji vrijeme pretrage.')
                moves={E.name(m):m for m in E.legal_moves(st)}
                st=E.apply(st,moves[reply['potez']])
        finally:
            p.kill()
            p.wait()
    print('Maksimum',round(peak,4),'s')
if __name__=='__main__':
    test(3)
