"""SEMENTARA (2 Jan 2027, usulan): compare the current photo check (flash-lite, 512 px, "generic is fine") with a
stricter one (flash, 768 px, the named place must be that place) on frames of real videos. Prints both answers."""
import json
import sys
from pathlib import Path

from pipeline.common import gemini_lihat
from pipeline.kolase import CEK_GAMBAR

KETAT = """You check the picture shown while one sentence of a short educational video (Indonesian audience) is spoken.
Sentence (Indonesian): "{narasi}"
Answer JSON {{"disebut": "the specific place, landmark, person, vehicle or object the sentence names, or empty",
 "terlihat": "what the picture shows, in Indonesian; name the place/country if it looks recognizable",
 "cocok": true/false, "alasan": "short reason in Indonesian"}}.
Rules:
- The sentence names a specific place, landmark, region, person or event: cocok=true only when the picture plausibly
  shows THAT one. A different well-known place (e.g. Moraine Lake in Canada for Danau Toba), snowy peaks or pine
  forests for a tropical Indonesian place, foreign signs/architecture/flags, or the wrong era: cocok=false.
- The sentence talks about a kind of thing (a car, a speedometer, a rest area): the picture must show that kind of
  thing as the sentence means it (a car's speedometer, not a motorbike's, when the sentence is about cars).
- A general sentence (a feeling, a warning, a question): a fitting generic picture is fine.
- When it looks like a different famous place than the one named, answer false even if unsure."""

kasus = json.loads(Path(sys.argv[1]).read_text())
for k in kasus:
    img = k["gambar"]
    lama = gemini_lihat(CEK_GAMBAR.format(narasi=k["narasi"], label="", q=k.get("q", ""), jenis="a framed photo",
                                          tambahan="or when it shows a recognizable real person."), img)
    baru = None
    for model in ("gemini-flash-latest", "gemini-2.5-flash", "gemini-flash-lite-latest"):
        baru = gemini_lihat(KETAT.format(narasi=k["narasi"]), img, model=model, ukuran=768)
        if isinstance(baru, dict):
            baru["_model"] = model
            break
    print(json.dumps({"kasus": k["nama"], "cek_sekarang": lama, "cek_baru": baru}, ensure_ascii=False))
