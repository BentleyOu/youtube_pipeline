import React from "react";
import { HookScene } from "../schema";
import { Kicker, SceneFrame, rise, useEnter } from "../anim";
import { useTheme } from "../theme";
import { Host } from "../illustrated/Host";

export const Hook: React.FC<{ scene: HookScene; accent: string }> = ({ scene, accent }) => {
  const theme = useTheme();
  const k = useEnter(0);
  const words = scene.title.split(" ");
  const hl = scene.highlight?.toLowerCase().replace(/[^\w$%]/g, "");
  return (
    <SceneFrame>
      {scene.kicker ? <Kicker text={scene.kicker} accent={accent} p={k} /> : null}
      <div style={{ fontSize: 104, fontWeight: 900, lineHeight: 1.04 }}>
        {words.map((w, i) => (
          <HookWord key={i} word={w} delay={4 + i * 3}
            color={hl && w.toLowerCase().replace(/[^\w$%]/g, "") === hl ? accent : undefined} />
        ))}
      </div>
      {theme.name === "illustrated" ? (
        <div style={{ alignSelf: "center", marginTop: 24 }}>
          <Host pose="wave" height={words.length > 6 ? 360 : 440} delay={8} />
        </div>
      ) : null}
    </SceneFrame>
  );
};

const HookWord: React.FC<{ word: string; delay: number; color?: string }> = ({ word, delay, color }) => {
  const p = useEnter(delay, 14);
  return (
    <span style={{ display: "inline-block", marginRight: 26, color, ...rise(p, 80) }}>{word}</span>
  );
};
