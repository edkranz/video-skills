import React from 'react';
import {AbsoluteFill, Img, interpolate, OffthreadVideo, Sequence, spring, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {Puppet} from './puppet';
import {C, FONT, MONO} from './theme';
import {Props, Scene, Visual} from './types';

// The scene visuals. Inside a scene, useCurrentFrame() counts from the scene's start; scene.lines are
// absolute frames, so each visual subtracts scene.start.

// The browser window every shot and clip sits in: clear of the chapter label above, the captions below and the camera box.
const FRAME = {x: 100, y: 112, w: 1340, bar: 40};
const fade = (frame: number, len = 10) => interpolate(frame, [0, len], [0, 1], {extrapolateRight: 'clamp'});

const Window: React.FC<{children: React.ReactNode; title?: string; dark?: boolean}> = ({children, title, dark}) => (
  <div style={{position: 'absolute', left: FRAME.x, top: FRAME.y, width: FRAME.w, borderRadius: 14, overflow: 'hidden',
    background: dark ? C.terminal : C.white, boxShadow: '0 18px 50px rgba(0,0,0,0.18)'}}>
    <div style={{height: FRAME.bar, display: 'flex', alignItems: 'center', gap: 9, padding: '0 16px', background: dark ? '#2D2D2D' : '#E6E6E6'}}>
      {['#FF5F57', '#FEBC2E', '#28C840'].map((c) => <div key={c} style={{width: 14, height: 14, borderRadius: 7, background: c}} />)}
      {title && <div style={{marginLeft: 14, fontFamily: FONT, fontSize: 20, color: dark ? '#BBBBBB' : C.grey}}>{title}</div>}
    </div>
    <div style={{position: 'relative', width: FRAME.w, height: (FRAME.w * 9) / 16}}>{children}</div>
  </div>
);

export const TitleCard: React.FC<{props: Props; from: number}> = ({props, from}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const rise = spring({frame, fps, config: {damping: 200}});
  return (
    <AbsoluteFill style={{background: C.page}}>
      <div style={{position: 'absolute', left: 120, top: 300, width: 900, opacity: rise, transform: `translateY(${(1 - rise) * 30}px)`}}>
        <div style={{fontFamily: FONT, fontSize: 34, fontWeight: 700, color: C.accent, letterSpacing: 2, textTransform: 'uppercase'}}>{props.project}</div>
        <div style={{fontFamily: FONT, fontSize: props.title.length > 28 ? 68 : 80, fontWeight: 800, color: C.ink, lineHeight: 1.08, marginTop: 18,
          textWrap: 'balance'}}>{props.title}</div>
        <div style={{width: 120, height: 8, background: C.accent, marginTop: 40, borderRadius: 4}} />
        {props.person.name && (
          <div style={{fontFamily: FONT, fontSize: 34, color: C.ink, marginTop: 36}}>
            <b>{props.person.name}</b>
            {props.person.title && <span style={{color: C.grey}}> · {props.person.title}</span>}
          </div>
        )}
      </div>
      <div style={{position: 'absolute', right: 140, top: 210, width: 640, height: 640, borderRadius: 320, overflow: 'hidden',
        background: C.camera, border: `10px solid ${C.white}`, boxShadow: '0 24px 60px rgba(0,0,0,0.2)'}}>
        <Puppet size={640} from={from} />
      </div>
    </AbsoluteFill>
  );
};

export const BlackCard: React.FC<{text: string}> = ({text}) => {
  const frame = useCurrentFrame();
  return (
    <AbsoluteFill style={{background: '#000', justifyContent: 'center', alignItems: 'center'}}>
      <div style={{fontFamily: FONT, fontSize: 120, fontWeight: 800, color: C.white, opacity: fade(frame, 8)}}>{text}</div>
    </AbsoluteFill>
  );
};

export const Shot: React.FC<{visual: Extract<Visual, {type: 'shot'}>; scene: Scene}> = ({visual, scene}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const [sw] = visual.size ?? [1600, 900];
  const k = FRAME.w / sw;
  const zoom = interpolate(frame, [0, scene.end - scene.start], [1, 1.035]);
  return (
    <Window>
      <div style={{position: 'absolute', inset: 0, transform: `scale(${zoom})`, transformOrigin: '50% 40%'}}>
        <Img src={staticFile(visual.src)} style={{position: 'absolute', width: '100%', height: '100%', objectFit: 'cover'}} />
        {(visual.blur ?? []).map(([x, y, w, h], i) => (
          <div key={i} style={{position: 'absolute', left: x * k, top: y * k, width: w * k, height: h * k, backdropFilter: 'blur(14px)', background: 'rgba(255,255,255,0.2)'}} />
        ))}
        {(visual.clicks ?? []).map(({line, box: [x, y, w, h]}, i) => {
          const at = (scene.lines[line]?.start ?? scene.start) - scene.start;
          if (frame < at) return null;
          const pop = spring({frame: frame - at, fps, config: {damping: 14}});
          const ring = interpolate(frame - at, [0, 18], [0, 1], {extrapolateRight: 'clamp'});
          return (
            <React.Fragment key={i}>
              <div style={{position: 'absolute', left: x * k - 6, top: y * k - 6, width: w * k + 12, height: h * k + 12, borderRadius: 10,
                border: `5px solid ${C.accent}`, opacity: pop, transform: `scale(${0.9 + 0.1 * pop})`}} />
              <div style={{position: 'absolute', left: (x + w / 2) * k - 30, top: (y + h / 2) * k - 30, width: 60, height: 60, borderRadius: 30,
                border: `4px solid ${C.accent}`, opacity: 1 - ring, transform: `scale(${0.4 + 1.2 * ring})`}} />
            </React.Fragment>
          );
        })}
      </div>
    </Window>
  );
};

/** A recorded clip, starting when the scene's Before/After card ends (`from`). */
export const Clip: React.FC<{visual: Extract<Visual, {type: 'clip'}>; from: number}> = ({visual, from}) => (
  <Window>
    <Sequence from={from} layout="none">
      <OffthreadVideo src={staticFile(visual.src)} startFrom={visual.startFrom ?? 0} muted
        style={{position: 'absolute', inset: 0, width: '100%', height: '100%', objectFit: 'cover'}} />
    </Sequence>
  </Window>
);

export const Terminal: React.FC<{visual: Extract<Visual, {type: 'terminal'}>; scene: Scene}> = ({visual, scene}) => {
  const frame = useCurrentFrame();
  const first = (scene.lines[0]?.start ?? scene.start) - scene.start;
  const last = (scene.lines[scene.lines.length - 1]?.end ?? scene.end) - scene.start;
  const shown = Math.floor(interpolate(frame, [first, Math.max(first + 1, last * 0.85)], [1, visual.lines.length], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'}));
  return (
    <Window dark title={visual.title ?? 'Terminal'}>
      <div style={{position: 'absolute', inset: 0, padding: '34px 40px', fontFamily: MONO, fontSize: 30, lineHeight: 1.55, color: '#E6E6E6', whiteSpace: 'pre-wrap'}}>
        {visual.lines.slice(0, shown).map((l, i) => (
          <div key={i} style={{color: l.startsWith('$') ? '#7EE787' : '#E6E6E6'}}>{l}</div>
        ))}
      </div>
    </Window>
  );
};

export const Summary: React.FC<{visual: Extract<Visual, {type: 'summary'}>; scene: Scene}> = ({visual, scene}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const span = Math.max(1, (scene.end - scene.start) * 0.5);
  return (
    <AbsoluteFill style={{background: C.page}}>
      <div style={{position: 'absolute', left: 140, top: 190, width: 1300}}>
        <div style={{fontFamily: FONT, fontSize: 72, fontWeight: 800, color: C.ink}}>Summary</div>
        {visual.points.map((p, i) => {
          const s = spring({frame: frame - (i * span) / visual.points.length, fps, config: {damping: 200}});
          return (
            <div key={i} style={{display: 'flex', gap: 26, alignItems: 'flex-start', marginTop: 40, opacity: s, transform: `translateX(${(1 - s) * 40}px)`}}>
              <div style={{flex: 'none', width: 46, height: 46, borderRadius: 23, background: C.accent, color: C.white, fontFamily: FONT, fontSize: 30,
                fontWeight: 800, display: 'flex', alignItems: 'center', justifyContent: 'center', marginTop: 4}}>✓</div>
              <div style={{fontFamily: FONT, fontSize: 46, color: C.ink, lineHeight: 1.25}}>{p}</div>
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};
