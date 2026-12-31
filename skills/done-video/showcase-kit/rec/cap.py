"""Frame-by-frame recorder. usage: cap.py <scene> [--draft]   Writes cap/<scene>/f%05d.jpg + track.json"""
import sys, json, subprocess, time, os, shutil, datetime, math
from playwright.sync_api import sync_playwright
SC=sys.argv[1]; DRAFT="--draft" in sys.argv; FPS=30; VW,VH=1040,650; NOW="2026-12-21T09:05:00+11:00"   # the date the app believes it is: match the made-up data
TL={s["id"]:s for s in json.load(open("../timeline.json"))["scenes"]}
PORT=5400+list(TL).index(SC); U=f"http://127.0.0.1:{PORT}"   # one server per scene, so scenes record side by side
srv=subprocess.Popen([*os.environ.get("SHOWCASE_SERVE","node serve.mjs").split(),str(PORT)],cwd=".."); time.sleep(1.2)   # starts the app on made-up data
ANIM="""(dt)=>{const M=(window.__an??=new Map());for(const a of document.getAnimations()){let s=M.get(a);if(!s){s={t:0};M.set(a,s);try{a.pause()}catch{}}else s.t+=dt;
 const tm=a.effect?.getComputedTiming?.();const end=tm?tm.endTime:0;if(Number.isFinite(end)&&s.t>=end){try{a.finish()}catch{};M.delete(a)}else{try{a.currentTime=s.t}catch{}}}}"""
class Rec:
    def __init__(s,g): s.g=g; s.ev=[]; s.mv=[]; s.pos=(VW*.62,VH*.93); s.track=[]; s.clicks=[]; s.marks={}; s.f=0
    def at(s,t,fn): s.ev.append([t,fn])
    def move(s,t0,t1,target,off=(.5,.5)): s.mv.append([t0,t1,target,off,None,None])
    def tgt(s,x,off):
        if callable(x): x=x()
        if isinstance(x,tuple): return x
        b=x.bounding_box(); return (b["x"]+b["width"]*off[0],b["y"]+b["height"]*off[1])
    def down(s,t): s.at(t,lambda:(s.g.mouse.down(),s.clicks.append([s.f/FPS,*s.pos,"down"])))
    def up(s,t): s.at(t,lambda:(s.g.mouse.up(),s.clicks.append([s.f/FPS,*s.pos,"up"])))
    def click(s,t,nav=None):
        s.down(t); s.up(t+.1)
        if nav: s.at(t+.1,lambda:(s.g.wait_for_url(nav,wait_until="load",timeout=8000),s.g.wait_for_timeout(150)))
    def type(s,t,text,gap=.09):
        for i,c in enumerate(text): s.at(t+i*gap,lambda c=c:s.g.keyboard.type(c))
    def scroll(s,t0,t1,sel,dy):
        n=max(1,round((t1-t0)*FPS)); e=lambda u:u*u*(3-2*u)
        for i in range(1,n+1): s.at(t0+i/FPS,lambda i=i:s.g.evaluate("([q,d])=>{const e=[...document.querySelectorAll(q)].find(e=>e.scrollHeight>e.clientHeight+4)||document.scrollingElement;e.scrollTop+=d}",[sel,dy*(e(i/n)-e((i-1)/n))]))
    def rect(s,name,t,loc): s.at(t,lambda:s.marks.__setitem__(name,(lambda b:b and [b["x"],b["y"],b["width"],b["height"]])((loc() if callable(loc) else loc).bounding_box())))
    def run(s,t0,t1,out):
        s.ev.sort(key=lambda e:e[0]); s.mv.sort(key=lambda m:m[0]); os.makedirs(out,exist_ok=True); clock=0
        for f in range(round(t1*FPS)):
            s.f=f; t=f/FPS
            for m in s.mv:
                if m[0]<=t and m[5] is None: m[4]=s.pos; m[5]=s.tgt(m[2],m[3])
                if m[0]<=t<=m[1]+1/FPS:
                    u=min(1,(t-m[0])/(m[1]-m[0])); u=u**3*(u*(6*u-15)+10) if not s.held() else u*u*(3-2*u)
                    d=math.dist(m[4],m[5]); arc=0 if s.held() else min(26,d*.08)*math.sin(math.pi*u)
                    s.pos=(m[4][0]+(m[5][0]-m[4][0])*u,m[4][1]+(m[5][1]-m[4][1])*u-arc); s.g.mouse.move(*s.pos)
            while s.ev and s.ev[0][0]<=t+1e-6: s.ev.pop(0)[1](); s.g.wait_for_timeout(25)
            nc=round((f+1)*1000/FPS); s.g.clock.run_for(nc-clock); s.g.evaluate(ANIM,nc-clock); clock=nc
            cur=s.g.evaluate("([x,y])=>{const e=document.elementFromPoint(x,y);return e?getComputedStyle(e).cursor:'default'}",list(s.pos))
            s.track.append([round(s.pos[0],2),round(s.pos[1],2),cur])
            if f>=round(t0*FPS):
                k=f-round(t0*FPS)
                if DRAFT:
                    if k%(3 if "--fine" in sys.argv else 15)==0: s.g.screenshot(path=f"{out}/f{k:05d}.jpg",type="jpeg",quality=80,scale="css")
                else: s.g.screenshot(path=f"{out}/f{k:05d}.jpg",type="jpeg",quality=94)
            else: s.g.wait_for_timeout(12)
        o=round(t0*FPS); json.dump({"track":s.track[o:],"clicks":[[c[0]-t0,*c[1:]] for c in s.clicks if c[0]>=t0],"marks":s.marks},open(f"{out}/track.json","w"))
    def held(s): return bool(s.clicks) and s.clicks[-1][3]=="down"
gate={"shut":False,"q":[]}
exec(open("scenes.py").read())
try:
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=os.environ.get("SHOWCASE_CHROME")); c=b.new_context(viewport={"width":VW,"height":VH},device_scale_factor=1 if DRAFT else 1320/VW*2,timezone_id="Australia/Sydney",locale="en-AU",bypass_csp=True); g=c.new_page()
        g.on("pageerror",lambda e:print("PAGEERR",str(e)[:200]))
        g.clock.install(time=datetime.datetime.fromisoformat(NOW))
        out="cap/"+SC+("-draft" if DRAFT else ""); shutil.rmtree(out,ignore_errors=True); w=time.time()
        r=Rec(g); t0,t1=SCENES[SC](r,g); r.run(t0,t1,out); print(SC,"frames",len(r.track),"in",round(time.time()-w),"s","marks",{k:v and [round(x) for x in v] for k,v in r.marks.items()})
        b.close()
finally: srv.terminate()
