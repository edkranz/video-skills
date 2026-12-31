// The props studio.py layout writes to <video>/props.json. Frames are at props.fps; cue times are in seconds.

import type {Cue, Span} from './face-track';

export type Box = [number, number, number, number]; // x, y, width, height in screenshot pixels

export type Visual =
  | {type: 'title'}
  | {type: 'shot'; src: string; size?: [number, number]; clicks?: {line: number; box: Box}[]; blur?: Box[]}
  | {type: 'clip'; src: string; size?: [number, number]; startFrom?: number}
  | {type: 'terminal'; lines: string[]; title?: string}
  | {type: 'summary'; points: string[]};

export type Scene = {
  id: string;
  label: string;
  card?: string | null;
  start: number;
  end: number;
  visual: Visual;
  lines: Span[];
};

export type Rig = {
  canvas: {w: number; h: number};
  frame: {x: number; y: number; size: number};
  pivot: {x: number; y: number};
  d: number;
  mouth: {x: number; y: number; half: number; smile: number; hintDrop: number; gapMax: number};
  lineWidth: number;
  line: string;
  skin: string;
  eyes: {x0: number; x1: number; top: number[]; bot: number[]}[];
};

export type Props = {
  fps: number;
  durationInFrames: number;
  mode: 'draft' | 'final';
  title: string;
  project: string;
  person: {name: string; title: string; aiName: string};
  scenes: Scene[];
  captions: {start: number; end: number; text: string}[];
  speaking: Span[];
  cues: Cue[];
  puppet: Rig | null;
};

export const SAMPLE: Props = {
  fps: 30,
  durationInFrames: 90,
  mode: 'draft',
  title: 'Run studio.py layout to fill this in',
  project: 'done-video',
  person: {name: '', title: '', aiName: ''},
  scenes: [{id: 'intro', label: 'Intro', start: 0, end: 90, visual: {type: 'title'}, lines: []}],
  captions: [],
  speaking: [],
  cues: [],
  puppet: null,
};
