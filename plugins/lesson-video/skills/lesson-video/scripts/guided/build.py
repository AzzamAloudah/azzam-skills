"""build.py text|voice|frames|sheet p1 ... ; mux OUT.mp4 "Title" p1 [p2 ...] ; check OUT [every]. Run inside the work folder."""
import sys,os,json,time,hashlib,subprocess,multiprocessing as mp
sys.path[:0]=['.',os.environ.get('SKILL','.')+'/scripts']
import kit
FX={**json.load(open(kit.CONF['fixes'])),**kit.CONF.get('say',{})} if kit.CONF.get('fixes') else kit.CONF.get('say',{})
def load(p):
    kit.SC.clear(); kit.STATE.update(ch='',n=''); g={}; exec(compile(open(p+'.py').read(),p,'exec'),g); return [dict(x) for x in kit.SC]
V=None
def voice(threads=1):
    global V
    if V is None:
        import onnxruntime as rt, speech
        from kokoro_onnx import Kokoro
        o=rt.SessionOptions(); o.intra_op_num_threads=threads; o.inter_op_num_threads=1
        V=speech.Voice('/tmp/tts','am_michael',0.95,fixes=FX); V._k=Kokoro.from_session(rt.InferenceSession('/tmp/tts/kokoro-v1.0.onnx',o,providers=['CPUExecutionProvider']),'/tmp/tts/voices-v1.0.bin')
    return V
def one(t):
    v=voice(); a=v.say(t); r=v.report[:]; v.report.clear(); return len(a)/24000,r
GAP=0.45; END=0.75
def beats(sc,durs):
    B=[]
    for i,s in enumerate(sc):
        if s['t']=='r':
            B.append((i,'q',durs[s['say'][0]]+.3,s['say'][0]))
            for k in range(s['sec'],0,-1): B.append((i,f't{k}',1.0,None))
            B.append((i,'a',durs[s['say'][1]]+1.2,s['say'][1]))
        else:
            for k,x in enumerate(s['say'],1): B.append((i,k,durs[x]+(END if k==len(s['say']) else GAP),x))
    return B
def warm(parts):
    T=[]
    for p in parts:
        for s in load(p): T+=[x for x in s['say'] if x not in T]
    t=time.time(); reps=[]; D={}
    with mp.get_context('spawn').Pool(4) as pool:
        for i,(x,(d,r)) in enumerate(zip(T,pool.imap(one,T,chunksize=2)),1):
            D[x]=d; reps+=r
    print('voiced',len(T),'lines',round(sum(D.values())/60,1),'min in',round(time.time()-t),'s'); print('\n'.join(reps))
    for p in parts:
        sc=load(p); json.dump({x:D[x] for s in sc for x in s['say']},open(p+'_dur.json','w'))
def frames(parts):
    out=[]
    for p in parts:
        sc=load(p); os.makedirs('f_'+p,exist_ok=True)
        for i,s in enumerate(sc):
            if s['t']=='r':
                body=f'<div class="q">{s["q"]}</div><div id="mid" class="tm"></div><div class="ans" id="ans">{s["a"]}</div>'; steps=['q']+[f't{k}' for k in range(s['sec'],0,-1)]+['a']
            else: body=s['body']; steps=list(range(1,len(s['say'])+1))
            h=f'<!doctype html><meta charset=utf8><style>{kit.CSS}</style><body class="{s["cls"]}"><div class="top"><span><b>{s["n"]}</b>{s["ch"]}</span><span>{kit.CONF["course"]}</span></div><div class="pbw"></div><div class="pb" style="width:{100*(i+1)/len(sc):.1f}%"></div><h2>{s["title"]}</h2><div class="body">{body}</div>'+(f'<div class="src">Source: {s["src"]}</div>' if s['src'] else '')
            key=hashlib.md5((h.replace(f'width:{100*(i+1)/len(sc):.1f}%','')+str(steps)).encode()).hexdigest()[:10]
            out.append(dict(html=h,steps=steps,dir=os.path.abspath('f_'+p),i=i,sec=s.get('sec',5),key=key))
    n=4; ps=[]
    for w in range(n):
        json.dump(out[w::n],open(f'fr{w}.json','w')); ps.append(subprocess.Popen(['node','shot.js',f'fr{w}.json']))
    for q in ps: assert q.wait()==0
