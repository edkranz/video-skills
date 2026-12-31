# Video skills

Two agent skills (made for Claude Code) that turn a photo of you into a cartoon that talks in your own cloned voice,
and use it to present short demo and launch videos.

<img src="skills/setup-done-video/engine/style-ref.png" width="220" alt="Example cartoon avatar">

| Skill | What it does |
|---|---|
| `setup-done-video` | Run once. Draws your cartoon, rigs its mouth, eyes and brows so it can talk, clones your voice, and plays a preview. |
| `done-video` | Makes a 1-4 minute video of something you built, narrated by your cartoon. Ask for a showcase instead and it makes a launch film of a whole product: the real app on screen, visuals on the beat, new music and a YouTube thumbnail. |

## Install

```bash
npx skills add edkranz/video-skills
```

Restart Claude Code, then ask: **"set up my talking avatar"**.

## What you need

- macOS or Windows. Setup installs the tools it needs (`uv`, `ffmpeg`, Node, `yt-dlp`).
- A front-facing photo of yourself.
- Any image generator that accepts reference pictures: ChatGPT, Gemini, an OpenAI or Gemini API key, or an image
  tool your agent already has. The agent works out which to use, or tell it which you prefer.
- A voice, either:
  - **Qwen (free)**: runs on your own computer, no account needed. Apple Silicon Mac or NVIDIA card, 6 GB download.
  - **ElevenLabs (paid plan)**: works on any computer.

## Good to know

- Your photo, voice and cartoon stay in `~/.done-video` on your computer, except what you send to the image
  generator, and to ElevenLabs if you use it.
- Only clone your own voice, or one you have permission to use.
- Videos are rendered with [Remotion](https://remotion.dev/license), which is free for individuals and small teams;
  larger companies need a licence.
