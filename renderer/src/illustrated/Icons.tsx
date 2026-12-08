import React from "react";
import { IconName } from "../schema";
import { palette } from "../theme";

// Flat props with thick ink outlines, drawn on a 200x200 grid. `color` is the
// main fill; `text` is printed on props that carry words (cards, papers, phones).

const K = palette.ink;
const S = { stroke: K, strokeWidth: 8, strokeLinejoin: "round" as const, strokeLinecap: "round" as const };
type P = { color: string; text?: string };

// Ink text on light fills, white on dark ones.
const onColor = (hex: string) => {
  const m = /^#?([0-9a-f]{6})$/i.exec(hex);
  if (!m) return "#FFFFFF";
  const n = parseInt(m[1], 16);
  const lum = 0.299 * (n >> 16) + 0.587 * ((n >> 8) & 255) + 0.114 * (n & 255);
  return lum > 150 ? K : "#FFFFFF";
};

const Card: React.FC<P> = ({ color, text }) => (
  <g>
    <rect x={14} y={44} width={172} height={112} rx={16} fill={color} {...S} />
    <rect x={34} y={78} width={34} height={26} rx={5} fill={palette.mustard} {...S} strokeWidth={5} />
    <path d="M 34 134 L 98 134 M 110 134 L 140 134" {...S} strokeWidth={6} stroke="#FFFFFF" opacity={0.85} />
    <circle cx={150} cy={88} r={14} fill="#FFFFFF" opacity={0.35} />
    {text ? (
      <text x={176} y={70} textAnchor="end" fontSize={17} fontWeight={900} fill={onColor(color)} letterSpacing={1}>
        {text.toUpperCase()}
      </text>
    ) : null}
  </g>
);

const Coin: React.FC<P> = ({ color }) => (
  <g>
    <ellipse cx={100} cy={112} rx={70} ry={70} fill={palette.gold} {...S} />
    <ellipse cx={100} cy={100} rx={70} ry={70} fill={color} {...S} />
    <circle cx={100} cy={100} r={48} fill="none" {...S} strokeWidth={5} opacity={0.5} />
    <text x={100} y={124} textAnchor="middle" fontSize={68} fontWeight={900} fill={K}>$</text>
  </g>
);

const Cash: React.FC<P> = ({ color }) => (
  <g>
    <rect x={30} y={60} width={150} height={84} rx={8} fill={color} {...S} transform="rotate(-8 100 100)" />
    <rect x={20} y={76} width={150} height={84} rx={8} fill={color} {...S} />
    <circle cx={95} cy={118} r={22} fill="#FFFFFF" opacity={0.5} {...S} strokeWidth={5} />
    <text x={95} y={130} textAnchor="middle" fontSize={32} fontWeight={900} fill={K}>$</text>
  </g>
);

const Piggy: React.FC<P> = ({ color }) => (
  <g>
    <rect x={54} y={136} width={22} height={34} rx={8} fill={color} {...S} />
    <rect x={124} y={136} width={22} height={34} rx={8} fill={color} {...S} />
    <ellipse cx={100} cy={110} rx={74} ry={56} fill={color} {...S} />
    <path d="M 62 64 L 70 40 L 88 58" fill={color} {...S} />
    <ellipse cx={166} cy={112} rx={16} ry={20} fill={color} {...S} />
    <circle cx={140} cy={92} r={6} fill={K} />
    <rect x={84} y={56} width={36} height={8} rx={4} fill={K} />
  </g>
);

const Plane: React.FC<P> = ({ color }) => (
  <g transform="rotate(-20 100 100)">
    <path d="M 20 100 Q 20 86 40 86 L 170 86 Q 188 92 188 100 Q 188 108 170 114 L 40 114 Q 20 114 20 100 Z" fill={color} {...S} />
    <path d="M 96 88 L 72 30 L 96 30 L 132 88 Z" fill={color} {...S} />
    <path d="M 96 112 L 72 170 L 96 170 L 132 112 Z" fill={color} {...S} />
    <path d="M 34 88 L 22 58 L 40 58 L 56 88 Z" fill={color} {...S} />
    <circle cx={150} cy={100} r={5} fill={K} />
    <circle cx={132} cy={100} r={5} fill={K} />
  </g>
);

