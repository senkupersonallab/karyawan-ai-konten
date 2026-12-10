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
- Balas HANYA dengan SATU blok kode JSON, tanpa penjelasan apa pun sebelum atau sesudahnya.
- Tulis JSON dalam bentuk ringkas (boleh satu baris), usahakan di bawah 3.500 karakter supaya muat di 1 pesan Telegram.
- Kalau saya minta revisi, kirim ulang JSON LENGKAP yang sudah diperbaiki.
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
