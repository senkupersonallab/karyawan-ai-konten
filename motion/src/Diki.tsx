import React from "react";
import { Img, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";

// "Diki" globe explorer mascot: poses cut from ojan's character model sheet (motion/public/diki/*.png).
export const POSES = [
  "menjelaskan", "berpikir", "terkejut", "jempol", "mencari", "menyapa", "lari", "depan", "tiga_perempat",
] as const;
export type Pose = (typeof POSES)[number] | "samping" | "belakang";

type Props = {
  pose: string;
  /** voice loudness 0..1 for this frame: drives the talking bounce */
  talk: number;
  height: number;
  /** frame at which the current pose started, for the pop-in */
  since: number;
  /** no drop shadow (for sticker outlines) */
  flat?: boolean;
};

export const Diki: React.FC<Props> = ({ pose, talk, height, since, flat }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const p = (POSES as readonly string[]).includes(pose) || pose === "samping" || pose === "belakang" ? pose : "menjelaskan";
  const pop = spring({ frame: f - since, fps, config: { damping: 9, stiffness: 180 } });
  const t = Math.max(0, Math.min(1, talk));
  // squash & stretch while talking, gentle idle sway otherwise
  const sy = 1 + t * 0.045 + Math.sin(f / 8) * 0.01;
  const sx = 1 - t * 0.03;
  const rot = Math.sin(f / 24) * 2.5 + (p === "lari" ? -4 : 0);
  const hop = -t * 14 + Math.sin(f / 10) * 5;
  return (
    <div
      style={{
        height, display: "flex", alignItems: "flex-end", justifyContent: "center",
        transform: `translateY(${hop}px) rotate(${rot}deg) scale(${(0.85 + 0.15 * pop) * sx}, ${(0.85 + 0.15 * pop) * sy})`,
        transformOrigin: "50% 100%",
      }}
    >
      <Img src={staticFile(`diki/${p}.png`)} style={{ height, filter: flat ? "none" : "drop-shadow(0 18px 18px rgba(0,0,0,.28))" }} />
    </div>
  );
};

/** default pose for scene i when the script did not pick one */
export const defaultPose = (i: number, last: number) =>
  i === 0 ? "menyapa" : i === last ? "jempol" : (["menjelaskan", "berpikir", "terkejut", "mencari"] as const)[(i - 1) % 4];
