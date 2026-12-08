import React from "react";
import { ComparisonScene } from "../schema";
import { SceneFrame, Title, rise, useEnter } from "../anim";
import { useTheme } from "../theme";

export const Comparison: React.FC<{ scene: ComparisonScene; accent: string }> = ({ scene, accent }) => {
  const theme = useTheme();
  const t = useEnter(0);
  const l = useEnter(6);
  const r = useEnter(14);
  const vs = useEnter(10);
  const card = (side: ComparisonScene["left"], p: number, win: boolean) => (
    <div style={{ ...rise(p, 80), flex: 1, borderRadius: 32, padding: "48px 36px", minHeight: 520,
      border: `4px solid ${win ? accent : theme.line}`, background: win ? `${accent}1F` : theme.card,
      display: "flex", flexDirection: "column", justifyContent: "center" }}>
      <div style={{ fontSize: 44, fontWeight: 700, color: theme.quiet, marginBottom: 24 }}>{side.heading}</div>
      <div style={{ fontSize: 96, fontWeight: 900, color: win ? accent : theme.ink, lineHeight: 1 }}>{side.value}</div>
      {side.note ? <div style={{ fontSize: 36, fontWeight: 500, color: theme.quiet, marginTop: 24, lineHeight: 1.25 }}>{side.note}</div> : null}
    </div>
  );
  return (
    <SceneFrame>
      {scene.title ? <Title text={scene.title} p={t} size={64} /> : null}
      <div style={{ display: "flex", gap: 28, alignItems: "stretch", position: "relative" }}>
        {card(scene.left, l, scene.winner === "left")}
        {card(scene.right, r, scene.winner === "right")}
        <div style={{ position: "absolute", left: "50%", top: "50%", transform: `translate(-50%,-50%) scale(${vs})`,
          width: 110, height: 110, borderRadius: 55, background: theme.bg, border: `4px solid ${theme.line}`,
          display: "flex", alignItems: "center", justifyContent: "center", fontSize: 40, fontWeight: 900 }}>VS</div>
      </div>
    </SceneFrame>
  );
};
