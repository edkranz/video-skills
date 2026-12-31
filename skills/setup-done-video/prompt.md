# Avatar prompt

The house style is a minimal sticker cartoon with strong, sharp outlines. `style-ref.png` in the engine
shows it. Every avatar must be front-facing with both eye whites showing and the mouth closed in a line:
the face rig needs those to animate it.

## Prompt

Replace `<PHOTO>`, `<STYLE>` and `<OUT>` with absolute paths.

```text
Use only your image generation tool; do not write code, SVG or HTML. If image generation fails, stop and say so.
Draw a cartoon avatar of the person in the photo at <PHOTO> (the likeness reference). Copy the art style EXACTLY
from the reference cartoon at <STYLE>: the same minimal sticker style, the same strong, sharp, dark, clean
vector-like outlines with a confident consistent weight, the same flat soft palette approach, the same big-head
proportions, framing, white sticker border and plain solid light grey background. Do NOT copy the reference
cartoon's face, hair or clothes: keep the photo person's own recognisable features (face shape, hairstyle and hair
colour, facial hair, glasses, any headwear, skin tone, clothing). Front-facing head and shoulders, centred, eyes
open looking straight at the viewer, mouth closed with lips together in a relaxed neutral expression with only a
hint of a smile. Square 1:1. Save the result to <OUT>
```

With the `generate-image` skill, pass this prompt as it says. Check that the file landed at `<OUT>`:
the image tool sometimes saves to a slightly different path, and the image is then the newest file in `agy`'s
own folder (`.gemini/antigravity-cli/brain/<session>/` under the user's home folder).

## Any image API

For a provider whose key is set (OpenAI, Gemini or another). Read the provider's current docs first: model names and
request formats change often. Then write a short Python script (run it with `uv run --no-project python <script>`) that:
1. uses the provider's newest image model that takes reference images. For OpenAI that is image **editing** with
   several input images, not plain text-to-image, which would never see the photo;
2. sends the prompt without its first sentence and without "Save the result to", with the photo first and the style
   second, and says in the text which is which ("the first image", "the second image") in place of the paths;
3. asks for a square picture and saves it to `<OUT>`.
Read the key from the environment, send it in the request header, and never put it in the URL, the script or your reply.

## Gemini API

Details for Gemini, when `GEMINI_API_KEY` is set. Write a short Python script (run it with `uv run --no-project python <script>`) that:
1. lists `https://generativelanguage.googleapis.com/v1beta/models` and picks the newest model whose name contains
   `-image` and whose `supportedGenerationMethods` include `generateContent` (not `imagen-*`, which is a different API);
2. POSTs to `.../v1beta/models/<model>:generateContent` with the prompt text (without its first sentence and without
   "Save the result to") and both images as `inline_data` parts (`mime_type`, base64 `data`);
3. decodes the image from `candidates[0].content.parts[].inline_data.data` to `<OUT>`.
Send the key in the `x-goog-api-key` header, read from the environment, never in the URL or the script.
A free-tier key may have no image quota at all: then use another way.

## Image app

The person makes the drafts in an image app they already use: the Gemini app
(gemini.google.com, or the phone app) or ChatGPT. Ask which one they use. These apps draw one picture per message,
so this way makes one draft, and another only when it is needed.
1. Copy the photo and `<home>/engine/style-ref.png` into `<home>/avatar/for-image-app/` as `1-photo.jpg` and
   `2-style.png`, then `STUDIO open` that folder so they can drag both images into the chat.
2. Put the draft message below on their clipboard (macOS: pipe it to `pbcopy`; Windows PowerShell: pipe it to
   `Set-Clipboard`), and show it in your reply too.
3. Tell them, in these words or close: start a new chat, attach `1-photo.jpg` and `2-style.png`, paste the
   message, send. (In Gemini, choose image creation if it asks.) Download the picture and tell me where it is
   (usually Downloads).
4. Copy it to `<home>/avatar/draft-1.png` (the next one is `draft-2.png`, and so on). A download that is not a PNG
   (`.webp`, `.jpg`) is converted first: `ffmpeg -i <download> <home>/avatar/draft-1.png`. Show it to them.
5. If they don't like how it looks, they start another new chat with the same two images and the same message (a
   second picture in the same chat tends to copy the first), and you repeat step 4. If they like it, build the
   rig with it; if the rig fails, see "If the rig fails" below.

Draft message (the same every time; it asks for one picture):

```text
I attached two pictures: a photo of me, and a cartoon of someone else that shows the art style I want.
Draw one picture: me as a cartoon avatar. Copy the art style EXACTLY from the cartoon: the same minimal sticker style,
the same strong, sharp, dark, clean vector-like outlines with a confident consistent weight, the same flat soft palette
approach, the same big-head proportions, framing, white sticker border and plain solid light grey background.
Do NOT copy the cartoon's face, hair or clothes: keep my own recognisable features from the photo (face shape,
hairstyle and hair colour, facial hair, glasses, any headwear, skin tone, clothing). Front-facing head and
shoulders, centred, eyes open looking straight at the viewer, mouth closed with lips together in a relaxed neutral
expression with only a hint of a smile. Square 1:1.
```

## If the rig fails

In an image app: put the fix message below on their clipboard and tell them to paste it into the same chat that
made the draft, send, and download the new picture. With the other ways, draw it again with this added to the prompt:
`Both eyes must be clearly open with white eye whites visible on both sides of each iris. The mouth is one closed
line, not open, not showing teeth. Glasses, if any, have clear lenses with no glare over the eyes.`

Fix message (image app):

```text
Draw this same cartoon again, changing only this: both eyes clearly open with white eye whites visible on both
sides of each iris; the mouth one closed line, not open, not showing teeth; glasses, if any, with clear lenses and
no glare over the eyes. Keep everything else exactly the same. Square 1:1.
```
