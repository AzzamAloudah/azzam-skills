# kit.py: the slide kit of the guided explainer video
# data-s="k": appears at step k; the current step gets class 'now'
import re, os, math, json
CONF=json.load(open('conf.json'))
# The one credit line, for the tool only, on the closing card. "credit": false in conf.json leaves it out
CREDIT='<div class="sig">Made with Lesson Video by Azzam Aloudah (azzamaloudah.com)</div>' if CONF.get('credit',True) else ''
ICO='/tmp/tts/icons/node_modules/lucide-static/icons/'
SC=[]; NAVY='#1f3a68'; ORG='#d0661c'; GRN='#2f7d4f'; RED='#b3392f'; GRY='#8a8f9a'; BLU='#4a7fc1'
STATE=dict(ch='',n='')
def ico(n,s=56,c=NAVY):
    p=ICO+n+'.svg'
    if not os.path.exists(p): raise SystemExit('no icon '+n)
    t=re.sub(r'<!--.*?-->','',open(p).read(),flags=re.S)
    return re.sub(r'<svg[^>]*>',f'<svg xmlns="http://www.w3.org/2000/svg" width="{s}" height="{s}" viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" class="ic">',t,count=1)
def el(s,h,cls='',st=''): return f'<div data-s="{s}" class="{cls}" style="{st}">{h}</div>'
def card(s,head,sub='',icon=None,c=NAVY):
    return el(s,(ico(icon,60,c) if icon else '')+f'<h3 style="color:{c}">{head}</h3>'+(f'<p>{sub}</p>' if sub else ''),'card',f'--c:{c}')
def cards(*items,n=None):
    n=n or len(items); return f'<div class="grid" style="grid-template-columns:repeat({n},1fr)">'+''.join(card(*i) if isinstance(i,tuple) else i for i in items)+'</div>'
def flow(*items):
    out=[]
    for k,i in enumerate(items):
        if k: out.append(el(i[0],'&#10142;','arr'))
        out.append(card(*i))
    return '<div class="flow">'+''.join(out)+'</div>'
def eq(s,h,sub=''): return el(s,f'<div class="f">{h}</div>'+(f'<div class="fs">{sub}</div>' if sub else ''),'eq')
def call(s,h): return el(s,h,'call')
def pic(s,h): return el(s,'<b class="tag">Extra, not from the course</b>'+h,'pic')
def exam(s,h): return el(s,'<b class="tag">Exam-ready sentence</b>'+h,'exam')
def row(*h,cols=None): return f'<div class="row" style="grid-template-columns:{cols or " ".join(["1fr"]*len(h))}">'+''.join(f'<div class="col">{x}</div>' for x in h)+'</div>'
def tbl(head,*rows,w=None,fs=32):
    cg='<colgroup>'+''.join(f'<col style="width:{x}%">' for x in w)+'</colgroup>' if w else ''
    return f'<table style="font-size:{fs}px">{cg}<tr>'+''.join(f'<th>{h}</th>' for h in head)+'</tr>'+''.join(f'<tr data-s="{r[0]}">'+''.join(f'<td>{c}</td>' for c in r[1])+'</tr>' for r in rows)+'</table>'
def bars(*items):
    return '<div class="bars">'+''.join(el(s,f'<span class="bl">{l}</span><span class="bw"><i style="width:{p}%;background:{c}"></i></span><span class="bt">{t}</span>','bar') for s,l,p,t,c in items)+'</div>'
