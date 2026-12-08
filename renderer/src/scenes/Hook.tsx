import React from "react";
import { HookScene } from "../schema";
import { Kicker, SceneFrame, rise, useEnter } from "../anim";

export const Hook: React.FC<{ scene: HookScene; accent: string }> = ({ scene, accent }) => {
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
    </SceneFrame>
  );
};

const HookWord: React.FC<{ word: string; delay: number; color?: string }> = ({ word, delay, color }) => {
  const p = useEnter(delay, 14);
  return (
    <span style={{ display: "inline-block", marginRight: 26, color, ...rise(p, 80) }}>{word}</span>
  );
};
