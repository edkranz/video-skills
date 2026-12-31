---
name: done-video
description: Use when the user asks for a done video, a demo or walkthrough video of shipped work, a video for a PR, PBI or issue, or to narrate a change in their AI voice with their cartoon avatar; also for a promo, launch or explainer video of a whole product hosted by their AI avatar, its music or YouTube thumbnail, or for redoing or fixing one.
disable-model-invocation: false
---

# Done video

A done video shows a stakeholder what shipped, in this
order: intro, overview, pain, demo, outro, in 1-4 minutes. The person's AI narrates in their cloned voice and
their cartoon talks in the camera box. Every video has the same look; only the script and the screens change.

`STUDIO` means `uv run "<home>/engine/studio.py"`, where home is `~/.done-video` (Windows `%USERPROFILE%\.done-video`).
Never use the system voice (`say`, SAPI), for anything.

**Which video?** One shipped change, for a PR or a Sprint Review: carry on below. A whole product, "show off the new X",
music, or matching the beat: do the preflight, then follow [showcase.md](showcase.md).

## 0. Preflight

Run `STUDIO doctor`. If it ends with anything but `ready`, follow its FIX lines: a missing profile, voice or
avatar is the setup-done-video skill. If `<this skill's base directory>/../setup-done-video/engine/VERSION` differs
from `<home>/engine/VERSION`, a newer engine came with the skills: run the setup-done-video skill first, which updates.

## 1. Understand what shipped

Read the PR (`gh pr view <n>`, `gh pr diff <n>`, `gh pr view <n> --comments`), its linked issue or PBI, and the commits.
Where the feature can run without side effects, run it once for real values to show and quote.
With no PR (a branch, a ticket, or the user's description), read the diff against the main branch and ask the
user what the pain was. Done when you can say in one sentence each: the pain before, the change, and the demo a viewer will see.

## 2. Start the video

`STUDIO new <short-name>` prints the folder (`<videos_dir>/NN-short-name`). Work in that folder.

## 3. Write the script

Edit `script.json`; [script.md](script.md) has every field and visual type. Rules:
- Speak to a product owner, not a developer: what the user can now do and why it matters.
  Never say PR numbers, branch names, class or function names, or file paths.
- The AI narrates about the person in the third person ("Alex added...") and talks to the viewer as "you".
- Keep the first line `Hi, I'm {{ai_name}}.` and the last `This was {{ai_name}}, signing off.`
  The starter's other fixed lines ("Now, let's talk about the pain.") are suggestions: reword or remove them.
- One sentence or two per line; each line is spoken, captioned, and timed on its own.
- `say` is the caption; put a spoken spelling in `tts` when they differ (`"P B I"`, numbers in words).
- 250-500 words in total, for 2-4 minutes (about 150 words a minute plus the cards and pauses); under 150 words
  makes a video under a minute. No `TODO` may remain: `voice` refuses to run with one.

## 4. Capture the screens

All screenshots and clips are 1600x900, saved under the video's `public/shots/` and `public/clips/`, and named in
the scene's `visual.src` relative to `public/` (`"shots/before.png"`).
- **Staging recipe.** The first time in a repo, work out how to run the app and save it to
  `<repo>/.done-video/staging.json`; reuse it on later videos:
  ```json
  {"install": "npm ci", "start": "npm run dev", "url": "http://localhost:5173", "ready": "GET /health returns 200",
   "login": "test account from .env.example (DEMO_USER); never real credentials", "seed": "npm run seed",
   "stop": "Ctrl+C the start command", "notes": "feature flag BULK_COMPLETE=1"}
  ```
  Leave out what does not apply. Never log in with real credentials yourself: the user logs in, or use the repo's test account.
- **Web UI.** Use Playwright: `uv run --with playwright python -c "..."` (first time: `uv run --with playwright playwright install chromium`).
  Set the viewport to 1600x900, go to the page, and `page.screenshot(path=...)`.
  For a click, read the element's box (`locator.bounding_box()`) and put it in the scene's `clicks`.
  Hide secrets (emails, keys, tokens) with the scene's `blur` boxes.
  For motion, record a clip (`browser.new_context(record_video_dir=..., record_video_size={"width":1600,"height":900})`)
  and convert it to mp4 with ffmpeg. **Record clips after the first draft layout**, so you know when each line
  is spoken: `STUDIO layout` prints, for each line, its seconds after the scene's visual starts (the clip's
  time 0). Wait in the recording until the line that describes the action, then act. Give the scene `hold`
  seconds if the clip runs past the narration. Headless Chromium draws no mouse pointer: add one to the page
  (a fixed-position dot that follows `mousemove`), move it with `page.mouse.move(x, y, steps=20)` before each
  click, and move it off the target after.
