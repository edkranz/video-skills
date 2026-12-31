// The face rig's performance, frame by frame: mouth dials from the lip-sync cues, blinks, glances and
// brow lifts. Pure functions with no imports, computed once per video, so every render gives the same frames.

/** A mouth shape over [start, end) seconds; `level` is how loud it is, 0 to 1. */
export type Cue = {start: number; end: number; value: string; level?: number};
/** A narration line in frames, as layout.json stores it: [start, end). */
export type Span = {start: number; end: number};

export const DIALS = ['open', 'wide', 'round', 'teethU', 'teethL', 'tongue', 'tongueUp', 'press'] as const;
export type Dials = Record<(typeof DIALS)[number], number>;

// The mouth shapes as dial targets: Rhubarb's A-H and X, and six more (studio.py's SHAPE table names the sounds).
//                            open  wide  round teethU teethL tongue tongueUp press
const SHAPES: Record<string, number[]> = {
  X: [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0], // rest
  A: [0.0, -0.08, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0], // M B P
  B: [0.2, 0.35, 0.0, 0.95, 0.95, 0.0, 0.0, 0.0], // S Z EE: teeth together
  C: [0.42, 0.15, 0.0, 0.6, 0.15, 0.25, 0.0, 0.0], // EH AH
  D: [0.85, 0.05, 0.0, 0.5, 0.1, 0.5, 0.0, 0.0], // AA AE
  E: [0.78, -0.58, 1.0, 0.25, 0.0, 0.2, 0.0, 0.0], // AW (talk) OH: a round O
  F: [0.5, -0.85, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0], // OO W UH: a small pucker
  G: [0.18, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0], // F V: upper teeth on the lip
  H: [0.4, 0.05, 0.0, 0.45, 0.0, 0.0, 1.0, 0.0], // L: tongue up
  I: [0.32, 0.3, 0.0, 0.55, 0.3, 0.1, 0.0, 0.0], // IH Y: teeth just parted
  J: [0.24, -0.35, 0.45, 0.95, 0.95, 0.0, 0.0, 0.0], // SH CH: lips flared forward, teeth together
  K: [0.38, 0.1, 0.0, 0.45, 0.2, 0.6, 0.0, 0.0], // K G NG: jaw dropped, tongue low
  N: [0.32, 0.2, 0.0, 0.45, 0.15, 0.0, 1.0, 0.0], // T D N: tongue up behind the teeth
  Q: [0.32, 0.15, 0.0, 0.45, 0.0, 1.0, 0.0, 0.0], // TH: tongue tip between the teeth
  R: [0.3, -0.3, 0.55, 0.5, 0.2, 0.2, 0.0, 0.0], // R ER: lips half round
  U: [0.5, -0.85, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0], // the rounding at the end of OH and OW: F's pucker, never drawn over the vowel
};

/** True while the narrator is talking, `pad` frames either side of each line. */
export const speakingAt = (frame: number, speaking: Span[], pad = 2) => speaking.some((s) => frame >= s.start - pad && frame < s.end + pad);

/** Exponential smoothing forwards then backwards: no lag, and each shape eases into the next. */
const smooth = (v: number[], tau: number, fps: number): number[] => {
  const a = 1 - Math.exp(-1 / fps / tau);
  const o = [...v];
  for (let i = 1; i < o.length; i++) o[i] = o[i - 1] + a * (o[i] - o[i - 1]);
  for (let i = o.length - 2; i >= 0; i--) o[i] = o[i + 1] + a * (o[i] - o[i + 1]);
  return o;
};

/** Lip shapes that must show, most important first: M B P, then F V, then OO W. */
const MUST = ['A', 'G', 'F'];
/** The open vowel shapes (EH AH, AA AE, AW OH), whose jaw drop follows the voice's loudness. */
const JAW = ['C', 'D', 'E'];

/**
 * One set of mouth dials per frame. Shapes start `lead` seconds before their sound, as animators do: a mouth that
 * moves a frame early reads as in sync, one a frame late reads as dubbed. Every shape holds for at least two
 * frames (a one-frame shape is a flicker), a lip closure (M B P) seals fully, and the jaw opens wider on the
 * louder vowels (the cue's `level`). Outside the narration lines the mouth rests, so another voice in the
 * video never moves it.
 */
