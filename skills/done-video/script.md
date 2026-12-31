# script.json

```json
{
  "title": "Faster Monday reports",
  "project": "Client Portal",
  "scenes": [
    {"id": "intro", "label": "Intro", "visual": {"type": "title"}, "lines": [
      {"say": "Hi, I'm {{ai_name}}.", "tts": "Hi, I'm {{ai_name_tts}}."},
      {"say": "Alex made the Monday report build itself."}]},
    {"id": "pain", "label": "The pain", "card": "Before",
     "visual": {"type": "shot", "src": "shots/before.png"}, "lines": [
      {"say": "Every Monday, someone copied numbers from three systems into a spreadsheet."}]},
    {"id": "demo", "label": "Demo", "card": "After",
     "visual": {"type": "shot", "src": "shots/report.png", "clicks": [{"line": 1, "box": [1180, 96, 220, 48]}]}, "lines": [
      {"say": "Now the report is waiting when you arrive."},
      {"say": "Click Export, and it's in your inbox."}]},
    {"id": "outro", "label": "Summary", "visual": {"type": "summary", "points": ["Report builds overnight", "Problems flagged in red"]}, "lines": [
      {"say": "Forty-five minutes of copying, gone."},
      {"say": "This was {{ai_name}}, signing off.", "tts": "This was {{ai_name_tts}}, signing off."}]}
  ]
}
```

## Fields

| Field | Meaning |
|---|---|
| `title` | The headline on the title card, and the video's file name. |
| `project` | The product, shown above the title. |
| `scenes[].id` | One lowercase word, unique. |
| `scenes[].label` | The chapter name shown top left. |
| `scenes[].card` | Optional black title card before the scene speaks: `"Before"` on the pain scene, `"After"` on the fix. |
| `scenes[].black` | Seconds the card shows (default 1.4). |
| `scenes[].hold` | Seconds the scene stays after its last line, for a clip to finish. |
| `scenes[].lines[]` | `say` is the caption and the spoken text; `tts`, when set, is spoken instead. |

`{{ai_name}}` and `{{ai_name_tts}}` come from the profile.

## Visuals

| `type` | Fields | Shows |
|---|---|---|
| `title` | none | Project, title, the person's name, and the cartoon large. Use it for the intro. |
| `shot` | `src`, optional `clicks: [{line, box}]`, `blur: [box]`, `size` | A screenshot in a browser window, slowly zooming. A click box highlights when line `line` (from 0) starts. |
| `clip` | `src`, optional `startFrom` (frames), `size` | A recorded mp4 in a browser window, muted, starting after the card. |
| `terminal` | `lines` (strings; `$ ` lines show as commands), optional `title` | A terminal window that prints its lines as the scene is spoken. |
| `summary` | `points` | Ticked summary points. Use it for the outro. |

A `box` is `[x, y, width, height]` in the screenshot's own pixels (1600x900 unless `size` says otherwise).
`src` is relative to the video's `public/` folder.
