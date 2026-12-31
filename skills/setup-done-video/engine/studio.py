# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy>=2", "opencv-python-headless>=4.10", "cmudict>=1.0", "faster-whisper>=1.1"]
# ///
"""done-video studio: the parts of a done video that need code. The skills do everything else.

Run with uv on macOS, Windows or Linux:  uv run <engine>/studio.py <command> ...

  home                          print the home folder's absolute path
  install                       copy this engine to the home folder, install the video template, rebuild the rig
  doctor                        check tools, profile, voice and avatar; prints FIX lines for what is missing
  avatar <portrait.png>         build the camera-box face rig from a cartoon portrait, with check images
  transcribe <audio>            print what is said, sentence by sentence with times (for picking voice clips)
  voices                        list the ElevenLabs account's own voices (cloned and professional)
  clone "<name>" <audio>...     make an ElevenLabs instant voice clone from samples; prints its voice_id
  open <file>                   open a file in the default app (play audio, watch a video, view an image)
  say "<text>" <out.wav> [--final]   voice one line in the profile's cloned voice (not the system voice), to hear it
  preview [--final]             a short video of the avatar talking in the profile's voice
  new <name>                    start a video folder with a starter script
  attach <video>                copy the current avatar rig into a video (after an avatar change or rig update)
  voice <video> [--final] [--dry-run]   voice every line of the script (cached; only changed lines are voiced)
  layout <video>                time the lines; build the narration, captions, mouth cues and props.json
  render <video> [--still N]    render the mp4 (or frame N to a png), check loudness, write a frame sheet
  mouth <video> <seconds> [--frames N]   what the mouth does at a moment: the line, its timing, the words heard,
                                the shape cued each frame, and a strip of those frames from the newest render

The home folder is ~/.done-video (or $DONE_VIDEO_HOME): profile.json, avatar/, voice/ and the installed engine/.
API keys come only from the environment (ELEVENLABS_API_KEY); nothing here stores or prints one.
"""
import base64, hashlib, json, os, platform, re, shutil, subprocess, sys, urllib.request, wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
HOME = Path(os.environ.get('DONE_VIDEO_HOME', Path.home() / '.done-video'))
PROFILE = HOME / 'profile.json'
FPS, SR = 30, 48000
RIG_VERSION = 4  # bump when face.py's detection or export changes, so install rebuilds every rig
# Windows consoles default to a legacy code page; names like "Zoë" and curly quotes must print.
for stream in (sys.stdout, sys.stderr):
    stream.reconfigure(encoding='utf-8', errors='replace')


def die(msg):
    sys.exit(f'error: {msg}')


def load_profile():
    if not PROFILE.exists():
        die(f'no profile at {PROFILE}: run the setup-done-video skill first')
    return json.loads(PROFILE.read_text(encoding="utf-8"))


def save_profile(p):
    PROFILE.write_text(json.dumps(p, indent=2) + '\n', encoding="utf-8")


def tool(name):
    """A tool on PATH, by its real file name (npx is npx.cmd on Windows)."""
    path = shutil.which(name)
    if not path:
        die(f'{name} is not installed: the setup-done-video skill installs it')
    return path


def run(cmd, **kw):
    return subprocess.run([str(c) for c in cmd], check=True, **kw)


def videos_dir(p):
    return Path(os.path.expanduser(p.get('videos_dir', '~/done-videos')))


def video_path(arg, p):
    v = Path(arg)
    return v if v.is_dir() else videos_dir(p) / arg


def fill(text, p):
    person = p['person']
    out = text.replace('{{ai_name}}', person['ai_name']).replace('{{ai_name_tts}}', person.get('ai_name_tts', person['ai_name']))
    return re.sub(r'(?<=[A-Z]\.)\.(?!\.)', '', out)  # "Alex's A.I." ending a sentence gets one full stop


def local_voice_backend():
    """Where the local Qwen voice can run: Apple Silicon (MLX), an NVIDIA GPU (CUDA), or nowhere."""
    if sys.platform == 'darwin' and platform.machine() == 'arm64':
        return 'mlx'
    if shutil.which('nvidia-smi') and subprocess.run(['nvidia-smi', '-L'], capture_output=True).returncode == 0:
        return 'cuda'
    return None


# ---------------------------------------------------------------- install

def cmd_install(args):
    """Copy the engine into HOME/engine (keeping installed packages), install the template, rebuild the rig."""
    dest = HOME / 'engine'
    HOME.mkdir(parents=True, exist_ok=True)
    if HERE != dest:
        modules = dest / 'template' / 'node_modules'
        keep = modules.exists() and (dest / 'template' / 'package.json').read_bytes() == (HERE / 'template' / 'package.json').read_bytes()
        if keep:
            shutil.move(str(modules), str(HOME / '.node_modules.keep'))
        shutil.rmtree(dest, ignore_errors=True)
        shutil.copytree(HERE, dest, ignore=shutil.ignore_patterns('node_modules', '__pycache__', 'out'))
        if keep:
            shutil.move(str(HOME / '.node_modules.keep'), str(modules))
    template = dest / 'template'
    if not (template / 'node_modules').exists():
        print('installing the video template (Remotion), once...')
        run([tool('npm'), 'install', '--no-audit', '--no-fund', '--loglevel=error'], cwd=template)
    version = (dest / 'VERSION').read_text(encoding="utf-8").strip()
    if PROFILE.exists():
        p = load_profile()
        portrait = HOME / p.get('avatar', {}).get('portrait', 'avatar/portrait.png')
        rig = HOME / 'avatar' / 'puppet.json'
        if portrait.exists() and (not rig.exists() or json.loads(rig.read_text(encoding="utf-8")).get('version') != RIG_VERSION):
            print('rebuilding the face rig for this engine...')
            build_avatar(portrait)
        p['engine_version'] = version
        save_profile(p)
    print(f'engine {version} installed at {dest}')


# ---------------------------------------------------------------- doctor

def cmd_doctor(args):
    oks, fixes = [], []
    def check(cond, good, bad):
        (oks if cond else fixes).append(good if cond else bad)
    for t in ['ffmpeg', 'node', 'npm', 'npx']:
        check(shutil.which(t), f'{t} is installed', f'install {t}')
    if shutil.which('node'):
        major = int(re.findall(r'\d+', subprocess.run([shutil.which('node'), '--version'], capture_output=True, text=True).stdout)[0])
        check(major >= 18, f'node {major}', f'node {major} is too old: install node 18 or newer')
    engine = HOME / 'engine'
    if (engine / 'VERSION').exists():
        oks.append(f'engine {(engine / "VERSION").read_text(encoding="utf-8").strip()} installed')
        check((engine / 'template' / 'node_modules').exists(), 'video template packages installed', 'run: studio.py install')
        if (HERE / 'VERSION').exists() and HERE != engine and (HERE / 'VERSION').read_text(encoding="utf-8") != (engine / 'VERSION').read_text(encoding="utf-8"):
            fixes.append(f'engine {(HERE / "VERSION").read_text(encoding="utf-8").strip()} is available: run the setup-done-video skill to update')
    else:
        fixes.append('engine not installed: run studio.py install')
    backend = local_voice_backend()
    oks.append(f'local voice possible here: {backend or "no (needs Apple Silicon or an NVIDIA GPU)"}')
    if not PROFILE.exists():
        fixes.append(f'no profile at {PROFILE}: run the setup-done-video skill')
    else:
        p = load_profile()
        v = p.get('voice', {})
        for role in ['draft', 'final']:
            check(v.get(role) in ('elevenlabs', 'qwen'), f'{role} voice: {v.get(role)}', f'voice.{role} must be elevenlabs or qwen (never the system voice)')
        if 'elevenlabs' in (v.get('draft'), v.get('final')):
            check(os.environ.get('ELEVENLABS_API_KEY'), 'ELEVENLABS_API_KEY is set', 'set ELEVENLABS_API_KEY in your shell profile (never in chat)')
            check(v.get('elevenlabs', {}).get('voice_id'), 'ElevenLabs voice chosen', 'set voice.elevenlabs.voice_id (setup-done-video, Voice)')
        if 'qwen' in (v.get('draft'), v.get('final')):
            q = v.get('qwen', {})
            check(backend, 'this machine can run the local voice', 'this machine cannot run the local voice: use elevenlabs for draft and final')
            check((HOME / q.get('ref_audio', 'voice/ref.wav')).exists() and q.get('ref_text'), 'local voice reference clip and transcript',
                  'make the local voice reference clip (setup-done-video, Voice)')
        check((HOME / 'avatar' / 'puppet.json').exists(), 'avatar rig built', 'build the avatar (setup-done-video, Avatar)')
        check(p.get('person', {}).get('ai_name'), 'AI name set', 'set person.ai_name in the profile')
    for m in oks:
        print('OK  ', m)
    for m in fixes:
        print('FIX ', m)
    print('ready' if not fixes else f'{len(fixes)} to fix')
    sys.exit(1 if fixes else 0)


