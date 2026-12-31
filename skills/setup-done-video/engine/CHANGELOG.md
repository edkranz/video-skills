# Engine changelog

Each version lists what changed and, under "Profile", any change an update (setup-done-video) must make to `profile.json`.

## 1.1.0

- Screenshots stay still: the slow zoom on `shot` visuals is gone.
- Scenes dissolve into each other over 8 frames instead of cutting.
- The cartoon smiles after the last line (`Puppet` takes `smile`, 0 to 1).
- Profile: none.

## 1.0.0

- First release: studio.py (install, doctor, avatar, transcribe, say, preview, new, voice, layout, render),
  the Remotion done-video template, and the face rig (glasses-safe eye detection, mouth found inside a box under the nose).
- Lip sync: 15 mouth shapes after the standard viseme sets; each phrase's sounds fitted to the voice's loudness and
  its dips, so Whisper's loose word edges don't misplace them; lip closures (M B P, F V, OO W) always drawn.
- Exact timings: ElevenLabs lines are voiced with character timestamps (no extra cost), and any line can be re-timed
  by ElevenLabs forced alignment when the API key allows it; otherwise Whisper's word times are used.
- `mouth <video> <seconds>`: the line, its timing, the word heard and the shape cued at each frame, and a strip
  of those frames, for finding why the mouth looks wrong; `layout` notes how many lines have only Whisper's times.
- Profile: none (new profiles come from setup-done-video).
