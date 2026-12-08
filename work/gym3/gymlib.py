"""Shared helpers for the gym3 Stage A/B/C tools (checker, batch builder, build script).

Everything here wraps the project's own code: 004 controlfix (run as a subprocess, exactly as the
documented pipeline does), lib.pcs_text.Charmap('ja') and 005's encode_text/compact_ability_description.
"""
from __future__ import annotations

import json
import os
import re
import runpy
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SHARED = ROOT / "work/gym3"          # prepared.json, mapscan.json, proper_nouns.json, names_lookup.json (one copy for every round)
GYM = os.environ.get("GYM", "gym3")  # round selected by the caller: GYM=gym6 .venv/bin/python work/gym3/<tool>.py
W = ROOT / "work" / GYM              # this round's selection / batches / filled / build output
sys.path.insert(0, str(ROOT))

from lib.gen3_font import NORMAL_JAPANESE_GLYPH_WIDTHS, RUNTIME_BUFFER_WIDTH, SINGLE_BYTE_GLYPH_WIDTHS  # noqa: E402
from lib.pcs_text import JAPANESE_CHAR_TO_BYTE, Charmap, fc_arg_count  # noqa: E402
from lib.translation_glossary import load_glossary  # noqa: E402
from lib.translation_tokens import (  # noqa: E402
    SEMANTIC_PLACEHOLDER_RE,
    restore_semantic_token_placeholders,
    strip_hma_quotes,
)

CM = Charmap("ja")
_inj = None
_glossary = None
_ctl = None

DIALOGUE_CATEGORIES = {"scripts", "plain_scripts", "pointer_texts", "gendered_dialogue_fragments"}
FIELD_LINE_PX = 208          # field dialogue box (English source lines reach ~200px)
BATTLE_LINE_PX = 222         # ROM-proven battle message window (docs/ja-phase6-renderer-widths-final.md)
SCREEN_PX = 240
# categories whose wrapped output must not use more lines per page than the English source
STRICT_LINE_CATEGORIES = {"move_descriptions", "item_descriptions", "ability_descriptions",
                          "pokedex_descriptions", "menu_pokemon_summary"}
BATTLE_MIN_LINES = 2
LAYOUT_RE = re.compile(r"\\[nlp](?![A-Za-z])|\n|\r")
KANJI_RE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")


# The Pokédex prints the species category and then, as a separate string (scr_415F8F, " Pokémon"), the suffix.
# So a pokedex_species text never ends in ポケモン; the build sets the suffix string itself (work/gym3/build.py).
DEX_SPECIES_CATEGORY = "pokedex_species"
DEX_SUFFIX_ID = "scr_415F8F"
DEX_SUFFIX = "ポケモン"


def strip_dex_suffix(text):
    """The category without its trailing ポケモン (the suffix string carries it)."""
    return text[:-len(DEX_SUFFIX)] if text.endswith(DEX_SUFFIX) and len(text) > len(DEX_SUFFIX) else text


def injector():
    global _inj
    if _inj is None:
        _inj = runpy.run_path(str(ROOT / "005_hybrid_injector.py"))
    return _inj


def glossary():
    global _glossary
    if _glossary is None:
        _glossary = load_glossary(ROOT / "glossaries/ja.json", expected_language="ja")
    return _glossary


def load_prepared():
    return {e["id"]: e for e in json.loads((SHARED / "prepared.json").read_text(encoding="utf-8"))["entries"]}


def load_selection():
    return json.loads((W / "selection.json").read_text(encoding="utf-8"))


def prior_translations(names):
    """{id: (round, ja)} for every non-empty answer in the earlier rounds' filled/*.json plus their PokeAPI prefills.
    ja is the answer as written (a list for FA-segmented entries); a later round never re-selects these ids."""
    out = {}
    for name in names:
        d = ROOT / "work" / name
        for f in sorted((d / "filled").glob("*.json")):
            doc = json.loads(f.read_text(encoding="utf-8"))
            rows = doc["translations"] if "translations" in doc else {
                r["id"]: (r.get("ja_segments") if r.get("fa_segments") else r.get("ja")) for r in doc["entries"]}
            for i, v in rows.items():
                if v if isinstance(v, str) else any(x.strip() for x in v or []):
                    out[i] = (name, v)
        pf = d / "prefilled.json"
        if pf.exists():
            for i, v in json.loads(pf.read_text(encoding="utf-8"))["entries"].items():
                out[i] = (name, v["ja"])
    return out


# ------------------------------------------------------------------ encodability