# ---------------------------------------------------------------- avatar

def build_avatar(portrait):
    import cv2
    sys.path.insert(0, str(HERE))
    import face
    img = face.imread(portrait)
    if img is None:
        die(f'cannot read {portrait}')
    try:
        rig = face.Rig(img)
    except face.FaceNotFound as e:
        die(f'no face found in {portrait} ({e}). The portrait must be front-facing flat cartoon art with both eye '
            'whites showing and a closed mouth line; generate it again with the setup prompt')
    av = HOME / 'avatar'
    (av / 'check').mkdir(parents=True, exist_ok=True)
    found, visemes = face.check_images(img, rig)
    face.imwrite(av / 'check' / 'found.png', found)
    face.imwrite(av / 'check' / 'visemes.png', visemes)
    manifest = face.export(rig, av / 'puppet')
    manifest['version'] = RIG_VERSION
    (av / 'puppet.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding="utf-8")
    if Path(portrait).resolve() != (av / 'portrait.png').resolve():
        face.imwrite(av / 'portrait.png', img)
    print(f'rig built: eyes {[(round(e[0]), round(e[1])) for e in rig.f["eyes"]]}, mouth {tuple(round(v) for v in rig.f["mouth"])}')
    print(f'check images: {av / "check" / "found.png"} and {av / "check" / "visemes.png"}')


def cmd_avatar(args):
    build_avatar(Path(args[0]))
    if PROFILE.exists():
        p = load_profile()
        p.setdefault('avatar', {})['portrait'] = 'avatar/portrait.png'
        save_profile(p)


# ---------------------------------------------------------------- voice

def to_wav(src_bytes_or_path, out, fmt=None):
    """Any audio in, 48 kHz mono 16-bit wav out."""
    cmd = [tool('ffmpeg'), '-v', 'error', '-y']
    if isinstance(src_bytes_or_path, (bytes, bytearray)):
        cmd += (['-f', fmt] if fmt else []) + ['-i', '-']
        subprocess.run(cmd + ['-ac', '1', '-ar', str(SR), '-c:a', 'pcm_s16le', str(out)], input=src_bytes_or_path, check=True)
    else:
        run(cmd + ['-i', src_bytes_or_path, '-ac', '1', '-ar', str(SR), '-c:a', 'pcm_s16le', out])


def read_wav(path):
    with wave.open(str(path)) as w:
        return np.frombuffer(w.readframes(w.getnframes()), np.int16)


def write_wav(path, x):
    with wave.open(str(path), 'wb') as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(SR)
        w.writeframes(x.astype(np.int16).tobytes())


def elevenlabs(text, cfg, out):
    """One line through ElevenLabs, written to <out>. Returns the time each character of `text` is spoken,
    [[char, start, end]] in seconds, which ElevenLabs gives at no extra cost."""
    key = os.environ.get('ELEVENLABS_API_KEY') or die('ELEVENLABS_API_KEY is not set in the environment')
    prefix = cfg.get('prefix', '')
    body = {'text': prefix + text, 'model_id': cfg.get('model_id', 'eleven_v4'),
            'voice_settings': {'stability': cfg.get('stability', 0.5), 'similarity_boost': cfg.get('similarity_boost', 0.85)}}
    if cfg.get('seed') is not None:
        body['seed'] = cfg['seed']
    req = urllib.request.Request(f'https://api.elevenlabs.io/v1/text-to-speech/{cfg["voice_id"]}/with-timestamps?output_format=mp3_44100_128',
                                 data=json.dumps(body).encode(), headers={'xi-api-key': key, 'content-type': 'application/json'})
    try:
        r = json.load(urllib.request.urlopen(req, timeout=120))
    except urllib.error.HTTPError as e:
        die(f'ElevenLabs said {e.code}: {e.read().decode()[:300]}')
    to_wav(base64.b64decode(r['audio_base64']), out, 'mp3')
    a = r.get('alignment') or {}
    chars = list(zip(a.get('characters', []), a.get('character_start_times_seconds', []), a.get('character_end_times_seconds', [])))
    return [list(c) for c in chars[len(prefix):]] if ''.join(c[0] for c in chars[len(prefix):]) == text else None


_align_denied = False


def eleven_align(text, wav):
    """Character times for audio already voiced (any engine), from ElevenLabs forced alignment: [[char, start, end]],
    or None without a key, or when the key is not allowed to use it (the restricted-key setting "Forced Alignment")."""
    global _align_denied
    key = os.environ.get('ELEVENLABS_API_KEY')
    if not key or _align_denied:
        return None
    boundary = 'doneVideo' + hashlib.sha1(text.encode()).hexdigest()[:16]
    data = (f'--{boundary}\r\nContent-Disposition: form-data; name="text"\r\n\r\n{text}\r\n'
            f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="line.wav"\r\nContent-Type: audio/wav\r\n\r\n').encode() \
        + Path(wav).read_bytes() + f'\r\n--{boundary}--\r\n'.encode()
    req = urllib.request.Request('https://api.elevenlabs.io/v1/forced-alignment', data=data,
                                 headers={'xi-api-key': key, 'content-type': f'multipart/form-data; boundary={boundary}'})
    try:
        r = json.load(urllib.request.urlopen(req, timeout=120))
    except urllib.error.HTTPError as e:
        _align_denied = True
        print(f'note: no exact timings for voiced lines (ElevenLabs forced alignment said {e.code}); using Whisper\'s.'
              + (' Allow "Forced Alignment" on the API key to get them.' if e.code == 401 else ''))
        return None
    return [[c['text'], c['start'], c['end']] for c in r.get('characters', [])]


_whisper = None


def transcribe(path):
    """Words with times, from faster-whisper (CPU, any OS)."""
    global _whisper
    if _whisper is None:
        from faster_whisper import WhisperModel
        _whisper = WhisperModel('base.en', device='cpu', compute_type='int8')
    # Decode with ffmpeg rather than faster-whisper's PyAV loader, which breaks on newer PyAV releases.
    pcm = subprocess.run([tool('ffmpeg'), '-v', 'error', '-i', str(path), '-ac', '1', '-ar', '16000', '-f', 's16le', '-'],
                         capture_output=True, check=True).stdout
    audio = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768
    segs, _ = _whisper.transcribe(audio, language='en', word_timestamps=True, vad_filter=False)
    return [{'w': w.word.strip(), 'start': w.start, 'end': w.end} for s in segs for w in s.words]


def wer(ref, hyp):
    norm = lambda s: re.sub(r"[^a-z0-9' ]", ' ', s.lower()).split()
    r, h = norm(ref), norm(hyp)
    d = list(range(len(h) + 1))
    for i in range(1, len(r) + 1):
        prev, d[0] = d[0], i
        for j in range(1, len(h) + 1):
            prev, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, prev + (r[i - 1] != h[j - 1]))
    return d[len(h)] / max(1, len(r))


QWEN_DEPS = {
    'mlx': ['--with', 'mlx-audio==0.5.9', '--with', 'soundfile'],
    'cuda': ['--with', 'qwen-tts', '--with', 'soundfile', '--with', 'torch', '--index', 'https://download.pytorch.org/whl/cu128',
             '--index-strategy', 'unsafe-best-match'],
}


def qwen(jobs, cfg, seed):
    """Voice many lines with the local Qwen3-TTS clone, in one model load. jobs: [{text, out}]."""
    backend = cfg.get('backend') or local_voice_backend() or die('no local voice on this machine (needs Apple Silicon or an NVIDIA GPU)')
    spec = HOME / 'voice' / 'qwen-jobs.json'
    spec.write_text(json.dumps({'jobs': [{'text': j['text'], 'out': str(j['raw'])} for j in jobs], 'seed': seed, 'backend': backend,
                                'model': cfg.get('model'), 'ref_audio': str(HOME / cfg.get('ref_audio', 'voice/ref.wav')), 'ref_text': cfg['ref_text']}))
    run([tool('uv'), 'run', '--no-project', '--python', '3.12', *QWEN_DEPS[backend], 'python', HERE / 'studio.py', '_qwen', spec])


def qwen_worker(spec_path):
    """Runs inside the local-voice environment (see QWEN_DEPS): loads the model once and voices each job."""
    spec = json.loads(Path(spec_path).read_text(encoding="utf-8"))
    import soundfile as sf
    if spec['backend'] == 'mlx':
        import mlx.core as mx
        from mlx_audio.tts.utils import load_model
        from mlx_audio.utils import load_audio
        mx.set_cache_limit(512 * 2 ** 20)
        model = load_model(spec['model'] or 'mlx-community/Qwen3-TTS-12Hz-1.7B-Base-bf16')
        ref = load_audio(spec['ref_audio'], sample_rate=24000)
        for i, j in enumerate(spec['jobs']):
            mx.random.seed(spec['seed'] + i)
            chunks = [np.array(r.audio, dtype=np.float32) for r in model.generate(
                text=j['text'], ref_audio=ref, ref_text=spec['ref_text'], lang_code='en', temperature=0.95, top_k=100, top_p=0.95,
                repetition_penalty=1.5, max_tokens=60 + 15 * len(j['text'].split()), split_pattern=None, verbose=False)]
            sf.write(j['out'], np.concatenate(chunks) if chunks else np.zeros(2400, np.float32), 24000)
            mx.clear_cache()
            print(f'  voiced {i + 1}/{len(spec["jobs"])}', file=sys.stderr)
    else:
        import torch
        from qwen_tts import Qwen3TTSModel
        model = Qwen3TTSModel.from_pretrained(spec['model'] or 'Qwen/Qwen3-TTS-12Hz-1.7B-Base', device_map='cuda:0',
                                              dtype=torch.bfloat16, attn_implementation='sdpa')
        for i, j in enumerate(spec['jobs']):
            torch.manual_seed(spec['seed'] + i)
            wavs, sr = model.generate_voice_clone(text=j['text'], language='English', ref_audio=spec['ref_audio'], ref_text=spec['ref_text'])
            sf.write(j['out'], wavs[0], sr)
            print(f'  voiced {i + 1}/{len(spec["jobs"])}', file=sys.stderr)


def voice_lines(items, p, final, dry=False):
    """Voice [{text, out}] with the profile's draft or final engine, caching by text and settings.

    Writes <out> (48 kHz wav) and <out>.json (the spoken words with times). Returns the engine used.
    Word times are exact ('aligned': ElevenLabs character timestamps or forced alignment) when ElevenLabs gives
    them, otherwise Whisper's ('whisper', up to a third of a second off). The WER check always uses Whisper.
    """
    v = p['voice']
    engine = v['final' if final else 'draft']
    want = 'aligned' if os.environ.get('ELEVENLABS_API_KEY') else 'whisper'
    if engine not in ('elevenlabs', 'qwen'):
        die(f'voice.{"final" if final else "draft"} is {engine!r}: it must be elevenlabs or qwen (never the system voice)')
    cfg = v[engine]
    todo = [i for i in items if not (Path(i['out']).exists() and Path(str(i['out']) + '.json').exists())]
    if not dry:
        for i in items:  # lines timed less exactly than this machine can now: time them again
            meta = Path(str(i['out']) + '.json')
            if i in todo:
                continue
            m = json.loads(meta.read_text(encoding="utf-8"))
            if m.get('timing') not in ('whisper', 'aligned'):
                m = timed(i['text'], i['out'])
            if m['timing'] == 'whisper' and want == 'aligned':
                m = with_chars(m, eleven_align(i['text'], i['out']))
            meta.write_text(json.dumps(m), encoding="utf-8")
    chars = sum(len(i['text']) for i in todo)
    print(f'{engine}: {len(items) - len(todo)} lines cached, {len(todo)} to voice ({chars} characters)')
    if dry or not todo:
        return engine
    if engine == 'elevenlabs':
        for i in todo:
            chars = elevenlabs(i['text'], cfg, i['out'])
            meta = with_chars(timed(i['text'], i['out']), chars or eleven_align(i['text'], i['out']))
            Path(str(i['out']) + '.json').write_text(json.dumps(meta), encoding="utf-8")
            err = meta['wer']
            print(f'  voiced ({"ok" if err <= 0.25 else f"WER {err:.2f}, check by ear"}): {i["text"][:70]}')
        return engine
    # Local voice: voice, check each take with Whisper, and retake the ones that drift from the text.
    for attempt in range(3):
        for i in todo:
            i['raw'] = Path(str(i['out']) + '.raw.wav')
        qwen(todo, cfg, seed=1000 + 97 * attempt)
        retry = []
        for i in todo:
            to_wav(i['raw'], i['out'])
            i['raw'].unlink()
            meta = timed(i['text'], i['out'])
            err = meta['wer']
            if err <= 0.25 or attempt == 2:
                meta = with_chars(meta, eleven_align(i['text'], i['out']))
            if err > 0.25 and attempt < 2:
                retry.append(i)
                Path(i['out']).unlink()
                continue
            Path(str(i['out']) + '.json').write_text(json.dumps(meta), encoding="utf-8")
            print(f'  voiced ({"ok" if err <= 0.25 else f"WER {err:.2f}, check by ear"}): {i["text"][:70]}')
        if not retry:
            break
        print(f'retaking {len(retry)} line(s) that did not match the text')
        todo = retry
    return engine


def timed(text, wav):
    """A voiced line's metadata: the words Whisper hears with their times, and how far they drift from the text."""
    words = transcribe(wav)
    return {'text': text, 'words': words, 'wer': round(wer(text, ' '.join(w['w'] for w in words)), 2), 'timing': 'whisper'}


def with_chars(meta, chars):
    """The metadata with exact times, when there are any: each word of the text with its characters' times, which
    replace Whisper's word times (off by up to a third of a second). Whisper's words still give the WER check."""
    if not chars:
        return meta
    words, cur = [], []
    for c in chars + [[' ', None, None]]:
        if c[0].isspace():
            if cur:
                words.append({'w': ''.join(x[0] for x in cur), 'start': cur[0][1], 'end': cur[-1][2], 'chars': cur})
            cur = []
        else:
            cur.append([c[0], round(c[1], 3), round(c[2], 3)])
    return {**meta, 'words': words, 'timing': 'aligned'}


def line_key(engine, cfg, text):
    keep = {k: cfg.get(k) for k in ['voice_id', 'model_id', 'stability', 'similarity_boost', 'prefix', 'seed', 'ref_audio', 'ref_text', 'model']}
    return hashlib.sha1(json.dumps([engine, keep, text], sort_keys=True).encode()).hexdigest()[:16]


def cmd_transcribe(args):
    """Print what is said in an audio file, with each word's time, to pick and caption voice clips."""
    wav = HOME / 'voice' / 'transcribe.wav'
    wav.parent.mkdir(parents=True, exist_ok=True)
    to_wav(args[0], wav)
    words = transcribe(wav)
    line, start = [], None
    for w in words:
        start = w['start'] if start is None else start
        line.append(w['w'])
        if re.search(r'[.!?]$', w['w']):
            print(f'[{start:7.2f} - {w["end"]:7.2f}] {" ".join(line)}')
            line, start = [], None
    if line:
        print(f'[{start:7.2f} - {words[-1]["end"]:7.2f}] {" ".join(line)}')


def eleven_get(path):
    key = os.environ.get('ELEVENLABS_API_KEY') or die('ELEVENLABS_API_KEY is not set in the environment (restart Claude Code after adding it)')
    try:
        return json.load(urllib.request.urlopen(urllib.request.Request(f'https://api.elevenlabs.io{path}', headers={'xi-api-key': key}), timeout=60))
    except urllib.error.HTTPError as e:
        die(f'ElevenLabs said {e.code}: {e.read().decode()[:300]}')


def cmd_voices(args):
    """The account's own voices only: the premade library is long and never the person."""
    voices = [v for v in eleven_get('/v1/voices')['voices'] if v['category'] in ('cloned', 'professional', 'generated')]
    for v in voices:
        print(f"{v['voice_id']}  {v['category']:<12}  {v['name']}")
    if not voices:
        print('no cloned voices in this account yet')


def cmd_clone(args):
    """An instant voice clone from samples (needs a paid ElevenLabs plan). Prints the new voice_id."""
    key = os.environ.get('ELEVENLABS_API_KEY') or die('ELEVENLABS_API_KEY is not set in the environment (restart Claude Code after adding it)')
    name, files = args[0], [Path(f) for f in args[1:]]
    if not files:
        die('give at least one audio sample')
    boundary = 'doneVideo' + hashlib.sha1(name.encode()).hexdigest()[:16]
    parts = []
    def field(k, v):
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    field('name', name)
    field('remove_background_noise', 'true')
    field('description', 'Cloned for done videos')
    for f in files:
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="files"; filename="{f.name}"\r\nContent-Type: application/octet-stream\r\n\r\n'.encode()
                     + f.read_bytes() + b'\r\n')
    parts.append(f'--{boundary}--\r\n'.encode())
    req = urllib.request.Request('https://api.elevenlabs.io/v1/voices/add', data=b''.join(parts),
                                 headers={'xi-api-key': key, 'content-type': f'multipart/form-data; boundary={boundary}'})
    try:
        r = json.load(urllib.request.urlopen(req, timeout=300))
    except urllib.error.HTTPError as e:
        die(f'ElevenLabs said {e.code}: {e.read().decode()[:300]} (cloning needs a paid plan)')
    print(f"voice_id {r['voice_id']}")


