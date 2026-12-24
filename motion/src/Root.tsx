import React from "react";
import { Composition } from "remotion";
import { Props, Video } from "./Video";
import { MascotPreview } from "./Preview";
import { Info, InfoProps } from "./Info";
import { Peta, PetaProps } from "./Peta";
import { Cerita, CeritaProps } from "./Cerita";
import { Gelap, GelapProps } from "./Gelap";
import { FaktaCard, Kolase, KolaseProps, KolaseThumb, TataLetak } from "./Kolase";

const FPS = 30;
const defaults: Props = {
  title: "Contoh", handle: "@taudikit.aja", audio: "work/voice.mp3", music: null, musicVolume: 0.12,
  amp: [], scenes: [{ start: 0, end: 3, keyword: "contoh", emoji: [] }], words: [], duration: 3, titleSecs: 2.2,
};

export const Root: React.FC = () => (
  <>
  <Composition id="MascotPreview" component={MascotPreview} width={1080} height={1080} fps={FPS} durationInFrames={90} />
  <Composition
    id="Video"
    component={Video}
    width={1080}
    height={1920}
    fps={FPS}
    durationInFrames={90}
    defaultProps={defaults}
    calculateMetadata={({ props }) => ({ durationInFrames: Math.ceil(props.duration * FPS) })}
  />
  <Composition
    id="Info"
    component={Info}
    width={1080}
    height={1920}
    fps={FPS}
    durationInFrames={90}
    defaultProps={{ ...defaults, scenes: [] } as unknown as InfoProps}
    calculateMetadata={({ props }) => ({ durationInFrames: Math.ceil(props.duration * FPS) })}
  />
  <Composition
    id="Peta"
    component={Peta}
    width={1080}
    height={1920}
    fps={FPS}
    durationInFrames={90}
    defaultProps={{ ...defaults, scenes: [], areaSize: 40000, tanggal: "", attribution: "" } as unknown as PetaProps}
    calculateMetadata={({ props }) => ({ durationInFrames: Math.ceil(props.duration * FPS) })}
  />
  <Composition
    id="Cerita"
    component={Cerita}
    width={1080}
    height={1920}
    fps={FPS}
    durationInFrames={90}
    defaultProps={{ ...defaults, scenes: [] } as unknown as CeritaProps}
    calculateMetadata={({ props }) => ({ durationInFrames: Math.ceil(props.duration * FPS) })}
  />
  <Composition
    id="Kolase"
    component={Kolase}
    width={1080}
    height={1920}
    fps={FPS}
    durationInFrames={90}
    defaultProps={{ ...defaults, scenes: [] } as unknown as KolaseProps}
    calculateMetadata={({ props }) => ({ durationInFrames: Math.ceil(props.duration * FPS) })}
  />
  <Composition
    id="FaktaCard"
    component={FaktaCard}
    width={1080}
    height={1350}
    fps={FPS}
    durationInFrames={1}
    defaultProps={{ ...defaults, scenes: [] } as unknown as KolaseProps}
  />
  <Composition
    id="KolaseThumb"
    component={KolaseThumb}
    width={1080}
    height={1920}
    fps={FPS}
    durationInFrames={1}
    defaultProps={{ ...defaults, scenes: [] } as unknown as KolaseProps}
  />
  <Composition
    id="TataLetak"
    component={TataLetak}
    width={1080}
    height={1920}
    fps={FPS}
    durationInFrames={1}
    defaultProps={{ ...defaults, scenes: [] } as unknown as KolaseProps}
    calculateMetadata={({ props }) => ({ durationInFrames: Math.max(1, props.scenes.length) })}
  />
  <Composition
    id="Gelap"
    component={Gelap}
    width={1080}
    height={1920}
    fps={FPS}
    durationInFrames={90}
    defaultProps={{ ...defaults, scenes: [], totalLangkah: 0, langkahLabel: "fakta" } as unknown as GelapProps}
    calculateMetadata={({ props }) => ({ durationInFrames: Math.ceil(props.duration * FPS) })}
  />
  </>
);
