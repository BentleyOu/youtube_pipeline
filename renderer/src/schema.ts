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

// --- Illustrated scenes (cartoon explainer style) ---------------------------

export const ICONS = [
  "card", "coin", "cash", "piggy", "plane", "hotel", "food", "lounge", "gift",
  "chip", "robot", "building", "capitol", "newspaper", "phone", "chartUp",
  "chartDown", "shield", "clock", "bulb", "globe", "warning", "house", "person",
  "scale", "handshake",
] as const;
export type IconName = (typeof ICONS)[number];

export const POSES = ["neutral", "wave", "point", "present", "think", "shrug", "celebrate", "worried"] as const;
export type Pose = (typeof POSES)[number];

export type PropItem = {
  icon: IconName;
  label?: string; // short caption under or beside the prop
  value?: string; // optional big value, e.g. "$795"
  color?: string; // palette name ("coral", "navy", ...) or CSS colour
  text?: string; // text printed on the prop itself (card name, headline)
  lottie?: string; // name in public/lottie/manifest.json; plays instead of the icon
};

export type ExplainerScene = Base & {
  type: "explainer";
  title?: string;
  pose?: Pose; // what the host does while this beat is spoken
  props: PropItem[]; // 1-3 illustrated props, revealed one by one
  flow?: boolean; // draw arrows between props (cause -> effect)
  hostSide?: "left" | "right";
};

export type VersusSide = {
  name: string; // "Amex Platinum"
  icon: IconName;
  color?: string;
  text?: string; // printed on the prop, e.g. card name
  lottie?: string; // animated prop from public/lottie, instead of the icon
  points: string[]; // 1-3 short perks or facts
};

export type VersusScene = Base & {
  type: "versus";
  title?: string;
  left: VersusSide;
  right: VersusSide;
  winner?: "left" | "right";
};

// A one-off picture drawn for this topic (the key visual). `layers` are
// sanitized inner-SVG strings on a 900x900 canvas (pipeline_core/svg_safe.py),
// revealed in order.
export type IllustrationScene = Base & {
  type: "illustration";
  title?: string;
  caption?: string;
  layers: string[];
};

export type Scene =
  | HookScene
  | BigNumberScene
  | BarChartScene
  | ComparisonScene
  | TimelineScene
  | ListScene
  | QuoteScene
  | CtaScene
  | ExplainerScene
  | VersusScene
  | IllustrationScene;

export type ShortProps = {
  title: string;
  audioSrc?: string; // file in public/ (staticFile) or an http(s) URL
  accent?: string; // CSS colour for highlights
  style?: "motion" | "illustrated"; // look of the whole video; default "motion"
  host?: HostLook; // illustrated style: the recurring presenter character
  series?: string; // series name shown as a badge, e.g. "Fine Print"
  words: Word[];
  scenes: Scene[];
};

export type HostLook = {
  shirt?: string; // palette name or CSS colour
  skin?: string;
  hair?: string;
  glasses?: boolean;
};

export const FPS = 30;
export const WIDTH = 1080;
export const HEIGHT = 1920;
