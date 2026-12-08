import React from "react";
import { spring, useCurrentFrame, useVideoConfig } from "remotion";
import { VersusScene, VersusSide } from "../schema";
import { SceneFrame, Title, useEnter } from "../anim";
import { colorOf, palette, useTheme } from "../theme";
import { Icon } from "../illustrated/Icons";
import { LottieProp } from "../illustrated/LottieProp";

// Two illustrated items face off; their points tick in one by one, then the
// winner (if any) gets a crown.
export const Versus: React.FC<{ scene: VersusScene; accent: string }> = ({ scene, accent }) => {
  const { durationInFrames } = useVideoConfig();
  const t = useEnter(0);
  const vs = useEnter(12, 8);
  const n = Math.max(scene.left.points.length, scene.right.points.length, 1);
  const step = Math.max(8, Math.floor((durationInFrames * 0.6) / (n * 2)));
  const crownAt = 14 + n * 2 * step;
  return (
    <SceneFrame justify="flex-start">
      {scene.title ? <Title text={scene.title} p={t} size={66} /> : null}
      <div style={{ display: "flex", gap: 34, position: "relative", alignItems: "stretch" }}>
        <Column side={scene.left} enter={4} step={step} offset={0} win={scene.winner === "left"} crownAt={crownAt} accent={accent} tilt={-6} />
        <Column side={scene.right} enter={10} step={step} offset={step} win={scene.winner === "right"} crownAt={crownAt} accent={accent} tilt={6} />
        <div style={{ position: "absolute", left: "50%", top: 150, transform: `translate(-50%,-50%) scale(${vs}) rotate(-8deg)`,
          width: 120, height: 120, borderRadius: 60, background: palette.mustard, border: `6px solid ${palette.ink}`,
          boxShadow: `0 8px 0 ${palette.ink}`, display: "flex", alignItems: "center", justifyContent: "center",
          fontSize: 46, fontWeight: 900, color: palette.ink }}>VS</div>
      </div>
    </SceneFrame>
  );
};

const Column: React.FC<{
  side: VersusSide; enter: number; step: number; offset: number; win: boolean; crownAt: number; accent: string; tilt: number;
}> = ({ side, enter, step, offset, win, crownAt, accent, tilt }) => {
  const theme = useTheme();
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const p = spring({ frame: frame - enter, fps, config: { damping: 11, mass: 0.7 } });
  const crown = win ? spring({ frame: frame - crownAt, fps, config: { damping: 8, mass: 0.6 } }) : 0;
  const float = Math.sin((frame + enter * 7) / 15) * 7;
  return (
    <div style={{ flex: 1, minWidth: 0, display: "flex", flexDirection: "column", alignItems: "center",
      opacity: Math.min(1, p * 2), transform: `translateY(${(1 - p) * 120}px)` }}>
      <div style={{ position: "relative", height: 270, display: "flex", alignItems: "center" }}>
        {side.lottie ? (
          <LottieProp name={side.lottie} size={270} style={{ transform: `translateY(${float}px)` }} />
        ) : (
          <Icon name={side.icon} color={side.color ? colorOf(side.color, side.color) : undefined} text={side.text}
            size={300} style={{ transform: `rotate(${tilt + Math.sin(frame / 20) * 2}deg) translateY(${float}px)` }} />
        )}
        {win ? (
          <svg viewBox="0 0 120 80" width={150} height={100} style={{ position: "absolute", left: "50%", top: -28,
            transform: `translateX(-50%) scale(${crown}) rotate(${(1 - crown) * -30}deg)` }}>
            <path d="M 10 70 L 6 18 L 36 40 L 60 8 L 84 40 L 114 18 L 110 70 Z" fill={palette.mustard}
              stroke={palette.ink} strokeWidth={7} strokeLinejoin="round" />
          </svg>
        ) : null}
      </div>
      <div style={{ fontSize: 46, fontWeight: 900, color: theme.ink, textAlign: "center", lineHeight: 1.05, margin: "10px 0 22px" }}>
        {side.name}
      </div>
      <div style={{ alignSelf: "stretch", background: theme.card, borderRadius: 28, padding: "22px 22px 10px",
        border: `6px solid ${win && crown > 0.5 ? accent : palette.ink}`, boxShadow: `0 10px 0 ${palette.ink}` }}>
        {side.points.slice(0, 3).map((pt, i) => (
          <Point key={i} text={pt} delay={enter + 16 + offset + i * step * 2} />
        ))}
      </div>
    </div>
  );
};

const Point: React.FC<{ text: string; delay: number }> = ({ text, delay }) => {
  const theme = useTheme();
  const p = useEnter(delay, 12);
  return (
    <div style={{ display: "flex", gap: 14, alignItems: "flex-start", marginBottom: 16, opacity: p,
      transform: `translateX(${(1 - p) * 40}px)` }}>
      <svg viewBox="0 0 40 40" width={40} height={40} style={{ flexShrink: 0, marginTop: 2, transform: `scale(${p})` }}>
        <circle cx={20} cy={20} r={17} fill={palette.green} stroke={palette.ink} strokeWidth={4} />
        <path d="M 12 20 L 18 26 L 28 14" fill="none" stroke="#FFFFFF" strokeWidth={5} strokeLinecap="round" strokeLinejoin="round" />
      </svg>
      <div style={{ fontSize: 36, fontWeight: 700, color: theme.ink, lineHeight: 1.15 }}>{text}</div>
    </div>
  );
};
