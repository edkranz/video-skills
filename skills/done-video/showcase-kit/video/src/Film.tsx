import React from 'react';
import {AbsoluteFill, Img, staticFile, useCurrentFrame} from 'remotion';
import data from './data.json';
import tracks from './tracks.json';
import answers from './answers.json';
import {PropsContext, Puppet, useVoiceLevel} from './puppet';
import {Abs, BG, CARD, during, ez, FONT, GREEN, Icon, LINE, MUTE, RED, Rise, S, said, sc, sp, Tick, TXT, useT} from './kit';

const WX = 540, WY = 56, WW = 1320, BAR = 40, WH = 825, K = WW / 1040, CX = WX + WW / 2;
const rnd = (i: number) => { const x = Math.sin(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
/** 1 on each beat, falling away. 120 BPM, so a beat is exactly 15 frames. */
const beat = (t: number) => Math.exp(-((t + 0.02) % 0.5) / 0.13);

export const Brand: React.FC<{size: number}> = ({size}) => <span style={{fontSize: size, fontWeight: 760, letterSpacing: '-0.045em', lineHeight: 1, whiteSpace: 'nowrap'}}>Acme.<span style={{color: '#e25252'}}>Walrus</span></span>;

/** The app's own walrus mark, with a jaw that opens, eyes that look, and reading glasses. */
export const Walrus: React.FC<{size: number; open?: number; look?: [number, number]; blink?: number; glasses?: number}> = ({size, open = 0, look = [0.3, 0.2], blink = 0, glasses = 0}) => {
  const up = -open * 2.4, my = 45 + open * 5.5, mr = 0.5 + open * 9.5;
  const head = 'M32 4C17.4 4 7.5 14.6 7.5 28.4c0 8.6 4 15.2 10.4 18.4 4.2 2.1 9 2.8 14.1 2.8s9.9-.7 14.1-2.8C52.5 43.6 56.5 37 56.5 28.4 56.5 14.6 46.6 4 32 4Z';
  const t1 = 'M22.6 38c-.6 9 .6 16.4 4.6 22.6 2.6-6 3.6-13.4 3.4-22.6Z', t2 = 'M41.4 38c.6 9-.6 16.4-4.6 22.6-2.6-6-3.6-13.4-3.4-22.6Z';
  return (<svg width={size} height={size * 1.12} viewBox="-2 -2 68 76.2" style={{display: 'block', overflow: 'visible', filter: 'drop-shadow(0 1.2px 2.4px rgba(0,0,0,.45))'}}>
    <g fill="#fff" stroke="#fff" strokeWidth={5.4} strokeLinejoin="round"><path d={head} /><g transform={`translate(0,${up})`}><path d={t1} /><path d={t2} /></g><ellipse cx={32} cy={my} rx={11.5} ry={mr + 2} /></g>
    <path d={head} fill="#3d3d3d" />
    <ellipse cx={32} cy={my} rx={11.5} ry={mr + 2} fill="#3d3d3d" /><ellipse cx={32} cy={my} rx={9} ry={Math.max(0, mr - 0.4)} fill="#6d1f22" /><ellipse cx={32} cy={my + mr * 0.55} rx={6} ry={Math.max(0, mr * 0.36)} fill="#e07b7b" />
    <g transform={`translate(0,${up})`}><path d={t1} fill="#F4EEDF" stroke="#333" strokeWidth={1.6} strokeLinejoin="round" /><path d={t2} fill="#F4EEDF" stroke="#333" strokeWidth={1.6} strokeLinejoin="round" /></g>
    {[22, 42].map((x) => <g key={x} transform={`translate(${x},22.5) scale(1,${1 - 0.92 * blink})`}><circle r={4} fill="#fff" /><circle cx={look[0] * 1.9} cy={look[1] * 1.9} r={2} fill="#262626" /><circle cx={look[0] * 1.9 + 0.7} cy={look[1] * 1.9 - 0.7} r={0.6} fill="#fff" /></g>)}
    <g transform={`translate(0,${up})`}><circle cx={24.4} cy={36.2} r={9.6} fill="#8a8a8a" /><circle cx={39.6} cy={36.2} r={9.6} fill="#8a8a8a" />
      <g fill="#5a5a5a">{[[19.6, 34.6], [23.4, 38.6], [19, 39.8], [24, 33.2], [44.4, 34.6], [40.6, 38.6], [45, 39.8], [40, 33.2]].map(([x, y]) => <circle key={x + y * 100} cx={x} cy={y} r={1.05} />)}</g>
      <path d="M27.4 28.4c0-2.1 2.1-3.4 4.6-3.4s4.6 1.3 4.6 3.4c0 2.3-2.5 4-4.6 4s-4.6-1.7-4.6-4Z" fill="#CD4242" /></g>
    {glasses > 0 && <g transform={`translate(0,${-16 * (1 - glasses)})`} opacity={Math.min(1, glasses * 2)} fill="rgba(255,255,255,.12)" stroke="#e25252" strokeWidth={1.7}><circle cx={22} cy={22.8} r={7} /><circle cx={42} cy={22.8} r={7} /><path d="M29 21.8q3-2 6 0M15 21.5l-6-2M49 21.500l6-2" fill="none" /></g>}
  </svg>);
};

const Backdrop: React.FC = () => {
  const t = useT(), b = beat(t), pain = during(t, S('pain') + 0.4, S('walrus') + 1, 0.8);
  return (<AbsoluteFill style={{background: BG}}>
    <div style={{position: 'absolute', inset: 0, opacity: 0.92 + 0.08 * b, background: `radial-gradient(950px 720px at ${16 + 5 * Math.sin(t / 5)}% ${90 + 4 * Math.cos(t / 6)}%, rgba(204,65,65,${0.27 + 0.05 * b + 0.12 * pain}), transparent 70%), radial-gradient(1000px 700px at 94% 2%, rgba(150,160,175,.13), transparent 70%)`}} />
    <svg width={1920} height={1080} style={{position: 'absolute'}}>{Array.from({length: 46}, (_, i) => { const r = 8 + rnd(i) ** 2 * 62, v = 26 + rnd(i + 60) * 46, y = 1160 - ((t * v + rnd(i + 20) * 1300) % 1300), x = rnd(i + 40) * 1920 + Math.sin(t * (0.5 + rnd(i + 80)) + i) * 26, red = rnd(i + 5) > 0.72; return (<g key={i} opacity={red ? 0.2 : 0.11}><circle cx={x} cy={y} r={r * (1 + 0.05 * b)} fill={red ? RED : '#fff'} fillOpacity={0.12} stroke={red ? '#e25252' : '#fff'} strokeWidth={2} /><path d={`M ${x - r * 0.55} ${y - r * 0.25} A ${r * 0.62} ${r * 0.62} 0 0 1 ${x - r * 0.1} ${y - r * 0.6}`} fill="none" stroke="#fff" strokeWidth={3} strokeLinecap="round" /></g>); })}</svg>
  </AbsoluteFill>);
};

/** Bubbles swell until they fill the frame at `at`, then pop open on the next scene. */
const Wipe: React.FC<{at: number}> = ({at}) => {
  const t = useT(); if (t < at - 0.55 || t > at + 0.65) return null; const out = [];
  for (let y = 0; y < 8; y++) for (let x = 0; x < 14; x++) {
    const i = y * 14 + x, d = ((7 - y) / 7) * 0.2 + rnd(i) * 0.05, a = at - 0.5 + d, b = at + 0.04 + d, k = Math.min(ez(t, a, a + 0.24), 1 - ez(t, b, b + 0.28)), r = rnd(i + 3);
    if (k > 0) out.push(<circle key={i} cx={x * 150 + (y % 2 ? 0 : -75)} cy={y * 150} r={112 * k} fill={r > 0.72 ? RED : r > 0.6 ? '#a93434' : r > 0.3 ? '#2a2a2a' : '#222'} />);
  }
  return <svg width={1920} height={1080} style={{position: 'absolute', left: 0, top: 0}}>{out}</svg>;
};

const Avatar: React.FC = () => {
  const t = useT(), frame = useCurrentFrame(), v = useVoiceLevel(frame, 5), end = said('end', "that's") - 0.35;
  const a = ez(t, S('ctf') - 0.35, S('ctf') + 0.45), b = ez(t, end, end + 0.8), m = a * (1 - b), inn = sp(t, 0.12, 14, 110), slide = ez(t, said('hi', 'let') - 0.25, said('hi', 'let') + 0.5);
  const big = b > 0 ? {x: 1450, y: 520, s: 620} : {x: 960 + 480 * slide, y: 530, s: 670}, small = {x: 262, y: 850, s: 320};
  const x = big.x + (small.x - big.x) * m, y = big.y + (small.y - big.y) * m, s = (big.s + (small.s - big.s) * m) * (0.6 + 0.4 * inn);
  const voice = data.speaking.some((q) => frame >= q.start - 2 && frame < q.end) ? v : 0;
  return (<div style={{position: 'absolute', left: x - s / 2, top: y - s / 2, width: s, height: s, opacity: Math.min(1, inn * 1.6)}}>
    {[1, 2].map((i) => <div key={i} style={{position: 'absolute', inset: -s * (0.018 + voice * 0.05 * i), borderRadius: '50%', border: `${Math.max(2, s * 0.008)}px solid ${RED}`, opacity: 0.55 / i}} />)}
    <div style={{position: 'absolute', inset: 0, borderRadius: '50%', background: 'radial-gradient(circle at 50% 28%, #dd5a5a, #962929 78%)', boxShadow: '0 30px 80px rgba(0,0,0,.5)'}} />
    <div style={{position: 'absolute', inset: 0, clipPath: `path('M ${-s * 0.2} ${-s * 0.3} H ${s * 1.2} V ${s / 2} H ${s} A ${s / 2} ${s / 2} 0 0 1 0 ${s / 2} H ${-s * 0.2} Z')`}}>
      <div style={{position: 'absolute', left: 0, top: -s * 0.07}}><Puppet size={s * 1.2} smile={ez(t, sc('end').start + 7.8, sc('end').start + 8.1)} /></div>
    </div>
  </div>);
};

const Captions: React.FC = () => {
  const t = useT(), c = data.captions.find((q) => t >= q.start && t < q.end); if (!c || c.end < said('hi', 'let')) return null; // the greeting is only spoken
  if (['ctf', 'pain', 'end'].some((x) => c.start < S(x) - 0.05 && t > S(x) - 0.28)) return null; // gone before the bubbles cover it
  const mid = t > S('ctf') - 0.2 && t < said('end', "that's") - 0.3 ? CX : 960, k = ez(t, c.start, c.start + 0.12);
  return (<div style={{position: 'absolute', left: mid - 800, width: 1600, top: 968, textAlign: 'center', fontSize: 42, fontWeight: 640, letterSpacing: '-0.012em', opacity: k, transform: `translateY(${(1 - k) * 8}px)`, textShadow: '0 2px 18px rgba(0,0,0,.9)'}}>
    {c.words.map((w, i) => <span key={i} style={{color: t >= w.s - 0.05 ? '#fff' : 'rgba(255,255,255,.42)'}}>{w.w}{i < c.words.length - 1 ? ' ' : ''}</span>)}
  </div>);
};

const Side: React.FC<{t0: number; t1: number; title: string; sub?: string; children?: React.ReactNode}> = ({t0, t1, title, sub, children}) => {
  const t = useT(); if (t < t0 - 0.1 || t > t1 + 0.1) return null;
  return (<Abs x={56} y={104} w={452}>
    <Rise t0={t0} t1={t1}><div style={{fontSize: 62, fontWeight: 740, lineHeight: 1.04, letterSpacing: '-0.035em'}}>{title}</div></Rise>
    {sub && <Rise t0={t0 + 0.12} t1={t1}><div style={{fontSize: 27, lineHeight: 1.4, color: MUTE, marginTop: 20}}>{sub}</div></Rise>}
    <div style={{marginTop: 34, display: 'flex', flexDirection: 'column', alignItems: 'flex-start', gap: 14}}>{children}</div>
  </Abs>);
};
const Chip: React.FC<{t0: number; t1: number; icon: string; children: React.ReactNode}> = ({t0, t1, icon, children}) => {
  const t = useT(), k = sp(t, t0, 13, 190, 0.6);
  return <div style={{display: 'flex', alignItems: 'center', gap: 14, background: CARD, border: `1.5px solid ${LINE}`, borderRadius: 14, padding: '12px 20px', fontSize: 27, fontWeight: 600, opacity: ez(t, t0, t0 + 0.12) * (1 - ez(t, t1 - 0.25, t1)), transform: `scale(${0.8 + 0.2 * k})`, transformOrigin: 'left center'}}><Icon n={icon} s={27} c="#f07070" w={2.3} />{children}</div>;
};

const Hi: React.FC = () => {
  const t = useT(); if (t > S('ctf')) return null; const w = said('hi', 'walrus'), k = sp(t, w, 11, 150, 0.7);
  return (<>
    <Abs x={150} y={575} w={1000}>
      <Rise t0={said('hi', 'show')}><div style={{fontSize: 74, fontWeight: 600, color: MUTE, letterSpacing: '-0.03em'}}>The new</div></Rise>
      <Rise t0={said('hi', 'acme') - 0.05} dy={60}><div style={{marginTop: 14}}><Brand size={136} /></div></Rise>
    </Abs>
    {t >= w && <Abs x={150} y={196} style={{transform: `translateY(${(1 - k) * 160}px) scale(${0.4 + 0.6 * k}) rotate(${(1 - k) * -14 + 4 * Math.sin(t * Math.PI * 2)}deg)`, opacity: Math.min(1, k * 2), transformOrigin: '50% 90%'}}><Walrus size={320} open={0.7 * during(t, w + 0.15, w + 0.5, 0.12)} look={[0.7, 0.2]} /></Abs>}
  </>);
};

const TOPICS = [['18/12', 'Should AI review our code first?'], ['11/12', 'Meetings that could be an email'], ['04/12', 'Passkeys over passwords'], ['27/11', 'Dark mode or light mode?']];
const Ctf: React.FC = () => {
  const t = useT(), s = S('ctf'), e = S('pain'); if (t < s || t > e) return null;
  const pick = s + 6, T = [said('ctf', 'read'), said('ctf', 'watch'), said('ctf', 'try'), said('ctf', 'tell')], up = ez(t, pick + 0.55, pick + 1.15), out = 1 - ez(t, e - 0.3, e);
  const A = ['Read a rule', 'Watch a video', 'Try a quick task', 'Tell us what you think'], take = 'AI finds the typos, so I can look at the design.';
  const typedTo = Math.max(0, Math.floor((t - T[3] - 0.4) * 34)); // the untyped part is laid out see-through, so the box always fits the whole answer
  const line = (w: number, hot = false, i = 0) => <div key={i} style={{position: 'relative', height: 17, width: w, borderRadius: 9, background: '#4a4a4a', overflow: 'hidden'}}>{hot && <div style={{position: 'absolute', inset: 0, background: RED, width: `${100 * ez(t, T[0] + 0.3 + i * 0.12, T[0] + 0.65 + i * 0.12)}%`}} />}</div>;
  const art = [
    <div style={{width: 430, height: 206, background: '#1b1b1b', border: '2px solid #474747', borderRadius: 16, padding: '26px 30px', boxSizing: 'border-box', display: 'flex', flexDirection: 'column', gap: 19}}>{line(230, true)}{line(360, false, 1)}{line(330, true, 2)}{line(370, false, 3)}{line(190, false, 4)}</div>,
    <div style={{width: 380, height: 206, background: 'linear-gradient(135deg,#7c2626,#2b1a1a)', borderRadius: 16, position: 'relative', display: 'grid', placeItems: 'center'}}><div style={{width: 92, height: 92, borderRadius: 92, background: '#fff', display: 'grid', placeItems: 'center', transform: `scale(${1 + 0.1 * beat(t)})`}}><svg width={44} height={44} viewBox="0 0 24 24"><path d="M7 4.500v15l12.500-7.500z" fill={RED} /></svg></div><div style={{position: 'absolute', left: 20, right: 20, bottom: 17, height: 9, borderRadius: 5, background: 'rgba(255,255,255,.28)'}}><div style={{width: `${100 * ez(t, T[1], T[1] + 3.2)}%`, height: 9, borderRadius: 5, background: '#fff'}} /></div></div>,
    <div style={{display: 'flex', flexDirection: 'column', gap: 24}}>{[300, 240, 330].map((w, i) => <div key={i} style={{display: 'flex', alignItems: 'center', gap: 22}}><div style={{width: 48, height: 48, borderRadius: 14, border: '3px solid #666', boxSizing: 'border-box', position: 'relative'}}><div style={{position: 'absolute', left: -3, top: -3}}><Tick t0={T[2] + 0.25 + i * 0.25} s={48} /></div></div><div style={{height: 17, width: w, borderRadius: 9, background: '#4a4a4a'}} /></div>)}</div>,
    <div style={{width: 500}}><div style={{display: 'flex', gap: 14, justifyContent: 'center'}}>{[0, 1, 2, 3, 4].map((i) => { const k = sp(t, T[3] + 0.1 + i * 0.1, 10, 220, 0.5), on = i < 4; return <svg key={i} width={58} height={58} viewBox="0 0 24 24" style={{transform: `scale(${0.7 + 0.3 * k})`}}><path d="M12 2.600l2.900 6.100 6.600.9-4.800 4.600 1.200 6.600L12 17.600l-5.900 3.200 1.200-6.600L2.500 9.600l6.600-.9z" fill={on && k > 0.1 ? '#f2b84b' : 'none'} stroke={on && k > 0.1 ? '#f2b84b' : '#666'} strokeWidth={1.6} strokeLinejoin="round" /></svg>; })}</div><div style={{marginTop: 22, minHeight: 104, borderRadius: 14, background: '#1b1b1b', border: '2px solid #474747', padding: '16px 20px', boxSizing: 'border-box', fontSize: 25, lineHeight: 1.35, color: '#e4e4e4'}}>{take.slice(0, typedTo)}<span style={{position: 'absolute', opacity: Math.floor(t * 4) % 2}}>▏</span><span style={{opacity: 0}}>{take.slice(typedTo)}</span></div></div>,
  ];
  return (<div style={{opacity: out}}>
    <Side t0={said('ctf', 'chewing') - 0.02} t1={e - 0.15} title="Chewing the Fat" sub="CTF for short. A quick survey, every week."><Chip t0={said('ctf', 'one')} t1={e - 0.2} icon="chat">One topic</Chip></Side>
    {TOPICS.map(([d, x], i) => { const t0 = s + [0.5, 1, 1.5, 2][i], k = sp(t, t0, 14, 150), mine = i === 0, away = mine ? 0 : ez(t, pick - 0.05, pick + 0.3), hot = mine ? ez(t, pick, pick + 0.2) : 0, y0 = 150 + i * 190; if (t < t0) return null;
      return (<div key={d} style={{position: 'absolute', left: WX + 60 * (mine ? 1 - up : 1) + 6 * (3 - i) * 0, top: y0 + (56 - y0) * (mine ? up : 0), width: WW - 120 * (mine ? 1 - up : 1), height: 160 - 44 * (mine ? up : 0), boxSizing: 'border-box', background: hot > 0.5 ? '#3a2222' : '#232323', border: `2.5px solid ${hot > 0.5 ? RED : '#3b3b3b'}`, borderRadius: 26, display: 'flex', alignItems: 'center', gap: 34, padding: '0 40px', opacity: Math.min(1, k * 1.6) * (1 - away), transform: `translateX(${(1 - k) * 340 + away * 120}px) scale(${1 + 0.03 * during(t, pick, pick + 0.35, 0.12)})`, boxShadow: '0 24px 60px rgba(0,0,0,.35)'}}>
        <div style={{textAlign: 'center', width: 104, flex: 'none'}}><div style={{fontSize: 21, color: '#f07070', fontWeight: 700}}>Friday</div><div style={{fontSize: 36, fontWeight: 740, letterSpacing: '-0.03em'}}>{d}</div></div><div style={{width: 2, height: 70, background: '#494949'}} /><div style={{fontSize: 46, fontWeight: 700, letterSpacing: '-0.03em'}}>{x}</div></div>); })}
    {art.map((a, i) => { const k = sp(t, T[i], 14, 160); if (t < T[i]) return null; const now = i === 3 || t < T[i + 1]; return (<Abs key={i} x={WX + (i % 2) * 670} y={194 + Math.floor(i / 2) * 368} w={650} h={348} style={{background: '#212121', border: `2px solid ${now ? '#6a6a6a' : '#333'}`, borderRadius: 26, boxSizing: 'border-box', opacity: Math.min(1, k * 1.6) * (now ? 1 : 0.72), transform: `translateY(${(1 - k) * 80}px) scale(${0.92 + 0.08 * k})`, boxShadow: '0 24px 60px rgba(0,0,0,.35)'}}>
      <div style={{height: 256, display: 'grid', placeItems: 'center'}}>{a}</div><div style={{padding: '8px 32px', display: 'flex', alignItems: 'center', gap: 18, fontSize: 34, fontWeight: 680, letterSpacing: '-0.02em'}}><span style={{width: 46, height: 46, borderRadius: 46, background: RED, display: 'grid', placeItems: 'center', fontSize: 26, fontWeight: 760, letterSpacing: 0}}>{i + 1}</span>{A[i]}</div></Abs>); })}
  </div>);
};

// ---- the flood of answers, and who eats it ----
const EAT = [1, 1.5, 2, 2.5].map((x) => x + 26); // on the beats of the walrus part (checked against the timeline below)
const N = 43, PILE = answers.slice(0, N).map((a, i) => { const c = i % 6, r = Math.floor(i / 6); return {name: a[0], text: a[1], x: WX + 175 + c * 194 + (rnd(i) - 0.5) * 130, y: 128 + r * 100 + (rnd(i + 70) - 0.5) * 66, rot: (rnd(i + 30) - 0.5) * 22, t0: 0.5 + 3.6 * (1 - (1 - i / N) ** 1.9) * 0.92, bite: (c === 2 || c === 3) && r > 0 && r < 6 ? 0 : 1 + Math.floor(rnd(i + 200) * 3)}; });
const Flood: React.FC = () => {
  const t = useT(), s = S('pain'), w = S('walrus'); if (t < s || t > EAT[3] + 0.1) return null; const mouth = [CX, 640];
  return (<>{PILE.map((p, i) => { const a = s + p.t0; if (t < a) return null; const k = sp(t, a, 15, 170, 0.7), T = EAT[p.bite], g = ez(t, T - 0.42 + rnd(i + 9) * 0.08, T - 0.02), z = 1 - 0.92 * g ** 1.4; if (g >= 1) return null;
    const shake = during(t, said('pain', "who's"), w, 0.4) * 3 * Math.sin(t * 21 + i);
    return (<div key={i} style={{position: 'absolute', left: p.x + (mouth[0] - p.x) * g - 170, top: p.y + (mouth[1] - p.y) * g - Math.sin(g * Math.PI) * 90 - 62, width: 340, boxSizing: 'border-box', background: i % 5 === 0 ? '#f6dede' : '#f7f7f7', color: '#2b2b2b', borderRadius: 16, padding: '15px 18px', boxShadow: '0 14px 34px rgba(0,0,0,.42)', opacity: Math.min(1, k * 2), transform: `translateY(${(1 - k) * -260}px) rotate(${p.rot + shake * 0.35 + g * 200 * (rnd(i + 4) - 0.5)}deg) scale(${z})`}}><div style={{fontSize: 17, fontWeight: 720, color: RED}}>{p.name}</div><div style={{fontSize: 21, lineHeight: 1.28, marginTop: 4, fontWeight: 520}}>{p.text}</div></div>); })}</>);
};
const PainSide: React.FC = () => {
  const t = useT(), s = S('pain'), e = S('walrus'); if (t < s || t > e + 0.1) return null; const n = Math.round(215 * ez(t, s + 0.5, said('pain', 'answers') + 0.3));
  return (<><Side t0={s + 0.15} t1={e - 0.05} title="One week of answers" /><Abs x={56} y={270} w={470}><Rise t0={s + 0.4} t1={e - 0.05}><div style={{fontSize: 176, fontWeight: 800, letterSpacing: '-0.06em', color: '#f07070', lineHeight: 1, fontVariantNumeric: 'tabular-nums', transform: `scale(${1 + 0.03 * beat(t)})`, transformOrigin: 'left center'}}>{n}</div><div style={{fontSize: 29, color: MUTE, marginTop: 14}}>from 43 people</div></Rise></Abs></>);
};
const Eater: React.FC = () => {
  const t = useT(), s = S('walrus'), serve = said('walrus', 'serves'); if (t < s - 0.05 || t > serve + 0.9) return null; const k = sp(t, s + 0.05, 14, 100), bye = ez(t, serve + 0.05, serve + 0.6);
  let open = 0; for (const T of EAT) open = Math.max(open, ez(t, T - 0.4, T - 0.16) * (1 - ez(t, T - 0.05, T + 0.05))); open = Math.max(open, during(t, serve - 0.3, serve + 0.5, 0.2) * 1.1);
  const chew = t > EAT[3] + 0.05 && t < serve - 0.3 ? 0.22 * Math.abs(Math.sin((t - EAT[3]) * Math.PI * 4)) : 0, bite = Math.max(...EAT.map((T) => (t >= T - 0.05 ? Math.exp(-(t - T + 0.05) / 0.1) : 0))), fat = 1 + 0.045 * EAT.filter((T) => t >= T).length * ez(t, EAT[0], EAT[0] + 0.2);
  const lick = t < EAT[3] ? [Math.sin(t * 4) * 0.8, -0.4] : [0.1, 0.5];
  return (<div style={{position: 'absolute', left: CX - 310, top: 170 + (1 - k) * 900 + bye * 500, opacity: 1 - ez(bye, 0.4, 1), transformOrigin: '50% 90%', transform: `scale(${fat * (1 + 0.05 * bite)},${fat * (1 - 0.06 * bite)}) rotate(${1.6 * Math.sin(t * Math.PI * 2)}deg)`}}><Walrus size={620} open={Math.max(open, chew)} look={lick as [number, number]} blink={during(t, EAT[3] + 0.15, EAT[3] + 0.75, 0.12)} /></div>);
};
const WalrusSide: React.FC = () => { const s = S('walrus'), e = S('dash') - 0.12; return <Side t0={said('walrus', 'does')} t1={e} title="Walrus chews through the lot"><Chip t0={said('walrus', 'monday')} t1={e} icon="cal">Ready on Monday</Chip></Side>; };

// ---- the real app ----
type Trk = {track: [number, number, string][]; clicks: [number, number, number, string][]};
const CLIPS = ['dash', 'portal', 'people', 'insights'];
const shotOf = (t: number) => { const id = [...CLIPS].reverse().find((c) => t >= S(c)) ?? 'dash'; return {id, f: Math.max(0, Math.min((tracks as unknown as Record<string, Trk>)[id].track.length - 1, Math.floor((t - S(id)) * 30 + 0.001)))}; };
const src = (q: {id: string; f: number}) => staticFile(`cap/${q.id}/f${String(q.f).padStart(5, '0')}.jpg`);
const Ring: React.FC<{r: number[]; a: number; b: number}> = ({r, a, b}) => { const t = useT(); if (t < a || t > b) return null; const k = sp(t, a, 12, 190, 0.6), g = 7; return <div style={{position: 'absolute', left: (r[0] - g) * K, top: (r[1] - g) * K, width: (r[2] + 2 * g) * K, height: (r[3] + 2 * g) * K, boxSizing: 'border-box', border: `5px solid ${RED}`, borderRadius: 16, boxShadow: '0 0 0 7px rgba(204,65,65,.18), 0 14px 40px rgba(204,65,65,.28)', opacity: during(t, a, b, 0.15), transform: `scale(${1.1 - 0.1 * k})`}} />; };

const AppWindow: React.FC = () => {
  const t = useT(), a = said('walrus', 'serves'), e = S('end'); if (t < a || t > e) return null;
  const k = sp(t, a, 17, 105), q = shotOf(t), cut = CLIPS.slice(1).map(S).find((c) => t >= c && t < c + 0.35), prev = cut ? shotOf(cut - 0.02) : null, tr = (tracks as unknown as Record<string, Trk>)[q.id], u = t - S(q.id);
  const cur = t >= S('dash') ? (tr.track[q.f] as unknown as number[]) : null, clicks = tr.clicks.filter((c) => c[3] === 'down' && u >= c[0] && u < c[0] + 0.5), cop = ez(t, S(q.id) + 0.05, S(q.id) + 0.3);
  const m = 640 - (WY + (WH + BAR) / 2);
  return (<div style={{position: 'absolute', left: WX, top: WY, width: WW, height: WH + BAR, borderRadius: 20, overflow: 'hidden', background: '#f8f9fb', boxShadow: '0 50px 120px rgba(0,0,0,.6), 0 0 0 1.5px #4a4a4a', opacity: Math.min(1, k * 4), transform: `translateY(${(1 - k) * m}px) scale(${0.06 + 0.94 * k})`}}>
    <div style={{height: BAR, background: '#262626', display: 'flex', alignItems: 'center', padding: '0 18px', gap: 9, boxSizing: 'border-box'}}>{['#ff5f57', '#febc2e', '#28c840'].map((x) => <span key={x} style={{width: 13, height: 13, borderRadius: 13, background: x}} />)}<span style={{flex: 1, display: 'flex', justifyContent: 'center'}}><span style={{fontSize: 17, color: '#d2d2d2', fontWeight: 560, background: '#383838', borderRadius: 8, padding: '4px 90px', boxShadow: `0 0 0 ${3 * during(t, said('portal', 'portal'), said('portal', 'portal') + 1, 0.15)}px ${RED}`}}>walrus.example</span></span><span style={{fontSize: 15, color: '#a8a8a8', border: '1px solid #555', borderRadius: 7, padding: '3px 10px'}}>Demo data</span></div>
    <div style={{position: 'relative', width: WW, height: WH, overflow: 'hidden'}}>
      <Img src={src(q)} style={{width: WW, height: WH, display: 'block'}} />
      {prev && <Img src={src(prev)} style={{position: 'absolute', left: 0, top: 0, width: WW, height: WH, opacity: 1 - ez(t, cut!, cut! + 0.35)}} />}
      <Ring r={[24, 169, 320, 78]} a={said('people', 'twin')} b={S('insights') - 0.05} />
      <Ring r={[78, 249, 600, 62]} a={said('insights', 'against')} b={said('insights', 'and') - 0.12} />
      <Ring r={[78, 113, 919, 29]} a={said('insights', 'bringing')} b={e - 0.4} />
      {clicks.map((x, i) => { const v = (u - x[0]) / 0.5, z = 24 + 78 * (1 - (1 - v) ** 3); return <div key={i} style={{position: 'absolute', left: x[1] * K - z / 2, top: x[2] * K - z / 2, width: z, height: z, borderRadius: z, border: `5px solid ${RED}`, background: 'rgba(204,65,65,.16)', opacity: 1 - v, boxSizing: 'border-box'}} />; })}
      {cur && <svg width={48} height={56} viewBox="0 0 22 26" style={{position: 'absolute', left: cur[0] * K - 4, top: cur[1] * K - 3, opacity: cop, transform: `scale(${clicks.some((x) => u - x[0] < 0.12) ? 0.84 : 1})`, transformOrigin: '10% 8%', filter: 'drop-shadow(0 4px 6px rgba(0,0,0,.35))'}}><path d="M2 1.500v18.200l4.700-4.300 3 7 3.500-1.500-3-6.800h6.300z" fill="#111" stroke="#fff" strokeWidth={1.7} strokeLinejoin="round" /></svg>}
    </div>
  </div>);
};
const Sides: React.FC = () => {
  const e = (id: string) => sc(id).end - 0.12, c = (id: string, w: string) => said(id, w);
  return (<>
    <Side t0={S('dash') + 0.1} t1={e('dash')} title="One tidy dashboard"><Chip t0={c('dash', 'where')} t1={e('dash')} icon="user">Where the team's at</Chip><Chip t0={c('dash', 'what')} t1={e('dash')} icon="chat">In their own words</Chip><Chip t0={said('dash', 'the', 1)} t1={e('dash')} icon="bolt">The hot takes</Chip></Side>
    <Side t0={S('portal') + 0.1} t1={e('portal')} title="A home for every CTF"><Chip t0={c('portal', 'account')} t1={e('portal')} icon="key">Acme sign-in</Chip><Chip t0={c('portal', 'every')} t1={e('portal')} icon="cal">Every past week</Chip></Side>
    <Side t0={S('people') + 0.1} t1={e('people')} title="Find yourself"><Chip t0={c('people', 'compare')} t1={e('people')} icon="user">You vs the team</Chip><Chip t0={c('people', 'twin')} t1={e('people')} icon="check">93% the same</Chip></Side>
    <Side t0={S('insights') + 0.1} t1={e('insights')} title="Insights across every week"><Chip t0={c('insights', 'against')} t1={e('insights')} icon="bolt">Against the crowd</Chip><Chip t0={c('insights', 'bringing')} t1={e('insights')} icon="pin">The next CTF topic?</Chip></Side>
  </>);
};

const End: React.FC = () => {
  const t = useT(), s = S('end'), th = said('end', "that's") - 0.3, hit = s + 8; if (t < s) return null; const go = ez(t, th, th + 0.45), k = sp(t, s + 0.1, 14, 100);
  const fill = said('end', 'fill'), read = said('end', "somebody's"), ck = sp(t, fill - 0.1, 15, 120), away = ez(t, read - 0.3, read + 0.3), typed = 'I read the rule twice. Worth it.', gl = sp(t, read, 11, 150, 0.7), scan = Math.sin((t - read) * Math.PI * 2) * 0.8;
  const cx = 720, cy = 470, W0 = 600, wx = 1290;
  return (<>
    {go < 1 && <div style={{opacity: 1 - go, transform: `translateY(${-go * 60}px)`}}>
      <div style={{position: 'absolute', left: wx, top: 215 + (1 - k) * 500, opacity: Math.min(1, k * 1.5), transform: `rotate(${1.5 * Math.sin(t * Math.PI * 2)}deg)`, transformOrigin: '50% 90%'}}><Walrus size={500} glasses={t >= read ? gl : 0} look={t < fill ? [0, 0] : t < read ? [-0.9, 0.3] : [-0.55 + 0.4 * scan, 0.65]} blink={during(t, read - 0.12, read + 0.1, 0.08)} open={0.35 * during(t, said('end', 'reading'), said('end', 'reading') + 0.45, 0.12)} /></div>
      <div style={{position: 'absolute', left: cx - 90 + away * 60, top: 250, width: W0, boxSizing: 'border-box', background: '#f7f7f7', color: '#2b2b2b', borderRadius: 26, padding: '34px 38px', opacity: Math.min(1, ck * 1.5), transform: `translateY(${(1 - ck) * 200}px) rotate(${-2 + away * 5}deg)`, boxShadow: `0 40px 90px rgba(0,0,0,.5), 0 0 0 ${6 * ez(t, read, read + 0.2)}px ${RED}`}}>
        <div style={{fontSize: 24, fontWeight: 720, color: RED}}>Your next CTF</div><div style={{fontSize: 40, fontWeight: 740, letterSpacing: '-0.03em', marginTop: 8}}>What's your take?</div>
        <div style={{marginTop: 24, minHeight: 124, borderRadius: 16, border: '2px solid #d5d5d5', background: '#fff', padding: '18px 22px', fontSize: 29, lineHeight: 1.4, boxSizing: 'border-box'}}>{typed.slice(0, Math.max(0, Math.floor((t - fill - 0.1) * 20)))}<span style={{opacity: t < read && Math.floor(t * 4) % 2 ? 1 : 0}}>▏</span></div>
        <div style={{marginTop: 22, display: 'inline-block', background: RED, color: '#fff', borderRadius: 12, padding: '13px 34px', fontSize: 26, fontWeight: 680, transform: `scale(${1 - 0.08 * during(t, read - 0.35, read - 0.1, 0.08)})`}}>Submit</div>
      </div></div>}
    <Abs x={150} y={250} w={1000}>
      {t > th && <div style={{transform: `scale(${1 + 0.06 * Math.exp(-Math.max(0, t - hit) / 0.18) * (t >= hit ? 1 : 0)})`, transformOrigin: 'left bottom'}}><Rise t0={said('end', 'acme') - 0.1} dy={60}><Walrus size={230} open={0.8 * during(t, hit - 0.05, hit + 0.45, 0.12)} look={[0.7, 0.1]} /></Rise></div>}
      <Rise t0={said('end', 'acme')} dy={60}><div style={{marginTop: 18}}><Brand size={136} /></div></Rise>
      <div style={{marginTop: 38, display: 'flex', alignItems: 'center', gap: 34, opacity: ez(t, hit - 0.02, hit + 0.12), transform: `scale(${1.2 - 0.2 * sp(t, hit - 0.02, 14, 150)})`, transformOrigin: 'left center'}}><Img src={staticFile('logo.svg')} style={{height: 120}} /><span style={{fontSize: 46, fontWeight: 640, letterSpacing: '-0.02em'}}>walrus.example</span></div>
    </Abs>
  </>);
};

export const Film: React.FC = () => {
  const t = useT(), end = data.durationInFrames / 30; if (Math.abs(EAT[0] - S('walrus') - 1) > 0.01) throw new Error('bites are off the beat');
  return (<PropsContext.Provider value={data as any}><AbsoluteFill style={{fontFamily: FONT, color: TXT, background: BG}}>
    <Backdrop /><Hi /><Ctf /><PainSide /><WalrusSide /><Eater /><Flood /><AppWindow /><Sides /><End />
    <Wipe at={S('ctf')} /><Wipe at={S('pain')} /><Wipe at={S('end')} />
    <Avatar /><Captions />
    <AbsoluteFill style={{background: '#000', opacity: Math.max(1 - ez(t, 0, 0.3), ez(t, end - 0.7, end - 0.1))}} />
  </AbsoluteFill></PropsContext.Provider>);
};
