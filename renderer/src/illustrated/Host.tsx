import React from "react";
import { spring, useCurrentFrame, useVideoConfig } from "remotion";
import { Pose } from "../schema";
import { colorOf, palette } from "../theme";
import { useHostLook, useMouthOpen, useVoiceTime } from "./clock";

// The channel's recurring presenter: a flat cartoon character drawn in SVG.
// Arms are two-segment rigs posed by angle; the mouth follows the voiceover's
// word timings; eyes blink; the body bobs so a held shot never freezes.

type ArmPose = [number, number]; // [upper, fore] in degrees from straight down; + = away from body
type PoseDef = { l: ArmPose; r: ArmPose; brow: number; worried?: boolean; lift?: number };

const POSE: Record<Pose, PoseDef> = {
  neutral: { l: [12, 6], r: [12, 6], brow: 0 },
  wave: { l: [12, 6], r: [150, 172], brow: 4 },
  point: { l: [12, 6], r: [84, 92], brow: 2 },
  present: { l: [12, 6], r: [48, 104], brow: 3 },
  think: { l: [12, 6], r: [-12, -158], brow: -3 },
  shrug: { l: [42, 112], r: [42, 112], brow: 8, lift: 8 },
  celebrate: { l: [158, 176], r: [158, 176], brow: 8 },
  worried: { l: [-14, -160], r: [-14, -160], brow: 6, worried: true },
};

const INK = palette.ink;
const L1 = 84;
const L2 = 80;
const rad = (d: number) => (d * Math.PI) / 180;

const Arm: React.FC<{ sx: number; sy: number; side: 1 | -1; a: ArmPose; color: string; skin: string }> = ({
  sx, sy, side, a, color, skin,
}) => {
  const ex = sx + side * L1 * Math.sin(rad(a[0]));
  const ey = sy + L1 * Math.cos(rad(a[0]));
  const hx = ex + side * L2 * Math.sin(rad(a[1]));
  const hy = ey + L2 * Math.cos(rad(a[1]));
  const d = `M ${sx} ${sy} L ${ex} ${ey} L ${hx} ${hy}`;
  return (
    <g>
      <path d={d} stroke={INK} strokeWidth={38} strokeLinecap="round" strokeLinejoin="round" fill="none" />
      <path d={d} stroke={color} strokeWidth={26} strokeLinecap="round" strokeLinejoin="round" fill="none" />
      <circle cx={hx} cy={hy} r={18} fill={skin} stroke={INK} strokeWidth={6} />
    </g>
  );
};

const mix = (a: number, b: number, p: number) => a + (b - a) * p;

