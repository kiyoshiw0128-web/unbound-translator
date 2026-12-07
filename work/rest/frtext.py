"""English FireRed strings from the pokefirered decomp (~/dev/tools/pokefirered) as a normalised set.
Used only to recognise Unbound text that is byte-for-byte vanilla FireRed wording (a hint for 'FireRed leftover' decisions)."""
import re, unicodedata, os, json
from pathlib import Path
FR = Path(os.environ.get("POKEFIRERED", Path.home() / "dev/tools/pokefirered"))

def norm(t):
    t = re.sub(r"\[[^\]]*\]", "", t)            # Unbound placeholders
    t = re.sub(r"\{[^}]*\}", "", t)             # decomp {PLAYER}, {STR_VAR_1}, {COLOR ...}
    t = re.sub(r"\\[nlp]|\$", " ", t)
    t = unicodedata.normalize("NFKD", t)
    return re.sub(r"[^a-z0-9]", "", t.lower())

STR = re.compile(r'^\s*\.string\s+"((?:[^"\\]|\\.)*)"')
CSTR = re.compile(r'"((?:[^"\\]|\\.)*)"')

def fr_origins():
    """{normalised string: set of origins}; origin = 'map:<MapName>' for data/maps/*/scripts.inc|text.inc, else the path relative to the decomp."""
    out = {}
    def add(t, p):
        k = norm(t)
        if k:
            rel = p.relative_to(FR).as_posix()
            o = "map:" + rel.split("/")[2] if rel.startswith("data/maps/") else rel
            out.setdefault(k, set()).add(o)
    for p in list((FR / "data").rglob("*")) + list((FR / "src").rglob("*")):
        if not p.is_file() or p.suffix not in (".inc", ".s", ".h", ".c", ".txt"):
            continue
        try:
            lines = p.read_text(encoding="utf-8", errors="ignore").splitlines()
        except Exception:
            continue
        cur = []
        for ln in lines:
            m = STR.match(ln)
            if m:
                cur.append(m.group(1))
                continue
            if cur:
                add("".join(cur), p)
                cur = []
            if '_("' in ln or ln.strip().startswith('"'):
                pass
        if cur:
            add("".join(cur), p)
        if p.suffix in (".h", ".c"):
            txt = "\n".join(lines)
            for m in re.finditer(r'_\(((?:\s*"(?:[^"\\]|\\.)*"\s*)+)\)', txt):
                add("".join(CSTR.findall(m.group(1))), p)
    return out


def fr_strings():
    return set(fr_origins())

if __name__ == "__main__":
    s = fr_strings()
    print(len(s))
