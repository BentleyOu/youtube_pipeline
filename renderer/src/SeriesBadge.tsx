import React from "react";
import { AbsoluteFill } from "remotion";
import { useEnter } from "./anim";
import { useTheme } from "./theme";

// Series name in the top-left corner, in the series' accent colour.
export const SeriesBadge: React.FC<{ name: string; accent: string }> = ({ name, accent }) => {
  const theme = useTheme();
  const p = useEnter(4);
  const outline = theme.name === "illustrated" ? `5px solid ${theme.ink}` : "none";
  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      <div style={{ position: "absolute", top: 120, left: 90, transform: `translateX(${(1 - p) * -60}px)`, opacity: p,
        background: accent, color: "#FFFFFF", border: outline, borderRadius: 999, padding: "12px 28px",
        fontFamily: theme.font, fontSize: 34, fontWeight: 900, letterSpacing: 3, textTransform: "uppercase" }}>
        {name}
      </div>
    </AbsoluteFill>
  );
};
