"""Pronunciation fixes for the paid voice (ElevenLabs, now Reyy): only the TTS input changes, subtitles keep the original text.
Acronyms in capitals are spelled with Indonesian letter names (PBB -> "Pé Bé Bé"), except ones read as a word (ASEAN, NASA).
config "lafal": {"KATA": "cara baca"} adds or overrides entries."""
import re

# Indonesian letter names, written so the voice says the open "é" (not the "e" of "emas")
HURUF = {
    "A": "A", "B": "Bé", "C": "Cé", "D": "Dé", "E": "É", "F": "Èf", "G": "Gé", "H": "Ha", "I": "I", "J": "Jé",
    "K": "Ka", "L": "Èl", "M": "Èm", "N": "Èn", "O": "O", "P": "Pé", "Q": "Ki", "R": "Èr", "S": "Ès", "T": "Té",
    "U": "U", "V": "Fé", "W": "Wé", "X": "Èks", "Y": "Yé", "Z": "Zèt",
}
# acronyms that are read as a word, not letter by letter
KATA = {
    "ASEAN", "NASA", "NATO", "UNESCO", "UNICEF", "OPEC", "FIFA", "BRICS", "COVID", "AIDS", "ABRI", "POLRI", "HAM", "LIPI",
    "BRIN", "BULOG", "PEMILU", "PERSIB", "PERSIJA", "SEA", "APEC", "ISIS", "LASER", "RADAR", "SONAR",
}
# fixed readings
TETAP = {"WHO": "Wé Ha O", "UNHCR": "U Èn Ha Cé Èr", "TV": "Tivi", "AC": "A Cé", "OK": "Oké"}
ROMAWI = re.compile(r"^(?=[IVXLC]+$)M{0,3}(C[MD]|D?C{0,3})(X[CL]|L?X{0,3})(I[XV]|V?I{0,3})$")


def eja(kata):
    return " ".join(HURUF.get(c, c) for c in kata)


def lafal(text, cfg=None):
    extra = {str(k).upper(): str(v) for k, v in ((cfg or {}).get("lafal") or {}).items()}

    def ganti(m):
        w = m.group(0)
        if w in extra:
            return extra[w]
        if w in TETAP:
            return TETAP[w]
        if w in KATA or ROMAWI.match(w):
            return w
        return eja(w)

    # all-caps tokens of 2-6 letters (optionally with a trailing plural/possessive like "PBB-nya" kept intact)
    return re.sub(r"(?<![\w-])[A-Z]{2,6}(?![a-z])", ganti, text)


if __name__ == "__main__":
    for t in ["Perserikatan Bangsa-Bangsa atau PBB berdiri tahun 1945.", "KPK, DPR, TNI dan BUMN.",
              "ASEAN dan NASA.", "Perang Dunia II.", "Majelis Umum PBB di Paris.", "Kata WHO, RI dan HAM."]:
        print(lafal(t, {"lafal": {}}))
