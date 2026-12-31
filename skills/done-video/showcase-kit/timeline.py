"""Scenes on a 120 BPM bar grid; voice lines placed inside them, with extra pauses at chosen words. Writes timeline.json and narration.wav."""
import json, wave, subprocess, sys, numpy as np
BAR=60/120*4; SR=48000
# id, bars, [(voice take, start in scene, {word index: extra pause before it})]
S=[("hi",3,[("hi-1",.62,{4:(0,11)})]),
   ("ctf",7,[("ctf-1",.25,{10:.1,17:(0,18),21:.1,24:.1,28:.15})]),
   ("pain",3,[("pain-0",.25,{9:0})]),
   ("walrus",3,[("walrus-1",.25,{2:0,7:0,10:0})]),
   ("dash",4,[("dash-1",.35,{6:.3,16:.1})]),
   ("portal",4,[("portal-1",.25,{7:0,14:0})]),
   ("people",4,[("people-0",.25,{3:.3,10:(.5,15)})]),
   ("insights",4,[("insights-0",.25,{3:0,9:0})]),
   ("end",5,[("end-0",.25,{8:0,12:.2})])]
END={}; GRID=.25   # {word: least pause}: the word is held back until it lands on the next half beat. {word: (least pause, later word)}: pause here, so that the later word lands
def load(n):
    x=wave.open(f"voice/{n}.wav"); a=np.frombuffer(x.readframes(x.getnframes()),np.int16).astype(np.float64)
    if n in END:
        e=np.sqrt(np.convolve(a**2,np.ones(480)/480,"same")); lo,hi=int(LO*SR),int((HI+.03)*SR); k=lo+int(np.argmin(e[lo:hi])); print("cut at",round(k/SR,2),"level",round(e[k]),"of",round(e.max())); a=a[:k].copy(); f=int(.03*SR); a[-f:]*=np.linspace(1,0,f)
    return a
def words(n):
    c=json.load(open(f"voice/{n}.json"))["chars"]; w=[];cur=[]
    if n in END: c=[x for x in c if x[1]<END[n]]
    for ch in c+[[" ",0,0]]:
        if ch[0].isspace():
            if cur: w.append(cur)
            cur=[]
        else: cur.append(ch)
    return w
t=0; scenes=[]; allw=[]; total=sum(b for _,b,_ in S)*BAR; mix=np.zeros(int((total+1)*SR)); speaking=[]
for sid,bars,vs in S:
    sc={"id":sid,"start":t,"end":t+bars*BAR,"words":[]}
    for n,off,pauses in vs:
        a=load(n); ws=words(n); base=t+off; add=0; prev=0; e=np.sqrt(np.convolve(a**2,np.ones(480)/480,"same"))
        cuts=[]
        for i,w in enumerate(ws):
            if i in pauses:
                p,j=pauses[i] if isinstance(pauses[i],tuple) else (pauses[i],i); at=base+add+ws[j][0][1]+p; pauses[i]=p+((-at)%GRID if (-at)%GRID<GRID-.02 else 0); add+=pauses[i]
                lo,hi=int(ws[i-1][-1][1]*SR),int((w[0][1]+.12)*SR); k=lo+int(np.argmin(e[lo:hi])); cuts.append((k,pauses[i])); q=e<.12*np.median(e[e>300]); g=h=k
                while g>0 and q[g]: g-=1
                while h<len(q)-1 and q[h]: h+=1
                quiet=(h-g)/SR; c=k/SR; assert quiet>.03 and (quiet>.15 or ws[i-1][-1][2]-.1<c<w[0][1]+.05),f"{n}: no real silence before '{''.join(x[0] for x in w)}', the pause would split a word. Pause at an earlier comma or full stop instead: {{word: (least pause, this word)}}"
                print('pause',n,'|',''.join(c[0] for c in ws[i-1]),'...',''.join(c[0] for c in w),'gap',round(w[0][1]-ws[i-1][-1][1],2))
        add=0; pos=int(base*SR); f=int(.012*SR)
        for k,p in cuts+[(len(a),0)]:
            seg=a[prev:k].copy(); 
            if prev: seg[:f]*=np.linspace(0,1,f)
            if k<len(a): seg[-f:]*=np.linspace(1,0,f)
            mix[pos:pos+len(seg)]+=seg; pos+=len(seg)+int(p*SR); prev=k
        for i,w in enumerate(ws):
            if i in pauses: add+=pauses[i]
            sh=base+add; d={"w":"".join(c[0] for c in w),"start":w[0][1]+sh,"end":w[-1][2]+sh,"chars":[[c,x+sh,y+sh] for c,x,y in w]}
            sc["words"].append(d); allw.append(d)
        speaking.append([base,pos/SR])
        assert pos/SR<t+bars*BAR+.3,(n,pos/SR-t,bars*BAR)
    scenes.append(sc); t+=bars*BAR
json.dump({"bar":BAR,"total":total,"scenes":scenes,"speaking":speaking},open("timeline.json","w"))
pk=np.abs(mix).max(); mix=np.clip(mix,-32767,32767)
with wave.open("voice/mix.wav","wb") as w: w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes(mix.astype(np.int16).tobytes())
for s in scenes: print(f"{s['id']:9}{s['start']:7.2f}-{s['end']:7.2f}  "+" ".join(f"{w['w']}@{w['start']-s['start']:.2f}" for w in s["words"])+f"  | ends {s['words'][-1]['end']-s['start']:.2f}/{s['end']-s['start']:.2f}")
print("total",total)