def ul(*items): return '<div class="ul">'+''.join(el(s,h,'li') for s,h in items)+'</div>'
def svg(w,h,*x,st=''): return f'<svg class="dg" viewBox="0 0 {w} {h}" style="{st}">'+f'<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="context-stroke"/></marker></defs>'+''.join(x)+'</svg>'
def g(s,*x): return f'<g data-s="{s}">'+''.join(x)+'</g>'
def tx(x,y,t,s=30,c='#222',a='middle',b=0): return f'<text x="{x}" y="{y}" font-size="{s}" fill="{c}" text-anchor="{a}" font-weight="{700 if b else 400}">{t}</text>'
def ln(x1,y1,x2,y2,c=NAVY,w=4,ar=1,d=''): return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="{w}" stroke-dasharray="{d}" {"marker-end=\'url(#a)\'" if ar else ""}/>'
def pa(d,c=NAVY,w=4,f='none',ar=0,da=''): return f'<path d="{d}" stroke="{c}" stroke-width="{w}" fill="{f}" stroke-dasharray="{da}" {"marker-end=\'url(#a)\'" if ar else ""}/>'
def ci(x,y,r,f='#fff',c=NAVY,w=4): return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{f}" stroke="{c}" stroke-width="{w}"/>'
def bx(x,y,w,h,t='',f='#fff',c=NAVY,s=30,tc='#222',b=1,sub='',ss=24):
    ls=t.split('|'); n=len(ls)+(1 if sub else 0); y0=y+h/2-(n-1)*s*.6+s*.35
    o=f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="{f}" stroke="{c}" stroke-width="4"/>'
    for i,l in enumerate(ls): o+=tx(x+w/2,y0+i*s*1.2,l,s,tc,b=b)
    if sub: o+=tx(x+w/2,y0+len(ls)*s*1.2,sub,ss,'#555')
    return o
def curve(fn,x0,x1,X,Y,n=80): return 'M'+' L'.join(f'{X(x0+(x1-x0)*i/n):.1f} {Y(fn(x0+(x1-x0)*i/n)):.1f}' for i in range(n+1))
def S(title,src,body,*say,cls=''):
    SC.append(dict(t='s',ch=STATE['ch'],n=STATE['n'],title=title,src=src,body=body,say=list(say),cls=cls))
def CH(n,name,question,topics,*say,icon='book-open'):
    STATE.update(ch=name,n=n)
    b=f'<div class="open"><div class="on">{ico(icon,150,"#fff")}<div class="k">{n}</div></div><div class="oq"><h1>{name}</h1><div data-s="1" class="bigq">{question}</div><div class="tl">'+''.join(el(2,f'<b>{i+1}</b>{t}','tp') for i,t in enumerate(topics))+'</div></div></div>'
    SC.append(dict(t='s',ch=name,n=n,title='',src='',body=b,say=list(say),cls='opening',chap=f'{n}: {name}'))
def R(q,a,src,sq=None,sa=None,sec=5):
    SC.append(dict(t='r',ch=STATE['ch'],n=STATE['n'],title='Quick recall: answer out loud',src=src,q=q,a=a,say=[sq or q, sa or a],sec=sec,cls='rec'))
def SUM(title,src,items,*say):
    b='<div class="sum">'+''.join(el(s,f'<b>{h}</b><span>{t}</span>','sm') for s,h,t in items)+'</div>'
    S(title,src,b,*say)
def END(big,line,tips,*say,icon='trophy'):
    CH('The end',big,line,tips,*say,icon=icon); SC[-1].pop('chap'); SC[-1]['body']+=CREDIT
