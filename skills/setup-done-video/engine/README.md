# done-video engine

The code behind the `setup-done-video` and `done-video` skills:
done videos narrated by an AI in your own cloned voice, with a cartoon of you talking in the camera box.
Set up once; after that, ask for "a done video for PR 123".

It lives inside `setup-done-video` because `npx skills` installs each skill folder on its own; done-video
reaches it as its sibling `../setup-done-video/engine`.

## Skills

| Skill | When |
|---|---|
| `setup-done-video` | Once per person: tools, your voice clone, your cartoon, a preview of you talking. Run it again after the skills update, to install the new engine. |
| `done-video` | Every video: reads the PR, writes the script, captures the screens, voices and renders a draft, then the final. |

## What you need

- macOS or Windows, with `uv`, `ffmpeg`, Node 18+ and `yt-dlp` (setup installs them).
- A voice engine, never the system voice:
  - **ElevenLabs**: an API key in your environment (`ELEVENLABS_API_KEY`). Any computer.
  - **Local Qwen3-TTS**: free, on Apple Silicon (MLX) or an NVIDIA GPU (CUDA), about 6 GB download.
- For the cartoon: the `generate-image` skill, a `GEMINI_API_KEY`, or any image app you paste a prompt into.

Remotion is free for individuals and small teams; a company over its size limit needs a Remotion company licence
(remotion.dev/license). Check before using this across a company.

## How it fits together

```
skills/
  setup-done-video/   setup instructions, and this engine:
    engine/
      studio.py       the one CLI: home, install, doctor, avatar, transcribe, voices, clone, open, say, preview,
                      new, attach, voice, layout, render, mouth
      face.py         finds the face in a cartoon and draws any mouth shape, blink and glance
      template/       the Remotion video: title card, Before/After cards, shots, clips, terminal, summary, captions
      style-ref.png   the house cartoon style
  done-video/         making a video
```

Your own things live in `~/.done-video`: `profile.json` (names and voice choices), `voice/`, `avatar/`, and the
installed `engine/`. Videos go to `~/done-videos/NN-name/`. An update replaces only `~/.done-video/engine`.

Code exists only where an agent can't do the work by hand or where it keeps every video the same:
the face rig (per-frame drawing), timing and lip-sync, and the video template. Everything else
(finding voice clips, cloning, writing the script, capturing screens) is the skills' instructions.

## Releasing a change

Change the engine, bump `VERSION`, and add a `CHANGELOG.md` entry
(with a "Profile" line when profile.json needs a change). Bump `RIG_VERSION` in studio.py when `face.py`'s
detection or export changes, so every installed rig is rebuilt.
