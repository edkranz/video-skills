"""timeline.json -> video/src/data.json: captions, mouth cues and word times, plus the cleaned narration."""
import os,sys,json,wave,numpy as np,re,subprocess
HOME=os.path.expanduser(os.environ.get("DONE_VIDEO_HOME","~/.done-video")); sys.path.insert(0,HOME+"/engine"); sys.argv=["x"]
import studio as S
tl=json.load(open("timeline.json")); F=30
words=[w for s in tl["scenes"] for w in s["words"]]
for w in words:  # spelled-out initials: say the letter names
    a=w["w"].strip(",.!?"); w["w"]=" ".join(a.replace(".","").lower()) if re.fullmatch(r"([A-Z]\.?){2,4}",a) else w["w"]
os.makedirs("video/public",exist_ok=True); subprocess.run(["ffmpeg","-v","error","-y","-i","voice/mix.wav","-af","highpass=f=70,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120:makeup=2,loudnorm=I=-16:TP=-1.5:LRA=9","-ar","48000","-ac","1","video/public/narration.wav"],check=True)
x=S.read_wav("video/public/narration.wav").astype(np.float64); cues=S.mouth_cues(words,S.loudness(x))
tl=json.load(open("timeline.json"))
fix=lambda t:t.replace("A.I.","AI").replace("P.B.I.","PBI").replace("...",",")
caps=[]
for s in tl["scenes"]:
    cur=[]
    for i,w in enumerate(s["words"]):
        cur.append({"w":fix(w["w"]),"s":w["start"],"e":w["end"]}); last=i==len(s["words"])-1
        gap=0 if last else s["words"][i+1]["start"]-w["end"]
        endp=bool(re.search(r"[.!?]$",w["w"])) and w["w"] not in("A.I.","P.B.I.")
        if last or endp or gap>.45 or (len(cur)>=3 and w["w"].endswith((",","..."))) or len(cur)>=10: caps.append(cur); cur=[]
m=[]
for c in caps:
    if m and re.search(r"[^.!?]$",m[-1][-1]["w"]) and (len(m[-1])<2 or len(c)<2) and len(m[-1])+len(c)<=9: m[-1]=m[-1]+c
    else: m.append(c)
caps=m; out=[]
for i,c in enumerate(caps):
    end=c[-1]["e"]+.35; 
    if i+1<len(caps): end=min(end,caps[i+1][0]["s"]-.04)
    out.append({"start":c[0]["s"]-.06,"end":end,"words":c})
json.dump({"fps":F,"durationInFrames":round(tl["total"]*F),"scenes":[{"id":s["id"],"start":s["start"],"end":s["end"],"words":[[w["w"],w["start"]] for w in s["words"]]} for s in tl["scenes"]],"captions":out,"speaking":[{"start":round(a*F),"end":round(b*F)} for a,b in tl["speaking"]],"cues":cues,"puppet":{**json.load(open(HOME+"/avatar/puppet.json")),"frame":{"x":155,"y":60,"size":850}}},open("video/src/data.json","w"))
print(len(cues),"cues",len(out),"captions"); print(" | ".join(" ".join(w["w"] for w in c["words"]) for c in out))
