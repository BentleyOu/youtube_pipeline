import React from "react";
import { interpolate, useCurrentFrame, Easing } from "remotion";
import { BigNumberScene } from "../schema";
import { SceneFrame, rise, useEnter } from "../anim";
import { useTheme } from "../theme";

export const BigNumber: React.FC<{ scene: BigNumberScene; accent: string }> = ({ scene, accent }) => {
  const theme = useTheme();
  const frame = useCurrentFrame();
  const p = useEnter(0);
  const label = useEnter(12);
  const count = interpolate(frame, [0, 36], [0, scene.value], {
    extrapolateRight: "clamp",
    easing: Easing.out(Easing.cubic),
  });
  const shown = count.toLocaleString("en-US", {
    minimumFractionDigits: scene.decimals ?? 0,
    maximumFractionDigits: scene.decimals ?? 0,
  });
  const text = `${scene.prefix ?? ""}${shown}${scene.suffix ?? ""}`;
  const size = text.length > 9 ? 150 : text.length > 6 ? 190 : 240;
  return (
    <SceneFrame>
      <div style={{ ...rise(p, 40), fontSize: size, fontWeight: 900, color: accent, lineHeight: 1,
        textShadow: `0 0 60px ${accent}55`, fontVariantNumeric: "tabular-nums" }}>
        {text}
      </div>
      <div style={{ ...rise(label, 40), fontSize: 56, fontWeight: 700, marginTop: 40, color: theme.ink, lineHeight: 1.2 }}>
        {scene.label}
      </div>
    </SceneFrame>
  );
};