def cmd_open(args):
    path = str(Path(args[0]).resolve())
    if sys.platform == 'win32':
        os.startfile(path)
    else:
        subprocess.Popen(['open' if sys.platform == 'darwin' else 'xdg-open', path])
    print(f'opened {path}')


def cmd_home(args):
    print(HOME.resolve())


def cmd_attach(args):
    vdir = video_path(args[0], load_profile())
    attach_puppet(vdir)
    print(f'rig copied into {vdir}; run layout and render again to use it')


def cmd_say(args):
    final = '--final' in args
    text, out = [a for a in args if a != '--final'][:2]
    p = load_profile()
    tmp = HOME / 'voice' / 'say.wav'
    tmp.parent.mkdir(parents=True, exist_ok=True)
    for f in [tmp, Path(str(tmp) + '.json')]:
        f.unlink(missing_ok=True)
    voice_lines([{'text': fill(text, p), 'out': tmp}], p, final)
    shutil.copy(tmp, out)
    print(f'wrote {out}')


def script_items(vdir, p, final):
    script = json.loads((vdir / 'script.json').read_text(encoding="utf-8"))
    engine = p['voice']['final' if final else 'draft']
    cfg = p['voice'][engine]
    items = []
    for s in script['scenes']:
        for n, line in enumerate(s['lines']):
            if 'TODO' in line.get('say', '') or 'TODO' in line.get('tts', ''):
                die(f'scene {s["id"]} line {n + 1} still has a TODO')
            text = fill(line.get('tts') or line['say'], p)
            items.append({'scene': s['id'], 'n': n, 'text': text, 'out': vdir / 'voice' / f'{engine}-{line_key(engine, cfg, text)}.wav'})
    return script, items


