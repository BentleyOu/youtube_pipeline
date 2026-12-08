import React, { useMemo } from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { Word } from "./schema";
import { layout, theme } from "./theme";

type Page = { start: number; end: number; words: Word[] };

// Up to 3 words per page; break early at sentence punctuation or a pause.
export const toPages = (words: Word[], maxWords = 3): Page[] => {
  const pages: Page[] = [];
  let cur: Word[] = [];
  const flush = () => {
    if (cur.length) pages.push({ start: cur[0].start, end: cur[cur.length - 1].end, words: cur });
    cur = [];
  };
  words.forEach((w, i) => {
    cur.push(w);
    const next = words[i + 1];
    const pause = next ? next.start - w.end > 0.35 : true;
    if (cur.length >= maxWords || /[.!?,:;]$/.test(w.text) || pause) flush();
  });
  flush();
  // Hold each page until the next one starts so captions don't flicker off.
  pages.forEach((p, i) => { if (pages[i + 1]) p.end = Math.max(p.end, pages[i + 1].start); });
  return pages;
};

export const Captions: React.FC<{ words: Word[]; accent: string }> = ({ words, accent }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const pages = useMemo(() => toPages(words), [words]);
  const page = pages.find((p) => t >= p.start && t < p.end + 0.15);
  if (!page) return null;
  return (
    <AbsoluteFill style={{ top: layout.captionTop, height: 260, left: 70, right: 70, width: "auto",
      display: "flex", flexDirection: "row", flexWrap: "wrap", justifyContent: "center", alignContent: "flex-start",
      fontFamily: theme.font, fontSize: 84, fontWeight: 900, textTransform: "uppercase", lineHeight: 1.15 }}>
      {page.words.map((w, i) => {
        const active = t >= w.start && t < w.end + 0.05;
        const pop = active ? Math.min(1, (t - w.start) * 12) : 0;
        return (
          <span key={i} style={{ margin: "0 14px", color: active ? accent : theme.ink,
            transform: `scale(${1 + 0.08 * pop})`, display: "inline-block",
            textShadow: "0 6px 0 rgba(0,0,0,0.55), 0 0 24px rgba(0,0,0,0.6)" }}>
            {w.text.replace(/[,.;:]$/, "")}
          </span>
        );
      })}
    </AbsoluteFill>
  );
};
