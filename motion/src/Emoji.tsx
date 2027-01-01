import React, { useEffect, useState } from "react";
import { Lottie, LottieAnimationData } from "@remotion/lottie";
import { Img, continueRender, delayRender, staticFile } from "remotion";

export type EmojiAsset = { file: string; type: "lottie" | "png" };

const Animated: React.FC<{ file: string; size: number }> = ({ file, size }) => {
  const [data, setData] = useState<LottieAnimationData | null>(null);
  const [handle] = useState(() => delayRender(`lottie ${file}`));
  useEffect(() => {
    fetch(staticFile(file))
      .then((r) => {
        if (!r.ok) throw new Error(`emoji ${file}: ${r.status}`);
        return r.json();
      })
      .then((j) => {
        // a file that is not a Lottie animation (no finite length) would crash <Lottie loop>: show nothing instead
        if (Number.isFinite(Number(j?.op))) setData(j);
        else console.error(`emoji ${file}: bukan animasi Lottie`);
        continueRender(handle);
      })
      .catch((e) => {
        console.error(e);
        continueRender(handle);
      });
  }, [file, handle]);
  if (!data) return null;
  return <Lottie animationData={data} loop style={{ width: size, height: size }} />;
};

export const Emoji: React.FC<{ asset: EmojiAsset; size: number }> = ({ asset, size }) =>
  asset.type === "lottie" ? (
    <Animated file={asset.file} size={size} />
  ) : (
    <Img src={staticFile(asset.file)} style={{ width: size, height: size }} />
  );
