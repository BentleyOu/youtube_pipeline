import React from "react";
import { BarChartScene } from "../schema";
import { SceneFrame, Title, rise, useEnter } from "../anim";
import { useTheme } from "../theme";

const fmt = (v: number) => v.toLocaleString("en-US", { maximumFractionDigits: 1 });

export const BarChart: React.FC<{ scene: BarChartScene; accent: string }> = ({ scene, accent }) => {
  const t = useEnter(0);
  const max = Math.max(...scene.bars.map((b) => b.value), 1);
  const chartH = 560;
  return (
    <SceneFrame>
      <Title text={scene.title} p={t} size={64} />
      <div style={{ display: "flex", alignItems: "flex-end", gap: 36, height: chartH + 120 }}>
        {scene.bars.map((b, i) => (
          <Bar key={i} label={b.label} value={b.value} unit={scene.unit} h={(b.value / max) * chartH}
            color={b.highlight ? accent : "rgba(255,255,255,0.28)"} delay={8 + i * 6} />
        ))}
      </div>
    </SceneFrame>
  );
};

const Bar: React.FC<{ label: string; value: number; unit?: string; h: number; color: string; delay: number }> = (
  { label, value, unit, h, color, delay },
) => {
  const theme = useTheme();
  const p = useEnter(delay, 20);
  return (
    <div style={{ flex: 1, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "flex-end", height: "100%" }}>
      <div style={{ ...rise(p, 20), fontSize: 44, fontWeight: 800, marginBottom: 14 }}>{unit ?? ""}{fmt(value * p)}</div>
      <div style={{ width: "100%", height: Math.max(h * p, 4), background: color, borderRadius: 18 }} />
      <div style={{ fontSize: 36, fontWeight: 600, color: theme.quiet, marginTop: 18, textAlign: "center" }}>{label}</div>
    </div>
  );
};