const Hotel: React.FC<P> = ({ color }) => (
  <g>
    <rect x={40} y={30} width={120} height={150} rx={6} fill={color} {...S} />
    {[0, 1, 2].map((r) => [0, 1, 2].map((c) => (
      <rect key={`${r}${c}`} x={56 + c * 34} y={46 + r * 34} width={20} height={22} rx={3} fill={palette.mustard} {...S} strokeWidth={5} />
    )))}
    <rect x={84} y={146} width={32} height={34} rx={3} fill={K} />
    <path d="M 20 180 L 180 180" {...S} />
  </g>
);

const Food: React.FC<P> = ({ color }) => (
  <g>
    <ellipse cx={100} cy={128} rx={80} ry={22} fill="#FFFFFF" {...S} />
    <path d="M 40 124 Q 40 56 100 56 Q 160 56 160 124 Z" fill={color} {...S} />
    <circle cx={100} cy={48} r={10} fill={color} {...S} />
  </g>
);

const Lounge: React.FC<P> = ({ color }) => (
  <g>
    <rect x={30} y={70} width={140} height={60} rx={20} fill={color} {...S} />
    <rect x={18} y={100} width={40} height={60} rx={14} fill={color} {...S} />
    <rect x={142} y={100} width={40} height={60} rx={14} fill={color} {...S} />
    <rect x={54} y={116} width={92} height={40} rx={10} fill={color} {...S} />
    <path d="M 40 160 L 40 176 M 160 160 L 160 176" {...S} />
  </g>
);

const Gift: React.FC<P> = ({ color }) => (
  <g>
    <rect x={36} y={86} width={128} height={92} rx={6} fill={color} {...S} />
    <rect x={26} y={62} width={148} height={30} rx={6} fill={color} {...S} />
    <path d="M 100 62 L 100 178" {...S} strokeWidth={14} stroke={palette.mustard} />
    <path d="M 100 62 L 100 178" {...S} fill="none" />
    <path d="M 100 60 Q 70 20 58 44 Q 52 60 100 60 Q 148 60 142 44 Q 130 20 100 60 Z" fill={palette.mustard} {...S} />
  </g>
);

const Chip: React.FC<P> = ({ color }) => (
  <g>
    {[0, 1, 2, 3].map((i) => (
      <g key={i}>
        <path d={`M ${58 + i * 28} 20 L ${58 + i * 28} 44 M ${58 + i * 28} 156 L ${58 + i * 28} 180`} {...S} />
        <path d={`M 20 ${58 + i * 28} L 44 ${58 + i * 28} M 156 ${58 + i * 28} L 180 ${58 + i * 28}`} {...S} />
      </g>
    ))}
    <rect x={40} y={40} width={120} height={120} rx={14} fill={color} {...S} />
    <rect x={68} y={68} width={64} height={64} rx={8} fill={palette.green} {...S} strokeWidth={6} />
    <text x={100} y={110} textAnchor="middle" fontSize={26} fontWeight={900} fill={K}>AI</text>
  </g>
);

const Robot: React.FC<P> = ({ color }) => (
  <g>
    <path d="M 100 26 L 100 48" {...S} />
    <circle cx={100} cy={22} r={10} fill={palette.coral} {...S} />
    <rect x={40} y={48} width={120} height={96} rx={26} fill={color} {...S} />
    <rect x={58} y={70} width={84} height={46} rx={20} fill={K} />
    <circle cx={82} cy={93} r={9} fill={palette.sky} />
    <circle cx={118} cy={93} r={9} fill={palette.sky} />
    <rect x={64} y={144} width={72} height={34} rx={10} fill={color} {...S} />
  </g>
);

const Building: React.FC<P> = ({ color }) => (
  <g>
    <path d="M 20 70 L 100 26 L 180 70 Z" fill={color} {...S} />
    {[0, 1, 2, 3].map((i) => (
      <rect key={i} x={38 + i * 36} y={80} width={18} height={76} fill="#FFFFFF" {...S} strokeWidth={6} />
    ))}
    <rect x={22} y={70} width={156} height={12} fill={color} {...S} />
    <rect x={16} y={156} width={168} height={22} fill={color} {...S} />
    <text x={100} y={62} textAnchor="middle" fontSize={22} fontWeight={900} fill={K}>$</text>
  </g>
);

