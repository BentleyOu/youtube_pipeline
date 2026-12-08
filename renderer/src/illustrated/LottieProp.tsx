import React, { useEffect, useState } from "react";
import { cancelRender, continueRender, delayRender, staticFile } from "remotion";
import { Lottie, LottieAnimationData } from "@remotion/lottie";

// A looping Lottie animation from public/lottie/<name>.json (see manifest.json
// and scripts/add_lottie.py), sized like an Icon so it can stand in for one.
export const LottieProp: React.FC<{ name: string; size: number; style?: React.CSSProperties }> = ({ name, size, style }) => {
  const [handle] = useState(() => delayRender(`Loading Lottie ${name}`));
  const [data, setData] = useState<LottieAnimationData | null>(null);
  useEffect(() => {
    fetch(staticFile(`lottie/${name}.json`))
      .then((r) => {
        if (!r.ok) throw new Error(`Lottie ${name}: HTTP ${r.status}`);
        return r.json();
      })
      .then((json) => {
        setData(json);
        continueRender(handle);
      })
      .catch((err) => cancelRender(err));
  }, [handle, name]);
  if (!data) return null;
  return (
    <div style={{ width: size, height: size, flexShrink: 0, ...style }}>
      <Lottie animationData={data} loop style={{ width: "100%", height: "100%" }} />
    </div>
  );
};
