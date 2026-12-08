import React from "react";
import {
  AbsoluteFill,
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { layout, useTheme } from "./theme";

// Spring from 0 to 1, starting `delay` frames into the current Sequence.
export const useEnter = (delay = 0, damping = 18) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return spring({ frame: frame - delay, fps, config: { damping, mass: 0.7 } });
};

// 1 while the scene is on screen, easing to 0 over the last `frames` frames.
export const useExit = (frames = 8) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  return interpolate(
    frame,
    [durationInFrames - frames, durationInFrames],
    [1, 0],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" },
  );
};

// Slow push-in so a held scene never sits perfectly still.
export const useDrift = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  return interpolate(frame, [0, durationInFrames], [1, 1.04]);
};

export const rise = (p: number, px = 60): React.CSSProperties => ({
  opacity: p,
  transform: `translateY(${(1 - p) * px}px)`,
});

// Frame for every scene: safe-area box, exit fade, slow drift.
export const SceneFrame: React.FC<{
  children: React.ReactNode;
  justify?: React.CSSProperties["justifyContent"];
}> = ({ children, justify = "center" }) => {
  const theme = useTheme();
  const exit = useExit();
  const drift = useDrift();
  return (
    <AbsoluteFill
      style={{
        top: layout.sceneTop,
        height: layout.sceneBottom - layout.sceneTop,
        left: layout.sideMargin,
        right: layout.sideMargin,
        width: "auto",
        display: "flex",
        flexDirection: "column",
        justifyContent: justify,
        opacity: exit,
        transform: `scale(${drift})`,
        fontFamily: theme.font,
        color: theme.ink,
      }}
    >
      {children}
    </AbsoluteFill>
  );
};

export const Kicker: React.FC<{ text: string; accent: string; p: number }> = ({
  text,
  accent,
  p,
}) => (
  <div
    style={{
      ...rise(p, 30),
      fontSize: 40,
      fontWeight: 700,
      letterSpacing: 6,
      textTransform: "uppercase",
      color: accent,
      marginBottom: 28,
    }}
  >
    {text}
  </div>
);

export const Title: React.FC<{ text: string; p: number; size?: number }> = ({
  text,
  p,
  size = 76,
}) => (
  <div
    style={{
      ...rise(p),
      fontSize: size,
      fontWeight: 900,
      lineHeight: 1.08,
      marginBottom: 56,
    }}
  >
    {text}
  </div>
);
