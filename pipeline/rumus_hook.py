"""Opening-line (hook) formulas for Tau Dikit scripts.

Adapted from the 21 hook formulas in skills/yt-script/hooks.json of
https://github.com/Jakeschincariol/youtube-agent-skill (MIT License, Copyright (c) 2026 Jake Schincariol).
Kept: the formulas that work for a faceless, short educational facts video in Indonesian whose scene 1 is ONE line of
at most 9 words (pipeline/common.py HOOK_MAKS_KATA). Dropped: the ones that need the creator on camera or a real
screenshot (I Tried It, The Receipt, The Teardown, The Stack, The Reveal), a named person's result or a date that the
AI could invent (Someone Else's Result, The Deadline, The Clock), and The Origin as "about the channel" (reused below as
the origin of a word, name or object). Every example is written as a question or a warning, so it still fits the
scrapbook rule that the hook is a QUESTION or a THREAT.

The bot rotates one formula per automatic video (generate.py and fullmotion.py), never one used in the last 3 videos.
"""
import random

# general rules from the skill, adapted (the hook is scene 1 only, so the skill's "first 15 seconds" become scene 1 + 2)
ATURAN_UMUM = """- Hook menepati janji judul: kata kunci judul ada di hook. Hook yang lari dari judulnya bikin penonton pergi di detik 5-8.
- Satu hook, satu ide. Hook yang menjanjikan dua hal tidak menepati keduanya.
- Spesifik mengalahkan besar: pakai angka, nama, atau tempat yang pasti, bukan kata "luar biasa", "gila", "rahasia besar".
- Jangan membuka dengan sapaan, nama akun, atau ajakan follow.
- Adegan 2 LANGSUNG memberi bukti pertama bahwa jawabannya ada (fakta, angka, atau gambar yang menjawab sebagian),
  BUKAN pengantar atau latar sejarah panjang. Penonton paling banyak pergi di detik 5-10."""

