import React from "react";
import { TimelineScene } from "../schema";
import { SceneFrame, Title, rise, useEnter } from "../anim";
import { useTheme } from "../theme";

export const Timeline: React.FC<{ scene: TimelineScene; accent: string }> = ({ scene, accent }) => {
  const theme = useTheme();
  const t = useEnter(0);
  const n = scene.points.length;
  const line = useEnter(6, 30);
  return (
    <SceneFrame>
      <Title text={scene.title} p={t} size={64} />
      <div style={{ position: "relative", paddingLeft: 70 }}>
        <div style={{ position: "absolute", left: 22, top: 20, width: 6, borderRadius: 3, background: theme.line,
          height: `calc(${line * 100}% - 40px)` }} />
        {scene.points.map((pt, i) => (
          <Point key={i} label={pt.label} value={pt.value} delay={10 + i * 8} accent={accent} last={i === n - 1} />
        ))}
      </div>
    </SceneFrame>
  );
};

const Point: React.FC<{ label: string; value: string; delay: number; accent: string; last: boolean }> = (
  { label, value, delay, accent, last },
) => {
  const theme = useTheme();
  const p = useEnter(delay);
  return (
    <div style={{ ...rise(p, 40), position: "relative", marginBottom: 56 }}>
      <div style={{ position: "absolute", left: -62, top: 14, width: 34, height: 34, borderRadius: 17,
        background: last ? accent : theme.bg, border: `6px solid ${last ? accent : theme.ink}` }} />
      <div style={{ fontSize: 40, fontWeight: 600, color: theme.quiet }}>{label}</div>
      <div style={{ fontSize: 72, fontWeight: 900, color: last ? accent : theme.ink, lineHeight: 1.1 }}>{value}</div>
    </div>
  );
};
