import React from "react";
import { AbsoluteFill, Audio, Sequence, staticFile, useVideoConfig } from "remotion";
import { ShortProps } from "./schema";
import { Background } from "./Background";
import { Captions } from "./Captions";
import { SeriesBadge } from "./SeriesBadge";
import { SceneView } from "./scenes";
import { ThemeProvider, themeFor } from "./theme";
import { ClockContext } from "./illustrated/clock";

export const Short: React.FC<ShortProps> = ({ audioSrc, accent, words, scenes, style, host, series }) => {
  const { fps } = useVideoConfig();
  const theme = themeFor(style);
  const color = accent ?? theme.accentDefault;
  const src = audioSrc ? (/^https?:/.test(audioSrc) ? audioSrc : staticFile(audioSrc)) : null;
  return (
    <ThemeProvider value={theme}>
    <AbsoluteFill>
      <Background accent={color} />
      {scenes.map((s, i) => {
        const from = Math.round(s.start * fps);
        const dur = Math.max(1, Math.round(s.end * fps) - from);
        return (
          <Sequence key={i} name={`${i + 1}. ${s.type}`} from={from} durationInFrames={dur}>
            <ClockContext.Provider value={{ offset: from / fps, words, host }}>
              <SceneView scene={s} accent={color} />
            </ClockContext.Provider>
          </Sequence>
        );
      })}
      {series ? <SeriesBadge name={series} accent={color} /> : null}
      <Captions words={words} accent={color} />
      {src ? <Audio src={src} /> : null}
    </AbsoluteFill>
    </ThemeProvider>
  );
};
