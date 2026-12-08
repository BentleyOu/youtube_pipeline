import React from "react";
import { spring, useCurrentFrame, useVideoConfig } from "remotion";
import { IllustrationScene } from "../schema";
import { SceneFrame, Title, rise, useEnter } from "../anim";
import { useTheme } from "../theme";

// The topic's key visual: a picture Claude drew for this video, revealed layer
// by layer over the first part of the beat, then kept gently alive.
export const Illustration: React.FC<{ scene: IllustrationScene; accent: string }> = ({ scene }) => {
  const theme = useTheme();
  const { durationInFrames } = useVideoConfig();
  const t = useEnter(0);
  const c = useEnter(Math.round(durationInFrames * 0.5));
  const n = Math.max(1, scene.layers.length);
  const step = Math.max(8, Math.floor((durationInFrames * 0.55) / n));
  const size = scene.title ? 760 : 860;
  return (
    <SceneFrame justify="flex-start">
      {scene.title ? <Title text={scene.title} p={t} size={66} /> : null}
      <div style={{ display: "flex", justifyContent: "center" }}>
        <svg viewBox="0 0 900 900" width={size} height={size} style={{ overflow: "visible", fontFamily: theme.font }}>
          {scene.layers.map((layer, i) => (
            <Layer key={i} markup={layer} delay={4 + i * step} index={i} />
          ))}
        </svg>
      </div>
      {scene.caption ? (
        <div style={{ ...rise(c, 30), fontSize: 44, fontWeight: 800, color: theme.ink, textAlign: "center", marginTop: 10 }}>
          {scene.caption}
        </div>
      ) : null}
    </SceneFrame>
  );
};

const Layer: React.FC<{ markup: string; delay: number; index: number }> = ({ markup, delay, index }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const p = spring({ frame: frame - delay, fps, config: { damping: 10, mass: 0.6, stiffness: 130 } });
  const float = index === 0 ? 0 : Math.sin((frame + index * 17) / 16) * 4;
  return (
    <g style={{ transformBox: "fill-box", transformOrigin: "center",
      transform: `translateY(${(1 - p) * 40 + float}px) scale(${0.6 + 0.4 * p})`, opacity: Math.min(1, p * 1.6) }}
      // Layers are sanitized to plain shapes in pipeline_core/svg_safe.py.
      dangerouslySetInnerHTML={{ __html: markup }} />
  );
};
