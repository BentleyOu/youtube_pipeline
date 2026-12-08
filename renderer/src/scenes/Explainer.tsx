import React from "react";
import { spring, useCurrentFrame, useVideoConfig } from "remotion";
import { ExplainerScene, PropItem } from "../schema";
import { SceneFrame, Title, useEnter } from "../anim";
import { colorOf, palette, useTheme } from "../theme";
import { Host } from "../illustrated/Host";
import { Icon } from "../illustrated/Icons";
import { LottieProp } from "../illustrated/LottieProp";

// The host stands beside 1-3 illustrated props that pop in one at a time over
// the first part of the beat, so each lands roughly as the narration names it.
export const Explainer: React.FC<{ scene: ExplainerScene; accent: string }> = ({ scene, accent }) => {
  const { durationInFrames } = useVideoConfig();
  const t = useEnter(0);
  const props = scene.props.slice(0, 3);
  const side = scene.hostSide ?? "left";
  const step = Math.max(10, Math.floor((durationInFrames * 0.55) / Math.max(1, props.length)));
  const host = (
    <div style={{ width: 330, display: "flex", justifyContent: "center", alignItems: "flex-end", flexShrink: 0 }}>
      <Host pose={scene.pose ?? "present"} height={props.length === 1 ? 560 : 600}
        facing={side === "left" ? "right" : "left"} />
    </div>
  );
  return (
    <SceneFrame justify="flex-start">
      {scene.title ? <Title text={scene.title} p={t} size={66} /> : null}
      <div style={{ flex: 1, display: "flex", flexDirection: side === "left" ? "row" : "row-reverse",
        alignItems: "flex-end", gap: 10, paddingBottom: 10 }}>
        {host}
        <div style={{ flex: 1, alignSelf: "stretch", display: "flex", flexDirection: "column",
          justifyContent: "center", gap: scene.flow ? 0 : 26 }}>
          {props.map((p, i) => (
            <React.Fragment key={i}>
              {scene.flow && i > 0 ? <FlowArrow delay={6 + i * step - 4} /> : null}
              <PropCard item={p} delay={6 + i * step} count={props.length} accent={accent} index={i} />
            </React.Fragment>
          ))}
        </div>
      </div>
    </SceneFrame>
  );
};

const PropCard: React.FC<{ item: PropItem; delay: number; count: number; accent: string; index: number }> = ({
  item, delay, count, accent, index,
}) => {
  const theme = useTheme();
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const pop = spring({ frame: frame - delay, fps, config: { damping: 9, mass: 0.6, stiffness: 140 } });
  const float = Math.sin((frame + index * 20) / 14) * 6;
  const wobble = (1 - Math.min(1, pop)) * (index % 2 ? 10 : -10);
  const color = item.color ? colorOf(item.color, item.color) : undefined;
  const solo = count === 1;
  const iconSize = solo ? 330 : count === 2 ? 190 : 150;
  return (
    <div style={{
      transform: `scale(${pop}) rotate(${wobble}deg) translateY(${float}px)`,
      opacity: Math.min(1, pop * 2),
      background: theme.card, border: `6px solid ${palette.ink}`, borderRadius: 30,
      boxShadow: `0 10px 0 ${palette.ink}`,
      padding: solo ? "28px 24px 34px" : "18px 22px",
      display: "flex", flexDirection: solo ? "column" : "row", alignItems: "center", gap: solo ? 10 : 18,
    }}>
      {item.lottie ? <LottieProp name={item.lottie} size={iconSize} />
        : <Icon name={item.icon} color={color} text={item.text} size={iconSize} />}
      <div style={{ display: "flex", flexDirection: "column", textAlign: solo ? "center" : "left", minWidth: 0 }}>
        {item.value ? (
          <div style={{ fontSize: solo ? 96 : count === 2 ? 66 : 54, fontWeight: 900, color: accent, lineHeight: 1 }}>
            {item.value}
          </div>
        ) : null}
        {item.label ? (
          <div style={{ fontSize: solo ? 46 : count === 2 ? 40 : 34, fontWeight: 800, color: theme.ink,
            lineHeight: 1.12, marginTop: item.value ? 8 : 0 }}>
            {item.label}
          </div>
        ) : null}
      </div>
    </div>
  );
};

const FlowArrow: React.FC<{ delay: number }> = ({ delay }) => {
  const p = useEnter(delay, 12);
  return (
    <div style={{ display: "flex", justifyContent: "center", height: 70, opacity: p }}>
      <svg viewBox="0 0 60 70" width={60} height={70 * p} preserveAspectRatio="xMidYMin meet">
        <path d="M 30 6 L 30 52 M 12 36 L 30 56 L 48 36" fill="none" stroke={palette.ink} strokeWidth={9}
          strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    </div>
  );
};
