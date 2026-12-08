import React from "react";
import { CalculateMetadataFunction, Composition } from "remotion";
import { FPS, HEIGHT, ShortProps, WIDTH } from "./schema";
import { Short } from "./Short";
import sample from "../sample/rule-of-72.json";
import illustratedSample from "../sample/amex-vs-sapphire.json";

// Length = the later of the last scene and the last spoken word, plus a short tail.
const calculateMetadata: CalculateMetadataFunction<ShortProps> = ({ props }) => {
  const lastScene = Math.max(0, ...props.scenes.map((s) => s.end));
  const lastWord = Math.max(0, ...props.words.map((w) => w.end));
  return { durationInFrames: Math.ceil((Math.max(lastScene, lastWord) + 0.4) * FPS) };
};

export const RemotionRoot: React.FC = () => (
  <>
  <Composition
    id="Short"
    component={Short}
    durationInFrames={FPS * 60}
    fps={FPS}
    width={WIDTH}
    height={HEIGHT}
    defaultProps={sample as ShortProps}
    calculateMetadata={calculateMetadata}
  />
  <Composition
    id="IllustratedSample"
    component={Short}
    durationInFrames={FPS * 60}
    fps={FPS}
    width={WIDTH}
    height={HEIGHT}
    defaultProps={illustratedSample as ShortProps}
    calculateMetadata={calculateMetadata}
  />
  </>
);