export const dialTrack = (cues: Cue[], fps: number, total: number, speaking: Span[], lead = 0.05): Dials[] => {
  const shapes = new Array<string>(total).fill('X');
  const level = new Array<number>(total).fill(1);
  // The lip shapes a viewer watches for (closed for M B P, lip under the teeth for F V, round for OO W) are
  // drawn even when their sound is shorter than a frame: of the sounds within a frame, the first of these wins.
  const rank = (v?: string) => (v && MUST.includes(v) ? MUST.indexOf(v) : MUST.length);
  let c = 0;
  for (let f = 0; f < total; f++) {
    const t = f / fps + lead;
    while (c < cues.length - 1 && cues[c].end <= t) c++;
    if (!speakingAt(f, speaking)) continue;
    let pick = cues[c] && cues[c].start <= t && t < cues[c].end ? cues[c] : undefined;
    for (let i = c; i < cues.length && cues[i].start < t + 1 / fps; i++) {
      if (cues[i].end > t && rank(cues[i].value) < rank(pick?.value)) pick = cues[i];
    }
    if (pick && SHAPES[pick.value]) [shapes[f], level[f]] = [pick.value, pick.level ?? 1];
  }
  // A one-frame lip shape (M B P, F V, OO W), or a word's last sound before the mouth rests ("pai-N"),
  // stretches into the next frame. A one-frame open vowel before a lip shape takes the frame before it instead
  // (the short "oh" in "so people"). Any other one-frame shape takes its neighbour's.
  for (let f = 1; f < total - 1; f++) {
    if (shapes[f] === shapes[f - 1] || shapes[f] === shapes[f + 1]) continue;
    if (rank(shapes[f]) < rank(shapes[f + 1]) || shapes[f + 1] === 'X') [shapes[f + 1], level[f + 1]] = [shapes[f], level[f]];
    else if (JAW.includes(shapes[f]) && rank(shapes[f - 1]) === MUST.length && shapes[f - 1] !== 'X') {
      [shapes[f - 1], level[f - 1]] = [shapes[f], level[f]];
    } else {
      const next = shapes[f + 1] !== 'A' && shapes[f + 1] !== 'X';
      [shapes[f], level[f]] = next ? [shapes[f + 1], level[f + 1]] : [shapes[f - 1], level[f - 1]];
    }
  }
  const targets = DIALS.map((_, j) => shapes.map((sh) => SHAPES[sh][j]));
  // Loudness sets how far the jaw drops on a vowel; a consonant's opening is already small and keeps it.
  targets[0] = targets[0].map((v, f) => Math.min(1, JAW.includes(shapes[f]) ? v * (0.6 + 0.55 * level[f]) : v));
  const curves = targets.map((v, j) => smooth(v, DIALS[j] === 'open' || DIALS[j] === 'press' ? 0.02 : 0.03, fps));
  return Array.from({length: total}, (_, f) => {
    const d = Object.fromEntries(DIALS.map((k, j) => [k, curves[j][f]])) as Dials;
    if (shapes[f] === 'A') [d.open, d.press] = [0, 1];
    return d;
  });
};

// Seeded random numbers (mulberry32), so blinks and glances land on the same frames every render.
const rng = (seed: number) => () => {
  seed = (seed + 0x6d2b79f5) | 0;
  let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
};

const BLINK = [0.45, 0.9, 1.0, 0.75, 0.4, 0.12];

/** How closed the lids are each frame, 0 open to 1 shut: a blink every 2.2 to 5 s. */
export const blinkTrack = (total: number, fps: number, seed = 7): number[] => {
  const r = rng(seed);
  const k = new Array<number>(total).fill(0);
  for (let f = Math.round(fps * 0.8); f < total; f += Math.round(fps * (2.2 + r() * 2.8))) {
    BLINK.forEach((v, j) => f + j < total && (k[f + j] = v));
  }
  return k;
};

/** Where the irises look each frame, -1 to 1 of the glance range: hold, dart, mostly back to the viewer. */
export const gazeTrack = (total: number, fps: number, seed = 11): {x: number[]; y: number[]} => {
  const r = rng(seed);
  const x = new Array<number>(total).fill(0);
  const y = new Array<number>(total).fill(0);
  let tx = 0;
  let ty = 0;
  for (let f = 0; f < total; ) {
    const hold = Math.round(fps * (0.8 + r() * 1.8));
    for (let i = f; i < Math.min(total, f + hold); i++) [x[i], y[i]] = [tx, ty];
    f += hold;
    // A glance is a clear look to one side, never a twitch; most of them come straight back.
    if ((tx || ty) && r() < 0.7) [tx, ty] = [0, 0];
    else [tx, ty] = [(r() < 0.5 ? -1 : 1) * (0.55 + 0.45 * r()), r() * 0.6 - 0.35];
  }
  return {x: smooth(x, 0.02, fps), y: smooth(y, 0.02, fps)};
};

/** A brow lift, 0 to 1, for half a second at the start of each narration line. */
export const phraseLift = (total: number, fps: number, speaking: Span[]): number[] => {
  const v = new Array<number>(total).fill(0);
  for (const s of speaking) for (let f = s.start; f < Math.min(total, s.start + fps * 0.5); f++) v[f] = 1;
  return smooth(v, 0.12, fps);
};
