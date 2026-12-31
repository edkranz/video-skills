# Showcase video

A short, fully generated film that presents a product: the cartoon hosts, the real app is on screen, and every
picture lands on a word and a beat. [showcase-kit/](showcase-kit/) is a complete one (74 s, for "Walrus", a survey tool) to copy and
rewrite. A done video explains one change; a showcase makes people want the product.

## House style

| Part | What it is |
|---|---|
| Length | 60-75 s for a tool people half know, up to 2 min for a big release. 130-170 words a minute. |
| Opening | The voice says "Hi, I'm AI Alex. Let me show you the new X." (the profile's `ai_name`, written out). The screen shows only the product's name; captions start at "Let me show you". |
| Order | What it is, the pain, the product arriving, 3-5 things you can do, one closing thought, name + address + company logo. |
| Screens | The real app at a fixed size, held still. Point with a ring, a cursor and a label beside the window. |
| Clicks | The viewer sees the cursor travel, the click, and the result. Say the word as the click lands. |
| Joins | A 0.35 s dissolve between recordings; a wipe in the product's theme between parts. Voice runs through joins, one take per scene. |
| Pop-ups | Solid backgrounds. Toolbars, titles and chips fit on their row at the recorded width. Text that types itself fits its box when fully typed, and is finished before the scene leaves. |
| Beat | Whole bars per scene. Cards, clicks, bites and pops land on beats and key words. |
| Music | New for each product, written in code, so nothing needs a licence. Sounds like a modern product launch: electric piano, muted synth pulse, warm pad, sub bass, tight drums. The product's theme belongs in the pictures; the music stays straight-faced. It thins out for the pain, opens up when the app arrives, and ends on one held chord on the last word. |
| Sound effects | Real clicks, typing and soft whooshes, quiet. |
| Last line | Said at the same loudness and pitch as the line before it. Write it with a full stop; an exclamation mark makes the voice shout. |
| Last shot | The cartoon large, smiling (`<Puppet smile={1}>`), held 2 s, then the fade. |
| Thumbnail | 1920x1080: "Meet the new" + the name in the largest type, the smiling cartoon, one product picture, company logo. The title has clear space all round. |

## Truth

- Run the real app on made-up data and write **Demo data** on the window. Invent the people and check none is a
  real colleague; Northwind is the client. Use the company's real job title format, taken from its own people page.
- When the user asks for real data, film the live app: they sign in, in the browser; you save the pages you need, their photos
  included, and `showcase-kit/snap.mjs` serves them to the recorder. Drop the Demo data label. Every quote is word for word from the person
  named beside it, and every count is the app's. Choose a week or record with no client in it, take the user's email out of the header, and
  stop each scroll before private sections. Then collect the text visible in every scene and search it for clients, emails, links and money.
  Tell the user which colleagues appear before it goes public.
- Example dates avoid sensitive days (disputed holidays, disasters). Every number spoken or labelled is the number on the screen.
- Claim only what is live: check the address loads, and that a feature is switched on, before a line promises it.
- The film sells the user's product and nobody else's. In the script, captions, labels, made-up text, picked quotes and thumbnail, an AI tool is
  "your favourite AI app" or "your agent": no Claude, ChatGPT or Copilot. From real answers, pick quotes that name no AI brand. Name one only when the
  user asks for it. A brand inside a real recorded screen stays as it is; prefer a page or record without one, and tell the user where one shows.
- For an MCP product, check how people really connect it (a link to paste, or something to install) and show that. A chat may be drawn instead of recorded: plain, no app's logo.
- Read the newest code on the main branch for what exists, then ask the user which features to show and which are gone. Old videos and READMEs go stale.

## Make it

Copy the kit into a work folder, then add what it expects:

```bash
cp -R "<this skill>/showcase-kit" work && cd work
cp "<home>"/engine/template/{package.json,tsconfig.json} video/ && cp "<home>"/engine/template/src/{index.ts,puppet.tsx,face-track.ts,types.ts} video/src/
mkdir -p music video/public && cp -R "<home>/avatar/puppet" video/public/   # also put there: inter.woff2 (the Inter font) and logo.svg (the company's logo, for a dark background)
(cd video && npm i && npm i @remotion/bundler@4.0.539 @remotion/renderer@4.0.539)
```

`PY` is `uv run --no-project --with numpy --with scipy --with pillow --with cmudict --with playwright python`.
Then `PY cutout.py` takes the background off the cartoon, and `PY -m playwright install chromium` gets the recorder's browser
(once per computer; ask first, or point `SHOWCASE_CHROME` at a Chromium that is already there).

1. **Script.** Write `script.json`, one take per scene. The voice is ElevenLabs and billed per character: show the user the words and
   the count, and wait for a yes unless they already told you to go ahead on your own.
2. **Voice.** `PY tts.py 2` makes two takes of each in the profile's voice. `STUDIO transcribe <wav>` each and pick the take that is heard right.
3. **Timeline.** In `timeline.py` set the tempo, whole bars per scene, and the words to hold until the next half beat
   (`{word index: least pause}`). Pause only at commas and full stops: a pause inside a phrase splits a word ("SS... W", "where... 's").
   To land a word mid-phrase, pause at the break before it: `{break: (least pause, that word)}`. `PY timeline.py` stops if a pause would
   split a word, and prints when each word is said.
4. **Screens.** Write a `serve.mjs <port>` that starts the app on made-up data with a stand-in sign-in; the kit's one is Walrus's. For an app
   that is slow to start or has a real database, start it once yourself, and make `cap.py` use that address (`U`) and no `srv`. Set `NOW` to the data's date. In `rec/scenes.py` write each scene as
   moves, clicks and scrolls timed to words. `cd rec && PY cap.py <scene> --draft`, look at a contact sheet, then again without
   `--draft`. The page's clock is stepped frame by frame, so nothing stutters. Scenes can record side by side.
5. **Music.** Rewrite `music.py` for the theme on the same bars.
6. **Film.** `PY props.py`, copy `rec/cap/<scene>` to `video/public/cap/`, gather each `track.json` in `video/src/tracks.json`,
   and rewrite `Film.tsx` (`answers.json` is only Walrus's pile of notes). `said('scene', 'word')` gives a word's time: hang every visual on it.
   `node stills.mjs out 3.5 12 ...` before any full render, with frames inside every wipe and pop-up, and one after each typed text is complete.
7. **Mix.** Set the cues in `mix.py` and run it: it reads the clicks and words from step 6. Voice sits about 12 dB over the music.
   Sound effects come from `SHOWCASE_SFX` (default: the media-use skill's folder).
8. **Render.** `node render.mjs ../master.mp4 2 18 9` (scale 2 is 4K), then `PY finish.py "<out>/<name>"` for the 4K, 1080p, `.srt` and
   frame sheet. Rewrite `Thumb.tsx` and run `node thumb.mjs out <a second after the last word>` for the thumbnail: while the voice talks, the mouth moves instead of smiling.

## Check before sending

- [ ] The final sound, transcribed, says the script; -15 LUFS, peak under -1 dBFS.
- [ ] The whole file decodes; black only at the fades; a frame sheet every 2-3 s was looked at.
- [ ] No captions during the greeting or under a wipe; no lone word on a caption or title line.
- [ ] No AI brand in the script, captions, `Film.tsx`, `answers.json` or `Thumb.tsx`: `grep -riE "claude|anthropic|chatgpt|openai|copilot|gemini"` over them finds nothing the user did not ask for.
- [ ] No real client, email address or secret in the text of any screen, searched, not only looked at.
- [ ] The cartoon is smiling before the last fade. New file name; earlier versions stay.