const Capitol: React.FC<P> = ({ color }) => (
  <g>
    <path d="M 100 18 L 100 34" {...S} />
    <path d="M 56 84 Q 56 34 100 34 Q 144 34 144 84 Z" fill={color} {...S} />
    <rect x={20} y={84} width={160} height={14} fill={color} {...S} />
    {[0, 1, 2, 3, 4].map((i) => (
      <rect key={i} x={32 + i * 30} y={98} width={16} height={60} fill="#FFFFFF" {...S} strokeWidth={6} />
    ))}
    <rect x={14} y={158} width={172} height={20} fill={color} {...S} />
  </g>
);

const Newspaper: React.FC<P> = ({ color, text }) => (
  <g>
    <rect x={26} y={30} width={148} height={146} rx={6} fill="#FFFFFF" {...S} />
    <rect x={40} y={46} width={120} height={30} fill={color} {...S} strokeWidth={5} />
    <text x={100} y={68} textAnchor="middle" fontSize={text && text.length > 10 ? 13 : 18} fontWeight={900} fill="#FFFFFF">
      {(text ?? "NEWS").toUpperCase()}
    </text>
    <rect x={40} y={90} width={52} height={44} fill={palette.silver} {...S} strokeWidth={5} />
    <path d="M 104 94 L 160 94 M 104 112 L 160 112 M 104 130 L 150 130 M 40 152 L 160 152" {...S} strokeWidth={6} />
  </g>
);

const Phone: React.FC<P> = ({ color, text }) => (
  <g>
    <rect x={56} y={16} width={88} height={168} rx={18} fill={K} />
    <rect x={64} y={32} width={72} height={136} rx={8} fill={color} />
    <circle cx={100} cy={24} r={3} fill="#FFFFFF" />
    {text ? (
      <text x={100} y={108} textAnchor="middle" fontSize={22} fontWeight={900} fill="#FFFFFF">{text}</text>
    ) : (
      <path d="M 78 70 L 122 70 M 78 92 L 112 92 M 78 114 L 122 114" stroke="#FFFFFF" strokeWidth={8} strokeLinecap="round" />
    )}
  </g>
);

const ChartUp: React.FC<P> = ({ color }) => (
  <g>
    <rect x={20} y={20} width={160} height={160} rx={16} fill="#FFFFFF" {...S} />
    <path d="M 40 150 L 80 110 L 108 128 L 160 60" fill="none" {...S} stroke={color} strokeWidth={14} />
    <path d="M 128 58 L 162 56 L 160 90" fill="none" {...S} stroke={color} strokeWidth={14} />
  </g>
);

const ChartDown: React.FC<P> = ({ color }) => (
  <g>
    <rect x={20} y={20} width={160} height={160} rx={16} fill="#FFFFFF" {...S} />
    <path d="M 40 60 L 80 100 L 108 84 L 160 150" fill="none" {...S} stroke={color} strokeWidth={14} />
    <path d="M 128 152 L 162 152 L 160 118" fill="none" {...S} stroke={color} strokeWidth={14} />
  </g>
);

const Shield: React.FC<P> = ({ color }) => (
  <g>
    <path d="M 100 20 L 168 44 Q 168 140 100 182 Q 32 140 32 44 Z" fill={color} {...S} />
    <path d="M 70 100 L 92 122 L 134 78" fill="none" {...S} stroke="#FFFFFF" strokeWidth={14} />
  </g>
);

const Clock: React.FC<P> = ({ color }) => (
  <g>
    <circle cx={100} cy={100} r={78} fill={color} {...S} />
    <circle cx={100} cy={100} r={60} fill="#FFFFFF" {...S} strokeWidth={5} />
    <path d="M 100 100 L 100 60 M 100 100 L 128 116" {...S} />
  </g>
);

const Bulb: React.FC<P> = ({ color }) => (
  <g>
    <path d="M 100 20 Q 152 20 156 76 Q 158 108 130 130 L 130 150 L 70 150 L 70 130 Q 42 108 44 76 Q 48 20 100 20 Z" fill={color} {...S} />
    <rect x={72} y={150} width={56} height={28} rx={6} fill={palette.silver} {...S} />
    <path d="M 84 110 L 100 84 L 116 110" fill="none" {...S} strokeWidth={6} />
  </g>
);

