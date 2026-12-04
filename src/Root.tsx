import { BasicCaptions } from './basic-captions.element';
import { Composition } from 'remotion';
import React, { useEffect, useRef, useState, useMemo } from 'react';
import { useVideoConfig, useCurrentFrame, AbsoluteFill, interpolate, SpringConfig, spring, Easing, staticFile, Audio } from 'remotion';
import type { Caption } from '@remotion/captions';

interface Repo {
  name: string;
  description: string;
  stars: number;
  url: string;
  language: string;
}

interface Manifest {
  title: string;
  format: string;
  resolution: { width: number; height: number };
  fps: number;
  duration_seconds: number;
  character: string;
  voice: string;
  repos: string;
  status: string;
}

interface RepoCapture {
  hero_image?: string;
  code_snippets?: Array<{ file_name: string; image_path: string; url: string }>;
  terminal_recording?: string;
  stats?: { stars?: string; forks?: string; watchers?: string };
}

const MainVideo: React.FC = () => {
  const { fps, durationInFrames, width, height } = useVideoConfig();
  const frame = useCurrentFrame();

  const [repos, setRepos] = useState<Repo[]>([]);
  const [manifest, setManifest] = useState<Manifest | null>(null);
  const [captions, setCaptions] = useState<Caption[]>([]);
  const [captures, setCaptures] = useState<Map<string, RepoCapture>>(new Map());

  useEffect(() => {
    // Load repos.json, manifest.json and captions
    async function loadData() {
      try {
        const [reposRes, manifestRes, captionsRes] = await Promise.all([
          fetch(staticFile('repos.json')),
          fetch(staticFile('manifest.json')),
          fetch(staticFile('captions_fixed.json'))
        ]);
        const reposData = await reposRes.json();
        const manifestData = await manifestRes.json();
        const captionsData = await captionsRes.json();
        setRepos(reposData);
        setManifest(manifestData);
        setCaptions(captionsData);
      } catch (e) {
        console.error('Failed to load data:', e);
      }
    }
    loadData();
  }, []);

  // Load capture data for each repo
  useEffect(() => {
    if (repos.length === 0) return;

    async function loadCaptures() {
      const captureMap = new Map<string, RepoCapture>();

      for (const repo of repos) {
        const safeName = repo.name.replace('/', '_').replace('-', '_');
        const capturesDir = `captures/${safeName}`;
        const statsUrl = staticFile(`${capturesDir}/stats.json`);
        const snippetsManifestUrl = staticFile(`${capturesDir}/snippets.json`);

        try {
          const statsRes = await fetch(statsUrl);
          if (statsRes.ok) {
            const stats = await statsRes.json();

            // Determine terminal recording format (webm or png fallback)
            let terminalRecording: string;
            const webmPath = staticFile(`${capturesDir}/terminal.webm`);
            const pngPath = staticFile(`${capturesDir}/terminal.png`);

            // Check if webm exists by trying to fetch it
            try {
              const webmRes = await fetch(webmPath, { method: 'HEAD' });
              terminalRecording = webmRes.ok ? webmPath : pngPath;
            } catch {
              terminalRecording = pngPath;
            }

            captureMap.set(repo.name, {
              hero_image: staticFile(`${capturesDir}/hero.png`),
              terminal_recording: terminalRecording,
              stats,
            });

            // Load code snippets from manifest
            try {
              const snippetsRes = await fetch(snippetsManifestUrl);
              if (snippetsRes.ok) {
                const manifest = await snippetsRes.json();
                const snippets = (manifest.snippets || []).map((s: { file_name: string; image_path: string; url: string }) => ({
                  file_name: s.file_name,
                  image_path: staticFile(`${capturesDir}/${s.image_path}`),
                  url: s.url,
                }));

                if (snippets.length > 0) {
                  const existing = captureMap.get(repo.name)!;
                  captureMap.set(repo.name, { ...existing, code_snippets: snippets });
                }
              }
            } catch (e) {
              console.warn(`No snippets manifest for ${repo.name}:`, e);
            }
          }
        } catch (e) {
          console.warn(`Failed to load captures for ${repo.name}:`, e);
        }
      }

      setCaptures(captureMap);
    }

    loadCaptures();
  }, [repos]);

  // Animation helpers
  const fadeIn = (startFrame: number, duration: number = 30) =>
    interpolate(frame, [startFrame, startFrame + duration], [0, 1], { extrapolateRight: 'clamp' });

  const fadeOut = (startFrame: number, duration: number = 30) =>
    interpolate(frame, [startFrame, startFrame + duration], [1, 0], { extrapolateLeft: 'clamp' });

  const slideUp = (startFrame: number, duration: number = 40, delay: number = 0) =>
    interpolate(frame, [startFrame + delay, startFrame + delay + duration], [50, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });

  const slideDown = (startFrame: number, duration: number = 40, delay: number = 0) =>
    interpolate(frame, [startFrame + delay, startFrame + delay + duration], [0, 50], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });

  const scaleIn = (startFrame: number, duration: number = 30) =>
    interpolate(frame, [startFrame, startFrame + duration], [0.8, 1], { extrapolateRight: 'clamp', easing: Easing.out(Easing.cubic) });

  const typingEffect = (startFrame: number, text: string, speed: number = 2) => {
    const charFrame = frame - startFrame;
    const visibleChars = Math.max(0, Math.floor(charFrame / speed));
    return text.slice(0, visibleChars);
  };

  // sequence helper (not available in Remotion 4.x, manual implementation)
  const sequence = (currentFrame: number, keyframes: [number, number, number, number][], options?: { extrapolateLeft?: 'clamp' | 'identity'; extrapolateRight?: 'clamp' | 'identity' }) => {
    for (const [start, end, startVal, endVal] of keyframes) {
      if (currentFrame >= start && currentFrame < end) {
        return interpolate(currentFrame, [start, end], [startVal, endVal], options);
      }
      if (currentFrame < start && options?.extrapolateLeft === 'clamp') {
        return startVal;
      }
      if (currentFrame >= end && options?.extrapolateRight === 'clamp') {
        return endVal;
      }
    }
    // Default to last value if past all keyframes
    const last = keyframes[keyframes.length - 1];
    return last[3];
  };

  // Timing constants (60 seconds = 1800 frames at 30fps)
  const SECTION_DURATION = 360; // 12 seconds per repo section
  const INTRO_DURATION = 180; // 6 seconds intro
  const OUTRO_DURATION = 180; // 6 seconds outro

  return (
    <>
      <AbsoluteFill style={{
        backgroundColor: '#0a0f1a',
        overflow: 'hidden',
        fontFamily: '"Inter", "Segoe UI", Roboto, sans-serif',
        color: '#f8fafc'
      }}>
        {/* Background ambient glow */}
        <div style={{
          position: 'absolute',
          top: '-20%',
          left: '-20%',
          width: '140%',
          height: '140%',
          background: 'radial-gradient(ellipse at center, rgba(56, 189, 248, 0.08) 0%, transparent 70%)',
          pointerEvents: 'none',
        }} />
      
        {/* Subtle grid pattern */}
        <div style={{
          position: 'absolute',
          inset: 0,
          backgroundImage: `linear-gradient(rgba(56, 189, 248, 0.03) 1px, transparent 1px), linear-gradient(90deg, rgba(56, 189, 248, 0.03) 1px, transparent 1px)`,
          backgroundSize: '60px 60px',
          pointerEvents: 'none',
          opacity: fadeIn(0, 60),
        }} />
      
        {/* Audio element - use AAC format padded to 60s */}
        <Audio src={staticFile('voiceover_60s.m4a')} />
      
        {/* INTRO SECTION (0-6s) */}
        {frame < INTRO_DURATION && (
          <div style={{
            position: 'absolute',
            inset: 0,
            display: 'flex',
            flexDirection: 'column',
            justifyContent: 'center',
            alignItems: 'center',
            padding: '60px',
            opacity: sequence(frame, [
              [0, 30, 0, 1],     // fade in
              [30, 120, 1, 1],   // hold
              [120, 180, 1, 0],  // fade out
            ], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }),
          }}>
            {/* Logo / Brand */}
            <div style={{
              transform: `translateY(${slideUp(0, 40)}px)`,
              opacity: fadeIn(0, 40),
            }}>
              <div style={{
                fontSize: '72px',
                fontWeight: 800,
                background: 'linear-gradient(135deg, #38bdf8 0%, #818cf8 50%, #f472b6 100%)',
                WebkitBackgroundClip: 'text',
                WebkitTextFillColor: 'transparent',
                letterSpacing: '-2px',
                marginBottom: '8px',
              }}>
                FACELESS STUDIO AI
              </div>
              <div style={{
                fontSize: '20px',
                color: '#64748b',
                letterSpacing: '4px',
                textTransform: 'uppercase',
                fontWeight: 500,
              }}>
                Autonomous Video Production
              </div>
            </div>
      
            {/* Title */}
            <div style={{
              marginTop: '60px',
              textAlign: 'center',
              transform: `translateY(${slideUp(30, 50, 30)}px)`,
              opacity: fadeIn(60, 40),
            }}>
              <div style={{
                fontSize: '48px',
                fontWeight: 700,
                lineHeight: 1.2,
                color: '#f8fafc',
                marginBottom: '24px',
                maxWidth: '900px',
              }}>
                {manifest?.title || '5 New GitHub Repositories Every AI Developer Should Know'}
              </div>
              <div style={{
                fontSize: '24px',
                color: '#94a3b8',
                maxWidth: '700px',
              }}>
                Entdecke die wichtigsten Open-Source KI-Repositories dieser Woche
              </div>
            </div>
      
            {/* Progress bar */}
            <div style={{
              marginTop: '80px',
              width: '600px',
              height: '4px',
              background: '#1e293b',
              borderRadius: '2px',
              overflow: 'hidden',
              transform: `translateY(${slideUp(120, 30, 60)}px)`,
              opacity: fadeIn(150, 30),
            }}>
              <div style={{
                width: `${interpolate(frame, [120, INTRO_DURATION], [0, 100], { extrapolateLeft: 'clamp' })}%`,
                height: '100%',
                background: 'linear-gradient(90deg, #38bdf8, #818cf8)',
                borderRadius: '2px',
              }} />
            </div>
          </div>
        )}
      
        {/* REPO SECTIONS (6s - 54s) */}
        {repos.map((repo, index) => {
          const sectionStart = INTRO_DURATION + index * SECTION_DURATION;
          const sectionEnd = sectionStart + SECTION_DURATION;
          const isActive = frame >= sectionStart && frame < sectionEnd;
          const isVisible = frame >= sectionStart - 30 && frame < sectionEnd + 30;

          if (!isVisible) return null;

          const sectionOpacity = sequence(frame, [
            [sectionStart - 30, sectionStart, 0, 1],
            [sectionStart, sectionEnd, 1, 1],
            [sectionEnd, sectionEnd + 30, 1, 0],
          ], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });

          const cardSlideY = slideUp(sectionStart, 50);
          const cardScale = scaleIn(sectionStart, 50);
          const contentFadeIn = fadeIn(sectionStart + 40, 40);
          const statsCountUp = interpolate(frame, [sectionStart + 40, sectionStart + 120], [0, repo.stars], { extrapolateRight: 'clamp' });
          const languageColor = repo.language === 'Python' ? '#3776ab' : repo.language === 'Go' ? '#00ADD8' : '#64748b';

          // Get capture data for this repo
          const capture = captures.get(repo.name);
          const hasHero = capture?.hero_image;
          const hasTerminal = capture?.terminal_recording?.endsWith('.webm');
          const snippets = capture?.code_snippets || [];

          return (
            <div key={repo.name} style={{
              position: 'absolute',
              inset: 0,
              display: 'flex',
              flexDirection: 'column',
              justifyContent: 'center',
              alignItems: 'center',
              padding: '60px',
              opacity: sectionOpacity,
              pointerEvents: 'none',
            }}>
              {/* B-Roll: Hero Image as background */}
              {hasHero && (
                <div style={{
                  position: 'absolute',
                  inset: 0,
                  opacity: 0.15,
                  pointerEvents: 'none',
                  zIndex: -1,
                }}>
                  <img
                    src={capture.hero_image}
                    alt={`${repo.name} Hero`}
                    style={{
                      width: '100%',
                      height: '100%',
                      objectFit: 'cover',
                      filter: 'blur(4px) brightness(0.3)',
                    }}
                  />
                </div>
              )}

              {/* B-Roll: Terminal recording as picture-in-picture */}
              {hasTerminal && (
                <div style={{
                  position: 'absolute',
                  bottom: '80px',
                  right: '60px',
                  width: '320px',
                  height: '180px',
                  borderRadius: '12px',
                  overflow: 'hidden',
                  border: '2px solid #334155',
                  boxShadow: '0 8px 32px rgba(0,0,0,0.5)',
                  opacity: fadeIn(sectionStart + 60, 40),
                  transform: `translateY(${slideUp(sectionStart + 60, 40)}px)`,
                  zIndex: 10,
                }}>
                  <video
                    src={capture.terminal_recording}
                    autoPlay
                    loop
                    muted
                    playsInline
                    style={{
                      width: '100%',
                      height: '100%',
                      objectFit: 'cover',
                    }}
                  />
                  <div style={{
                    position: 'absolute',
                    bottom: 0,
                    left: 0,
                    right: 0,
                    padding: '8px 12px',
                    background: 'linear-gradient(180deg, transparent, rgba(0,0,0,0.8))',
                    fontSize: '11px',
                    fontFamily: '"JetBrains Mono", monospace',
                    color: '#94a3b8',
                    textAlign: 'center',
                  }}>
                    Terminal Demo
                  </div>
                </div>
              )}

              {/* B-Roll: Code snippet carousel */}
              {snippets.length > 0 && (
                <div style={{
                  position: 'absolute',
                  top: '80px',
                  left: '60px',
                  width: '300px',
                  height: '400px',
                  borderRadius: '12px',
                  overflow: 'hidden',
                  border: '2px solid #334155',
                  boxShadow: '0 8px 32px rgba(0,0,0,0.5)',
                  opacity: fadeIn(sectionStart + 80, 40),
                  transform: `translateY(${slideUp(sectionStart + 80, 40)}px)`,
                  zIndex: 10,
                }}>
                  {snippets.map((snippet, i) => {
                      const snippetStart = sectionStart + 80 + i * 80;
                      const snippetInEnd = snippetStart + 40;
                      const snippetOutStart = snippetInEnd + 40;
                      const snippetOutEnd = snippetOutStart + 40;

                      return (
                        <img
                          key={snippet.file_name}
                          src={snippet.image_path}
                          alt={`${repo.name} - ${snippet.file_name}`}
                          style={{
                            position: 'absolute',
                            inset: 0,
                            width: '100%',
                            height: '100%',
                            objectFit: 'cover',
                            opacity: interpolate(frame,
                              [snippetStart, snippetInEnd, snippetOutStart, snippetOutEnd],
                              [0, 1, 1, 0],
                              { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }
                            ),
                          }}
                        />
                      );
                    })}
                  <div style={{
                    position: 'absolute',
                    bottom: 0,
                    left: 0,
                    right: 0,
                    padding: '8px 12px',
                    background: 'linear-gradient(180deg, transparent, rgba(0,0,0,0.8))',
                    fontSize: '11px',
                    fontFamily: '"JetBrains Mono", monospace',
                    color: '#94a3b8',
                    textAlign: 'center',
                  }}>
                    Code: {snippets[Math.floor((frame - sectionStart - 80) / 80) % snippets.length]?.file_name || snippets[0].file_name}
                  </div>
                </div>
              )}

              {/* Repo Card */}
              <div style={{
                transform: `translateY(${cardSlideY}px) scale(${cardScale})`,
                opacity: contentFadeIn,
                width: '100%',
                maxWidth: '880px',
              }}>
                {/* Header with repo name and stars */}
                <div style={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'flex-start',
                  marginBottom: '24px',
                }}>
                  <div>
                    <div style={{
                      display: 'flex',
                      alignItems: 'center',
                      gap: '16px',
                      marginBottom: '8px',
                    }}>
                      <span style={{
                        fontSize: '14px',
                        fontWeight: 600,
                        color: languageColor,
                        background: `${languageColor}20`,
                        padding: '6px 12px',
                        borderRadius: '20px',
                        textTransform: 'uppercase',
                        letterSpacing: '1px',
                      }}>
                        {repo.language}
                      </span>
                      <span style={{
                        fontSize: '14px',
                        color: '#64748b',
                        fontFamily: '"JetBrains Mono", monospace',
                      }}>
                        #{index + 1}
                      </span>
                    </div>
                    <h2 style={{
                      fontSize: '42px',
                      fontWeight: 800,
                      color: '#f8fafc',
                      lineHeight: 1.1,
                      marginBottom: '4px',
                      wordBreak: 'break-word',
                    }}>
                      {repo.name}
                    </h2>
                  </div>
                  <div style={{
                    textAlign: 'right',
                    background: 'linear-gradient(135deg, #fbbf24 0%, #f59e0b 100%)',
                    padding: '16px 24px',
                    borderRadius: '16px',
                    minWidth: '120px',
                  }}>
                    <div style={{
                      fontSize: '36px',
                      fontWeight: 800,
                      color: '#1e293b',
                      fontFamily: '"JetBrains Mono", monospace',
                      lineHeight: 1,
                    }}>
                      {Math.floor(statsCountUp).toLocaleString()}
                    </div>
                    <div style={{
                      fontSize: '12px',
                      color: '#78350f',
                      fontWeight: 600,
                      textTransform: 'uppercase',
                      letterSpacing: '1px',
                    }}>
                      ⭐ Stars
                    </div>
                  </div>
                </div>

                {/* Description */}
                <div style={{
                  fontSize: '22px',
                  color: '#cbd5e1',
                  lineHeight: 1.6,
                  marginBottom: '32px',
                  paddingRight: '40px',
                }}>
                  {repo.description}
                </div>

                {/* Animated progress bar */}
                <div style={{
                  height: '6px',
                  background: '#1e293b',
                  borderRadius: '3px',
                  overflow: 'hidden',
                  marginBottom: '24px',
                }}>
                  <div style={{
                    width: `${interpolate(frame, [sectionStart + 40, sectionStart + 200], [0, 100], { extrapolateRight: 'clamp' })}%`,
                    height: '100%',
                    background: 'linear-gradient(90deg, #38bdf8, #818cf8)',
                    borderRadius: '3px',
                  }} />
                </div>

                {/* Features / Tech tags */}
                <div style={{
                  display: 'flex',
                  flexWrap: 'wrap',
                  gap: '12px',
                }}>
                  {[
                    'Open Source',
                    'Production Ready',
                    'Active Development',
                    'MIT / Apache 2.0',
                  ].map((tag, i) => (
                    <span key={tag} style={{
                      opacity: fadeIn(sectionStart + 100 + i * 20, 30),
                      transform: `translateY(${slideUp(sectionStart + 100 + i * 20, 30)}px)`,
                      fontSize: '14px',
                      fontWeight: 500,
                      color: '#64748b',
                      background: '#1e293b',
                      border: '1px solid #334155',
                      padding: '8px 16px',
                      borderRadius: '10px',
                    }}>
                      {tag}
                    </span>
                  ))}
                </div>

                {/* URL */}
                <div style={{
                  marginTop: '32px',
                  padding: '16px 20px',
                  background: '#1e293b',
                  border: '1px solid #334155',
                  borderRadius: '12px',
                  fontSize: '16px',
                  fontFamily: '"JetBrains Mono", monospace',
                  color: '#38bdf8',
                  wordBreak: 'break-all',
                  opacity: fadeIn(sectionStart + 180, 40),
                }}>
                  {repo.url}
                </div>
              </div>
            </div>
          );
        })}
      
        {/* OUTRO SECTION (54s - 60s) */}
        {frame >= INTRO_DURATION + repos.length * SECTION_DURATION && (
          <div style={{
            position: 'absolute',
            inset: 0,
            display: 'flex',
            flexDirection: 'column',
            justifyContent: 'center',
            alignItems: 'center',
            padding: '60px',
            opacity: fadeIn(INTRO_DURATION + repos.length * SECTION_DURATION, 60),
          }}>
            <div style={{
              textAlign: 'center',
              transform: `translateY(${slideUp(INTRO_DURATION + repos.length * SECTION_DURATION, 50)}px)`,
            }}>
              <div style={{
                fontSize: '56px',
                fontWeight: 800,
                background: 'linear-gradient(135deg, #38bdf8 0%, #f472b6 100%)',
                WebkitBackgroundClip: 'text',
                WebkitTextFillColor: 'transparent',
                marginBottom: '24px',
              }}>
                Danke fürs Zuschauen!
              </div>
              <div style={{
                fontSize: '24px',
                color: '#94a3b8',
                marginBottom: '48px',
                maxWidth: '700px',
              }}>
                Star die Repositories in der Beschreibung und abonniere für mehr KI-Entwickler-Insights.
              </div>
              <div style={{
                display: 'flex',
                gap: '24px',
                justifyContent: 'center',
              }}>
                <div style={{
                  padding: '16px 32px',
                  background: 'linear-gradient(135deg, #38bdf8 0%, #818cf8 100%)',
                  borderRadius: '50px',
                  fontSize: '18px',
                  fontWeight: 700,
                  color: '#0f172a',
                }}>
                  Abonnieren
                </div>
                <div style={{
                  padding: '16px 32px',
                  background: 'transparent',
                  border: '2px solid #334155',
                  borderRadius: '50px',
                  fontSize: '18px',
                  fontWeight: 600,
                  color: '#cbd5e1',
                }}>
                  GitHub Links
                </div>
              </div>
            </div>
      
            {/* Brand footer */}
            <div style={{
              marginTop: '80px',
              opacity: fadeIn(INTRO_DURATION + repos.length * SECTION_DURATION + 60, 60),
            }}>
              <div style={{
                fontSize: '24px',
                fontWeight: 700,
                background: 'linear-gradient(135deg, #38bdf8 0%, #818cf8 50%, #f472b6 100%)',
                WebkitBackgroundClip: 'text',
                WebkitTextFillColor: 'transparent',
              }}>
                FACELESS STUDIO AI
              </div>
              <div style={{
                fontSize: '14px',
                color: '#475569',
                marginTop: '8px',
                letterSpacing: '2px',
              }}>
                Automatisierte Videoproduktion · Lokal · Kostenlos
              </div>
            </div>
          </div>
        )}
      
        {/* Character reference indicator (subtle) */}
        <div style={{
          position: 'absolute',
          bottom: '30px',
          right: '30px',
          opacity: 0.15,
          pointerEvents: 'none',
          transform: `translateY(${slideUp(0, 60)}px)`,
        }}>
          <img
            src={staticFile('characters/Sascha/references/master.jpg')}
            alt="Sascha Character Reference"
            style={{
              width: '80px',
              height: '80px',
              borderRadius: '50%',
              objectFit: 'cover',
              border: '2px solid #334155',
              boxShadow: '0 8px 32px rgba(0,0,0,0.4)',
            }}
          />
        </div>
      
        {/* Frame counter for debugging */}
        <div style={{
          position: 'absolute',
          top: '20px',
          left: '20px',
          fontSize: '12px',
          fontFamily: '"JetBrains Mono", monospace',
          color: '#475569',
          background: 'rgba(15, 23, 42, 0.8)',
          padding: '8px 12px',
          borderRadius: '6px',
          border: '1px solid #334155',
        }}>
          Frame: {frame} / {durationInFrames} | {Math.floor(frame / fps)}s / {Math.floor(durationInFrames / fps)}s
        </div>
      </AbsoluteFill>
      {captions.length > 0 && (
        <BasicCaptions
          captions={captions}
          combineTokensWithinMilliseconds={3000}
          width={900}
          name="Kinetic Word Captions"
          from={0}
          style={{ position: 'absolute', bottom: 120, translate: '510px 0px' }}
        />
      )}
    </>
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