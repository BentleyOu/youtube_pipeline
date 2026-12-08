// The scene list the script writer produces. Times are seconds from the start
// of the voiceover. Python validates the same shape before rendering.

export type Word = { text: string; start: number; end: number };

type Base = { start: number; end: number };

export type HookScene = Base & {
  type: "hook";
  kicker?: string; // small line above, e.g. "MONEY MATH"
  title: string; // the big hook line
  highlight?: string; // a word in title to colour with the accent
};

export type BigNumberScene = Base & {
  type: "bigNumber";
  value: number;
  prefix?: string; // "$"
  suffix?: string; // "%", " years"
  decimals?: number;
  label: string; // what the number means
};

export type BarChartScene = Base & {
  type: "barChart";
  title: string;
  unit?: string; // prefix for values, e.g. "$"
  bars: { label: string; value: number; highlight?: boolean }[];
};

export type ComparisonScene = Base & {
  type: "comparison";
  title?: string;
  left: { heading: string; value: string; note?: string };
  right: { heading: string; value: string; note?: string };
  winner?: "left" | "right";
};

export type TimelineScene = Base & {
  type: "timeline";
  title: string;
  points: { label: string; value: string }[];
};

export type ListScene = Base & {
  type: "list";
  title: string;
  items: string[];
};

export type QuoteScene = Base & {
  type: "quote";
  text: string;
  source?: string;
};

export type CtaScene = Base & {
  type: "cta";
  title: string;
  subtitle?: string;
};

export type Scene =
  | HookScene
  | BigNumberScene
  | BarChartScene
  | ComparisonScene
  | TimelineScene
  | ListScene
  | QuoteScene
  | CtaScene;

export type ShortProps = {
  title: string;
  audioSrc?: string; // file in public/ (staticFile) or an http(s) URL
  accent?: string; // CSS colour for highlights
  words: Word[];
  scenes: Scene[];
};

export const FPS = 30;
export const WIDTH = 1080;
export const HEIGHT = 1920;
