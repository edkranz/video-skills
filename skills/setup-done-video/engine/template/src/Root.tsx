import React from 'react';
import {Composition} from 'remotion';
import {Video} from './Video';
import {Props, SAMPLE} from './types';

// One composition; studio.py passes each video's props.json and public folder at render time.
export const Root: React.FC = () => (
  <Composition
    id="Video"
    component={Video}
    width={1920}
    height={1080}
    fps={30}
    durationInFrames={SAMPLE.durationInFrames}
    defaultProps={SAMPLE}
    calculateMetadata={({props}: {props: Props}) => ({durationInFrames: props.durationInFrames, fps: props.fps})}
  />
);
