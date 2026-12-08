import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { useTheme } from "./theme";

export const Background: React.FC<{ accent: string }> = ({ accent }) => {
  const theme = useTheme();
  const frame = useCurrentFrame();
  const { durationInFrames, width } = useVideoConfig();
  const a = frame / 90;
  const progress = interpolate(frame, [0, durationInFrames - 1], [0, 1]);
  if (theme.name === "illustrated") return <PaperBackground accent={accent} a={a} progress={progress * width} />;
  return (
    <AbsoluteFill style={{ background: `linear-gradient(180deg, ${theme.bg} 0%, ${theme.bg2} 100%)` }}>
      <AbsoluteFill style={{
        backgroundImage: `linear-gradient(${theme.line} 1px, transparent 1px), linear-gradient(90deg, ${theme.line} 1px, transparent 1px)`,
        backgroundSize: "90px 90px", backgroundPosition: `0 ${(frame * 0.6) % 90}px`, opacity: 0.35 }} />
      <div style={{ position: "absolute", width: 900, height: 900, borderRadius: 450, filter: "blur(140px)",
        background: accent, opacity: 0.18, left: 300 + 160 * Math.sin(a), top: 200 + 120 * Math.cos(a * 0.8) }} />
      <div style={{ position: "absolute", width: 700, height: 700, borderRadius: 350, filter: "blur(140px)",
        background: "#5B7CFF", opacity: 0.16, left: -200 + 140 * Math.cos(a * 0.7), top: 1000 + 160 * Math.sin(a * 0.6) }} />
      <div style={{ position: "absolute", top: 0, left: 0, height: 10, width: width * progress, background: accent }} />
    </AbsoluteFill>
  );
};

// Warm paper with slow-drifting flat shapes and a dotted texture.
const SHAPES = [
  { x: -120, y: 120, r: 260, c: "#FFD9A8" },
  { x: 820, y: 420, r: 220, c: "#CDEBE6" },
  { x: -60, y: 1300, r: 300, c: "#FFE1D6" },
  { x: 760, y: 1560, r: 260, c: "#E3DCF7" },
];
const PaperBackground: React.FC<{ accent: string; a: number; progress: number }> = ({ accent, a, progress }) => {
  const theme = useTheme();
  return (
    <AbsoluteFill style={{ background: `linear-gradient(180deg, ${theme.bg} 0%, ${theme.bg2} 100%)` }}>
      {SHAPES.map((s, i) => (
        <div key={i} style={{ position: "absolute", width: s.r * 2, height: s.r * 2, borderRadius: "46% 54% 52% 48%",
          background: s.c, left: s.x + 24 * Math.sin(a + i), top: s.y + 18 * Math.cos(a * 0.8 + i),
          transform: `rotate(${a * 6 + i * 40}deg)` }} />
      ))}
      <AbsoluteFill style={{ backgroundImage: `radial-gradient(${theme.line} 3px, transparent 3.5px)`,
        backgroundSize: "44px 44px", opacity: 0.55 }} />
      <div style={{ position: "absolute", top: 0, left: 0, height: 14, width: progress, background: accent,
        borderBottom: "4px solid #1F1B2D" }} />
    </AbsoluteFill>
  );
};
