---
name: setup-done-video
description: Use when someone wants to create a talking cartoon avatar of themselves, start making done videos, set up or redo their AI voice or cartoon avatar for done videos, update their done-video setup, engine, template or face rig, or when done-video finds no profile, no voice, no avatar or a newer engine. Works on macOS and Windows.
disable-model-invocation: false
---

# Set up done videos

This sets up one person's done-video studio (tools, their cloned voice, and their talking cartoon), and updates it.
Their things live in a home folder (`~/.done-video`, on Windows `%USERPROFILE%\.done-video`):
`profile.json`, `voice/`, `avatar/`, and the installed `engine/`. After setup, the done-video skill makes videos.

Rules that always hold:
- **Never use the system voice** (macOS `say`, Windows SAPI), not even for a test. `studio.py say` is the cloned voice.
- **Clone only the person's own voice**, or one they have the speaker's permission to use.
- **You never handle API keys.** The person adds a key in their own terminal; you only check it is set (doctor).
- Ask one question at a time, with AskUserQuestion when there are fixed options.

## How to run things

- `STUDIO` means `uv run "<engine>/studio.py"`: before step 1 is done, `<engine>` is `<this skill's base directory>/engine`;
  after it, `<home>/engine`. Get `<home>` as an absolute path from `STUDIO home` and use absolute paths everywhere
  (`~` does not expand inside quotes or on Windows).
- On Windows, run commands in PowerShell. Prefer `STUDIO` commands over raw `curl`, which differs per shell.
- Create a folder before writing into it (`mkdir -p` works in both shells).
- Long steps (the first `install`, the first `transcribe`, the first local-voice line, a long download) can take
  several minutes: run them in the background or with a long timeout, and wait.
- **Resuming.** Start every run with `STUDIO doctor` and read `<home>/profile.json` if it exists. Skip what is done,
  and change only the part the person asked to redo. Never rewrite a profile from the example.

## Updating

This skill's `engine/` is the newest engine the person has; `<home>/engine` is the one they run. When
`<home>/profile.json` exists and `<this skill's base directory>/engine/VERSION` differs from `<home>/engine/VERSION`:
1. Read this skill's `engine/CHANGELOG.md` for every version after the installed one, and tell the person what is new in a few lines.
2. Run `STUDIO install` with the new engine (`<this skill's base directory>/engine`). It replaces `<home>/engine`,
   reinstalls the video template only when its packages changed (minutes: wait), and rebuilds the face rig from the
   saved portrait when the rig format changed.
3. Apply each version's "Profile" step to `<home>/profile.json`, in version order, changing only the fields it names.
4. Resume from doctor as below; when it says `ready`, run the preview (step 5) so they see their cartoon still talks.

An update never changes their voice, their avatar picture or their videos. Videos already made keep their own rig;
to give one the new template, run `layout` and `render` on it, and for the new rig too, `STUDIO attach <video>` first.
If the person asks to update and the versions match, getting new skills is their step: `npx skills update` in a
terminal, then restart Claude Code. Then run this skill again.

## 1. Tools

Check `uv --version`, `ffmpeg -version`, `node --version` (18 or newer), `yt-dlp --version`.
Say what you will install, then install what is missing:

| Tool | macOS (Homebrew) | Windows |
|---|---|---|
| uv | `brew install uv` | `winget install --id=astral-sh.uv -e --accept-source-agreements --accept-package-agreements` |
| ffmpeg | `brew install ffmpeg` | `winget install --id=Gyan.FFmpeg -e --accept-source-agreements --accept-package-agreements` |
| node | `brew install node` | `winget install --id=OpenJS.NodeJS.LTS -e --accept-source-agreements --accept-package-agreements` |
| yt-dlp | `brew install yt-dlp` | `winget install --id=yt-dlp.yt-dlp -e --accept-source-agreements --accept-package-agreements` |

On a Mac without `brew`, ask the person to install Homebrew from brew.sh first. Windows may show an admin prompt for Node.
**A fresh install is not on this session's PATH.** If anything was installed, ask the person to quit and reopen
Claude Code, then say "continue done-video setup"; resume from doctor.
Then run `STUDIO install` (a few minutes the first time). Done when it prints `engine <version> installed at <path>`.

