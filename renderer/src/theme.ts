import { loadFont } from "@remotion/google-fonts/Inter";

const { fontFamily } = loadFont("normal", {
  weights: ["500", "700", "900"],
  subsets: ["latin"],
});

export const theme = {
  font: fontFamily,
  bg: "#0B1020",
  bg2: "#141B33",
  ink: "#FFFFFF",
  quiet: "rgba(255,255,255,0.62)",
  line: "rgba(255,255,255,0.14)",
  accentDefault: "#3DDC97",
  warn: "#FF6B6B",
};

// Safe area for 1080x1920 Shorts: keep scene content out of the top 220px,
// the caption band, and the bottom 420px where YouTube draws its UI.
export const layout = {
  sideMargin: 90,
  sceneTop: 260,
  sceneBottom: 1180,
  captionTop: 1260,
};
