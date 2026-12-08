import React from "react";
import { loadFont } from "@remotion/google-fonts/Inter";

const { fontFamily } = loadFont("normal", {
  weights: ["500", "700", "900"],
  subsets: ["latin"],
});

export type Theme = {
  name: "motion" | "illustrated";
  font: string;
  bg: string;
  bg2: string;
  ink: string;
  quiet: string;
  line: string;
  card: string; // fill behind cards and panels
  accentDefault: string;
  warn: string;
  captionShadow: string;
};

// Dark motion-graphics look (the original style).
export const theme: Theme = {
  name: "motion",
  font: fontFamily,
  bg: "#0B1020",
  bg2: "#141B33",
  ink: "#FFFFFF",
  quiet: "rgba(255,255,255,0.62)",
  line: "rgba(255,255,255,0.14)",
  card: "rgba(255,255,255,0.04)",
  accentDefault: "#3DDC97",
  warn: "#FF6B6B",
  captionShadow: "0 6px 0 rgba(0,0,0,0.55), 0 0 24px rgba(0,0,0,0.6)",
};

// Warm paper, flat colour and thick ink outlines: the cartoon explainer look.
export const illustrated: Theme = {
  name: "illustrated",
  font: fontFamily,
  bg: "#F7F0E3",
  bg2: "#EFE4D0",
  ink: "#1F1B2D",
  quiet: "rgba(31,27,45,0.62)",
  line: "rgba(31,27,45,0.16)",
  card: "#FFFFFF",
  accentDefault: "#FF6B4A",
  warn: "#E5484D",
  captionShadow:
    "-4px -4px 0 #fff, 4px -4px 0 #fff, -4px 4px 0 #fff, 4px 4px 0 #fff, 0 6px 0 #fff, 0 10px 0 rgba(31,27,45,0.25)",
};

// Flat palette for illustrated props and the host. Pick by name in scene JSON.
export const palette = {
  ink: "#1F1B2D",
  paper: "#F7F0E3",
  white: "#FFFFFF",
  coral: "#FF6B4A",
  teal: "#1FB5A8",
  mustard: "#FFC23D",
  navy: "#2A3A73",
  sky: "#7CC6FE",
  green: "#3DBE6B",
  red: "#E5484D",
  purple: "#8B6CF0",
  gold: "#D9A94A",
  silver: "#C9CED6",
  blue: "#2F6FE4",
  skin: "#F2C29B",
  skinShade: "#E0A77E",
  hair: "#2B2233",
};
export type PaletteName = keyof typeof palette;
export const colorOf = (c: string | undefined, fallback: string): string =>
  c ? (palette as Record<string, string>)[c] ?? c : fallback;

const ThemeContext = React.createContext<Theme>(theme);
export const ThemeProvider = ThemeContext.Provider;
export const useTheme = () => React.useContext(ThemeContext);
export const themeFor = (style?: string): Theme => (style === "illustrated" ? illustrated : theme);

// Safe area for 1080x1920 Shorts: keep scene content out of the top 220px,
// the caption band, and the bottom 420px where YouTube draws its UI.
export const layout = {
  sideMargin: 90,
  sceneTop: 260,
  sceneBottom: 1180,
  captionTop: 1260,
};