def cmd_voice(args):
    p = load_profile()
    vdir = video_path(args[0], p)
    final = '--final' in args
    (vdir / 'voice').mkdir(exist_ok=True)
    script, items = script_items(vdir, p, final)
    engine = voice_lines(items, p, final, dry='--dry-run' in args)
    if '--dry-run' not in args:
        (vdir / 'voice' / 'mode.json').write_text(json.dumps({'mode': 'final' if final else 'draft', 'engine': engine}), encoding="utf-8")
        print(f'voiced in {"FINAL" if final else "DRAFT"} ({engine}); next: studio.py layout {vdir}')


# ---------------------------------------------------------------- layout

# Each sound's mouth shape, after the standard lip-sync viseme sets (Preston Blair, Meta's 15 visemes):
# A M B P lips pressed      B S Z EE teeth together     C EH AH mid open      D AA AE wide open
# E AO oh, rounded          F OO W UH lips pushed round  G F V lip under teeth  H L tongue up, open
# I IH Y teeth parted       J SH CH JH ZH lips flared    K K G NG jaw dropped   N T D N tongue up behind teeth
# Q TH DH tongue tip out    R R ER lips half round      U the rounding at the end of OH and OW    X rest
SHAPE = {
    **dict.fromkeys(['P', 'B', 'M'], 'A'),
    **dict.fromkeys(['S', 'Z', 'IY'], 'B'),
    **dict.fromkeys(['EH', 'AH'], 'C'),
    **dict.fromkeys(['AA', 'AE'], 'D'),
    'AO': 'E',
    **dict.fromkeys(['UW', 'UH', 'W'], 'F'),
    **dict.fromkeys(['F', 'V'], 'G'),
    'L': 'H',
    **dict.fromkeys(['IH', 'Y'], 'I'),
    **dict.fromkeys(['SH', 'CH', 'JH', 'ZH'], 'J'),
    **dict.fromkeys(['K', 'G', 'NG'], 'K'),
    **dict.fromkeys(['T', 'D', 'N'], 'N'),
    **dict.fromkeys(['TH', 'DH'], 'Q'),
    **dict.fromkeys(['R', 'ER'], 'R'),
}
# Sounds the mouth moves through: "eye" opens wide then narrows, "ow" opens then rounds.
# Their rounding tail is U, the OO pucker but drawn only where it does not take the vowel's frame.
GLIDE = {'AY': ['D', 'I'], 'AW': ['D', 'U'], 'OY': ['E', 'I'], 'EY': ['C', 'I'], 'OW': ['E', 'U']}
VOWELS = {'AA', 'AE', 'AH', 'AO', 'AW', 'AY', 'EH', 'ER', 'EY', 'IH', 'IY', 'OW', 'OY', 'UH', 'UW'}
LETTER = {'a': 'C', 'e': 'C', 'i': 'I', 'o': 'E', 'u': 'F', 'y': 'I', 'b': 'A', 'm': 'A', 'p': 'A', 'f': 'G', 'v': 'G', 'l': 'H',
          'w': 'F', 'r': 'R', 'j': 'J', 'c': 'K', 'k': 'K', 'g': 'K', 'q': 'K', 't': 'N', 'd': 'N', 'n': 'N', 'h': 'C'}