const Globe: React.FC<P> = ({ color }) => (
  <g>
    <circle cx={100} cy={100} r={80} fill={color} {...S} />
    <path d="M 58 56 Q 86 50 92 76 Q 70 92 76 116 Q 52 120 34 96 M 120 32 Q 146 70 128 88 Q 150 110 140 150 Q 166 130 172 108" fill={palette.green} {...S} strokeWidth={6} />
  </g>
);

const Warning: React.FC<P> = ({ color }) => (
  <g>
    <path d="M 100 22 L 184 170 L 16 170 Z" fill={color} {...S} />
    <path d="M 100 72 L 100 124" {...S} strokeWidth={14} />
    <circle cx={100} cy={148} r={8} fill={K} />
  </g>
);

const House: React.FC<P> = ({ color }) => (
  <g>
    <path d="M 34 94 L 34 176 L 166 176 L 166 94" fill={color} {...S} />
    <path d="M 16 102 L 100 28 L 184 102" fill="none" {...S} strokeWidth={12} />
    <rect x={82} y={122} width={36} height={54} rx={4} fill={K} />
    <rect x={130} y={112} width={22} height={22} fill={palette.mustard} {...S} strokeWidth={5} />
  </g>
);

const Person: React.FC<P> = ({ color }) => (
  <g>
    <circle cx={100} cy={62} r={36} fill={palette.skin} {...S} />
    <path d="M 36 182 Q 36 112 100 112 Q 164 112 164 182 Z" fill={color} {...S} />
    <circle cx={88} cy={62} r={5} fill={K} />
    <circle cx={112} cy={62} r={5} fill={K} />
  </g>
);

const Scale: React.FC<P> = ({ color }) => (
  <g>
    <path d="M 100 30 L 100 170 M 60 176 L 140 176 M 34 56 L 166 56" {...S} />
    <path d="M 34 56 L 14 116 L 54 116 Z M 166 56 L 146 116 L 186 116 Z" fill="none" {...S} strokeWidth={5} />
    <path d="M 10 116 Q 34 146 58 116 Z M 142 116 Q 166 146 190 116 Z" fill={color} {...S} />
    <circle cx={100} cy={30} r={10} fill={color} {...S} />
  </g>
);

const Handshake: React.FC<P> = ({ color }) => (
  <g>
    <path d="M 10 80 L 60 70 L 110 100 L 80 140 L 30 130 Z" fill={color} {...S} />
    <path d="M 190 80 L 140 70 L 90 100 Q 100 120 120 112 L 150 140 L 176 130 Z" fill={palette.skin} {...S} />
    <path d="M 84 116 L 104 134 M 96 106 L 118 124" {...S} strokeWidth={6} />
  </g>
);

const MAP: Record<IconName, React.FC<P>> = {
  card: Card, coin: Coin, cash: Cash, piggy: Piggy, plane: Plane, hotel: Hotel, food: Food,
  lounge: Lounge, gift: Gift, chip: Chip, robot: Robot, building: Building, capitol: Capitol,
  newspaper: Newspaper, phone: Phone, chartUp: ChartUp, chartDown: ChartDown, shield: Shield,
  clock: Clock, bulb: Bulb, globe: Globe, warning: Warning, house: House, person: Person,
  scale: Scale, handshake: Handshake,
};

export const DEFAULT_COLOR: Record<IconName, string> = {
  card: palette.navy, coin: palette.mustard, cash: palette.green, piggy: "#F7A8B8", plane: palette.sky,
  hotel: palette.coral, food: palette.silver, lounge: palette.purple, gift: palette.coral, chip: palette.navy,
  robot: palette.silver, building: palette.silver, capitol: "#FFFFFF", newspaper: palette.coral, phone: palette.blue,
  chartUp: palette.green, chartDown: palette.red, shield: palette.teal, clock: palette.mustard, bulb: palette.mustard,
  globe: palette.sky, warning: palette.mustard, house: palette.coral, person: palette.teal, scale: palette.gold,
  handshake: palette.teal,
};

export const Icon: React.FC<{ name: IconName; color?: string; text?: string; size: number; style?: React.CSSProperties }> = ({
  name, color, text, size, style,
}) => {
  const C = MAP[name] ?? MAP.bulb;
  return (
    <svg viewBox="0 0 200 200" width={size} height={size} style={{ overflow: "visible", ...style }}>
      <C color={color ?? DEFAULT_COLOR[name] ?? palette.coral} text={text} />
    </svg>
  );
};
