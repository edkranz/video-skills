import numpy as np, wave
from scipy.signal import butter,sosfilt,fftconvolve
SR=48000; BPM=120; B=60/BPM; BAR=4*B; NB=37; N=int((NB*BAR+1)*SR); rng=np.random.default_rng(21)
bus={k:np.zeros((N,2)) for k in("pad","bass","pluck","bell","drum","kick","fx")}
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

# --- the walrus band: tuba, marimba, clarinet-ish lead, finger snaps, water drops. Shuffled eighths = the waddle.
def tuba(m,d):
    t=T(d); f=hz(m)*(1-.035*np.exp(-t*38)); ph=2*np.pi*np.cumsum(f)/SR; x=sum(np.sin(k*ph)*a for k,a in((1,1),(2,.62),(3,.40),(4,.20),(5,.11),(6,.06)))
    return np.tanh(1.1*x)*np.minimum(1,t/.018)*np.clip((d-t)/.05,0,1)*(.72+.28*np.exp(-t*7))
def marimba(m,d=.7):
    t=T(d); f=hz(m); return (np.sin(2*np.pi*f*t)*np.exp(-t*6.2)+.34*np.sin(2*np.pi*3.93*f*t)*np.exp(-t*21)+.12*np.sin(2*np.pi*9.2*f*t)*np.exp(-t*55)+.05*rng.normal(size=len(t))*np.exp(-t*320))*np.minimum(1,t/.0015)*np.minimum(1,(d-t)/.03)
def reed(m,d):
    t=T(d); f=hz(m); v=1+.0045*np.sin(2*np.pi*5.4*t)*np.minimum(1,t/.25); ph=2*np.pi*np.cumsum(f*v)/SR; x=sum(np.sin(k*ph)*a for k,a in((1,1),(2,.05),(3,.36),(5,.17),(7,.07)))
    return x*np.minimum(1,t/.022)*np.clip((d-t)/.06,0,1)*(.82+.18*np.exp(-t*5))
