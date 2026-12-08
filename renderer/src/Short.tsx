import React from "react";
import { AbsoluteFill, Audio, Sequence, staticFile, useVideoConfig } from "remotion";
import { ShortProps } from "./schema";
import { Background } from "./Background";
import { Captions } from "./Captions";
import { SceneView } from "./scenes";
import { theme } from "./theme";

export const Short: React.FC<ShortProps> = ({ audioSrc, accent, words, scenes }) => {
  const { fps } = useVideoConfig();
  const color = accent ?? theme.accentDefault;
  const src = audioSrc ? (/^https?:/.test(audioSrc) ? audioSrc : staticFile(audioSrc)) : null;
  return (
    <AbsoluteFill>
      <Background accent={color} />
      {scenes.map((s, i) => {
        const from = Math.round(s.start * fps);
        const dur = Math.max(1, Math.round(s.end * fps) - from);
        return (
          <Sequence key={i} name={`${i + 1}. ${s.type}`} from={from} durationInFrames={dur}>
            <SceneView scene={s} accent={color} />
          </Sequence>
        );
      })}
      <Captions words={words} accent={color} />
      {src ? <Audio src={src} /> : null}
    </AbsoluteFill>
  );
};
