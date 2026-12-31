"""Joins master.mp4 and voice/final.wav, and writes the 1080p copy, the subtitles and a frame sheet. usage: finish.py "<out folder>/<name>"   Never overwrites."""
import json,subprocess,sys
from concurrent.futures import ThreadPoolExecutor
O=sys.argv[1]; j=["-i","master.mp4","-i","voice/final.wav","-map","0:v","-map","1:a","-c:a","aac","-b:a","256k","-shortest","-movflags","+faststart"]
bt=[x for k in("colorspace","color_primaries","color_trc") for x in("-"+k,"bt709")]
ff=lambda *a:subprocess.run(["ffmpeg","-v","error","-n",*a],check=True)
with ThreadPoolExecutor(2) as p: list(p.map(lambda a:ff(*a),[[*j,"-c:v","copy",O+" (4K).mp4"],[*j,"-vf","scale=1920:1080:flags=lanczos","-c:v","libx264","-crf","18","-pix_fmt","yuv420p",*bt,O+".mp4"]]))
f=lambda ms:"%02d:%02d:%02d,%03d"%(ms//3600000,ms//60000%60,ms//1000%60,ms%1000)
with open(O+".srt","x") as s:
    for i,c in enumerate(json.load(open("video/src/data.json"))["captions"]): s.write(f"{i+1}\n{f(max(0,round(c['start']*1000)))} --> {f(round(c['end']*1000))}\n{' '.join(w['w'] for w in c['words'])}\n\n")
e=subprocess.run(["ffmpeg","-hide_banner","-i",O+".mp4","-vf","blackdetect=d=0.05","-f","null","-"],capture_output=True,text=True); print(*[l[l.index("black_start"):] for l in e.stderr.splitlines() if "black_start" in l],sep="\n"); assert e.returncode==0,"does not decode"
subprocess.run(["ffmpeg","-v","error","-y","-i",O+".mp4","-vf","fps=1/2.5,scale=480:-1,tile=6x9:padding=6","-frames:v","1","sheet.jpg"],check=True); print("look at sheet.jpg")
