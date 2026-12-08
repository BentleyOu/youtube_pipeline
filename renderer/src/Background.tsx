import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { theme } from "./theme";

export const Background: React.FC<{ accent: string }> = ({ accent }) => {
  const frame = useCurrentFrame();
  const { durationInFrames, width } = useVideoConfig();
  const a = frame / 90;
  const progress = interpolate(frame, [0, durationInFrames - 1], [0, 1]);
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
