#!/usr/bin/env python3
"""Validate one filled translation batch.

    .venv/bin/python work/gym3/check_batch.py work/gym3/filled/001.json
    .venv/bin/python work/gym3/check_batch.py FILLED.json --pristine work/gym3/batches   (default dir)
    options: --allow-incomplete   untranslated entries are reported as PENDING instead of errors
             --json OUT.json      machine-readable per-entry result (used by build.py)

Every filled entry goes through the project's own pipeline (004 controlfix --target-lang ja, then the 005
injector's encoder) and is judged on the controlfixed result:
  * kana only: every character must exist on the Japanese PCS page (no kanji, no 「」, no fullwidth Latin)
  * control tokens: same placeholders, same order, same count (FA entries: per source segment)
  * fits: fixed slots by encoded bytes; ability descriptions by the 46-byte cap; relocatable text is allowed to grow
  * RAM copies: an entry listed in work/gym3/ram_copy_capacity.json is copied by game code into a fixed RAM buffer;
    its encoded bytes (FF included) must not exceed the listed capacity (the Francis/Fresia prologue crash)
  * widths/lines: field dialogue <=208px, battle <=222px, <=screen, line count not above the English page for
    description categories and battle messages
  * Pokédex categories (pokedex_species) do not end in ポケモン: the dex draws that suffix as a separate string
  * glossary names/places/titles from glossaries/ja.json appear (generic 'term' words only warn)
  * WARNING only: English proper nouns of work/gym3/proper_nouns.json found in `en` whose Japanese is missing
Input may be the full batch file with ja/ja_segments filled in, or the compact answer file
  {"batch": "003", "translations": {"<id>": "ja text" | ["segment", ...]}, "skip": {"<id>": "reason"}}
Exit status 1 if any entry has an error.
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gymlib import (DEX_SPECIES_CATEGORY, DEX_SUFFIX, SHARED, W, load_prepared, make_pipeline_entry, postcheck, precheck,  # noqa: E402
                    run_controlfix, strip_dex_suffix)

def load_filled(path, pristine_dir):
    """Accept the full filled batch file or the compact answer file
    {"batch": "003", "translations": {id: "ja" | ["seg", ...]}, "skip": {id: "reason"}}.
    Returns (filled_doc, pristine_doc)."""
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    pristine = json.loads((Path(pristine_dir) / f"{doc['batch']}.json").read_text(encoding="utf-8"))
    if "translations" not in doc:
        return doc, pristine
    tr, sk = doc.get("translations", {}), doc.get("skip", {})
    unknown = [i for i in list(tr) + list(sk) if i not in {r["id"] for r in pristine["entries"]}]
    rows = []
    for r in pristine["entries"]:
        r = dict(r)
        v = tr.get(r["id"])
        if r.get("fa_segments"):
            r["ja_segments"] = v if v is not None else r["ja_segments"]
        else:
            r["ja"] = v if v is not None else r["ja"]
        r["skip"] = sk.get(r["id"], "")
        rows.append(r)
    rows += [{"id": i, "unknown_id": True} for i in unknown]
    return {"batch": doc["batch"], "entries": rows}, pristine


PROPER_NOUNS_PATH = SHARED / "proper_nouns.json"
PROPER_NOUNS_OVERLAY = W / "proper_nouns_overlay.json"  # later rounds only ADD terms; a changed shared value is an error
# keys that are also ordinary English words or short first names; skipped to keep the warning quiet
PROPER_NOUN_SKIP = {"Trainer", "Trainers", "Gym", "Gyms", "Badge", "Badges", "Ability", "Abilities", "Nature", "Bike", "Boss",
                    "Player", "Lady", "LADY", "Twins", "Raid", "Ranger", "Breeder", "Worker", "Shadow", "Rival", "Leader",
                    "Mark", "Guy", "Ruby", "Dale", "Cole", "Robin", "Sally", "Cooper", "Foster", "Clark", "Patty", "Lily",
                    "Coins", "COINS", "Pokémon", "Successor", "Bill", "Nat", "Tamer", "Painter", "Developer", "Collector", "Camper", "Rocker"}
_PN_END = r"(?![\w]|’(?:t|ll|m|d|re|ve)\b)"


def load_proper_nouns():
    try:
        pn = json.loads(PROPER_NOUNS_PATH.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []
    if PROPER_NOUNS_OVERLAY != PROPER_NOUNS_PATH and PROPER_NOUNS_OVERLAY.exists():
        extra = json.loads(PROPER_NOUNS_OVERLAY.read_text(encoding="utf-8"))
        clash = {k: (pn[k], v) for k, v in extra.items() if k in pn and pn[k] != v}
        if clash:
            raise SystemExit(f"{PROPER_NOUNS_OVERLAY} changes shared proper nouns: {clash}")
        pn = {**pn, **extra}
    keys = [k for k in pn if k not in PROPER_NOUN_SKIP and len(k) > 3 and k[0].isupper()]
    return sorted(((k, pn[k]) for k in keys), key=lambda kv: -len(kv[0]))


def proper_noun_warnings(en, ja, pn_items):
    """WARN for each English proper noun in `en` whose fixed Japanese (proper_nouns.json) is absent from `ja`.
    Longest keys match first and are blanked out, so 'Black Ferrothorn' is not also reported as 'Black'."""
    text = re.sub(r"\[[a-z0-9-]+\]", " ", en.replace("'", "’"))
    squash = lambda t: re.sub(r"[\s　]+", "", t)  # noqa: E731 - spaces are word breaks in kana-only text
    ja_all = squash(" ".join(ja) if isinstance(ja, list) else ja)
    out = []
    for k, v in pn_items:
        pat = re.compile(r"(?<![\w’])" + re.escape(k.replace("'", "’")) + _PN_END)
        if not pat.search(text):
            continue
        text = pat.sub(lambda m: " " * len(m.group(0)), text)
        if squash(v) not in ja_all:
            out.append(f"proper noun '{k}' should appear as '{v}' (work/gym3/proper_nouns.json or the round's proper_nouns_overlay.json)")
    return out


RAM_COPY_CAPACITY = json.loads((SHARED / "ram_copy_capacity.json").read_text(encoding="utf-8"))["entries"]


def ram_copy_errors(entry_id, encoded_bytes):
    c = RAM_COPY_CAPACITY.get(entry_id)
    if c is None or encoded_bytes <= c["capacity"]:
        return []
    return [f"{encoded_bytes} bytes > {c['capacity']}-byte RAM buffer {c['dest']} ({c['copy']}); shorten it "
            f"(work/gym3/ram_copy_capacity.json)"]


IMMUTABLE = ("id", "category", "en", "placeholders", "en_raw", "fa_segments", "limits", "can_relocate")


def evaluate(pristine_doc, filled_doc, allow_incomplete=False, prep=None):
    prep = prep or load_prepared()
    pn_items = load_proper_nouns()
    pr = {r["id"]: r for r in pristine_doc["entries"]}
    out, seen = {}, set()
    todo = []
    for fr in filled_doc["entries"]:
        i = fr.get("id")
        res = {"errors": [], "warnings": [], "info": {}, "status": "ok"}
        out[i] = res
        if i not in pr:
            res["errors"].append("id is not in the pristine batch")
            continue
        if i in seen:
            res["errors"].append("duplicate id in filled batch")
            continue
        seen.add(i)
        base = pr[i]
        changed = [k for k in IMMUTABLE if fr.get(k) != base.get(k)]
        if changed:
            res["errors"].append(f"read-only field(s) were modified: {changed}")
            continue
        fa = bool(base.get("fa_segments"))
        ja = fr.get("ja_segments") if fa else fr.get("ja")
        skip = (fr.get("skip") or "").strip()
        empty = (not any(s.strip() for s in ja)) if fa and isinstance(ja, list) else (not ja or not str(ja).strip())
        if empty and skip:
            res["status"] = "skipped"
            res["warnings"].append(f"skipped by translator: {skip}")
            continue
        if empty:
            res["status"] = "pending"
            if not allow_incomplete:
                res["errors"].append("not translated (fill ja / ja_segments, or set skip with a reason)")
            continue
        if skip:
            res["warnings"].append("both a translation and a skip reason are present; the translation is used")
        errs = precheck(base, prep[i], ja)
        if errs:
            res["errors"].extend(errs)
            continue
        if base["category"] == DEX_SPECIES_CATEGORY and strip_dex_suffix(ja.strip()) != ja.strip():
            res["errors"].append(f"Pokédex category must not end in {DEX_SUFFIX}: the dex prints that suffix as its own string "
                                 f"(scr_415F8F); write '{strip_dex_suffix(ja.strip())}'")
            continue
        res["ja"] = ja
        res["warnings"].extend(proper_noun_warnings(base["en"], ja, pn_items))
        todo.append((i, base, ja))
    for i in pr:
        if i not in seen and i not in out:
            out[i] = {"errors": ["entry missing from filled batch"], "warnings": [], "info": {}, "status": "missing"}
    if todo:
        entries = [make_pipeline_entry(prep[i], base, ja) for i, base, ja in todo]
        fixed, _report = run_controlfix(entries)
        for i, base, ja in todo:
            errs, warns, info = postcheck(base, prep[i], ja, fixed.get(i))
            errs += ram_copy_errors(i, info.get("bytes", 0))
            out[i]["errors"].extend(errs)
            out[i]["warnings"].extend(warns)
            out[i]["info"] = info
            if not errs:
                out[i]["fixed_translated"] = fixed[i]["translated"]
    for res in out.values():
        if res["errors"]:
            res["status"] = "error"
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("filled")
    ap.add_argument("--pristine", default=str(W / "batches"), help="directory with the untouched batch files")
    ap.add_argument("--allow-incomplete", action="store_true")
    ap.add_argument("--json")
    a = ap.parse_args()
    filled, pristine = load_filled(a.filled, a.pristine)
    res = evaluate(pristine, filled, a.allow_incomplete)
    counts = {"ok": 0, "error": 0, "pending": 0, "skipped": 0, "missing": 0}
    for i, r in res.items():
        counts[r["status"]] = counts.get(r["status"], 0) + 1
        for e in r["errors"]:
            print(f"ERROR   {i}: {e}")
        for w in r["warnings"]:
            print(f"warning {i}: {w}")
    print(f"batch {filled['batch']}: {len(res)} entries  ok={counts['ok']} error={counts['error']} pending={counts['pending']} "
          f"skipped={counts['skipped']} missing={counts['missing']}")
    if a.json:
        Path(a.json).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    sys.exit(1 if counts["error"] or counts["missing"] else 0)


if __name__ == "__main__":
    main()
