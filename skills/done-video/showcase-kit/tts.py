"""Voice script.json with the profile's ElevenLabs voice and exact word times. usage: tts.py <takes> [scene ids]   Costs characters: ask first."""
import json,os,sys,base64,subprocess,urllib.request,urllib.error,re
from concurrent.futures import ThreadPoolExecutor
k=os.environ["ELEVENLABS_API_KEY"]; only=set(sys.argv[2:]); takes=int(sys.argv[1])
HOME=os.path.expanduser(os.environ.get("DONE_VIDEO_HOME","~/.done-video")); VOICE=os.environ.get("SHOWCASE_VOICE_ID") or json.load(open(HOME+"/profile.json"))["voice"]["elevenlabs"]["voice_id"]; os.makedirs("voice",exist_ok=True)
def one(j):
    s,t=j; o=f"voice/{s['id']}-{t}"
    b={"text":s["text"],"model_id":"eleven_v4","seed":100+t,"voice_settings":{"stability":0.5,"similarity_boost":0.85}}
    r=urllib.request.Request("https://api.elevenlabs.io/v1/text-to-speech/"+VOICE+"/with-timestamps?output_format=mp3_44100_192",json.dumps(b).encode(),{"xi-api-key":k,"content-type":"application/json"})
    for q in ("192","128"):
        r.full_url=re.sub(r"44100_\d+",f"44100_{q}",r.full_url)
        try: x=urllib.request.urlopen(r,timeout=180); break
        except urllib.error.HTTPError as e:
            m=e.read().decode()[:300]
            if q=="128": return f"{o} FAIL {e.code} {m}"
    c=x.headers.get("character-cost"); d=json.load(x)
    subprocess.run(["ffmpeg","-v","error","-y","-f","mp3","-i","-","-ac","1","-ar","48000","-c:a","pcm_s16le",o+".wav"],input=base64.b64decode(d["audio_base64"]),check=True)
    a=d.get("alignment") or {}; ch=list(zip(a["characters"],a["character_start_times_seconds"],a["character_end_times_seconds"]))
    json.dump({"text":s["text"],"chars":ch},open(o+".json","w"))
    return f"{o} q{q} cost {c} match {''.join(z[0] for z in ch)==s['text']} dur {ch[-1][2]:.2f}"
jobs=[(s,t) for s in json.load(open("script.json")) if not only or s["id"] in only for t in range(takes)]
with ThreadPoolExecutor(3) as p:
    for r in p.map(one,jobs): print(r)