def mux(parts,out,title):
    import numpy as np,soundfile as sf
    fr=[];au=[];chs=[];subs=[];t=0.0; import speech
    v=voice(4)
    for p in parts:
        sc=load(p); D={x:len(v.say(x))/24000 for s in sc for x in s['say']}; seen=set()
        for (i,k,d,x) in beats(sc,D):
            if i not in seen:
                seen.add(i)
                if sc[i].get('chap'): chs.append((t,sc[i]['chap']))
            d=round(d+.0499,1); n=round(d*24000); a=np.zeros(n,np.float32)
            if x:
                y=v.say(x); a[:len(y)]=y[:n]; subs.append((t,t+len(y)/24000,x))
            au.append(a); fr.append((os.path.abspath(f'f_{p}/{i:03d}_{k}.png'),d)); t+=d
    A=np.concatenate(au); rms=float(np.sqrt(np.mean(A[np.abs(A)>.01]**2))); A=np.clip(A*min(.115/rms,.97/np.abs(A).max()),-1,1)
    b=out[:-4]; sf.write(b+'.wav',A,24000)
    with open(b+'.txt','w') as f:
        for q,d in fr: f.write(f"file '{q}'\nduration {d:.1f}\n")
        f.write(f"file '{fr[-1][0]}'\n")
    ts=lambda z:f'{int(z//3600):02d}:{int(z//60)%60:02d}:{int(z)%60:02d},{int(z*1000)%1000:03d}'
    import re; cl=lambda z:re.sub(r'<[^>]+>|\*\*','',z)
    open(b+'.srt','w').write('\n'.join(f'{i}\n{ts(a)} --> {ts(c)}\n{cl(x)}\n' for i,(a,c,x) in enumerate(subs,1)))
    m=';FFMETADATA1\ntitle='+title+'\n'
    for j,(a,n) in enumerate(chs): m+=f'[CHAPTER]\nTIMEBASE=1/1000\nSTART={int(a*1000)}\nEND={int((chs[j+1][0] if j+1<len(chs) else t)*1000)}\ntitle={n}\n'
    open(b+'.meta','w').write(m); json.dump(dict(total=t,ch=chs),open(b+'.json','w'))
    subprocess.run(['ffmpeg','-y','-loglevel','error','-f','concat','-safe','0','-i',b+'.txt','-i',b+'.wav','-i',b+'.srt','-i',b+'.meta','-map','0:v','-map','1:a','-map','2:s','-map_metadata','3','-map_chapters','3','-vf','fps=10,format=yuv420p','-c:v','libx264','-preset','veryfast','-tune','stillimage','-crf','22','-g','50','-c:a','aac','-b:a','96k','-ar','48000','-c:s','mov_text','-metadata:s:s:0','language=eng','-disposition:s:0','0','-t',f'{t:.1f}','-movflags','+faststart',out],check=True)
    print(out,round(t/60,2),'min',os.path.getsize(out)//2**20,'MB'); [print(f'  {int(a//60)}:{int(a%60):02d}',n) for a,n in chs]
def sheet(p):
    from PIL import Image
    L=[f'f_{p}/{i:03d}_'+('a' if s['t']=='r' else str(len(s['say'])))+'.png' for i,s in enumerate(load(p))]
    for k in range(0,len(L),9):
        S=Image.new('RGB',(1920,1080))
        for j,f in enumerate(L[k:k+9]): S.paste(Image.open(f).convert('RGB').resize((640,360),Image.LANCZOS),((j%3)*640,(j//3)*360))
        S.save(f'sheet_{p}_{k//9}.png'); print(f'sheet_{p}_{k//9}.png')
def check(out,every=6):
    import re,difflib,numpy as np,soundfile as sf; from PIL import Image
    b=out[:-4]; print(open(b+'.json').read())
    e=subprocess.run(['ffmpeg','-v','error','-i',out,'-map','0:v','-map','0:a','-f','null','-'],capture_output=True,text=True); print('decode',('ERRORS '+e.stderr[:300]) if e.stderr or e.returncode else 'ok')
    P=[];t=0
    for f,d in re.findall(r"file '(.+)'\nduration ([\d.]+)",open(b+'.txt').read()): P.append((t,f)); t+=float(d)
    q=lambda z:np.asarray(Image.open(z).convert('L').resize((480,270)),float); bad=n=0
    for a,f in P[1::max(1,len(P)//14)]:
        subprocess.run(['ffmpeg','-y','-loglevel','error','-ss',f'{a+.3:.2f}','-i',out,'-frames:v','1',b+'_x.png']); n+=1
        if abs(q(b+'_x.png')-q(f)).mean()>2.5: bad+=1; print('OUT OF SYNC at',a,f)
    print('sync frames',n,'bad',bad)
    try: import sherpa_onnx
    except ImportError: return print('no transcriber installed: narration NOT checked by transcript')
    d='/tmp/tts/asr/sherpa-onnx-whisper-base.en/base.en-'
    if not os.path.exists(d+'tokens.txt'): return print('no whisper model: narration NOT checked by transcript')
    R=sherpa_onnx.OfflineRecognizer.from_whisper(encoder=d+'encoder.int8.onnx',decoder=d+'decoder.int8.onnx',tokens=d+'tokens.txt',num_threads=2)
    sec=lambda z:sum(float(x.replace(',','.'))*m for x,m in zip(z.split(':'),(3600,60,1))); w=lambda z:re.sub(r'[^a-z ]','',z.lower().replace('-',' ')).split()
    S=open(b+'.srt').read().strip().split('\n\n'); g=sf.SoundFile(b+'.wav')
    for l in S[::every]:
        _,x,want=l.split('\n',2); a,c=map(sec,x.split(' --> ')); g.seek(int(a*24000)); s=R.create_stream(); s.accept_waveform(24000,g.read(int(min(c-a,29.5)*24000),dtype='float32')); R.decode_stream(s); got=s.result.text.strip()
        if difflib.SequenceMatcher(None,w(want),w(got)).ratio()<.8 or re.search(r'\b(comma|slides?|chapter|textbook)\b',got): print('LISTEN\n  want',want,'\n  got ',got)
    print('transcribed',len(S[::every]),'of',len(S),'lines')
if __name__=='__main__':
    c=sys.argv[1]
    if c=='voice': warm(sys.argv[2:])
    if c=='frames': frames(sys.argv[2:])
    if c=='mux': mux(sys.argv[4:],sys.argv[2],sys.argv[3])
    if c=='sheet': [sheet(p) for p in sys.argv[2:]]
    if c=='check': check(sys.argv[2],int(sys.argv[3]) if len(sys.argv)>3 else 6)
    if c=='text':
        import speech
        n=0
        for p in sys.argv[2:]:
            sc=load(p); nn=0; ps=sum(s.get('sec',0) for s in sc)
            for s in sc:
                for x in s['say']:
                    t=speech.to_speech(x,{**speech.DEFAULT_FIXES,**FX}); nn+=len(t); b=speech.check(t)
                    if b: print('BAD',b,x)
            print(p,'scenes',len(sc),'chars',nn,'min~',round(nn/14.5/60+ps/60+sum(len(s['say']) for s in sc)*.5/60,1)); n+=nn
