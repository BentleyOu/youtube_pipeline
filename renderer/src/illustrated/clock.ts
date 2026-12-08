import React from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { HostLook, Word } from "../schema";

// Scenes run inside a <Sequence>, so useCurrentFrame() restarts at 0 for each
// one. The host's lip sync needs the voiceover clock, so Short provides the
// scene's start time and the word timings here.
type Clock = { offset: number; words: Word[]; host?: HostLook };
export const ClockContext = React.createContext<Clock>({ offset: 0, words: [] });

export const useVoiceTime = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const { offset } = React.useContext(ClockContext);
  return offset + frame / fps;
};

// 0 when silent, up to 1 at the loudest part of a syllable. Word timings come
// from ElevenLabs; syllables are faked with a sine at a rate set by word length.
export const useMouthOpen = () => {
  const t = useVoiceTime();
  const { words } = React.useContext(ClockContext);
  const w = words.find((x) => t >= x.start && t < x.end);
  if (!w) return 0;
  const letters = w.text.replace(/[^a-z0-9]/gi, "").length || 1;
  const syllables = Math.max(1, Math.round(letters / 3));
  const phase = ((t - w.start) / Math.max(0.08, w.end - w.start)) * syllables * Math.PI;
  return 0.25 + 0.75 * Math.abs(Math.sin(phase));
};

export const useHostLook = () => React.useContext(ClockContext).host ?? {};
