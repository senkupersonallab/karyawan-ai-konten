"""Writes docs/prompt-claude-<gaya>.md: ready-to-paste prompts for writing scripts by hand in a Claude chat
(manual mode, sent back through Telegram /naskah). Re-run after changing the pipeline prompts."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline.common import ROOT, load_config  # noqa: E402
from pipeline.generate import build_prompt  # noqa: E402

FLAGS = {"scrapbook": {"kolase": True}, "motion": {"motion": True}, "info": {"info": True}, "cerita": {"cerita": True},
         "kartun": {"cerita": True}, "gelap": {"gelap": True}}
NAMA = {"scrapbook": "Kolase / scrapbook foto arsip", "motion": "Maskot Diki + emoji animasi", "info": "Infografis kartu", "cerita": "Cerita + video stok Pixabay",
        "kartun": "Animasi 2D kartun (gambar AI, berbayar Classai)", "gelap": "UI gelap + video stok"}


def make(gaya, cfg):
    p = build_prompt(cfg, [], "<<TOPIK>>", **FLAGS[gaya])
    p = p.replace("Tema hari ini: <<TOPIK>>.", "TOPIK: [TULIS TOPIK ATAU IDE KAMU DI SINI]")
    p = p.replace("Jangan mengulang topik yang sudah pernah dibuat ini: []\n", "")
    p = p.replace("Buat SATU video tentang satu fakta menarik", "Buat SATU video dari topik di atas, berisi fakta menarik")
    return f"""{p}
ATURAN TAMBAHAN (WAJIB):
- Tambahkan di JSON utama: "gaya": "{'kolase' if gaya == 'scrapbook' else gaya}".
- Cek ulang semua fakta dan angka. Kalau ragu, pilih fakta lain yang pasti benar.
{JAWAB_GEMINI if gaya == 'scrapbook' else JAWAB_BIASA}- Kalau JSON terpaksa ditulis di chat, tulis ringkas (boleh satu baris), di bawah 3.500 karakter supaya muat di 1 pesan Telegram.
- Kalau saya minta revisi, kirim ulang JSON LENGKAP yang sudah diperbaiki, juga sebagai file .txt.
- INGAT: jawaban utama adalah FILE .txt berisi JSON yang bisa saya unduh.
"""

JAWAB_BIASA = "- Balas HANYA dengan SATU blok kode JSON, tanpa penjelasan apa pun sebelum atau sesudahnya.\n"
# scrapbook: after the JSON, 2-3 ready-to-copy image prompts that ojan makes in Gemini and sends to the bot ("adegan N")
JAWAB_GEMINI = """- Kirim JSON-nya sebagai FILE .txt yang bisa diunduh (misal naskah.txt), BUKAN ditulis di dalam chat.
  Isi file hanya JSON (tanpa ``` dan tanpa penjelasan).
- Kalau kamu tidak bisa membuat file, tulis SATU blok kode JSON dulu (tanpa penjelasan sebelumnya).
- Setelah file JSON, tulis di chat judul "GAMBAR UNTUK GEMINI" lalu 2-3 prompt gambar untuk adegan yang paling sulit dicari fotonya
  (suasana zaman dulu, peristiwa tanpa foto, konsep abstrak, benda langka). Format tiap prompt:
  "Adegan N (foto)" atau "Adegan N (objek)", lalu SATU blok kode berisi prompt BAHASA INGGRIS siap salin. Aturan prompt:
  * (objek) = SATU benda, "isolated on a plain pure white background, centered, studio product photo, no text" (jadi stiker).
  * (foto) = suasana/tempat/peristiwa, "portrait 4:5, documentary photo style, natural light, no text, no logos".
  * Orang umum: pakai "watercolor sketch illustration", wajah tidak detail. JANGAN wajah realistis tokoh nyata,
    JANGAN adegan tokoh (tokoh hanya memakai foto asli), JANGAN tulisan/huruf, JANGAN peta.
  * JANGAN pakai tanda kurung kurawal di bagian ini.
  Akhiri dengan satu kalimat: Kirim tiap gambar ke bot dengan caption "adegan N", lalu kirim file .txt naskahnya ke bot (atau tempel JSON dengan /naskah).
"""


def main():
    cfg = load_config()
    out = ROOT / "docs"
    out.mkdir(exist_ok=True)
    for gaya in FLAGS:
        body = make(gaya, cfg)
        (out / f"prompt-claude-{gaya}.txt").write_text(body)
        print(gaya, len(body), "karakter")


if __name__ == "__main__":
    main()
