import numpy as np, wave
from scipy.signal import butter,sosfilt,fftconvolve
SR=48000; BPM=120; B=60/BPM; BAR=4*B; NB=37; N=int((NB*BAR+1)*SR); rng=np.random.default_rng(77)
bus={k:np.zeros((N,2)) for k in("pad","sub","keys","pulse","lead","drum","kick","fx")}
hz=lambda m:440*2**((m-69)/12)
def put(b,t,x,g=1,pan=0):
    i=int(t*SR); x=np.asarray(x); 
    if x.ndim==1: x=np.stack([x*np.cos((pan+1)*np.pi/4),x*np.sin((pan+1)*np.pi/4)],1)*1.2
    n=min(len(x),N-i)
    if n>0: bus[b][i:i+n]+=x[:n]*g
def T(d): return np.arange(int(d*SR))/SR
def lp(x,f,o=2): return sosfilt(butter(o,f,"low",fs=SR,output="sos"),x,axis=0)
def hp(x,f,o=2): return sosfilt(butter(o,f,"high",fs=SR,output="sos"),x,axis=0)
def pluck(m,d=.9,br=1.):
    t=T(d); f=hz(m); x=0
    for k in range(1,13):
        if f*k<15000: x=x+np.sin(2*np.pi*f*k*t*(1+.0002*k*k)+k)*(1/k**1.15)*np.exp(-t*(3.4+(2.4/br)*k))
    return x*np.minimum(1,t/.003)*np.minimum(1,(d-t)/.03)
def bell(m,d=2.2):
    t=T(d); f=hz(m); return np.sin(2*np.pi*f*t+1.6*np.exp(-t*5)*np.sin(2*np.pi*f*2*t)+.5*np.exp(-t*12)*np.sin(2*np.pi*f*7*t))*np.exp(-t*2.2)*np.minimum(1,t/.004)*np.minimum(1,(d-t)/.05)
def saw(f,t,ph=0): 
    x=0
    for k in range(1,int(min(40,9000/f))+1): x=x+np.sin(2*np.pi*f*k*t+ph*k)/k
    return x
def pad(ms,d,cut):
    t=T(d+.7); L=R=0
    for m in ms:
        for c,(dl) in enumerate((-.006,.0,.007)):
            v=saw(hz(m)*(1+dl),t,rng.uniform(0,6)); L=L+v*(.5+.4*(c==0)); R=R+v*(.5+.4*(c==2))
    e=np.minimum(1,t/.35)*np.clip((d+.7-t)/.7,0,1); x=lp(np.stack([L*e,R*e],1),cut); return x/len(ms)
def bass(m,d,cut=420):
    t=T(d); f=hz(m); x=np.sin(2*np.pi*f*t)+.45*lp(saw(f,t),cut); x=np.tanh(1.3*x); return x*np.minimum(1,t/.006)*np.clip((d-t)/.04,0,1)*np.exp(-t*.9)
def kick(): t=T(.32); return np.tanh(1.6*np.sin(2*np.pi*(47*t+(110/28)*(1-np.exp(-28*t))))*np.exp(-t*11))+.12*rng.normal(size=len(t))*np.exp(-t*260)
def clap():
    t=T(.28); n=rng.normal(size=(len(t),2)); e=sum(np.where(t>=d,np.exp(-(t-d)*(95 if d<.02 else 21)),0) for d in(0,.009,.02)); return lp(hp(n*e[:,None],900),7500)*.5
def hat(o=False): t=T(.22 if o else .06); return hp(rng.normal(size=len(t)),7800)*np.exp(-t*(17 if o else 75))*.5
def rim(): t=T(.08); return (np.sin(2*np.pi*1750*t)+.5*np.sin(2*np.pi*840*t))*np.exp(-t*75)
def riser(d):
    t=T(d); n=rng.normal(size=(len(t),2)); out=np.zeros_like(n); k=24; L=len(t)//k+1
    for i in range(k): 
        s=slice(max(0,i*L-960),min(len(t),(i+1)*L)); seg=sosfilt(butter(2,[300*2**(i/k*3.6),700*2**(i/k*3.9)],"band",fs=SR,output="sos"),n[s],axis=0); w=np.ones(len(seg)); f=min(960,len(seg)); 
        if i: w[:f]=np.linspace(0,1,f)
        w[-f:]*=np.linspace(1,0,f) if i<k-1 else 1; out[s]+=seg*w[:,None]
    return out*((t/d)**2.2)[:,None]
def impact(): t=T(2.4); return np.stack([np.tanh(1.5*np.sin(2*np.pi*(36*t+3.2*(1-np.exp(-9*t))))*np.exp(-t*2.6))+.16*lp(rng.normal(size=len(t)),2600)*np.exp(-t*4)]*2,1)

