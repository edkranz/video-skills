import React from 'react';
import {continueRender, delayRender, Easing, interpolate, spring, staticFile, useCurrentFrame} from 'remotion';
import data from './data.json';
export const RED = '#CC4141', TEAL = '#01B8AA', BG = '#171717', CARD = '#262626', LINE = '#3a3a3a', TXT = '#f4f4f4', MUTE = '#a6a6a6', GREEN = '#35c27a';
export const FONT = 'InterV, Helvetica, Arial, sans-serif', MONO = 'Menlo, monospace';
const h = delayRender('font');
new FontFace('InterV', `url(${staticFile('inter.woff2')})`, {weight: '100 900'}).load().then((f) => { (document.fonts as any).add(f); continueRender(h); });
export const useT = () => useCurrentFrame() / 30;
export const sc = (id: string) => data.scenes.find((s) => s.id === id)!;
export const S = (id: string) => sc(id).start;
/** When a word is said, in video seconds. */
export const said = (id: string, w: string, n = 0) => {
  const m = sc(id).words.filter((x) => (x[0] as string).toLowerCase().replace(/[^a-z.']/g, '').startsWith(w));
  if (!m[n]) throw new Error(`no word ${w} in ${id}`);
  return m[n][1] as number;
};
export const sp = (t: number, t0: number, damping = 17, stiffness = 130, mass = 0.8) => (t < t0 ? 0 : spring({frame: (t - t0) * 30, fps: 30, config: {damping, stiffness, mass}}));
export const ez = (t: number, a: number, b: number, from = 0, to = 1) => interpolate(t, [a, b], [from, to], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.inOut(Easing.cubic)});
/** 1 between a and b, easing in and out. */
export const during = (t: number, a: number, b: number, f = 0.3) => Math.min(ez(t, a, a + f), 1 - ez(t, b - f, b));
export const Abs: React.FC<{x?: number; y?: number; w?: number | string; h?: number | string; style?: React.CSSProperties; children?: React.ReactNode}> = ({x = 0, y = 0, w, h: hh, style, children}) => (
  <div style={{position: 'absolute', left: x, top: y, width: w, height: hh, ...style}}>{children}</div>
);
/** Rises into place and fades in at t0; leaves at t1. */
export const Rise: React.FC<{t0: number; t1?: number; dy?: number; style?: React.CSSProperties; children?: React.ReactNode}> = ({t0, t1 = 1e9, dy = 34, style, children}) => {
  const t = useT();
  if (t < t0 || t > t1) return <div style={{...style, opacity: 0}}>{children}</div>;
  const k = sp(t, t0), o = ez(t, t0, t0 + 0.25) * (1 - ez(t, t1 - 0.28, t1));
  return <div style={{...style, opacity: o, transform: `translateY(${(1 - k) * dy - ez(t, t1 - 0.28, t1) * 18}px)`}}>{children}</div>;
};
const P: Record<string, string> = {
  bolt: 'M13 2.500L5 13.500h6l-1 8 8-11h-6z',
  check: 'M5 12.5l4.5 4.5L19 7.5', key: 'M15.5 8.5m-4.5 0a4.5 4.5 0 1 0 9 0a4.5 4.5 0 1 0-9 0M12.3 11.7L4 20M7 17l2.5 2.5M4 20l2 2', cal: 'M5 5h14a1.5 1.5 0 0 1 1.5 1.5V19a1.5 1.5 0 0 1-1.5 1.5H5A1.5 1.5 0 0 1 3.5 19V6.500A1.5 1.5 0 0 1 5 5zM3.500 10h17M8 3v4M16 3v4',
  db: 'M12 8c4.400 0 8-1.300 8-3s-3.600-3-8-3-8 1.300-8 3 3.600 3 8 3zM4 5v14c0 1.700 3.600 3 8 3s8-1.300 8-3V5M4 12c0 1.700 3.600 3 8 3s8-1.300 8-3', user: 'M12 11.500a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM4 21c.6-4 3.800-6.500 8-6.500s7.400 2.500 8 6.500', x: 'M6 6l12 12M18 6L6 18', chat: 'M4 5h16v11H11l-5 4v-4H4z', up: 'M12 19V5M6 11l6-6 6 6', mail: 'M3.500 5.500h17v13h-17zM3.500 6l8.500 7 8.500-7', pin: 'M12 21c4.500-4.500 7-8 7-11a7 7 0 1 0-14 0c0 3 2.500 6.500 7 11zM12 12.500a2.500 2.500 0 1 0 0-5 2.500 2.500 0 0 0 0 5z',
};
export const Icon: React.FC<{n: string; s?: number; c?: string; w?: number; draw?: number}> = ({n, s = 28, c = TXT, w = 2, draw = 1}) => (
  <svg width={s} height={s} viewBox="0 0 24 24" fill="none" stroke={c} strokeWidth={w} strokeLinecap="round" strokeLinejoin="round" style={{flex: 'none', display: 'block'}}>
    <path d={P[n]} pathLength={1} strokeDasharray={draw < 1 ? `${draw} 2` : undefined} />
  </svg>
);
export const Tick: React.FC<{t0: number; s?: number; c?: string}> = ({t0, s = 40, c = GREEN}) => {
  const t = useT(); const k = sp(t, t0, 12, 200, 0.6);
  return <div style={{width: s, height: s, borderRadius: s, background: c, display: 'grid', placeItems: 'center', transform: `scale(${k})`, flex: 'none'}}><Icon n="check" s={s * 0.66} w={3} c="#fff" draw={Math.max(0.001, ez(t, t0 + 0.1, t0 + 0.35))} /></div>;
};
