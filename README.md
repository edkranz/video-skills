# Talking avatar skill

Two agent skills (made for Claude Code) that turn a photo of you into a cartoon that talks in your own cloned voice,
and use it to narrate short demo videos.

<img src="skills/setup-done-video/engine/style-ref.png" width="220" alt="Example cartoon avatar">

| Skill | What it does |
|---|---|
| `setup-done-video` | Run once. Draws your cartoon, rigs its mouth, eyes and brows so it can talk, clones your voice, and plays a preview. |
| `done-video` | Makes a 1-4 minute video of something you built, narrated by your cartoon. |

## Install

```bash
npx skills add edkranz/talking-avatar-skill
```

Restart Claude Code, then ask: **"set up my talking avatar"**.

## What you need

- macOS or Windows. Setup installs the tools it needs (`uv`, `ffmpeg`, Node, `yt-dlp`).
- A front-facing photo of yourself.
- Something to draw the cartoon: a `GEMINI_API_KEY`, or an image app such as Gemini or ChatGPT.
- A voice: a paid ElevenLabs plan, or a free local voice on Apple Silicon or an NVIDIA card (6 GB download).

## Good to know

- Your photo, voice and cartoon stay in `~/.done-video` on your computer, except what you send to the image app or
  ElevenLabs you choose.
- Only clone your own voice, or one you have permission to use.
- Videos are rendered with [Remotion](https://remotion.dev/license), which is free for individuals and small teams;
  larger companies need a licence.