# --- a restrained product-launch track: electric piano, a muted synth pulse, warm pad, sub bass, tight drums. Straight, not swung.
def keys(m,d=2.2,v=1.):
    t=T(d); f=hz(m); tine=.16*np.sin(2*np.pi*f*14*t)*np.exp(-t*22)*(m<76)
    x=np.sin(2*np.pi*f*t+(.95*v*np.exp(-t*3.2)+.12)*np.sin(2*np.pi*f*t)+tine)*np.exp(-t*(1.1+.012*(m-50)))*np.minimum(1,t/.005)*np.clip((d-t)/.18,0,1)
    tr=.12*np.sin(2*np.pi*4.0*t); return np.stack([x*(1+tr),x*(1-tr)],1)*.75
def pulse(m,br,d=.26):
    t=T(d); f=hz(m); x=0
    for k in range(1,15): x=x+np.sin(2*np.pi*f*k*t+.3*k)/k*np.exp(-k/br)*np.exp(-t*(9+2.2*k))
    return x*np.minimum(1,t/.004)*np.minimum(1,(d-t)/.04)
def sub(m,d): t=T(d); f=hz(m); return (np.sin(2*np.pi*f*t)+.22*np.sin(4*np.pi*f*t)+.07*np.sin(6*np.pi*f*t))*np.minimum(1,t/.012)*np.clip((d-t)/.06,0,1)
def snare(): t=T(.2); n=rng.normal(size=(len(t),2)); return lp(hp(n,1100),6800)*(np.exp(-t*26))[:,None]*.34+(np.sin(2*np.pi*196*t)*np.exp(-t*34)*.30)[:,None]
def shaker(): t=T(.05); return hp(rng.normal(size=len(t)),7000)*np.sin(np.pi*t/.05)**2*.5
def hit(): t=T(.7); return (np.tanh(1.3*np.sin(2*np.pi*(44*t+2.1*(1-np.exp(-16*t)))))*np.exp(-t*6.5))
# C minor / E flat: open, add9 voicings
Ab=(44,[60,63,67,70]);Bb=(46,[62,65,69,72]);Cm=(36,[58,63,67,70]);Eb=(39,[58,62,65,70]);Fm=(41,[60,63,67,68]);Gm=(43,[58,62,65,70]);EbG=(43,[58,63,65,70])
sec=[("hi",3),("ctf",7),("pain",3),("walrus",3),("dash",4),("portal",4),("people",4),("insights",4),("end",5)]; st={};n=0
for k,l in sec: st[k]=n; n+=l
P=[Ab,Bb,Eb]+[Ab,Ab,EbG,EbG,Fm,Fm,Bb]+[Cm,Cm,Fm]+[Cm,Cm,Bb]+[Ab,EbG,Fm,Bb]+[Ab,EbG,Cm,Bb]+[Fm,Gm,Ab,Bb]+[Ab,EbG,Cm,Bb]+[Ab,EbG,Fm,Bb,Eb]
inn=lambda b,*ks:any(st[k]<=b<st[k]+dict(sec)[k] for k in ks)
arp=[0,2,1,2,3,2,1,2]
for b in range(st["end"]+4):
    t0=b*BAR; r,v=P[b]; pain=inn(b,"pain"); eat=inn(b,"walrus") and b<st["walrus"]+2; groove=(st["walrus"]+2<=b<st["end"]); light=inn(b,"ctf") and b>=st["ctf"]+2; end=inn(b,"end")
    put("pad",t0,pad([r+12,*v[:3]],BAR,520+170*(b-st["pain"]) if pain else 1250 if groove else 850),.085 if groove else .10)
    # electric piano: held chords, with a pushed second hit in the groove
    if not pain and not eat:
        for i,m in enumerate(v): put("keys",t0+i*.009,keys(m,2.0,.8),.115)
        if groove or light:
            for i,m in enumerate(v[1:]): put("keys",t0+2.5*B+i*.006,keys(m,1.0,.6),.075)
    # pulse: steady eighths, opening up as the story does
    br=1.2 if b<st["ctf"] else 1.9 if inn(b,"ctf") else 1.0+.9*(b-st["pain"]) if pain else 2.0 if eat else 3.1 if groove else 2.2
    for s in range(16 if pain and b>=st["pain"]+1 or groove else 8):
        n16=16 if pain and b>=st["pain"]+1 or groove else 8; m=v[arp[s%8]]+(0 if not groove else 12 if s%8==4 else 0)
        put("pulse",t0+s*BAR/n16,pulse(m,br),(.20 if s%(n16//4)==0 else .13)*(.8 if n16==16 else 1),pan=.45*np.sin(s*2.4))
    # sub bass
    lo=r-12 if r>43 else r
    if groove or light:
        for s,l in((0,1.3),(1.5,.8),(2.5,1.3)): put("sub",t0+s*B,sub(lo,l*B),.36 if groove else .27)
    elif pain or eat: put("sub",t0,sub(lo,BAR*.98),.20+.03*(b-st["pain"]))
    elif b or end: put("sub",t0,sub(lo,BAR*.96),.24)
    # drums
    if groove:
        for s in range(4): put("kick",t0+s*B,kick(),.40)
        for s in(1,3): put("drum",t0+s*B,snare(),.40)
        for s in range(8): put("drum",t0+s*B/2,hat(),.13 if s%2 else .06,pan=.22)
        for s in range(16): put("drum",t0+s*B/4,shaker(),.055*(1 if s%4==2 else .6),pan=-.35)
    elif light:
        for s in(0,2): put("kick",t0+s*B,kick(),.28)
        for s in range(8): put("drum",t0+s*B/2,hat(),.075 if s%2 else .035,pan=.22)
        if b>=st["ctf"]+4:
            for s in(1,3): put("drum",t0+s*B,snare(),.17)
    elif pain:
        for s in range(8): put("drum",t0+s*B/2,hat(),.05+.012*(b-st["pain"]),pan=.3 if s%2 else -.3)
    elif end and b>=st["end"]+2:
        for s in(0,2): put("kick",t0+s*B,kick(),.26)
        for s in range(8): put("drum",t0+s*B/2,hat(),.06 if s%2 else .03,pan=.22)
# a short, plain motif on the piano: twice in the groove and once to close
motif=[[(0,75),(1.5,74),(2.5,70)],[(0,74),(2,70)],[(0,72),(1.5,75),(2.5,79)],[(0,77),(2,74)]]
for a in(st["portal"],st["insights"]):
    for i in range(4):
        for s,m in motif[i]: put("lead",(a+i)*BAR+s*B,keys(m+12 if m<72 else m,1.8,1.1),.105,pan=-.12)
for b,m in((0,75),(1,74),(2,70),(st["end"],75),(st["end"]+1,74),(st["end"]+2,72),(st["end"]+3,74)): put("lead",b*BAR+B*2,keys(m+12,2.2,.8),.070,pan=.15)
# joins, and four low hits where the answers are eaten
for k,l in(("ctf",.5),("walrus",1),("end",.5)): put("fx",(st[k]-l)*BAR,riser(l*BAR),.055)
put("fx",(st["walrus"]+1)*BAR,riser(BAR),.075)
for x in(2,3,4,5): put("fx",(st["walrus"]*4+x)*B,hit(),.42)
put("fx",(st["walrus"]+2)*BAR,impact(),.34); put("fx",st["end"]*BAR,impact(),.20)
for s in range(4): put("drum",(st["end"]*4-1)*B+s*B/4,snare(),.12+.06*s)
# the last chord, on the last word
h=(st["end"]+4)*BAR
for i,m in enumerate((51,58,63,67,70,74,77)): put("keys",h+i*.014,keys(m,2.0,1.),.17)
put("pad",h,pad([51,58,62,67],BAR*.9,1500),.12); put("sub",h,sub(39,BAR*.9),.34); put("fx",h,impact(),.28); put("lead",h+B,keys(86,2,.7),.05)
def verb(x,d,g):
    t=T(d); ir=hp(rng.normal(size=(len(t),2)),350)*np.exp(-t*6.9/d)[:,None]; ir=lp(ir,6500); ir/=np.sqrt((ir**2).sum(0)); return np.stack([fftconvolve(x[:,c],ir[:,c])[:N] for c in(0,1)],1)*g
def delay(x,dt,g):
    y=x.copy(); src=x
    for i in range(1,5): 
        k=int(dt*SR*i); s=np.zeros_like(x); s[k:]=x[:-k]*(g**i); y+=lp(s if i%2==0 else s[:,::-1],5200)
    return y

pu=delay(bus["pulse"],.75*B,.30); wet=verb(pu*.30+bus["keys"]*.5+bus["lead"]*1.0+bus["drum"]*.10+bus["pad"]*.3,1.7,.34)
sc=np.ones(N)
for b in range(st["walrus"]+2,st["end"]):
    for s in range(4): i=int((b*BAR+s*B)*SR); t=T(.30); sc[i:i+len(t)]=np.minimum(sc[i:i+len(t)],1-.42*np.exp(-t*10))
mus=(bus["pad"]*1.5+bus["sub"]*.36+pu*2.3+wet*1.5+bus["keys"]*1.15)*sc[:,None]+bus["lead"]*2.0+bus["drum"]*3.3+bus["kick"]*.60+bus["fx"]*.85
mus=hp(mus,32); mus=mus+.55*hp(mus,2200,1); mus=np.tanh(mus/np.abs(mus).max()*1.15)/np.tanh(1.15)*.62; end=int(NB*BAR*SR); mus=mus[:end]; f=int(.9*SR); mus[-f:]*=np.linspace(1,0,f)[:,None]**1.5
with wave.open("music/bed.wav","wb") as w: w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes((mus*30000).astype(np.int16).tobytes())
for k,b in bus.items(): print(k,round(20*np.log10(np.sqrt((b**2).mean())+1e-9),1),end="  ")
print("\nby part",[(k,round(float(20*np.log10(mus[int(st[k]*BAR*SR):int((st[k]+l)*BAR*SR)].std())),1)) for k,l in sec])
