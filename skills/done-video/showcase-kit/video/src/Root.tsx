import React from 'react';
import {Composition} from 'remotion';
import {Film} from './Film';
import {Thumb} from './Thumb';
import data from './data.json';
export const Root: React.FC = () => <>
  <Composition id="Film" component={Film} width={1920} height={1080} fps={30} durationInFrames={data.durationInFrames} />
  <Composition id="Thumb" component={Thumb} width={1920} height={1080} fps={30} durationInFrames={data.durationInFrames} />
</>;
