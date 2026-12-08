import React from "react";
import { Scene } from "../schema";
import { Hook } from "./Hook";
import { BigNumber } from "./BigNumber";
import { BarChart } from "./BarChart";
import { Comparison } from "./Comparison";
import { Timeline } from "./Timeline";
import { List } from "./List";
import { Quote } from "./Quote";
import { Cta } from "./Cta";
import { Explainer } from "./Explainer";
import { Versus } from "./Versus";
import { Illustration } from "./Illustration";

export const SceneView: React.FC<{ scene: Scene; accent: string }> = ({ scene, accent }) => {
  switch (scene.type) {
    case "hook": return <Hook scene={scene} accent={accent} />;
    case "bigNumber": return <BigNumber scene={scene} accent={accent} />;
    case "barChart": return <BarChart scene={scene} accent={accent} />;
    case "comparison": return <Comparison scene={scene} accent={accent} />;
    case "timeline": return <Timeline scene={scene} accent={accent} />;
    case "list": return <List scene={scene} accent={accent} />;
    case "quote": return <Quote scene={scene} accent={accent} />;
    case "cta": return <Cta scene={scene} accent={accent} />;
    case "explainer": return <Explainer scene={scene} accent={accent} />;
    case "versus": return <Versus scene={scene} accent={accent} />;
    case "illustration": return <Illustration scene={scene} accent={accent} />;
  }
};
