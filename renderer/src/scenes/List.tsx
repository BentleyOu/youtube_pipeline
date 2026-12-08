import React from "react";
import { ListScene } from "../schema";
import { SceneFrame, Title, rise, useEnter } from "../anim";
import { useTheme } from "../theme";

export const List: React.FC<{ scene: ListScene; accent: string }> = ({ scene, accent }) => {
  const t = useEnter(0);
  return (
    <SceneFrame>
      <Title text={scene.title} p={t} size={68} />
      {scene.items.map((item, i) => (
        <Item key={i} n={i + 1} text={item} delay={8 + i * 10} accent={accent} />
      ))}
    </SceneFrame>
  );
};

const Item: React.FC<{ n: number; text: string; delay: number; accent: string }> = ({ n, text, delay, accent }) => {
  const theme = useTheme();
  const p = useEnter(delay);
  return (
    <div style={{ ...rise(p, 50), display: "flex", alignItems: "center", gap: 32, marginBottom: 40 }}>
      <div style={{ flex: "none", width: 96, height: 96, borderRadius: 24, background: `${accent}26`,
        border: `4px solid ${accent}`, display: "flex", alignItems: "center", justifyContent: "center",
        fontSize: 52, fontWeight: 900, color: accent }}>{n}</div>
      <div style={{ fontSize: 56, fontWeight: 700, lineHeight: 1.15, color: theme.ink }}>{text}</div>
    </div>
  );
};
