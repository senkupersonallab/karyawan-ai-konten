import React from "react";
import { AbsoluteFill, useCurrentFrame } from "remotion";
import { Mascot, TEAL } from "./Mascot";

export const MascotPreview: React.FC = () => {
  const f = useCurrentFrame();
  const m = Math.max(0, Math.sin(f / 3)) * 0.9;
  return (
    <AbsoluteFill style={{ backgroundColor: TEAL, justifyContent: "center", alignItems: "center" }}>
      <Mascot mouth={m} size={1000} point={-10} wave={f > 60} />
    </AbsoluteFill>
  );
};
