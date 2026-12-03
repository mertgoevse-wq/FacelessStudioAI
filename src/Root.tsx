import { Composition } from 'remotion';
import React from 'react';
import { useVideoConfig, useCurrentFrame, AbsoluteFill, interpolate } from 'remotion';

const MainVideo: React.FC = () => {
  const { fps, durationInFrames } = useVideoConfig();
  const frame = useCurrentFrame();

  const opacity = interpolate(frame, [0, 30], [0, 1], {
    extrapolateRight: 'clamp',
  });

  return (
    <AbsoluteFill style={{ backgroundColor: '#0f172a', justifyContent: 'center', alignItems: 'center', fontFamily: 'sans-serif', color: 'white' }}>
      <div style={{ opacity, textAlign: 'center', padding: '40px' }}>
        <h1 style={{ fontSize: '64px', color: '#38bdf8', marginBottom: '20px' }}>Faceless Studio AI</h1>
        <h2 style={{ fontSize: '36px', color: '#e2e8f0', marginBottom: '40px' }}>5 New GitHub Repositories Every AI Developer Should Know</h2>
        <div style={{ background: '#1e293b', border: '2px solid #334155', borderRadius: '16px', padding: '30px', width: '800px', margin: '0 auto' }}>
          <p style={{ fontSize: '28px', color: '#f8fafc' }}>1. langchain-ai/langchain (⭐ 98,500)</p>
          <p style={{ fontSize: '24px', color: '#94a3b8' }}>Building applications with LLMs through composability</p>
        </div>
      </div>
    </AbsoluteFill>
  );
};

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="5NewRepos"
      component={MainVideo}
      durationInFrames={1800}
      fps={30}
      width={1080}
      height={1920}
    />
  );
};