def bloop(f0=420,d=.16): t=T(d); return np.sin(2*np.pi*np.cumsum(f0*(1+1.5*(t/d)**1.6))/SR)*np.sin(np.pi*np.minimum(1,t/d))**1.3
def snap(): t=T(.16); n=rng.normal(size=(len(t),2)); return sosfilt(butter(2,[1500,5200],"band",fs=SR,output="sos"),n,axis=0)*(np.exp(-t*48)+.6*np.exp(-np.maximum(0,t-.011)*70)*(t>.011))[:,None]
def shaker(): t=T(.07); return hp(rng.normal(size=len(t)),6200)*np.sin(np.pi*t/.07)**1.5*.5
def gulp(): t=T(.34); return np.sin(2*np.pi*np.cumsum(330*np.exp(-t*7)+70)/SR)*np.exp(-t*8)*np.minimum(1,t/.004)
SW=2/3                                   # where the off-beat eighth falls: a lazy shuffle
at=lambda bar,b8: (bar*4+b8//2+(SW if b8%2 else 0))*B
# F major, cheeky: F D7 Gm C7, darker for the pile of answers
Ch={"F":(41,[57,60,65,67]),"D7":(38,[54,60,62,66]),"Gm":(43,[58,62,65,67]),"C7":(36,[58,60,64,67]),"Bb":(34,[58,62,65,69]),"Bdim":(35,[56,59,62,65]),"Dm":(38,[57,62,65,69]),"Bbm":(34,[58,61,65,70]),"A7":(45,[55,61,64,67])}
sec=[("hi",3),("ctf",7),("pain",3),("walrus",3),("dash",4),("portal",4),("people",4),("insights",4),("end",5)]; st={};n=0
for k,l in sec: st[k]=n; n+=l
P=["F","D7","Gm"]+["F","F","D7","D7","Gm","C7","C7"]+["Dm","Bbm","A7"]+["Dm","Gm","C7"]+["F","D7","Gm","C7"]+["Bb","Bdim","F","D7"]+["Gm","C7","F","D7"]+["Bb","Bdim","F","C7"]+["Gm","C7","F","F","F"]
def inn(b,*ks): return any(st[k]<=b<st[k]+dict(sec)[k] for k in ks)
fifth=lambda r: r+7 if r<40 else r-5
hook=[[(0,77),(1,74),(2,72),(5,74),(6,77)],[(0,78),(2,74),(3,72),(6,69)],[(0,70),(1,74),(2,79),(5,77),(6,74)],[(0,76),(2,72),(3,70),(4,67),(7,72)]]
for b in range(st["end"]+4):
    r,v=Ch[P[b]]; quiet=inn(b,"hi","ctf"); pain=inn(b,"pain"); full=not quiet and not pain; big=inn(b,"dash","portal","people","insights"); last=b>=st["end"]
    # tuba: root on 1, fifth on 3, a pick-up into the next bar
    if pain:
        for i in range(8): put("bass",at(b,i),tuba(r+12 if i%4==2 else r,.16),.17+.03*(b-st["pain"]))
    else:
        put("bass",at(b,0),tuba(r,.34),.40); put("bass",at(b,4),tuba(fifth(r),.30),.34)
        if b%2 or full: put("bass",at(b,7),tuba(r+2 if b%4<3 else r-1,.14),.24)
        if big: put("bass",at(b,3),tuba(r+12,.13),.17)
    # marimba comp on the off-beats, answers in the gaps
    if not pain:
        for i in((1,3,5,7) if b>=st["ctf"] else (1,5)):
            for j,m in enumerate(v[:3]): put("pluck",at(b,i)+j*.004,marimba(m+12),.105 if i in(1,5) else .075,pan=-.35+.2*j)
        if quiet and b%2: 
            for i,m in((5,v[3]+12),(6,v[2]+12),(7,v[1]+12)): put("pluck",at(b,i),marimba(m+12),.12,pan=.4)
    else:
        for i in range(12): put("pluck",(b*4+i/3)*B,marimba(v[[0,1,2,3,2,1][i%6]]+12+12*(b-st["pain"]==2),.4),.07+.012*(b-st["pain"])*3,pan=.6*np.sin(i))
        put("pad",b*BAR,pad([m for m in v],BAR,700+300*(b-st["pain"])),.10)
    # lead: the walrus tune, only where the voice leaves room to be under it
    if (big and (b-st["dash"])%8<4) or last or inn(b,"hi"):
        for i,m in hook[b%4 if not inn(b,"hi") else b]:
            put("bell",at(b,i),reed(m if not last else m,.30),.050 if not last else .070,pan=.18)
    elif big:
        for i,m in hook[b%4]: put("pluck",at(b,i),marimba(m,.9),.17,pan=.25)
    # drums
    if full or b>=st["ctf"]+2 and not pain:
        put("kick",at(b,0),kick(),.34); put("kick",at(b,4),kick(),.30)
        if full: put("kick",at(b,3),kick(),.16)
    if not pain:
        for i in(2,6): put("drum",at(b,i),snap(),.42 if full else .30,pan=.1)
        if full:
            for i in range(8): put("drum",at(b,i),shaker(),.20 if i%2 else .11,pan=-.4)
            for i in(2,6): put("drum",at(b,i),clap(),.10 if b<st["dash"] else .15)
    else:
        for i in range(4+4*(b-st["pain"])): put("drum",(b*4+i*4/(4+4*(b-st["pain"])))*B,rim(),.07)
    # water drops
    if b%2==0 and not pain: put("fx",at(b,3),bloop(380+90*(b%5)),.075,pan=.55); put("fx",at(b,7),bloop(560+70*(b%3),.12),.055,pan=-.55)
# transitions: a rise into each new part, a slide-down gulp where the walrus eats, one big hit when it arrives
for k,l in(("ctf",.5),("pain",.5),("walrus",1.5),("dash",.5),("portal",.5),("end",1)): put("fx",(st[k]-l)*BAR,riser(l*BAR),.10)
for k in("walrus","dash","end"): put("fx",st[k]*BAR,impact(),.36 if k!="end" else .30)
for i,x in enumerate((2,3,4,5)): put("fx",(st["walrus"]*4+x)*B,gulp(),.34)
# stop on the last word, then the "ta-da"
h=(st["end"]+4)*BAR
for i,m in enumerate((53,57,60,65,69,72,77)): put("pluck",h+i*.014,marimba(m+12,1.6),.20,pan=-.6+.2*i)
put("bass",h,tuba(41-12,.8),.5); put("bass",h,tuba(41,.8),.36); put("kick",h,kick(),.5); put("fx",h,impact(),.34)
for m in(65,69,72): put("bell",h,reed(m+12,.9),.045,pan=.1)
put("fx",h+B*1.5,bloop(420,.2),.13,pan=.4); put("fx",h+B*2,bloop(700,.16),.11,pan=-.3)
def verb(x,d,g):
    t=T(d); ir=hp(rng.normal(size=(len(t),2)),350)*np.exp(-t*6.9/d)[:,None]; ir=lp(ir,6500); ir/=np.sqrt((ir**2).sum(0)); return np.stack([fftconvolve(x[:,c],ir[:,c])[:N] for c in(0,1)],1)*g
def delay(x,dt,g):
    y=x.copy(); src=x
    for i in range(1,5): 
        k=int(dt*SR*i); s=np.zeros_like(x); s[k:]=x[:-k]*(g**i); y+=lp(s if i%2==0 else s[:,::-1],5200)
    return y

pl=bus["pluck"]; wet=verb(pl*.55+bus["bell"]*.8+bus["drum"]*.20+bus["fx"]*.35+bus["pad"]*.4,1.1,.34)
mus=bus["pad"]*1.2+bus["bass"]*.62+pl*2.1+bus["bell"]*1.9+bus["drum"]*1.5+bus["kick"]*.70+bus["fx"]*.9+wet*1.4
mus=hp(mus,32); mus=np.tanh(mus/np.abs(mus).max()*1.5)/np.tanh(1.5); end=int(NB*BAR*SR); mus=mus[:end]; f=int(.8*SR); mus[-f:]*=np.linspace(1,0,f)[:,None]**1.5
with wave.open("music/bed.wav","wb") as w: w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes((mus*30000).astype(np.int16).tobytes())
for k,b in bus.items(): print(k,round(20*np.log10(np.sqrt((b**2).mean())+1e-9),1),end="  ")
print("\nby part",[(k,round(20*np.log10(mus[int(st[k]*BAR*SR):int((st[k]+l)*BAR*SR)].std()),1)) for k,l in sec])