def bad_chars(text: str, layout: bool = False):
    """Characters of a translator string that the Japanese PCS page cannot show (tokens excluded).
    layout=True also drops the explicit \\n \\l \\p break tokens (see explicit_layout)."""
    probe = SEMANTIC_PLACEHOLDER_RE.sub("", text)
    if layout:
        probe = re.sub(r"\\(?:[nl]|p(?!k))", "", probe)
    probe = re.sub(r"\\(?:CC[0-9A-Fa-f]{4,10}|btn[0-9A-Fa-f]{2}|\\[0-9A-Fa-f]{2}|\?[0-9A-Fa-f]{2}|9[0-9A-Fa-f]{2}|F[0-9A-Fa-f]|!?[0-9A-Fa-f ]+|pk|Po|mn|Ke|Bl|Lo|Ck|Lv|qo|qc|sm|sf|au|ad|al|ar|e|d|\.|<|>|\+|r)", "", probe)
    probe = re.sub(r"\[[A-Za-z0-9_]+\]", "", probe)
    bad = []
    for ch in probe:
        norm = CM._sanitize(ch)  # what the codec would actually encode (fullwidth digits/letters -> ASCII, 、 -> ,)
        if all(c in JAPANESE_CHAR_TO_BYTE or c == "\n" for c in norm):
            continue
        if ch not in bad:
            bad.append(ch)
    return bad


# ------------------------------------------------------------------ pixel widths (single-byte kana; FC15 runs use the JP table)

def line_widths(translated: str, buffer_px: int = RUNTIME_BUFFER_WIDTH):
    """Pixel width of every display line of a final (controlfixed) string. FD buffers count buffer_px (default 54)."""
    enc = CM.encode(translated)
    widths, cur, i, ja = [], 0, 0, False
    while i < len(enc):
        b = enc[i]
        i += 1
        if b == 0xFF:
            break
        if b == 0xFC:
            cmd = enc[i]
            i += 1 + fc_arg_count(cmd)
            if cmd == 0x15:
                ja = True
            elif cmd == 0x16:
                ja = False
            continue
        if b == 0xFD:
            cur += buffer_px
            i += 1
            continue
        if b in (0xF7, 0xF8, 0xF9):
            i += 1
            continue
        if b in (0xFA, 0xFB, 0xFE):
            widths.append(cur)
            cur = 0
            continue
        cur += (10 if b == 0 else NORMAL_JAPANESE_GLYPH_WIDTHS[b]) if ja else SINGLE_BYTE_GLYPH_WIDTHS[b]  # ja: only the FC15 fallback runs
    widths.append(cur)
    return widths


def page_line_counts(text: str):
    """Max display lines on any page: pages are split at \\l-free blank lines / FB."""
    text = text.replace("[japanese]", "").replace("[latin]", "")
    pages = re.split(r"\n\n|\\p", text.replace("\\l", "\n"))
    return max((len([l for l in p.split("\n") if l.strip()]) for p in pages), default=0)


def explicit_layout(prep):
    """True when the answer may carry its own line/page breaks: the category is one controlfix never wraps (pointer_texts, e.g. signs and
    boxes whose English already has hand-made \\n / blank-line breaks) and the English source itself contains breaks. Everything else
    keeps the rule 'layout is added by controlfix'."""
    return prep["category"] == "pointer_texts" and bool(LAYOUT_RE.search(prep["original"]))


