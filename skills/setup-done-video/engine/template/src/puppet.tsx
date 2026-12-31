import React from 'react';
import {cancelRender, continueRender, delayRender, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {useAudioData, visualizeAudio} from '@remotion/media-utils';
import {blinkTrack, Dials, dialTrack, gazeTrack, phraseLift, speakingAt} from './face-track';
import {Props, Rig} from './types';

// The speaker as a talking cartoon in the camera box, drawn as a bendable face rig over one AI portrait.
// studio.py avatar finds the face in the portrait once and writes the layers to public/puppet/ and the
// manifest into props.puppet. Each frame, the mouth and the lids are vector curves set by smooth dials,
// the irises slide inside the eye whites, an SVG displacement filter lifts the brows and drops the chin,
// and the head sways. Everything is a pure function of the frame, so two renders give the same pixels.

type Eye = Rig['eyes'][number];

/** The video's props, for the Puppet wherever it is drawn. */
export const PropsContext = React.createContext<Props | null>(null);

const INSIDE = '#5c2230';
const TEETH = '#fcfaf8';
const TONGUE = '#e27680';
const IMAGES = ['clean', 'eyes-blank', 'iris-0', 'iris-1', 'inner-0', 'inner-1', 'brow-map', 'jaw-map'].map((n) => staticFile(`puppet/${n}.png`));

/** Voice loudness, 0 to 1, read from the narration at video frame `frame` and averaged over `frames`. */
export const useVoiceLevel = (frame: number, frames = 1) => {
  const {fps} = useVideoConfig();
  const audio = useAudioData(staticFile('narration.wav'));
  if (!audio) return 0;
  let sum = 0;
  for (let i = 0; i < frames; i++) {
    const v = visualizeAudio({fps, frame: Math.max(0, frame - i), audioData: audio, numberOfSamples: 32});
    sum += Math.min(1, (v.slice(0, 12).reduce((a, b) => a + b, 0) / 12) * 6);
  }
  return sum / frames;
};

/** Hold the frame until every rig image is decoded, so no frame draws half a face. */
const usePreload = (urls: string[], on: boolean) => {
  const [handle] = React.useState(() => delayRender('face rig images'));
  React.useEffect(() => {
    if (!on) return continueRender(handle);
    Promise.all(urls.map((u) => {
      const img = new Image();
      img.src = u;
      return img.decode();
    })).then(() => continueRender(handle), cancelRender);
  }, [handle, urls, on]);
};

type Pt = [number, number];
const pt = ([x, y]: Pt) => `${x.toFixed(2)},${y.toFixed(2)}`;
const add = ([x, y]: Pt, dx: number, dy: number): Pt => [x + dx, y + dy];
const polyval = (c: number[], x: number) => c.reduce((acc, k) => acc * x + k, 0);

/** The mouth's paths for one set of dials: the same geometry as face_rig.py. */
const mouthShape = (m: Rig['mouth'], d: number, dl: Dials) => {
  const {x: cx, y: cy, half: half0, smile, gapMax} = m;
  // Pressed lips (M B P) squeeze in: a narrower, flatter, heavier line with the lower lip bunched up under it.
  const half = half0 * (1 + 0.22 * dl.wide - 0.42 * dl.round - 0.12 * dl.press);
  const gap = dl.open * gapMax;
  const up = (0.36 + 0.14 * dl.round) * gap; // the upper lip lifts too, more for round shapes
  const down = gap - up;
  const k = 0.62 + 0.45 * dl.round;
  const ko = half * 0.22 * dl.round; // control points past the corners round them off
  const corner = -smile * (1 - dl.round) * (1 - 0.5 * dl.open) * (1 - 0.7 * dl.press) + 0.12 * gap * (1 - dl.round);
  const L: Pt = [cx - half, cy + corner];
  const R: Pt = [cx + half, cy + corner];
  const u1: Pt = [cx - half * k - ko, cy - up * 1.33];
  const u2: Pt = [cx + half * k + ko, cy - up * 1.33];
  const l1: Pt = [cx - half * k - ko, cy + down * 1.33];
  const l2: Pt = [cx + half * k + ko, cy + down * 1.33];
  const band = (a: Pt, c1: Pt, c2: Pt, b: Pt, dy: number) =>
    `M${pt(a)} C${pt(c1)} ${pt(c2)} ${pt(b)} L${pt(add(b, 0, dy))} C${pt(add(c2, 0, dy))} ${pt(add(c1, 0, dy))} ${pt(add(a, 0, dy))} Z`;
  const hw = 0.15 * d * (1 - 0.35 * dl.round) * (1 - 0.25 * dl.press);
  const hy = cy + down + m.hintDrop - 2 - 0.4 * m.hintDrop * dl.press;
  const sag = smile * 0.35 * (1 - 0.7 * dl.press);
  const mid: Pt = [cx, cy];
  return {
    open: gap >= 2.5,
    closed: `M${pt(L)} C${pt(add([(L[0] + mid[0]) / 2, (L[1] + mid[1]) / 2], 0, sag))} ${pt(add([(R[0] + mid[0]) / 2, (R[1] + mid[1]) / 2], 0, sag))} ${pt(R)}`,
    hole: `M${pt(L)} C${pt(u1)} ${pt(u2)} ${pt(R)} C${pt(l2)} ${pt(l1)} ${pt(L)} Z`,
    teethU: dl.teethU > 0.01 ? band(L, u1, u2, R, dl.teethU * Math.min(gap * 0.55, 0.09 * d)) : null,
    teethL: dl.teethL > 0.01 ? band(L, l1, l2, R, -dl.teethL * Math.min(gap * 0.5, 0.07 * d)) : null,
    tongue: dl.tongue > 0.01 ? {cx, cy: cy + down - gap * 0.08, rx: half * 0.6, ry: Math.max(1, gap * 0.38 * dl.tongue)} : null,
    tongueUp: dl.tongueUp > 0.01 ? {cx, cy: cy - up + gap * 0.42, rx: half * 0.32, ry: Math.max(1, gap * 0.32 * dl.tongueUp)} : null,
    hint: `M${pt([cx - hw, hy])} C${pt([cx - hw * 0.4, hy + 4 + 5 * dl.press])} ${pt([cx + hw * 0.4, hy + 4 + 5 * dl.press])} ${pt([cx + hw, hy])}`,
    pressWidth: 1 + 0.6 * dl.press,
  };
};

/** One eye's lid at closure k: skin from the eye's top edge down to the lid curve, and the lash line along it. */
const lidShape = (e: Eye, k: number) => {
  const top: Pt[] = [];
  const lid: Pt[] = [];
  for (let x = e.x0; x <= e.x1; x++) {
    const t = polyval(e.top, x);
    const b = polyval(e.bot, x) + 1.5; // a closed lid reaches just past the eye white, so no sliver shows
    top.push([x, t - 2]);
    lid.push([x, t + k * (b - t)]);
  }
  return {
    cover: `M${top.map(pt).join(' L')} L${[...lid].reverse().map(pt).join(' L')} Z`,
    lash: `M${lid.map(pt).join(' L')}`,
  };
};

/**
 * The puppet framed on its head and shoulders, filling a `size` square. Inside a Sequence, useCurrentFrame()
 * counts from the Sequence's start, but the cues and the narration count from the video's start: `from` is
 * the frame the enclosing Sequence starts at.
 */
export const Puppet: React.FC<{size: number; from?: number; smile?: number}> = ({size, from = 0, smile = 0}) => {
  const props = React.useContext(PropsContext);
  const frame = useCurrentFrame() + from;
  const config = useVideoConfig();
  const fps = config.fps;
  const durationInFrames = props?.durationInFrames ?? config.durationInFrames;
  usePreload(IMAGES, Boolean(props?.puppet));
  const lines = props?.speaking ?? [];
  const track = React.useMemo(() => ({
    dials: dialTrack(props?.cues ?? [], fps, durationInFrames, lines),
    blink: blinkTrack(durationInFrames, fps),
    gaze: gazeTrack(durationInFrames, fps),
    lift: phraseLift(durationInFrames, fps, lines),
  }), [props, fps, durationInFrames]);
  const voiceRaw = useVoiceLevel(frame, 6);
  if (!props?.puppet) return null;
  const r = props.puppet;
  const {canvas: {w: W, h: H}, d} = r;
  const s = d / 172.8; // motion was tuned on a portrait whose eyes sit 172.8 px apart

  const voice = speakingAt(frame, lines) ? voiceRaw : 0;
  const dl = track.dials[Math.min(frame, durationInFrames - 1)];
  const blink = (track.blink[frame] ?? 0) * (1 - smile);
  const t = frame / fps;
  const tilt = 1.1 * Math.sin((2 * Math.PI * t) / 5.3) + 0.45 * Math.sin((2 * Math.PI * t) / 2.7 + 1.3) + 1.4 * voice * Math.sin((2 * Math.PI * t) / 1.9);
  const nod = (1.6 * Math.sin((2 * Math.PI * t) / 3.9) + 5 * voice) * s;
  const sway = 2.0 * Math.sin((2 * Math.PI * t) / 6.1 + 0.4) * s;
  const browPx = Math.min(1, track.lift[frame] + 0.7 * smile + 1.2 * Math.max(0, voice - 0.55)) * 0.032 * d;
  const jawPx = dl.open * r.mouth.gapMax * 0.3;
  const gx = track.gaze.x[frame] * 0.045 * d;
  const gy = track.gaze.y[frame] * 0.045 * d;
  const mouth = mouthShape(r.mouth, d, dl);
  // A held grin: the corners go up and out, the lips part over the top teeth, and the cheeks crease.
  const grin = smile > 0.01 && dl.open < 0.05 ? (() => {
    const {x, y, half} = r.mouth, h = half * (1 + 0.24 * smile), cy = y - 22 * smile, up = y + 5 * smile, lo = y + 44 * smile;
    const top = `C${x - h * 0.5},${up} ${x + h * 0.5},${up} ${x + h},${cy}`;
    return {
      lips: `M${x - h},${cy} ${top} C${x + h * 0.62},${lo} ${x - h * 0.62},${lo} ${x - h},${cy} Z`,
      creases: [-1, 1].map((q) => `M${x + q * (h + 1)},${cy - 9 * smile} Q${x + q * (h + 9 * smile)},${cy} ${x + q * (h + 2)},${cy + 9 * smile}`),
    };
  })() : null;
  const lw = r.lineWidth;
  const full = {x: 0, y: 0, width: W, height: H};
  const id = `rig-${frame}`;

  return (
    <svg width={size} height={size} viewBox={`${r.frame.x} ${r.frame.y} ${r.frame.size} ${r.frame.size}`} style={{position: 'absolute', display: 'block'}}>
      <defs>
        {/* Displacement maps: green 128 is still; scale is twice the move at full weight. */}
        <filter id={`${id}-warp`} filterUnits="userSpaceOnUse" {...full} colorInterpolationFilters="sRGB">
          <feImage href={IMAGES[6]} {...full} preserveAspectRatio="none" result="browMap" />
          <feDisplacementMap in="SourceGraphic" in2="browMap" scale={2 * browPx} xChannelSelector="R" yChannelSelector="G" result="browed" />
          <feImage href={IMAGES[7]} {...full} preserveAspectRatio="none" result="jawMap" />
          <feDisplacementMap in="browed" in2="jawMap" scale={-2 * jawPx} xChannelSelector="R" yChannelSelector="G" />
        </filter>
        {[0, 1].map((i) => (
          <mask key={i} id={`${id}-inner-${i}`} maskUnits="userSpaceOnUse" {...full}>
            <image href={IMAGES[4 + i]} {...full} />
          </mask>
        ))}
        <clipPath id={`${id}-hole`}>
          <path d={mouth.hole} />
        </clipPath>
      </defs>
      <g transform={`translate(${sway} ${nod}) rotate(${-tilt} ${r.pivot.x} ${r.pivot.y})`}>
        <g filter={`url(#${id}-warp)`}>
          <image href={IMAGES[0]} {...full} />
          <image href={IMAGES[1]} {...full} />
          {[0, 1].map((i) => (
            <g key={i} mask={`url(#${id}-inner-${i})`}>
              <image href={IMAGES[2 + i]} {...full} x={gx} y={gy} />
            </g>
          ))}
        </g>
        <g fill="none" stroke={r.line} strokeLinecap="round" strokeLinejoin="round">
          {grin ? (
            <>
              <path d={grin.lips} fill={TEETH} strokeWidth={lw} />
              {grin.creases.map((c) => <path key={c} d={c} strokeWidth={lw * 0.8} />)}
            </>
          ) : mouth.open ? (
            <>
              <path d={mouth.hole} fill={INSIDE} stroke="none" />
              <g clipPath={`url(#${id}-hole)`} stroke="none">
                {mouth.tongue && <path d={`M${mouth.tongue.cx - mouth.tongue.rx},${mouth.tongue.cy} A${mouth.tongue.rx} ${mouth.tongue.ry} 0 0 1 ${mouth.tongue.cx + mouth.tongue.rx},${mouth.tongue.cy} Z`} fill={TONGUE} />}
                {mouth.tongueUp && <ellipse cx={mouth.tongueUp.cx} cy={mouth.tongueUp.cy} rx={mouth.tongueUp.rx} ry={mouth.tongueUp.ry} fill={TONGUE} />}
                {mouth.teethU && <path d={mouth.teethU} fill={TEETH} />}
                {mouth.teethL && <path d={mouth.teethL} fill={TEETH} />}
              </g>
              <path d={mouth.hole} strokeWidth={lw} />
            </>
          ) : (
            <path d={mouth.closed} strokeWidth={lw * mouth.pressWidth} />
          )}
          <path d={mouth.hint} strokeWidth={lw * 0.85} />
          {blink > 0.02 &&
            r.eyes.map((e, i) => {
              const lid = lidShape(e, blink);
              return (
                <g key={i}>
                  <path d={lid.cover} fill={r.skin} stroke={r.skin} strokeWidth={2} />
                  <path d={lid.lash} strokeWidth={Math.max(2, lw * (1.2 - 0.3 * blink))} />
                </g>
              );
            })}
        </g>
      </g>
    </svg>
  );
};