KIND = lambda x: 'V' if x in VOWELS else 'C'
LETTER_KIND = lambda c: 'V' if c in 'aeiou' else 'C'
ONES = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split()
TENS = 'twenty thirty forty fifty sixty seventy eighty ninety'.split()
_cmu = None


def number_words(n):
    """How a number up to 9999 is said, for the mouth ("30" is "thirty")."""
    if n < 20:
        return [ONES[n]]
    if n < 100:
        return [TENS[n // 10 - 2]] + (number_words(n % 10) if n % 10 else [])
    if n < 1000:
        return number_words(n // 100) + ['hundred'] + (number_words(n % 100) if n % 100 else [])
    return number_words(n // 1000) + ['thousand'] + (number_words(n % 1000) if n % 1000 else [])


def sounds(word):
    """A word's mouth sounds: [(shape, kind)], from the CMU dictionary, or letter by letter if it is not there."""
    out = []
    for part in re.findall(r"[a-z']+|\d+", word.lower().replace(',', '')):
        if part.isdigit():
            out += [x for w in number_words(int(part[:4])) for x in sounds(w)]
            continue
        if part not in _cmu:
            out += [(LETTER.get(c, 'B'), LETTER_KIND(c)) for c in part if c.isalpha()]
            continue
        ph = [re.sub(r'\d', '', x) for x in _cmu[part][0]]
        for k, x in enumerate(ph):
            if x in GLIDE:  # the vowel, then its glide, which is short and fades like a consonant ("ai" ends in "ee")
                out += [(GLIDE[x][0], 'V'), (GLIDE[x][1], 'C')]
            elif x == 'HH':  # "h" is breath through the shape of the vowel that follows
                nxt = next((y for y in ph[k + 1:] if y in VOWELS), 'AH')
                out.append(((GLIDE.get(nxt) or [SHAPE[nxt]])[0], 'C'))
            else:
                out.append((SHAPE.get(x, 'B'), KIND(x)))
    return out or [('C', 'V')]


VOWEL_BIAS = 0.5


def fit_sounds(snds, env, expect=None, band=8):
    """Split a stretch of speech (env: its loudness, 100 per second) among its sounds, in order: vowels take the loud
    stretches and consonants the quiet ones, each kept near the span `expect` gives it ([lo, hi) in env steps;
    default an even split). Returns each sound's count of env steps."""
    n, m = len(snds), len(env)
    vowel = [k == 'V' for _, k in snds]
    weights = np.array([2.0 if v else 1.0 for v in vowel])
    if m < n + 2 or env.max() - env.min() < 1e-6:  # too short or no audio: share by weight
        return np.diff(np.round(np.concatenate([[0], np.cumsum(weights)]) / weights.sum() * m)).astype(int)
    e = (env - env.min()) / (env.max() - env.min())
    if expect is None:
        edges = np.concatenate([[0], np.cumsum(weights)]) / weights.sum() * m
        expect = np.stack([edges[:-1], edges[1:]], 1)
    lo, hi = np.asarray(expect, float).T
    pos = np.arange(m)[:, None] + 0.5
    # A consonant between two vowels shows as a dip in the loudness even when it is voiced and never goes quiet (the
    # P in "so people"); dips over a quarter deep below the lower of the peaks either side draw consonants and push
    # vowels away. Shallower ripples happen inside long vowels and are ignored.
    pad = np.pad(env, 6, mode='edge')
    rim = np.minimum([pad[i:i + 6].max() for i in range(m)], [pad[i + 7:i + 13].max() for i in range(m)])
    dip = np.clip((rim - env) / np.maximum(rim, 1e-9), 0, 1) * (rim > 0.15 * env.max())
    dip = np.maximum(0, dip - 0.25) / 0.75 * 4
    # VOWEL_BIAS keeps vowels about as long as speech has them; without it the quiet tails of vowels go to consonants.
    # A sound may sit `band` steps past its expected span for free (Whisper's word edges are off by up to a tenth of a
    # second; exact times much less), and costs more the further past that.
    gain = (np.stack([e + VOWEL_BIAS - dip if v else 1 - e + dip for v in vowel], 1)
            - 0.05 * np.maximum(0, np.maximum(lo - pos, pos - hi) - band))
    # Every sound lasts a minimum time, or a vowel can be squeezed to nothing between its consonants: vowels 4 steps
    # (0.04 s), consonants 2, shrunk to fit fast speech. Each sound becomes a chain of that many states, and only its
    # last state can repeat.
    mins = np.array([4 if v else 2 for v in vowel])
    if mins.sum() > m:
        mins = np.maximum(1, mins * m // mins.sum())
    owner = np.repeat(np.arange(n), mins)
    can_stay = np.concatenate([np.arange(k) == k - 1 for k in mins])
    g = gain[:, owner]
    best = np.full((m, len(owner)), -np.inf)
    back = np.zeros((m, len(owner)), int)
    best[0, 0] = g[0, 0]
    for i in range(1, m):
        stay = np.where(can_stay, best[i - 1], -np.inf)
        move = np.concatenate([[-np.inf], best[i - 1, :-1]])
        back[i] = move > stay
        best[i] = np.maximum(stay, move) + g[i]
    k, counts = len(owner) - 1, np.zeros(n, int)
    for i in range(m - 1, -1, -1):
        counts[owner[k]] += 1
        k -= back[i, k]
    return counts


def mouth_cues(words, env=None):
    """Mouth shapes (A-H, X) from timed words. Inside each word the sounds are fitted to the narration's loudness
    (env, 100 values a second from the video's start), so the mouth opens on the vowels the voice actually stresses."""
    global _cmu
    if _cmu is None:
        import cmudict
        _cmu = cmudict.dict()
    cues = []
    def add(start, end, value):
        if end - start < 0.005:
            return
        if cues and cues[-1]['value'] == value and abs(cues[-1]['end'] - start) < 0.01:
            cues[-1]['end'] = round(end, 3)
        else:
            cues.append({'start': round(start, 3), 'end': round(end, 3), 'value': value})
    ref = 0.0
    if env is not None and len(env):
        talk = env[env > env.max() * 0.02]
        ref = float(np.percentile(talk, 90)) if len(talk) else 0.0  # the narration's loud speech
    def settle(until):
        """Before the mouth rests, the word's last sound shows for at least two video frames, or a quiet final
        sound ("pai-N") falls between frames and is never drawn. Returns when the rest starts."""
        last = cues[-1] if cues else None
        if last and last['value'] != 'X' and last['end'] - last['start'] < 0.07:
            last['end'] = round(min(until, last['start'] + 0.07), 3)
        return last['end'] if last else 0.0

    # Each word's audible span, in env steps (hundredths of a second), and where each of its sounds is expected.
    spans, t = [], 0
    for k, w in enumerate(words):
        i0, i1 = int(round(w['start'] * 100)), int(round(w['end'] * 100))
        letters = [c for c in w.get('chars', []) if c[0].isalpha()]
        if letters:  # exact times from the voice: the word is where its letters are
            i0, i1 = int(round(letters[0][1] * 100)), int(round(letters[-1][2] * 100))
        elif ref:
            # Whisper often ends a sentence's last word early: run the word on while the voice carries on (up to
            # the next word, at most 0.3 s), then trim it to where the voice is audible.
            stop = min(len(env), i1 + 30, int(round(words[k + 1]['start'] * 100)) if k + 1 < len(words) else len(env))
            while i1 < stop and env[i1] > 0.06 * ref:
                i1 += 1
            on = np.nonzero(env[i0:i1] > 0.06 * ref)[0]
            if len(on) and on[-1] - on[0] >= 4:
                i0, i1 = i0 + int(on[0]), i0 + int(on[-1]) + 1
        i0 = max(t, i0)
        i1 = max(i0 + 1, i1)
        s = sounds(w['w'])
        if letters:  # each sound near the letters that spell it, shared out in order
            n, L = len(s), len(letters)
            where = [(letters[j * L // n][1], letters[max(j * L // n, -(-(j + 1) * L // n) - 1)][2]) for j in range(n)]
        else:  # each sound where it would be if the word's time were shared out by weight
            cum = np.concatenate([[0], np.cumsum([2.0 if k_ == 'V' else 1.0 for _, k_ in s])])
            edges = i0 + cum / cum[-1] * (i1 - i0)
            where = [(a / 100, b / 100) for a, b in zip(edges[:-1], edges[1:])]
        spans.append((i0, i1, s, where, bool(letters)))
        t = i1
    # Words said without a pause between them make one phrase. Its sounds are fitted to the voice together, because
    # Whisper's word edges are off by as much as a whole sound: in "so closing" it ends "so" before its "oh" does,
    # and a fit inside each word gives that "oh" two frames and draws "closing"'s K on the rest of it.
    # Exact times leave gaps between words (ElevenLabs times the spaces too) that the voice often fills: those words
    # join the phrase unless the voice is silent for 0.08 s between them.
    def silent_gap(a, b):
        quiet = (env[a:b] <= 0.06 * ref) if ref and b > a else np.ones(max(0, b - a), bool)
        run = best = 0
        for q in quiet:
            run = run + 1 if q else 0
            best = max(best, run)
        return best >= 8
    phrases = []
    for sp in spans:
        if phrases and (sp[0] <= phrases[-1][-1][1] + 5 or (sp[4] and phrases[-1][-1][4] and not silent_gap(phrases[-1][-1][1], sp[0]))):
            phrases[-1].append(sp)
        else:
            phrases.append([sp])
    t = 0.0
    for ph in phrases:
        i0, i1 = ph[0][0], ph[-1][1]
        start, end = i0 / 100, i1 / 100
        if start > t + 0.05:
            t = settle(start)
            add(t, start, 'X')
        snds, expect = [], []
        for _, _, s, where, _ in ph:
            expect += [(a * 100 - i0, b * 100 - i0) for a, b in where]
            snds += s
        seg = env[i0:i1] if env is not None and len(env) >= i1 else np.zeros(i1 - i0)
        # With exact times a sound may stray only 6 steps (0.06 s) from its letters for free.
        counts = fit_sounds(snds, seg, expect, 6 if all(x[4] for x in ph) else 8)
        at = start
        for (shape, _), c in zip(snds, counts):
            add(at, at + c / 100, shape)
            at += c / 100
        t = max(t, end)
    t = settle(t + 0.3)
    add(t, t + 0.3, 'X')
    if ref:
        # How loud each shape is, 0 to 1 of the loud speech, so stressed syllables open the jaw wider.
        for c in cues:
            seg = env[int(c['start'] * 100):max(int(c['start'] * 100) + 1, int(c['end'] * 100))]
            c['level'] = round(min(1.0, float(seg.mean()) / ref), 2) if len(seg) and ref else 1.0
    return cues


def loudness(x):
    """RMS loudness, 100 values a second."""
    hop = SR // 100
    x = x[:len(x) // hop * hop].astype(np.float64).reshape(-1, hop)
    return np.sqrt((x ** 2).mean(1))


def caption_chunks(say, start, end, max_words=7):
    """The subtitle text in short chunks, timed across the spoken line by length."""
    words = say.split()
    chunks, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= max_words or (re.search(r'[.!?,;:]$', w) and len(cur) >= 3):
            chunks.append(' '.join(cur))
            cur = []
    if cur:
        chunks.append(' '.join(cur))
    total = sum(len(c) for c in chunks) or 1
    out, at = [], start
    for c in chunks:
        dur = (end - start) * len(c) / total
        out.append({'start': round(at, 3), 'end': round(at + dur, 3), 'text': c})
        at += dur
    return out


def cmd_layout(args):
    p = load_profile()
    vdir = video_path(args[0], p)
    mode = json.loads((vdir / 'voice' / 'mode.json').read_text(encoding="utf-8")) if (vdir / 'voice' / 'mode.json').exists() else die('run studio.py voice first')
    final = mode['mode'] == 'final'
    script, items = script_items(vdir, p, final)
    by = {(i['scene'], i['n']): i for i in items}
    t = 0.5  # lead-in
    scenes, captions, words_all, speaking = [], [], [], []
    pieces, timing, missing = [], [], []
    for s in script['scenes']:
        start = t
        if s.get('card'):
            t += s.get('black', 1.4)  # a black title card ("Before", "After") before the scene speaks
        src = s.get('visual', {}).get('src')
        if src and not (vdir / 'public' / src).exists():
            missing.append(f'{s["id"]}: public/{src}')
        vis = t
        timing.append(f'  {s["id"]:<10} {start:6.1f} s   visual starts {vis:6.1f} s')
        lines = []
        for n, line in enumerate(s['lines']):
            it = by[(s['id'], n)]
            if not Path(it['out']).exists():
                die(f'scene {s["id"]} line {n + 1} is not voiced: run studio.py voice {vdir}{" --final" if final else ""}')
            data = json.loads(Path(str(it['out']) + '.json').read_text(encoding="utf-8"))
            audio = read_wav(it['out'])
            dur = len(audio) / SR
            pieces.append((t, audio))
            ws = [{**w, 'start': t + w['start'], 'end': t + w['end'], **({'chars': [[c, t + a, t + b] for c, a, b in w['chars']]} if 'chars' in w else {})}
                  for w in data['words']]
            words_all += ws
            sp_start, sp_end = (ws[0]['start'], ws[-1]['end']) if ws else (t, t + dur)
            # Seconds after the visual starts: what a clip recording must match.
            timing.append(f'    line {n + 1}: {sp_start - vis:5.1f}-{sp_end - vis:5.1f} s  {fill(line["say"], p)[:60]}')
            captions += caption_chunks(fill(line['say'], p), sp_start, sp_end)
            lines.append({'start': round(t * FPS), 'end': round((t + dur) * FPS), 'say': fill(line['say'], p),
                          'timing': data.get('timing', 'whisper'), 'voice': Path(it['out']).name})
            speaking.append({'start': round(sp_start * FPS), 'end': round(sp_end * FPS)})
            t += dur + 0.35
        t += s.get('hold', 0) + 0.45
        scenes.append({'id': s['id'], 'label': s.get('label', s['id'].capitalize()), 'card': s.get('card'),
                       'start': round(start * FPS), 'end': round(t * FPS), 'visual': s.get('visual', {'type': 'title'}), 'lines': lines})
    t += 1.6  # time for the closing smile
    total = round(t * FPS)
    scenes[-1]['end'] = total
    mix = np.zeros(int(t * SR) + SR, np.int32)
    for at, a in pieces:
        i = int(at * SR)
        mix[i:i + len(a)] += a
    raw = vdir / 'voice' / 'narration-raw.wav'
    write_wav(raw, np.clip(mix, -32768, 32767))
    # One loudness for every video: -16 LUFS integrated, a common level for web video.
    run([tool('ffmpeg'), '-v', 'error', '-y', '-i', raw, '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11', '-ar', str(SR), '-ac', '1', vdir / 'public' / 'narration.wav'])
    cues = mouth_cues(words_all, loudness(mix))
    # A line's mouth moves until its voice stops, which is often after Whisper's end for its last word.
    for sp in speaking:
        last = max((c['end'] for c in cues if c['value'] != 'X' and c['start'] * FPS < sp['end']), default=0)
        sp['end'] = max(sp['end'], round(last * FPS))
    person = p['person']
    props = {
        'fps': FPS, 'durationInFrames': total, 'mode': mode['mode'],
        'title': script.get('title', ''), 'project': script.get('project', ''),
        'person': {'name': person.get('name', ''), 'title': person.get('title', ''), 'aiName': person['ai_name']},
        'scenes': scenes, 'captions': [{**c, 'start': round(c['start'] * FPS), 'end': round(c['end'] * FPS)} for c in captions],
        'speaking': speaking, 'cues': cues,
        'words': [{'w': w['w'], 'start': round(w['start'], 3), 'end': round(w['end'], 3)} for w in words_all],
        'puppet': json.loads((vdir / 'puppet.json').read_text(encoding="utf-8")) if (vdir / 'puppet.json').exists() else None,
    }
    (vdir / 'props.json').write_text(json.dumps(props), encoding="utf-8")
    print('scene        starts   (line times are seconds after the visual starts)')
    print('\n'.join(timing))
    words = sum(len(fill(l['say'], p).split()) for s in script['scenes'] for l in s['lines'])
    print(f'layout: {len(scenes)} scenes, {words} words, {t:.1f} s ({mode["mode"]})')
    loose = sum(l['timing'] == 'whisper' for sc in scenes for l in sc['lines'])
    if loose:
        print(f'note: {loose} of {sum(len(sc["lines"]) for sc in scenes)} lines are timed by Whisper (up to 0.3 s off), so '
              'their mouth can run early or late. Exact timings: allow Forced Alignment on the ElevenLabs key (free), '
              'or re-voice those lines with ElevenLabs.')
    if t < 60:
        print('note: under a minute; most done videos run 1-4 minutes (about 150 spoken words a minute)')
    if missing:
        print('MISSING visuals (the render will fail):\n  ' + '\n  '.join(missing))
    else:
        print(f'next: studio.py render {vdir}')


# ---------------------------------------------------------------- new, render, preview

STARTER = {
    'title': 'TODO: short title of what shipped',
    'project': 'TODO: product name',
    'scenes': [
        {'id': 'intro', 'label': 'Intro', 'visual': {'type': 'title'}, 'lines': [
            {'say': "Hi, I'm {{ai_name}}.", 'tts': "Hi, I'm {{ai_name_tts}}."},
            {'say': 'TODO: one line on what this delivers.'}]},
        {'id': 'overview', 'label': 'Overview', 'visual': {'type': 'shot', 'src': 'shots/TODO.png'}, 'lines': [
            {'say': 'TODO: the work in one or two sentences, and who asked for it.'}]},
        {'id': 'pain', 'label': 'The pain', 'card': 'Before', 'visual': {'type': 'shot', 'src': 'shots/TODO.png'}, 'lines': [
            {'say': "Now, let's talk about the pain."},
            {'say': 'TODO: what was broken or slow before, as the user saw it.'}]},
        {'id': 'demo', 'label': 'Demo', 'card': 'After', 'visual': {'type': 'shot', 'src': 'shots/TODO.png'}, 'lines': [
            {'say': 'Let me show you how it works now.'},
            {'say': 'TODO: walk the real flow, one action per line.'}]},
        {'id': 'outro', 'label': 'Summary', 'visual': {'type': 'summary', 'points': ['TODO: what changed']}, 'lines': [
            {'say': 'TODO: one line on what changed.'},
            {'say': 'This was {{ai_name}}, signing off.', 'tts': 'This was {{ai_name_tts}}, signing off.'}]},
    ],
}


def attach_puppet(vdir):
    """Copy the person's rig into the video, so a later avatar change never alters this video."""
    rig = HOME / 'avatar' / 'puppet.json'
    if rig.exists():
        shutil.copytree(HOME / 'avatar' / 'puppet', vdir / 'public' / 'puppet', dirs_exist_ok=True)
        shutil.copy(rig, vdir / 'puppet.json')


def cmd_new(args):
    p = load_profile()
    root = videos_dir(p)
    root.mkdir(parents=True, exist_ok=True)
    nums = [int(m.group(1)) for d in root.iterdir() if (m := re.match(r'(\d+)-', d.name))]
    vdir = root / f'{(max(nums) + 1) if nums else 1:02d}-{re.sub(r"[^a-z0-9]+", "-", args[0].lower()).strip("-")}'
    for sub in ['public/shots', 'public/clips', 'voice', 'out']:
        (vdir / sub).mkdir(parents=True, exist_ok=True)
    (vdir / 'script.json').write_text(json.dumps(STARTER, indent=2) + '\n', encoding="utf-8")
    attach_puppet(vdir)
    print(f'ready: {vdir}')


def remotion(vdir, *extra):
    template = HOME / 'engine' / 'template'
    if not (template / 'node_modules').exists():
        die('the video template is not installed: run studio.py install')
    run([tool('npx'), 'remotion', *extra, '--public-dir', vdir / 'public', '--props', vdir / 'props.json', '--log=error'], cwd=template)


def cmd_render(args):
    p = load_profile()
    vdir = video_path(args[0], p)
    props = json.loads((vdir / 'props.json').read_text(encoding="utf-8")) if (vdir / 'props.json').exists() else die('run studio.py layout first')
    if '--still' in args:
        n = args[args.index('--still') + 1]
        out = vdir / 'out' / f'still-{n}.png'
        remotion(vdir, 'still', 'src/index.ts', 'Video', out, f'--frame={n}')
        print(f'wrote {out}')
        return
    title = re.sub(r'[\\/:*?"<>|]+', '', props['title'] or vdir.name).strip()
    draft = props['mode'] == 'draft'
    pat = re.compile(re.escape(title) + (r' draft' if draft else r'') + r' v(\d+)\.mp4$')
    n = 1 + max([int(m.group(1)) for f in vdir.iterdir() if (m := pat.match(f.name))] or [0])
    out = vdir / f'{title}{" draft" if draft else ""} v{n}.mp4'
    tmp = vdir / 'out' / 'video.mp4'
    remotion(vdir, 'render', 'src/index.ts', 'Video', tmp)
    shutil.move(str(tmp), str(out))
    loud = subprocess.run([tool('ffmpeg'), '-i', out, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    lufs = re.findall(r'I:\s+(-?[\d.]+) LUFS', loud)
    cells = sheet(out, props, vdir / 'out' / 'sheet.jpg')
    print(f'rendered: {out}')
    print(f'loudness: {lufs[-1] if lufs else "?"} LUFS (aim for about -16)')
    print(f'frame sheet: {vdir / "out" / "sheet.jpg"}, 5 per row, left to right:')
    print('  ' + '   '.join(cells))


def sheet(video, props, out):
    """About 24 evenly spaced frames plus one in every Before/After card, tiled 5 wide; returns each cell's label."""
    total = props['durationInFrames']
    step = max(FPS * 2, total // 24)
    frames = set(range(FPS // 2, total, step))
    frames |= {sc['start'] + FPS // 2 for sc in props['scenes'] if sc.get('card')}
    frames = sorted(frames)[:40]
    scene_at = lambda f: next((sc['id'] for sc in props['scenes'] if sc['start'] <= f < sc['end']), '')
    pick = '+'.join(f'eq(n,{f})' for f in frames)
    rows = -(-len(frames) // 5)
    run([tool('ffmpeg'), '-v', 'error', '-y', '-i', video, '-vf', f"select='{pick}',scale=480:-1,tile=5x{rows}",
         '-fps_mode', 'passthrough', '-frames:v', '1', out])
    return [f'{i + 1}={f / FPS:.1f}s {scene_at(f)}' for i, f in enumerate(frames)]


SHAPE_NAME = {'X': 'rest', 'A': 'M B P: lips closed', 'B': 'S Z EE: teeth together', 'C': 'EH AH: mid open',
              'D': 'AA AE: wide open', 'E': 'OH AW: round O', 'F': 'OO W: pucker', 'G': 'F V: lip under teeth',
              'H': 'L: tongue up', 'I': 'IH Y: teeth parted', 'J': 'SH CH: lips flared', 'K': 'K G NG: jaw dropped',
              'N': 'T D N: tongue behind teeth', 'Q': 'TH: tongue out', 'R': 'R ER: half round', 'U': 'end of OH OW: pucker'}


def cmd_mouth(args):
    """What the mouth does around a moment of the video, frame by frame, to find why it looks wrong there."""
    p = load_profile()
    vdir = video_path(args[0], p)
    props = json.loads((vdir / 'props.json').read_text(encoding="utf-8")) if (vdir / 'props.json').exists() else die('run studio.py layout first')
    if len(args) < 2:
        die('usage: studio.py mouth <video> <seconds> [--frames N]')
    at = float(args[1])
    n = int(args[args.index('--frames') + 1]) if '--frames' in args else 30
    f0 = max(0, round(at * FPS) - n // 3)  # a third of the frames before the moment, two thirds after
    frames = list(range(f0, min(props['durationInFrames'], f0 + n)))
    scene = next((sc for sc in props['scenes'] if sc['start'] <= round(at * FPS) < sc['end']), props['scenes'][-1])
    line = next(((k, l) for k, l in enumerate(scene['lines']) if l['start'] <= round(at * FPS) < l['end']), None)
    if line:
        k, l = line
        timing = l.get('timing', 'whisper')
        print(f'scene {scene["id"]}, line {k + 1}: {l.get("say", "")}')
        print(f'timing: {timing} ' + ('(exact)' if timing == 'aligned' else '(Whisper word times, up to 0.3 s off)')
              + (f'   voice file: voice/{l["voice"]}' if 'voice' in l else ''))
    else:
        print(f'scene {scene["id"]}: no narration line at {at:.2f} s')
    at_time = lambda items, t: next((x for x in items if x['start'] <= t < x['end']), None)
    print('frame    time   heard        cued shape (drawn 0.05 s early; a shape shorter than a frame may be skipped)')
    for f in frames:
        w = at_time(props.get('words', []), f / FPS)
        c = at_time(props['cues'], f / FPS + 0.05)
        v = c['value'] if c else 'X'
        print(f'{f:6d} {f / FPS:7.2f}   {(w["w"] if w else "-"):<12} {v}  {SHAPE_NAME.get(v, "")}')
    videos = sorted(vdir.glob('*.mp4'), key=lambda x: x.stat().st_mtime)
    if not videos:
        print('no render yet: run studio.py render for the strip of frames')
        return
    video = videos[-1]
    if video.stat().st_mtime < (vdir / 'props.json').stat().st_mtime:
        print(f'note: {video.name} is older than the layout; render again to see these cues')
    # The mouth: on the title card's big portrait, or the camera box (template/src visuals.tsx, Video.tsx).
    crop = '360:240:1290:560' if scene['visual'].get('type') == 'title' else '180:120:1624:889'
    out = vdir / 'out' / f'mouth-{at:.2f}s.jpg'
    rows = -(-len(frames) // 10)
    run([tool('ffmpeg'), '-v', 'error', '-y', '-i', video, '-vf',
         f"select='between(n,{frames[0]},{frames[-1]})',crop={crop},scale=240:-2,tile=10x{rows}",
         '-fps_mode', 'passthrough', '-frames:v', '1', out])
    print(f'strip: {out} (from {video.name}), 10 frames a row, frame {frames[0]} top left, in the order above')
    print(f'shapes for comparison: {HOME / "avatar" / "check" / "visemes.png"}')


def cmd_preview(args):
    """A one-scene video of the avatar saying a line, to judge the voice and the face together."""
    p = load_profile()
    vdir = HOME / 'preview'
    shutil.rmtree(vdir / 'public', ignore_errors=True)
    for sub in ['public', 'voice', 'out']:
        (vdir / sub).mkdir(parents=True, exist_ok=True)
    line = ("Hi, I'm {{ai_name}}. This is a quick test of my voice and my cartoon, "
            "so you can check that both sound and look like you before we make a real video.")
    (vdir / 'script.json').write_text(json.dumps({'title': 'Preview', 'project': 'done-video', 'scenes': [
        {'id': 'intro', 'label': 'Preview', 'visual': {'type': 'title'}, 'lines': [{'say': line, 'tts': line.replace('{{ai_name}}', '{{ai_name_tts}}')}]}]}), encoding="utf-8")
    attach_puppet(vdir)
    cmd_voice([str(vdir)] + (['--final'] if '--final' in args else []))
    cmd_layout([str(vdir)])
    cmd_render([str(vdir)])


COMMANDS = {'home': cmd_home, 'install': cmd_install, 'doctor': cmd_doctor, 'avatar': cmd_avatar, 'transcribe': cmd_transcribe,
            'voices': cmd_voices, 'clone': cmd_clone, 'open': cmd_open, 'say': cmd_say, 'preview': cmd_preview,
            'new': cmd_new, 'attach': cmd_attach, 'voice': cmd_voice, 'layout': cmd_layout, 'render': cmd_render,
            'mouth': cmd_mouth}

if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[1] == '_qwen':
        qwen_worker(sys.argv[2])
    elif len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        print(__doc__)
        sys.exit(2)
    else:
        COMMANDS[sys.argv[1]](sys.argv[2:])