export const Host: React.FC<{
  pose?: Pose;
  height?: number;
  facing?: "right" | "left";
  delay?: number;
}> = ({ pose = "neutral", height = 560, facing = "right", delay = 0 }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = useVoiceTime();
  const open = useMouthOpen();
  const look = useHostLook();
  const shirt = colorOf(look.shirt, palette.teal);
  const skin = colorOf(look.skin, palette.skin);
  const hair = colorOf(look.hair, palette.hair);
  const glasses = look.glasses ?? true;

  const enter = spring({ frame: frame - delay, fps, config: { damping: 14, mass: 0.8 } });
  const strike = spring({ frame: frame - delay - 6, fps, config: { damping: 11, mass: 0.6 } });
  const target = POSE[pose];
  const base = POSE.neutral;
  const arm = (side: "l" | "r"): ArmPose => {
    const a: ArmPose = [mix(base[side][0], target[side][0], strike), mix(base[side][1], target[side][1], strike)];
    if (pose === "wave" && side === "r") a[1] += 22 * Math.sin(t * 9);
    if (pose === "celebrate") a[1] += 10 * Math.sin(t * 7 + (side === "l" ? 0 : Math.PI));
    if (pose === "present" && side === "r") a[1] += 4 * Math.sin(t * 2.4);
    return a;
  };

  const bob = pose === "celebrate" ? -Math.abs(Math.sin(t * 6)) * 22 : 4 * Math.sin(t * 2.6);
  const tilt = 2.2 * Math.sin(t * 1.7) + (open > 0 ? 1.2 * open : 0) + (pose === "think" ? 6 : 0);
  const blink = t % 3.4 < 0.12 ? 0.12 : 1;
  const lift = (target.lift ?? 0) * strike;
  const brow = target.brow * strike;
  const worried = target.worried && strike > 0.5;

  const eyes = [120, 180];
  return (
    <svg
      viewBox="0 0 300 540"
      style={{
        height,
        width: (height * 300) / 540,
        overflow: "visible",
        opacity: Math.min(1, enter * 1.5),
        transform: `translateY(${(1 - enter) * 120}px) scaleX(${facing === "left" ? -1 : 1})`,
      }}
    >
      <ellipse cx={150} cy={524} rx={96 - bob} ry={12} fill={INK} opacity={0.12} />
      <g transform={`translate(0 ${bob})`}>
        {/* legs + shoes */}
        <rect x={102} y={370} width={40} height={118} rx={14} fill={palette.navy} stroke={INK} strokeWidth={7} />
        <rect x={158} y={370} width={40} height={118} rx={14} fill={palette.navy} stroke={INK} strokeWidth={7} />
        <path d="M 92 494 Q 92 470 122 472 L 146 474 Q 150 500 146 506 L 96 506 Q 90 504 92 494 Z" fill={INK} />
        <path d="M 208 494 Q 208 470 178 472 L 154 474 Q 150 500 154 506 L 204 506 Q 210 504 208 494 Z" fill={INK} />
        {/* torso (hoodie) */}
        <g transform={`translate(0 ${-lift * 0.4})`}>
          <path
            d="M 96 236 Q 150 216 204 236 Q 230 248 228 302 L 222 388 Q 150 404 78 388 L 72 302 Q 70 248 96 236 Z"
            fill={shirt} stroke={INK} strokeWidth={7} strokeLinejoin="round"
          />
          <path d="M 112 330 Q 150 340 188 330 L 184 372 Q 150 380 116 372 Z" fill="none" stroke={INK} strokeWidth={5} opacity={0.5} />
          <path d="M 132 236 L 140 262 M 168 236 L 160 262" stroke={palette.white} strokeWidth={5} strokeLinecap="round" />
        </g>
        {/* arms */}
        <g transform={`translate(0 ${-lift})`}>
          <Arm sx={90} sy={252} side={-1} a={arm("l")} color={shirt} skin={skin} />
          <Arm sx={210} sy={252} side={1} a={arm("r")} color={shirt} skin={skin} />
        </g>
        {/* head */}
        <g transform={`rotate(${tilt} 150 220)`}>
          <circle cx={60} cy={152} r={17} fill={skin} stroke={INK} strokeWidth={6} />
          <circle cx={240} cy={152} r={17} fill={skin} stroke={INK} strokeWidth={6} />
          <circle cx={150} cy={142} r={92} fill={skin} stroke={INK} strokeWidth={7} />
          <path
            d="M 60 132 Q 56 48 150 42 Q 246 46 242 132 Q 222 96 176 98 Q 124 86 96 112 Q 76 120 60 132 Z"
            fill={hair} stroke={INK} strokeWidth={6} strokeLinejoin="round"
          />
          <circle cx={98} cy={184} r={14} fill={palette.coral} opacity={0.3} />
          <circle cx={202} cy={184} r={14} fill={palette.coral} opacity={0.3} />
          {eyes.map((x, i) => (
            <ellipse key={i} cx={x} cy={150} rx={10} ry={13 * blink} fill={INK} />
          ))}
          {glasses ? (
            <g stroke={INK} strokeWidth={6} fill="#FFFFFF" fillOpacity={0.18}>
              <circle cx={120} cy={150} r={28} />
              <circle cx={180} cy={150} r={28} />
              <path d="M 148 148 Q 150 143 152 148" fill="none" />
            </g>
          ) : null}
          {/* brows */}
          {eyes.map((x, i) => {
            const s = i === 0 ? -1 : 1;
            const inner = worried ? -8 : 0;
            return (
              <path key={i}
                d={`M ${x - 16 * s} ${110 - brow} L ${x + 16 * s} ${110 - brow + inner}`}
                stroke={INK} strokeWidth={7} strokeLinecap="round" />
            );
          })}
          {/* mouth */}
          {open > 0 ? (
            <ellipse cx={150} cy={200} rx={16 + 5 * open} ry={3 + 15 * open} fill="#6B2433" stroke={INK} strokeWidth={5} />
          ) : worried ? (
            <path d="M 130 204 Q 140 196 150 204 Q 160 212 170 204" stroke={INK} strokeWidth={6} fill="none" strokeLinecap="round" />
          ) : (
            <path d="M 128 194 Q 150 214 172 194" stroke={INK} strokeWidth={6} fill="none" strokeLinecap="round" />
          )}
        </g>
      </g>
    </svg>
  );
};
