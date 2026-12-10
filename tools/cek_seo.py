"""Try the SEO caption step on a sample script (free Gemini, no posting)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline import seo  # noqa: E402
from pipeline.common import load_config  # noqa: E402

script = {"judul": "Kenapa Pulau Timor Terbagi Dua?", "adegan": [{"narasi": t} for t in (
    "Pulau Timor itu unik. Satu pulau, tapi dibagi dua negara: Indonesia dan Timor Leste.",
    "Semuanya bermula di abad ke-16, saat Portugis dan Belanda sama-sama datang mencari kayu cendana.",
    "Mereka berebut wilayah selama ratusan tahun, sampai akhirnya membuat perjanjian batas pada tahun 1859.",
    "Bagian barat jadi milik Belanda, bagian timur milik Portugis.",
    "Saat Indonesia merdeka, Timor barat ikut Indonesia. Timor timur baru merdeka sebagai Timor Leste tahun 2002.",
    "Bahkan ada Oecusse, wilayah Timor Leste yang terkurung di tengah wilayah Indonesia!",
)]}
print(json.dumps(seo.tulis(script, load_config(), "📷 Foto: Wikimedia Commons"), ensure_ascii=False, indent=1))
