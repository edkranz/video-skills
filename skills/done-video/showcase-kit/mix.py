"""Voice + ducked music + sound effects on the words and clicks -> voice/final.wav at -15 LUFS."""
import os,json,wave,numpy as np,subprocess
from scipy.ndimage import maximum_filter1d,uniform_filter1d
SR=48000; D=json.load(open("video/src/data.json")); S={s["id"]:s for s in D["scenes"]}; st=lambda i:S[i]["start"]
A=os.path.expanduser(os.environ.get("SHOWCASE_SFX","~/.claude/skills/media-use/audio/assets/sfx"))+"/"   # whoosh.mp3, pop.mp3, click.mp3 ...
def rd(p): 
    x=np.frombuffer(subprocess.run(["ffmpeg","-v","error","-i",p,"-ac","2","-ar",str(SR),"-f","f32le","-"],capture_output=True,check=True).stdout,np.float32).reshape(-1,2).astype(float); return x
N=int(D["durationInFrames"]/30*SR); v=np.zeros((N,2)); m=np.zeros((N,2)); fx=np.zeros((N,2))
a=rd("video/public/narration.wav")/np.sqrt(2)*np.sqrt(2); n=min(N,len(a)); v[:n]=a[:n]; b=rd("music/bed.wav"); n=min(N,len(b)); m[:n]=b[:n]
env=np.sqrt(np.maximum(0,uniform_filter1d(v[:,0]**2,int(.05*SR)))); on=(env>.012).astype(float); on=maximum_filter1d(on,int(.55*SR)); on=uniform_filter1d(uniform_filter1d(on,int(.28*SR)),int(.2*SR))
HI,LO=-5.0,-11.5; g=10**((HI+(LO-HI)*on)/20); m*=g[:,None]
cache={}
def put(name,t,db,dur=None):
    x=cache.setdefault(name,rd(A+name+".mp3")); k=np.argmax(np.abs(x).max(1)>.02); x=x[k:]
    if dur: x=x[:int(dur*SR)].copy(); f=int(.06*SR); x[-f:]*=np.linspace(1,0,f)[:,None]
    x=x/np.abs(x).max()*10**(db/20); i=int(t*SR); n=min(len(x),N-i); fx[i:i+n]+=x[:n]
w=lambda s,x,n=0:[q for q in S[s]["words"] if q[0].lower().strip(".,!?").startswith(x)][n][1]
for s in("ctf","pain","end"): put("whoosh",st(s)-.42,-18)
put("pop",w("hi","walrus"),-20); put("sparkle",w("hi","walrus")+.05,-27)
for i in(.5,1,1.5,2): put("whoosh-short",st("ctf")+i-.12,-26); put("pop",st("ctf")+i,-25)
put("click",st("ctf")+6,-17)
for x in("read","watch","try","tell"): put("pop",w("ctf",x),-20)
for i in range(3): put("click-soft",w("ctf","try")+.25+i*.25,-22)
put("typing",w("ctf","tell")+.4,-27,1.2)
for i in range(14): put("pop",st("pain")+.5+3.4*(i/14)**.8,-29)
for i,x in enumerate((1,1.5,2,2.5)): put("whoosh-short",st("walrus")+x-.4,-25); put("impact-bass-1",st("walrus")+x-.03,-23,.4)
put("whoosh",w("walrus","serves")-.1,-20); put("sparkle",w("walrus","one"),-26)
T=json.load(open("video/src/tracks.json"))
for s,t in T.items():
    for c in t["clicks"]:
        if c[3]=="down": put("click",st(s)+c[0],-14)
put("chime",w("portal","account")+.4,-25)
put("pop",w("people","compare"),-24); put("chime",w("people","twin"),-22)
put("pop",w("insights","against"),-23); put("pop",w("insights","bringing"),-23)
put("typing",w("end","fill")+.1,-25,1.7); put("click-soft",w("end","somebody")-.3,-16); put("pop",w("end","somebody"),-20)
put("whoosh-short",w("end","that's")-.3,-22); put("sparkle",st("end")+8,-24)
mix=v+m+fx
def lufs(x,n):
    with wave.open(f"voice/{n}.wav","wb") as o: o.setnchannels(2);o.setsampwidth(2);o.setframerate(SR);o.writeframes((np.clip(x,-1,1)*32767).astype(np.int16).tobytes())
    e=subprocess.run(["ffmpeg","-hide_banner","-i",f"voice/{n}.wav","-af","ebur128","-f","null","-"],capture_output=True,text=True).stderr; print(n,[l.strip() for l in e.splitlines() if l.strip().startswith("I:")][-1],"peak",round(20*np.log10(np.abs(x).max()),1))
for x,n in((v,"m-voice"),(m,"m-music"),(fx,"m-fx"),(mix,"m-all")): lufs(x,n)
r=lambda x,mk:20*np.log10(np.sqrt((x[mk]**2).mean())+1e-9); sp=on>.9; print("while talking: voice",round(r(v,sp),1),"music",round(r(m,sp),1),"| gaps: music",round(r(m,on<.1),1))
subprocess.run(["ffmpeg","-v","error","-y","-i","voice/m-all.wav","-af","alimiter=limit=0.84:level=false,loudnorm=I=-15:TP=-1.2:LRA=9:linear=true","-ar","48000","voice/final.wav"],check=True)
