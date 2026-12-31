import React from 'react';
import {AbsoluteFill, Audio, interpolate, Sequence, staticFile, useCurrentFrame} from 'remotion';
import {Puppet, PropsContext} from './puppet';
import {BlackCard, Clip, Shot, Summary, Terminal, TitleCard} from './visuals';
import {C, FONT} from './theme';
import {Props, Scene} from './types';

// A done video in the usual order (intro, overview, pain, demo, outro): one visual per scene, the speaker's
// cartoon in the camera box, the chapter name top left, and subtitles. Every value comes from props.json.

// Each scene dissolves over the one before it, so no cut is abrupt.
const DISSOLVE = 8;

const CameraBox: React.FC<{from: number; smile?: number}> = ({from, smile}) => (
  <div style={{position: 'absolute', right: 56, bottom: 56, width: 300, height: 300, borderRadius: 150, overflow: 'hidden',
    background: C.camera, border: `6px solid ${C.white}`, boxShadow: '0 12px 40px rgba(0,0,0,0.25)'}}>
    <Puppet size={300} from={from} smile={smile} />
  </div>
);

const Chapter: React.FC<{label: string}> = ({label}) => (
  <div style={{position: 'absolute', left: 56, top: 40, padding: '10px 22px', borderRadius: 8, background: C.accent, color: C.white,
    fontFamily: FONT, fontSize: 30, fontWeight: 700, letterSpacing: 0.5}}>
    {label}
  </div>
);

const Captions: React.FC<{props: Props}> = ({props}) => {
  const frame = useCurrentFrame();
  const c = props.captions.find((x) => frame >= x.start && frame < x.end);
  if (!c) return null;
  return (
    <div style={{position: 'absolute', left: 0, right: 0, bottom: 64, display: 'flex', justifyContent: 'center'}}>
      <div style={{maxWidth: 1240, padding: '12px 28px', borderRadius: 10, background: 'rgba(20,20,20,0.82)', color: C.white,
        fontFamily: FONT, fontSize: 44, fontWeight: 600, lineHeight: 1.25, textAlign: 'center'}}>
        {c.text}
      </div>
    </div>
  );
};

const SceneView: React.FC<{scene: Scene; props: Props}> = ({scene, props}) => {
  const v = scene.visual;
  const frame = useCurrentFrame();
  const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
  const shown = scene.start === 0 ? 1 : interpolate(frame, [0, DISSOLVE], [0, 1], clamp);
  // The cartoon smiles once the last word is out.
  const done = (scene.lines[scene.lines.length - 1]?.end ?? scene.end) - scene.start;
  const smile = scene === props.scenes[props.scenes.length - 1] ? interpolate(frame, [done, done + 8], [0, 1], clamp) : 0;
  // A Before/After card fills the screen until the scene's first line starts.
  const cardEnd = scene.card && scene.lines.length ? scene.lines[0].start - scene.start : 0;
  const body = v.type === 'title' ? <TitleCard props={props} from={scene.start} /> :
    v.type === 'shot' ? <Shot visual={v} scene={scene} /> :
    v.type === 'clip' ? <Clip visual={v} from={cardEnd} /> :
    v.type === 'terminal' ? <Terminal visual={v} scene={scene} /> :
    <Summary visual={v} scene={scene} />;
  return (
    <AbsoluteFill style={{opacity: shown}}>
      {body}
      {v.type !== 'title' && <Chapter label={scene.label} />}
      {v.type !== 'title' && <CameraBox from={scene.start} smile={smile} />}
      {cardEnd > 0 && (
        <Sequence durationInFrames={cardEnd} layout="none">
          <BlackCard text={scene.card as string} />
        </Sequence>
      )}
    </AbsoluteFill>
  );
};

export const Video: React.FC<Props> = (props) => (
  <PropsContext.Provider value={props}>
    <AbsoluteFill style={{background: C.page}}>
      <Audio src={staticFile('narration.wav')} />
      {props.scenes.map((s, i) => (
        <Sequence key={s.id} from={s.start} durationInFrames={Math.max(1, s.end - s.start) + (i < props.scenes.length - 1 ? DISSOLVE : 0)}>
          <SceneView scene={s} props={props} />
        </Sequence>
      ))}
      <Captions props={props} />
      {props.mode === 'draft' && (
        <div style={{position: 'absolute', right: 40, top: 40, padding: '6px 14px', borderRadius: 6, background: C.ink, color: C.white,
          fontFamily: FONT, fontSize: 22, fontWeight: 700, opacity: 0.75}}>DRAFT VOICE</div>
      )}
    </AbsoluteFill>
  </PropsContext.Provider>
);