- **CLI or API.** Use a `terminal` visual with the real commands and real output, trimmed to what matters.
- A quoted value (a count, a time, a price) must match what the shot shows.
- Show the click itself: cursor arrives, clicks, result appears. Screens stay still; point with `clicks`.
- Show made-up data: Northwind as the client, invented people with believable job titles.

## 5. Draft

```
STUDIO voice <video>      # the draft voice; only changed lines are voiced again
STUDIO layout <video>
STUDIO render <video>     # "<title> draft vN.mp4" in the video folder, and out/sheet.jpg
```
`layout` lists each scene's start and each line's time, and names any missing visual file. `render` prints which
time and scene each cell of `out/sheet.jpg` shows; check it and a few stills (`STUDIO render <video> --still <frame>`,
frame = seconds x 30): nothing may overlap the captions or the camera box, and every scene must show its visual.
Fix, then repeat from the step that changed. Clips recorded now go in, then `layout` and `render` again
(voicing is cached, so only changed lines cost anything).
Then give the user the draft to watch.

## When the mouth looks wrong

The user names a word or moment ("wrong shape on 'just'", "his mouth is late"). The words stay as the user
approved them: fix the timing, never the script.
1. Find the moment's seconds (`layout` prints each line's time; `props.json` has `words` with times), then run
   `STUDIO mouth <video> <seconds>`. It prints the line, its `timing`, and for each frame the word heard and the
   shape cued, and saves a strip of those frames from the newest render. Look at the strip next to
   `<home>/avatar/check/visemes.png`.
2. Act on what it shows:
   | It shows | Cause and fix |
   |---|---|
   | `timing: whisper` | Whisper's word times are up to 0.3 s off, so shapes land on the neighbouring word. Get exact times: if the ElevenLabs key allows Forced Alignment, the next `STUDIO voice` re-times every Whisper line for free; ask the user to tick it on their key (elevenlabs.io, Developers, API keys). Without it, an ElevenLabs line is exact once voiced again: delete its two files (`voice/<file>.wav` and `.wav.json`, named by `mouth`) and run `voice`. That costs the line's characters and gives a new take: ask first. A Qwen line can only be re-timed by Forced Alignment. |
   | `timing: aligned`, a cue that does not fit its word, or one on the wrong word | The engine's lip sync is wrong. Tell the user it is an engine bug, with the `mouth` output and the strip, and offer to open an issue on edkranz/video-skills titled `done-video - <what is wrong>` (ask first: it is public). Do not work around it. |
   | The right cue, but the strip shows another shape | The render is older than the layout (`mouth` says so): render again. Otherwise the rig: show visemes.png and offer to rebuild the avatar (setup-done-video). |
   A sound shorter than a frame (a quick T, D or K) may not show; that is normal. Closed lips (M B P), lip under
   teeth (F V) and the pucker (OO W) always show.
3. `layout`, `render`, then `mouth` at the same seconds again: done when the shape lands on its word. Give the user the new draft.

## 6. Final

Only after the user says the draft is good. If the final voice is ElevenLabs, it is billed per character:
run `STUDIO voice <video> --final --dry-run` first and tell the user the character count.
```
STUDIO voice <video> --final
STUDIO layout <video>
STUDIO render <video>     # "<title> vN.mp4"
```
Done when the render prints loudness near -16 LUFS and the sheet shows every scene. Open the video for the user.

## 7. Deliver

Rendered files are never overwritten; each render is a new `vN`. Older finals the user replaces get a `zz ` prefix
on request. Attaching the video to the PR is outward-facing: ask first. On a yes, upload it as a release asset
(`gh release create done-video-pr-<n> "<file>" --title "Done video: <title>" --notes "<one line>" --prerelease`)
and comment the link on the PR (`gh pr comment <n> --body "..."`).

## Common mistakes

| Mistake | Fix |
|---|---|
| Narrating code ("updated the `UserService`") | Say what the user can now do. |
| Voicing the final before the user saw a draft | Draft first; the final can cost money. |
| A screenshot that disagrees with the narration | Set the page to the value the line quotes, then shoot. |
| A clip recorded before the voice | The action misses its line. Lay out first, then record to the printed times. |
| A system voice when ElevenLabs or Qwen fails | Fix the voice (doctor), never swap it. |
| Editing files in `<home>/engine` | The next update replaces them. Change the video's own files. |
| Rewording a line, or adding a comma, to steer the mouth | Fix the timing ("When the mouth looks wrong"); the words stay. |