RUMUS_HOOK = [
    {"id": "angka", "nama": "Angka mengejutkan",
     "bentuk": "satu angka pasti yang belum diketahui penonton, disebut datar, langsung terasa akibatnya",
     "contoh": "Suara Krakatau 1883 terdengar hampir lima ribu kilometer?",
     "hindari": "angka kira-kira atau tidak pasti; kalau tidak ada angka yang pasti, pakai rumus lain"},
    {"id": "salah-kaprah", "nama": "Kesalahan yang sedang dilakukan",
     "bentuk": "sebut kesalahan yang kemungkinan sedang dilakukan penonton sekarang",
     "contoh": "Charger kamu masih menancap tanpa HP di stopkontak?",
     "hindari": "kesalahan yang jarang dilakukan orang; harus umum dan bisa dicek penonton dalam sedetik"},
    {"id": "bantah", "nama": "Membantah anggapan umum",
     "bentuk": "sebut anggapan yang dipercaya banyak orang, lalu tunjukkan bahwa itu keliru",
     "contoh": "Benarkah kelelawar itu buta seperti kata orang?",
     "hindari": "membantah tanpa bukti; buktinya harus muncul di adegan 2-3"},
    {"id": "paling", "nama": "Paling atau satu-satunya",
     "bentuk": "yang terbesar, terdalam, tertua, atau satu-satunya di kategorinya",
     "contoh": "Danau terdalam di Asia Tenggara ternyata ada di Sulawesi?",
     "hindari": "klaim paling yang tidak pasti benar; sebut dibanding apa"},
    {"id": "pertanyaan-penonton", "nama": "Pertanyaan penonton",
     "bentuk": "pertanyaan persis yang biasa diketik atau diucapkan orang sehari-hari",
     "contoh": "Kenapa dispenser galon bikin tagihan listrik naik?",
     "hindari": "pertanyaan kuis yang tidak pernah ditanyakan orang"},
    {"id": "dulu-sekarang", "nama": "Dulu dan sekarang",
     "bentuk": "dua keadaan yang berbeda jauh, dulu dan sekarang",
     "contoh": "Dulu Jawa dan Sumatra menyatu, kenapa sekarang terpisah?",
     "hindari": "topik yang gambarnya tidak bisa menunjukkan dua keadaan itu"},
    {"id": "peringatan", "nama": "Peringatan",
     "bentuk": "bahaya atau kerugian nyata yang bisa menimpa penonton",
     "contoh": "Jangan mendekati pantai saat air laut tiba-tiba surut!",
     "hindari": "bahaya kecil yang dibesar-besarkan; itu terasa bohong"},
    {"id": "daftar", "nama": "Daftar berhitung",
     "bentuk": "jumlah pasti disebut di kalimat pertama, lalu naskah membahas semuanya",
     "contoh": "Tiga tanda tsunami datang, sudah tahu yang ketiga?",
     "hindari": "jumlah yang tidak cocok dengan isi naskah, atau butir yang mirip satu sama lain"},
    {"id": "tersembunyi", "nama": "Hal yang jarang disadari",
     "bentuk": "sesuatu yang ada di depan mata tapi hampir tidak ada yang memperhatikan",
     "contoh": "Siapa sebenarnya Bajo di nama Labuan Bajo?",
     "hindari": "mengaku punya informasi rahasia atau orang dalam"},
    {"id": "mustahil", "nama": "Terdengar mustahil",
     "bentuk": "pernyataan yang terdengar tidak mungkin, lalu dibuktikan",
     "contoh": "Burung Sulawesi ini menetaskan telur pakai panas bumi?",
     "hindari": "bukti yang baru muncul di akhir; mulai buktikan di adegan 2"},
    {"id": "adu", "nama": "Adu dua pilihan",
     "bentuk": "dua hal yang dibandingkan, satu menang",
     "contoh": "Komodo atau buaya, gigitan siapa yang lebih kuat?",
     "hindari": "perbandingan tanpa pemenang yang jelas; sebut yang kalah"},
    {"id": "asal-usul", "nama": "Asal-usul",
     "bentuk": "dari mana sebuah nama, kata, atau benda sebenarnya berasal",
     "contoh": "Dari mana sebenarnya nama Indonesia berasal?",
     "hindari": "cerita rakyat yang disajikan sebagai fakta; pakai asal-usul yang tercatat pasti"},
    {"id": "sapa-penonton", "nama": "Menyapa penonton tertentu",
     "bentuk": "sebut penonton yang dituju di 6 kata pertama, sesempit mungkin",
     "contoh": "Kamu yang tinggal dekat pantai, sudah hafal tanda ini?",
     "hindari": "sasaran terlalu luas seperti \"kamu yang suka sejarah\""},
    {"id": "kaitan-indonesia", "nama": "Kaitan tak terduga dengan Indonesia",
     "bentuk": "hubungan mengejutkan antara topik dan Indonesia atau kehidupan sehari-hari",
     "contoh": "Kenapa ada kampung Portugis di Jakarta Utara?",
     "hindari": "kaitan yang dipaksakan atau tidak benar"},
]

BY_ID = {r["id"]: r for r in RUMUS_HOOK}


def pilih(history, hindari_terakhir=3):
    """One formula for this video, never one of the last `hindari_terakhir` used (history entries carry "pola_hook")."""
    dipakai = [h.get("pola_hook") for h in reversed(history or []) if h.get("pola_hook") in BY_ID][:hindari_terakhir]
    calon = [r for r in RUMUS_HOOK if r["id"] not in dipakai] or RUMUS_HOOK
    return random.choice(calon)


def instruksi(r):
    """Prompt lines telling the writer which formula THIS video's hook must use."""
    return (f'- Untuk video INI, hook WAJIB memakai rumus "{r["nama"]}": {r["bentuk"]}.\n'
            f'  Contoh bentuknya (topik lain, jangan disalin): "{r["contoh"]}"\n'
            f'  Hindari: {r["hindari"]}.\n'
            '  Kalau rumus ini membuat hook jadi tidak benar untuk topik ini, pakai rumus "Pertanyaan penonton" saja.')


def daftar(contoh=True):
    """Short list of all formulas, for prompts where the writer picks one (manual templates, idea finder)."""
    baris = [f'  {i}. {r["nama"]}: {r["bentuk"]}' + (f' (contoh: "{r["contoh"]}")' if contoh else "")
             for i, r in enumerate(RUMUS_HOOK, 1)]
    return "\n".join(baris)