CSS='''*{box-sizing:border-box;margin:0;padding:0}body{width:1920px;height:1080px;background:#fbf7ec;font-family:"Liberation Sans",Arial;color:#222;overflow:hidden;position:relative}
.top{height:66px;background:#1f3a68;color:#fff;display:flex;align-items:center;padding:0 60px;font-size:28px;justify-content:space-between}.top b{color:#f3c78f;margin-right:18px}
.pb{position:absolute;top:66px;left:0;height:8px;background:#d0661c}.pbw{position:absolute;top:66px;left:0;right:0;height:8px;background:#e4d9bd}
h2{font-size:52px;color:#1f3a68;margin:36px 90px 0;line-height:1.15}
.body{position:absolute;left:90px;right:90px;top:200px;bottom:72px;display:flex;flex-direction:column;justify-content:center;gap:30px}
.src{position:absolute;right:60px;bottom:20px;font-size:23px;color:#77705f}
[data-s]{opacity:0}[data-s].vis{opacity:1}
.grid{display:grid;gap:28px}.card{background:#fff;border:3px solid #ddd2b4;border-top:10px solid var(--c);border-radius:18px;padding:26px 28px;min-width:0}.card h3{font-size:36px;margin:8px 0 10px;line-height:1.15}.card p{font-size:30px;line-height:1.32}
.card.now{border-color:#d0661c;box-shadow:0 0 0 5px #f6d3b5}
.flow{display:flex;align-items:stretch;gap:14px}.flow .card{flex:1}.arr{align-self:center;font-size:46px;color:#d0661c}
.eq{background:#fff;border-left:12px solid #1f3a68;border-radius:12px;padding:20px 34px}.eq .f{font-size:44px;font-weight:700;color:#1f3a68;line-height:1.25}.eq .fs{font-size:30px;color:#444;margin-top:8px;line-height:1.3}.eq.now{border-left-color:#d0661c;background:#fff4e8}
.call{background:#1f3a68;color:#fff;border-radius:16px;padding:22px 34px;font-size:35px;line-height:1.3}.call b{color:#ffd39f}
.exam{background:#e9f4ec;border:3px solid #2f7d4f;border-radius:16px;padding:20px 32px;font-size:33px;line-height:1.32}.exam .tag{color:#2f7d4f}.tag{display:block;font-size:23px;letter-spacing:.5px;margin-bottom:6px}
.pic{background:#fffdf6;border:3px dashed #c9b98f;border-radius:16px;padding:18px 30px;font-size:32px;line-height:1.3}.pic .tag{color:#8a7a45}
.row{display:grid;gap:44px;align-items:center}.col{display:flex;flex-direction:column;gap:26px;min-width:0}
table{width:100%;border-collapse:separate;border-spacing:0 10px}th{background:#1f3a68;color:#fff;padding:14px 20px;text-align:left}td{background:#fff;padding:15px 20px;border-top:2px solid #ddd2b4;border-bottom:2px solid #ddd2b4;line-height:1.28}tr.now td{background:#fff0e0;border-color:#d0661c}td:first-child{font-weight:700;color:#1f3a68}
.bars{display:flex;flex-direction:column;gap:22px}.bar{display:grid;grid-template-columns:520px 1fr 330px;gap:24px;align-items:center;font-size:32px}.bw{height:44px;background:#eee4ca;border-radius:10px;overflow:hidden}.bw i{display:block;height:100%}.bt{font-weight:700}.col .bar{grid-template-columns:minmax(150px,auto) 1fr minmax(110px,auto)}
.ul{display:flex;flex-direction:column;gap:18px}.li{background:#fff;border-left:10px solid #c9b98f;border-radius:10px;padding:18px 28px;font-size:34px;line-height:1.32}.li.now{border-left-color:#d0661c;background:#fff4e8}.li b{color:#1f3a68}
.dg{width:100%;height:100%;max-height:800px;font-family:"Liberation Sans"}.ic{flex:none}
g[data-s].now text{fill:#b04f0f}
.opening h2{display:none}.opening .body{top:74px;left:0;right:0;bottom:0;display:block}.open{display:grid;grid-template-columns:560px 1fr;height:100%}.on{background:#1f3a68;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:40px}.k{color:#ffd39f;font-size:60px;font-weight:700;text-align:center;padding:0 30px}.oq{padding:70px 90px;display:flex;flex-direction:column;justify-content:center;gap:40px}.oq h1{font-size:70px;color:#1f3a68;line-height:1.1}.bigq{font-size:44px;color:#d0661c;line-height:1.3;font-weight:700}.tl{display:flex;flex-direction:column;gap:14px}.tp{font-size:35px;background:#fff;border-radius:12px;padding:15px 24px}.tp b{color:#d0661c;margin-right:20px}.sig{position:absolute;left:590px;bottom:18px;font-size:23px;color:#77705f}
.q{font-size:52px;line-height:1.3;font-weight:700;color:#1f3a68;background:#fff;border-radius:22px;border:4px solid #c9b98f;padding:46px 56px}.ans{font-size:43px;line-height:1.35;background:#e9f4ec;border:4px solid #2f7d4f;border-radius:22px;padding:38px 56px}.tm{height:150px;display:flex;align-items:center;justify-content:center}
.sum{display:grid;gap:15px}.sm{display:grid;grid-template-columns:430px 1fr;gap:26px;background:#fff;border-radius:12px;border:2px solid #ddd2b4;padding:16px 26px;font-size:32px;line-height:1.28;align-items:center}.sm b{color:#1f3a68}.sm.now{background:#fff0e0;border-color:#d0661c}
.small .card p{font-size:27px}.small .card h3{font-size:32px}'''
