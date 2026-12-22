"""Word times for the subtitles and the animation keys: map the voice's word timestamps onto the script words."""
import re


def _norm(w):
    return re.sub(r"[^0-9a-z]", "", str(w).lower())


def selaraskan(narasi, tokens):
    """narasi: the script text; tokens: [(start, end, word)] from edge-tts (may spell out acronyms/numbers, so
    token count differs). Returns one start time per narasi word, never going backwards."""
    words = narasi.split()
    if not tokens:
        return []
    out, j = [], 0
    for n, w in enumerate(words):
        out.append(float(tokens[min(j, len(tokens) - 1)][0]))
        j += 1
        if n + 1 < len(words):
            nxt = _norm(words[n + 1])
            for look in range(j, min(j + 6, len(tokens))):
                if _norm(tokens[look][2]) == nxt:
                    j = look
                    break
    for k in range(1, len(out)):
        out[k] = max(out[k], out[k - 1])
    return out
