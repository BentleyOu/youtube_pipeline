import React from "react";
import { useCurrentFrame } from "remotion";
import { CtaScene } from "../schema";
import { SceneFrame, rise, useEnter } from "../anim";
import { useTheme } from "../theme";
import { Host } from "../illustrated/Host";

export const Cta: React.FC<{ scene: CtaScene; accent: string }> = ({ scene, accent }) => {
  const theme = useTheme();
  const frame = useCurrentFrame();
  const p = useEnter(0);
  const b = useEnter(10, 12);
  const pulse = 1 + 0.03 * Math.sin(frame / 6);
  // Skip the button when the CTA text already asks for the follow.
  const showButton = !/follow|subscribe/i.test(`${scene.title} ${scene.subtitle ?? ""}`);
  return (
    <SceneFrame>
      <div style={{ ...rise(p), fontSize: 92, fontWeight: 900, lineHeight: 1.08 }}>{scene.title}</div>
      {scene.subtitle ? (
        <div style={{ ...rise(p, 40), fontSize: 48, fontWeight: 600, color: theme.quiet, marginTop: 32 }}>{scene.subtitle}</div>
      ) : null}
      {showButton ? <div style={{ marginTop: 72, alignSelf: "flex-start", transform: `scale(${b * pulse})`, background: accent,
        color: theme.bg, borderRadius: 999, padding: "28px 56px", fontSize: 52, fontWeight: 900 }}>Follow for more</div> : null}
      {theme.name === "illustrated" ? (
        <div style={{ alignSelf: "center", marginTop: 40 }}><Host pose="celebrate" height={400} delay={6} /></div>
      ) : null}
    </SceneFrame>
  );
};
