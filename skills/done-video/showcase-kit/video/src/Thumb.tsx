import React from 'react';
import {AbsoluteFill, Img, staticFile} from 'remotion';
import data from './data.json';
import {PropsContext, Puppet} from './puppet';
import {FONT, RED, TXT} from './kit';
import {Walrus} from './Film';

const NOTES: [number, number, number, string][] = [[60, 560, -9, 'It catches the boring stuff.'], [30, 740, 6, 'Nice helper, bad boss.'], [90, 905, -5, 'Two reviews beat one.']];
export const Thumb: React.FC = () => (<PropsContext.Provider value={data as any}><AbsoluteFill style={{fontFamily: FONT, color: TXT, background: 'radial-gradient(circle at 74% 48%, #7a2626 0%, #2c1515 45%, #131313 78%)', overflow: 'hidden'}}>
  <div style={{position: 'absolute', left: 84, top: 74}}>
    <div style={{display: 'inline-block', background: RED, borderRadius: 20, padding: '10px 34px 14px', fontSize: 84, fontWeight: 780, letterSpacing: '-0.03em', transform: 'rotate(-3deg)', boxShadow: '0 16px 40px rgba(0,0,0,.45)'}}>Meet the new</div>
    <div style={{marginTop: 22, fontSize: 160, fontWeight: 800, letterSpacing: '-0.055em', lineHeight: 1, whiteSpace: 'nowrap', textShadow: '0 12px 50px rgba(0,0,0,.75)'}}>Acme.<span style={{color: '#ff5a5a'}}>Walrus</span></div>
  </div>
  <div style={{position: 'absolute', left: 1100, top: 130, width: 960, height: 960, borderRadius: '50%', background: 'radial-gradient(circle, rgba(238,90,90,.75) 0%, rgba(204,65,65,0) 68%)'}} />
  {NOTES.map(([x, y, r, s]) => <div key={s} style={{position: 'absolute', left: x, top: y, width: 500, boxSizing: 'border-box', background: '#f7f7f7', color: '#2b2b2b', borderRadius: 22, padding: '26px 30px', fontSize: 46, lineHeight: 1.15, fontWeight: 700, letterSpacing: '-0.03em', textWrap: 'balance', transform: `rotate(${r}deg)`, boxShadow: '0 20px 50px rgba(0,0,0,.5)'}}>{s}</div>)}
  <div style={{position: 'absolute', left: 520, top: 440, transform: 'rotate(-5deg)'}}><Walrus size={590} open={1} look={[-0.9, 0.2]} /></div>
  <div style={{position: 'absolute', left: 1130, top: 200, width: 930, height: 930, filter: 'drop-shadow(0 24px 50px rgba(0,0,0,.6))'}}><Puppet size={930} smile={1} /></div>
  <Img src={staticFile('logo.svg')} style={{position: 'absolute', right: 70, top: 54, height: 118}} />
</AbsoluteFill></PropsContext.Provider>);
