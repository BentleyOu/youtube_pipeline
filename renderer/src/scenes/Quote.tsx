import React from "react";
import { QuoteScene } from "../schema";
import { SceneFrame, rise, useEnter } from "../anim";
import { useTheme } from "../theme";

export const Quote: React.FC<{ scene: QuoteScene; accent: string }> = ({ scene, accent }) => {
  const theme = useTheme();
  const p = useEnter(0);
  const s = useEnter(14);
  return (
    <SceneFrame>
      <div style={{ ...rise(p, 30), fontSize: 220, fontWeight: 900, color: accent, lineHeight: 0.6, height: 120 }}>“</div>
      <div style={{ ...rise(p, 50), fontSize: 76, fontWeight: 800, lineHeight: 1.15 }}>{scene.text}</div>
      {scene.source ? (
        <div style={{ ...rise(s, 30), fontSize: 40, fontWeight: 600, color: theme.quiet, marginTop: 40 }}>— {scene.source}</div>
      ) : null}
    </SceneFrame>
  );
};