## 2. About the person

If `<home>/profile.json` exists, keep it. Otherwise ask for, or read from `git config user.name`: full name,
job title, and the AI narrator's name (default `<First name>'s AI`), then write `<home>/profile.json`:

```json
{
  "person": {"name": "Alex Smith", "title": "Software Engineer", "ai_name": "Alex's AI", "ai_name_tts": "Alex's A.I."},
  "voice": {"draft": "", "final": ""},
  "avatar": {"portrait": "avatar/portrait.png"},
  "videos_dir": "~/done-videos"
}
```

`ai_name_tts` is how the voice says the name (spell letters out: "A.I.", "P B I").

## 3. Voice

1. **Choose the engine.** `STUDIO doctor` prints `local voice possible here:` with `mlx` (Apple Silicon), `cuda`
   (NVIDIA) or `no`. Offer only what fits:
   - **ElevenLabs**: best quality, any computer, paid per character; a new clone needs a paid plan (Starter or above).
   - **Local Qwen**: free, runs on their own computer and needs no account or key; a 6 GB download, slower; Apple
     Silicon or NVIDIA only. It can do everything: set both `draft` and `final` to `qwen`.
   - **Both** (recommended when local is possible and they already pay for ElevenLabs): free Qwen drafts, ElevenLabs final.
   If they don't want to pay and local is possible, use Qwen alone and skip step 2.
   With `no` local voice and no paid ElevenLabs plan, there is no way to voice videos: say so and stop.
2. **ElevenLabs key** (if chosen). If doctor says the key is not set, ask the person to create one at
   elevenlabs.io (Developers, API keys; allow Text to Speech, Voices and Forced Alignment, which times every word exactly so the mouth lands on it) and add it **in their own terminal**:
   macOS `echo 'export ELEVENLABS_API_KEY=<key>' >> ~/.zshrc`; Windows PowerShell `setx ELEVENLABS_API_KEY "<key>"`.
   Then they quit and reopen Claude Code and say "continue done-video setup".
   With the key set, run `STUDIO voices`. If one listed voice is theirs, use its id and skip to step 5.
3. **Get clean audio of them** (for any new clone, ElevenLabs or Qwen). Ask first: "Is this your own voice, or do
   you have the speaker's permission?" Continue only on yes. Then offer three ways:
   - **Record a script now**: give them [recording-script.md](recording-script.md); ask for 2-3 minutes in a quiet
     room (phone voice memo, QuickTime, Windows Sound Recorder) and the file's path. Use the whole recording.
   - **Videos they name**: links or files where they speak alone.
   - **Find their talks**: `yt-dlp --flat-playlist --print "%(id)s %(title)s" "ytsearch15:<channel or company> <full name>"`; let them pick the ones where they speak.
   For a video: `yt-dlp -f bestaudio -x --audio-format m4a -o "<home>/voice/src/%(id)s.%(ext)s" <url>`.
   `STUDIO transcribe <file>` shows what is said and when, but not who says it: pick stretches of 15-60 s that
   look like one person talking, then have them listen (`STUDIO open <clip>`) and confirm it is only them.
   Cut each confirmed stretch into `<home>/voice/samples/`:
   `ffmpeg -ss <start> -to <end> -i <file> -af "highpass=f=70,loudnorm=I=-18:TP=-2:LRA=11" -ac 1 "<home>/voice/samples/<n>.mp3"`.
   Aim for 1-3 minutes in total.
4. **Make the voice.**
   - ElevenLabs: `STUDIO clone "<Full name> (done-video)" <sample files>` prints the `voice_id`.
   - Qwen: it copies a voice from one clean, lively 10-15 s clip and its exact words. Cut it with
     `ffmpeg -ss <start> -to <end> -i <file> -ac 1 -ar 24000 "<home>/voice/ref.wav"`, then `STUDIO transcribe` it and copy the words exactly.
5. **Save it** in the profile (keep any other fields):
   `"voice": {"draft": "qwen|elevenlabs", "final": "qwen|elevenlabs",
   "elevenlabs": {"voice_id": "...", "model_id": "eleven_v4", "stability": 0.5, "similarity_boost": 0.85, "prefix": "", "seed": 1729},
   "qwen": {"ref_audio": "voice/ref.wav", "ref_text": "<the exact words>"}}` (include only the engines chosen).
6. **Test.** `STUDIO say "Hi, I'm {{ai_name_tts}}. This is my voice for done videos." "<home>/voice/test.wav"`
   (add `--final` for the final voice; ElevenLabs lines cost a few hundred characters), then `STUDIO open` it.
   The first Qwen line downloads the model (about 6 GB): say so first. Ask if it sounds like them.
   If an ElevenLabs clone drifts to another accent, set `prefix` to a tag such as `"[Australian accent] "` and test again.

Done when they say the test sounds like them.

## 4. Avatar

1. **Photo.** Tell them the photo goes to the image model you use in step 2 (Google's, OpenAI's or another). Ask for a front-facing
   photo of themselves in good light. Save it to `<home>/avatar/photo.jpg`.
2. **Draw the cartoon** in the house style with [prompt.md](prompt.md): the photo, plus `<home>/engine/style-ref.png`
   as the style reference (its style, never its face). Write two versions to `<home>/avatar/draft-1.png` and `draft-2.png`.
   **You choose how to draw it.** Any image model works if it accepts both pictures as references (the photo and the
   style). Look at what this person already has: an image skill or tool in this session, an API key that is set
   (`GEMINI_API_KEY`, `OPENAI_API_KEY` or another provider's), or an image app such as ChatGPT or Gemini. If they named
   one, use it. If several would work, ask which they prefer; if one does, use it and say which. Check a key without printing it:
   `uv run --no-project python -c "import os; print([k for k in ('GEMINI_API_KEY', 'OPENAI_API_KEY') if os.environ.get(k)])"`.
   A key may cost them money per picture: say so before the first one. prompt.md has the prompt and notes for each way.
   With no tool and no key, use their image app: it needs no setup.
   An HTTP 429 means the image quota ran out: wait for the reset it names, or use another way.
   Show both drafts and let them pick (the image app makes one at a time instead). A non-square picture is cropped to a centred square first.
3. **Build the rig**: `STUDIO avatar <picked.png>`, then `STUDIO open` `<home>/avatar/check/found.png` and `visemes.png`.
   found.png must show red lid lines over both eyes, green irises, a blue line on the mouth and a yellow line on the chin;
   visemes.png shows 15 mouth shapes, each distinct. If it says `no face found` or a mark is misplaced, draw again (prompt.md, "If the rig fails").

Done when found.png marks both eyes and the mouth correctly, and they like the look.

## 5. Preview

Run `STUDIO preview` (the first render downloads a headless Chrome for Remotion, about 100 MB), then `STUDIO open` the mp4
it names: their cartoon on the title card, saying a line in the draft voice. With draft `qwen` and final `elevenlabs`,
`STUDIO preview --final` plays the final voice (it costs ElevenLabs characters). `STUDIO doctor` must end with `ready`.

Done when they have watched it and doctor says `ready`. Tell them to ask for "a done video for <PR or PBI>" next.

## Common mistakes

| Mistake | Fix |
|---|---|
| A system voice "just for a test" | Never. `STUDIO say` uses their clone. |
| Asking the person to paste an API key | They add it in their own terminal, then restart Claude Code. |
| Expecting a fresh install or key to work without a restart | Quit and reopen Claude Code, then resume from doctor. |
| Cloning clips with another speaker or music | Transcribe, pick, and have them listen before cutting. |
| Accepting an avatar whose rig marks are wrong | It will talk with a mouth in the wrong place. Redraw it. |
| Rewriting profile.json to redo one part | Change only that part. |
| Regenerating the avatar picture on an update | The rig rebuilds from the saved portrait; the picture stays. |
| Editing `<home>/engine` to fix something | The next update replaces it. Fix it in the skill's own `engine/` (github.com/edkranz/talking-avatar-skill) and bump `VERSION`. |