def layout_pages(text: str):
    """[[line, ...], ...]: pages split at \\p (a blank line is a page break, as in 004), lines at \\n / \\l. Counts every line, empty ones too."""
    t = text.replace("[japanese]", "").replace("[latin]", "").replace("\r\n", "\n").replace("\r", "\n")
    t = re.sub(r"\n{2,}", lambda m: "\\p" * (len(m.group(0)) // 2) + ("\\n" if len(m.group(0)) % 2 else ""), t).replace("\n", "\\n")
    return [re.split(r"\\[nl]", pg) for pg in re.split(r"\\p(?!k)", t)]


def layout_errors(en_original: str, ja_final: str):
    """Japanese layout may not use more pages than the English, nor more lines on page k than English page k."""
    en_p, ja_p = layout_pages(en_original), layout_pages(ja_final)
    errs = []
    if len(ja_p) > len(en_p):
        errs.append(f"{len(ja_p)} pages, the English source has {len(en_p)}")
    for k, (jp, ep) in enumerate(zip(ja_p, en_p), 1):
        if len(jp) > len(ep):
            errs.append(f"page {k} has {len(jp)} lines, the English page has {len(ep)}")
    return errs


# ------------------------------------------------------------------ pipeline entries

def make_pipeline_entry(prep, rec, ja):
    """003-style entry (prepared fields + translated) for one filled batch row.
    ja is a str (normal entries) or list[str] (FA entries). Raises ValueError on structural problems."""
    e = {k: v for k, v in prep.items()}
    if rec.get("fa_segments"):
        e["control_segments"] = [{"text": s["text"], "after_control": s["after"]} for s in rec["fa_segments"]]
        e["translated_segments"] = list(ja)
        e["fa_layout_reviewed"] = True
        e["translated"] = "".join(ja)  # truthy marker; controlfix rebuilds from segments
    else:
        e["translated"] = restore_semantic_token_placeholders(ja, prep.get("semantic_token_placeholders") or [])
    return e


def run_controlfix(entries):
    """Run the real 004 on a list of 003-style entries; returns {id: fixed_entry}."""
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        (td / "in.json").write_text(json.dumps({"entries": entries}, ensure_ascii=False), encoding="utf-8")
        r = subprocess.run(
            [sys.executable, str(ROOT / "004_controlfix_translations.py"), str(td / "in.json"), "-o", str(td / "out.json"),
             "--source", str(SHARED / "prepared.json"), "--report", str(td / "report.json"), "--target-lang", "ja"],
            cwd=ROOT, capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError("004 controlfix failed:\n" + r.stdout[-800:] + r.stderr[-800:])
        out = json.loads((td / "out.json").read_text(encoding="utf-8"))["entries"]
        report = json.loads((td / "report.json").read_text(encoding="utf-8"))
    return {e["id"]: e for e in out}, report


# ------------------------------------------------------------------ the per-entry checks

def token_sequence(text):
    """Placeholder sequence in order (normal entries)."""
    return SEMANTIC_PLACEHOLDER_RE.findall(text)


def precheck(rec, prep, ja):
    """Cheap structural checks before controlfix. Returns list of error strings."""
    errs = []
    if rec.get("fa_segments"):
        segs = rec["fa_segments"]
        if not isinstance(ja, list) or not all(isinstance(x, str) for x in ja):
            return ["ja_segments must be a list of strings"]
        if len(ja) != len(segs):
            return [f"ja_segments has {len(ja)} items, source has {len(segs)} segments"]
        from collections import Counter as C
        import importlib.util
        ctl = _controlfix()
        for n, (s, t) in enumerate(zip(segs, ja), 1):
            if (s["text"].strip() == "") != (t.strip() == ""):
                errs.append(f"segment {n}: must be empty exactly when the source segment is empty")
            if LAYOUT_RE.search(t) or "[japanese]" in t or "[latin]" in t:
                errs.append(f"segment {n}: contains a layout break or page switch (the boundaries are fixed)")
            if ctl.control_sequence(s["text"]) != ctl.control_sequence(t):
                errs.append(f"segment {n}: control tokens differ or are reordered: "
                            f"source {ctl.control_sequence(s['text'])} vs ja {ctl.control_sequence(t)}")
            b = bad_chars(t)
            if b:
                errs.append(f"segment {n}: characters not encodable in the kana page: {''.join(b)!r}"
                            + (" (kanji)" if any(KANJI_RE.match(c) for c in b) else ""))
        return errs
    # normal entry
    if not isinstance(ja, str):
        return ["ja must be a string"]
    if not ja.strip():
        return ["ja is empty"]
    explicit = explicit_layout(prep)
    if ja != (ja.strip(" \u3000") if explicit else ja.strip()):
        errs.append("ja has leading/trailing whitespace")
    if "[japanese]" in ja or "[latin]" in ja or (LAYOUT_RE.search(ja) and not explicit):
        errs.append("ja contains a line break/page marker (\\n, \\l, \\p, newline, [japanese], [latin]); layout is added by controlfix "
                    "(explicit breaks are only allowed when the English source has its own, category pointer_texts)")
    b = bad_chars(ja, layout=explicit)
    if b:
        errs.append(f"characters not encodable in the kana page: {''.join(b)!r}" + (" (kanji)" if any(KANJI_RE.match(c) for c in b) else ""))
    exp = [p["placeholder"] for p in (prep.get("semantic_token_placeholders") or [])]
    got = token_sequence(ja)
    if Counter(exp) != Counter(got):
        missing = list((Counter(exp) - Counter(got)).elements())
        extra = list((Counter(got) - Counter(exp)).elements())
        errs.append(f"placeholders differ: missing {missing} extra {extra}")
    elif exp != got:
        errs.append(f"placeholders are in a different order: expected {exp}, got {got} (order must match the source)")
    return errs


_ctl_mod = None


def _controlfix():
    global _ctl_mod
    if _ctl_mod is None:
        import importlib.util
        spec = importlib.util.spec_from_file_location("controlfix004", ROOT / "004_controlfix_translations.py")
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        _ctl_mod = m
    return _ctl_mod


def postcheck(rec, prep, ja, fixed):
    """Checks on the controlfixed entry. Returns (errors, warnings, info)."""
    errs, warns, info = [], [], {}
    cat = prep["category"]
    if fixed is None or not fixed.get("translated"):
        why = (fixed or {}).get("fa_placement_reason") or "controlfix produced no translation"
        return [f"controlfix rejected the entry: {why}"], warns, info
    final = fixed["translated"]
    orig = strip_hma_quotes(prep["original"])
    ctl = _controlfix()
    if not ctl.controls_match(ctl.strip_japanese_page(final), orig):
        errs.append(f"critical controls differ from the source after controlfix: {ctl.control_sequence(ctl.strip_japanese_page(final))} vs {ctl.control_sequence(orig)}")
    try:
        enc = injector()["encode_text"](CM, final, plain_script=cat == "plain_scripts")
    except Exception as exc:  # noqa: BLE001
        return errs + [f"cannot encode: {exc}"], warns, info
    info["bytes"] = len(enc)
    slot = prep["byte_length"]
    info["slot"] = slot
    if cat == "ability_descriptions":
        comp = injector()["compact_ability_description"](enc, injector()["encode_text"](CM, "."))
        if comp != enc:
            errs.append(f"ability description is {len(enc)} bytes; the game keeps only {injector()['ABILITY_DESCRIPTION_MAX_BYTES']} (injector would cut it)")
    if len(enc) > slot:
        if not rec["can_relocate"]:
            errs.append(f"{len(enc)} bytes > fixed slot {slot} bytes ({rec.get('reloc_note', 'fixed slot')})")
        else:
            info["relocates"] = True
            if len(enc) > max(4 * slot, slot + 120):
                warns.append(f"{len(enc)} bytes is much longer than the {slot}-byte slot (relocates; uses shared free space)")
    widths = line_widths(final, 0)          # the text itself, runtime names counted as 0
    worst = line_widths(final)              # runtime names at the project's 54px model
    info["max_px"] = max(widths)
    info["max_px_worst"] = max(worst)
    limit = None
    if cat == "battle_messages":
        limit = BATTLE_LINE_PX
    elif cat in DIALOGUE_CATEGORIES:
        limit = FIELD_LINE_PX
    if limit and max(widths) > limit:
        errs.append(f"a line is {max(widths)}px wide before any runtime name, limit {limit}px (widths {widths})")
    elif limit and max(worst) > limit:
        warns.append(f"with runtime names at 54px each a line reaches {max(worst)}px (limit {limit}px); real names are shorter, playtest this one")
    elif not limit and max(widths) > SCREEN_PX:
        errs.append(f"a line is {max(widths)}px, wider than the 240px screen")
    elif not limit and cat not in STRICT_LINE_CATEGORIES and max(widths) > max(int(rec.get("en_px", 0) * 1.6), rec.get("en_px", 0) + 24, 60):
        warns.append(f"widest line {max(widths)}px; English was {rec.get('en_px')}px (menu/label windows are not proven, keep it near the English width)")
    en_lines = page_line_counts(orig)
    ja_lines = page_line_counts(final)
    info["lines"] = (en_lines, ja_lines)
    if cat in STRICT_LINE_CATEGORIES and ja_lines > en_lines:
        errs.append(f"{ja_lines} lines after wrapping, the source has {en_lines}")
    if cat == "battle_messages" and ja_lines > max(en_lines, BATTLE_MIN_LINES):
        errs.append(f"battle message needs {ja_lines} lines after wrapping, the window shows {max(en_lines, BATTLE_MIN_LINES)}")
    if explicit_layout(prep):
        errs += [f"explicit layout: {m}" for m in layout_errors(orig, ctl.strip_japanese_page(final))]
    # glossary on the unwrapped text
    if rec.get("fa_segments"):
        flat = " ".join(ja)
    else:
        flat = restore_semantic_token_placeholders(ja, prep.get("semantic_token_placeholders") or [])
    src_flat = prep.get("translation_source") or ""
    miss = glossary().missing_targets(src_flat, flat, cat, entry_id=prep["id"]) if src_flat else []
    kinds = {}
    for a, b, term in glossary().matches(src_flat, cat, entry_id=prep["id"]):
        kinds.setdefault(term.target_for(cat), set()).add(term.kind)
    for target, want, have in miss:
        msg = f"glossary: {target!r} must appear {want}x (found {have}x)"
        # generic vocabulary words (kind 'term': puzzle, reward, stealth, ...) are advisory; names/places/titles are binding
        (warns if kinds.get(target) == {"term"} else errs).append(msg)
    return errs, warns, info
