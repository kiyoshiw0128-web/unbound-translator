#!/usr/bin/env python3
"""Which gym3/gym6/inventory entries were left English (or cut short) for size and fit with single-byte kana.

    .venv/bin/python work/font/now_fit.py            # writes work/font/now_fit.json

Budget rule. A fixed slot of N bytes holds N-1 characters plus FF. With the old two-page encoding a Japanese run cost
FC15 + FC16 (4 bytes) on top of its kana, and each kana was one byte inside the run. With the single-byte build every
kana, space, digit and letter is one byte, so the budget is N-1 characters. Nothing here is translated: where the
repo already holds a Japanese candidate (a batch's prior_draft, the glossary, or the inventory's candidate_japanese)
that candidate is encoded both ways and compared with the slot. Entries with no candidate list only the budget.

Sources
  skip         work/gym*/filled/*.json "skip": entries the translator left English, with the stated reason
  rejected     batch entries whose PokeAPI / prior draft was rejected for bytes (gym3 type names)
  inventory    out/phase7 inventory entries held back (not applied) whose candidate_japanese overflowed its slot
                 under the two-page encoding and fits now
"""
from __future__ import annotations

import glob
import json
import os
import re
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "work/gym3"))
os.environ.setdefault("GYM", "gym3")

from lib.pcs_text import Charmap  # noqa: E402

OLD, NEW = Charmap("ja-pages"), Charmap("ja")
INJ = runpy.run_path(str(ROOT / "005_hybrid_injector.py"))


def enc(cm, text, plain=False):
    return INJ["encode_text"](cm, text, plain_script=plain)


def bytes_both(text, plain=False):
    """(old two-page bytes incl. FF, new single-byte bytes incl. FF) of a Japanese candidate."""
    if "[japanese]" not in text:
        text = f"[japanese]{text}[latin]"  # what the controlfix step wraps around every kana run
    text = INJ["translation_for_injection"]({"translated": text, "category": "plain_scripts" if plain else "menu"})
    return len(enc(OLD, text, plain)), len(enc(NEW, text, plain))


# skip reasons that are about bytes, not meaning: the budget grew, so the translator can try again
SIZE_REASON = re.compile(r"page switch|overhead|needs \d+ (bytes|kana)|fits only|allows only|too small|"
                         r"does not fit|no Japanese fits|shortest kana word|needs FC15", re.I)
# reasons that stay blocked for non-size causes
OTHER_REASON = re.compile(r"not pointers|garbled|control char|fragment|runtime tokens", re.I)


def tokens_only(en_entry):
    tokens = "".join(p["token"] for p in en_entry.get("placeholders") or [])
    return len(enc(NEW, tokens)) if tokens else 0


def main():
    rows = {"skip_now_fit": [], "skip_still_blocked": [], "rejected_now_fit": [], "inventory_now_fit": [], "shortened_not_byte_bound": []}
    prepared = {}
    for g in ("gym3", "gym6"):
        for pf in sorted(glob.glob(str(ROOT / f"work/{g}/batches/*.json"))):
            pristine = json.load(open(pf, encoding="utf-8"))
            ff = pf.replace("/batches/", "/filled/")
            filled = json.load(open(ff, encoding="utf-8")) if os.path.exists(ff) else {"translations": {}, "skip": {}}
            for e in pristine["entries"]:
                prepared[e["id"]] = (g, pristine["batch"], e, filled["translations"].get(e["id"]), filled["skip"].get(e["id"]))

    RAM = json.load(open(ROOT / "work/gym3/ram_copy_capacity.json", encoding="utf-8"))["entries"]
    inv = {e["id"]: e for e in json.load(open(ROOT / "out/phase7/ja_full_localization_inventory.json", encoding="utf-8"))["entries"]}

    # ---- 1. skipped entries
    for eid, (g, batch, e, ja, skip) in prepared.items():
        if not skip:
            continue
        slot = e["limits"]["slot_bytes"]
        row = {"id": eid, "set": g, "batch": batch, "category": e["category"], "english": e["en"],
               "current": e["en_raw"] if ja is None else ja, "why_skipped": skip,
               "slot_bytes": slot, "new_budget_bytes": slot, "new_budget_chars": slot - 1,
               "can_relocate": e["can_relocate"]}
        cand = e.get("prior_draft")
        if not cand and eid in inv and inv[eid].get("candidate_japanese"):
            cand = inv[eid]["candidate_japanese"]
        glossary_ja = [x["ja"] for x in e.get("glossary", []) if x["en"].lower() == e["en"].lower()]
        if not cand and glossary_ja:
            cand = glossary_ja[0]
        if cand:
            o, n = bytes_both(cand)
            row.update({"candidate": cand, "candidate_source": "prior_draft/inventory/glossary (existing, not new)",
                        "candidate_bytes_old": o, "candidate_bytes_new": n, "fits_now": n <= slot, "fitted_before": o <= slot})
        if e.get("placeholders"):
            row["runtime_tokens_bytes_new"] = tokens_only(e)
            row["chars_left_after_tokens"] = slot - 1 - row["runtime_tokens_bytes_new"]
        cap = RAM.get(eid)
        if cap:
            row["ram_capacity_bytes"] = cap["capacity"]
            row["new_budget_bytes"] = row["new_budget_chars"] = None
            row["new_budget_bytes"] = cap["capacity"] if e["can_relocate"] else min(slot, cap["capacity"])
            row["new_budget_chars"] = row["new_budget_bytes"] - 1
            row["budget_note"] = "RAM copy buffer: " + cap["dest"] + ("; the string relocates" if e["can_relocate"] else "")
        size = bool(SIZE_REASON.search(skip)) and not re.search(r"not pointers|garbled|control char|runtime tokens", skip)
        fragment = bool(re.search(r"fragment", skip))
        if size and not fragment and (row.get("fits_now", True)):
            row["note"] = "size-limited skip; budget is now %d chars" % (slot - 1) + ("" if cand else "; no candidate in the repo, translator picks")
            rows["skip_now_fit"].append(row)
        else:
            row["blocked_by"] = ("fragment of a longer sentence" if fragment else "runtime tokens alone exceed the slot (same under both encodings)" if "runtime tokens" in skip else "candidate still too long" if cand and not row.get("fits_now") else "not a size problem")
            rows["skip_still_blocked"].append(row)

    # ---- 2. prior draft / PokeAPI value rejected for bytes but not in a skip list
    seen = {r["id"] for r in rows["skip_now_fit"] + rows["skip_still_blocked"]}
    for eid, (g, batch, e, ja, skip) in prepared.items():
        rej = e.get("pokeapi_value_rejected")
        if eid in seen or not rej or "bytes >" not in rej:
            continue
        cand = rej.split("  (")[0]
        o, n = bytes_both(cand)
        slot = e["limits"]["slot_bytes"]
        rows["rejected_now_fit"].append({"id": eid, "set": g, "batch": batch, "category": e["category"], "english": e["en"],
                                         "current": e["en_raw"] if ja is None else ja, "candidate": cand, "rejected_because": rej,
                                         "slot_bytes": slot, "new_budget_bytes": slot, "new_budget_chars": slot - 1,
                                         "candidate_bytes_old": o, "candidate_bytes_new": n, "fits_now": n <= slot})

    # ---- 3. inventory entries held back with a candidate that overflowed before and fits now (bytes only)
    for eid, e in inv.items():
        cand = e.get("candidate_japanese")
        if e["translation_state"] == "APPLIED_REVIEWED" or not cand or eid in prepared:
            continue
        slot = e["slot_size"]
        try:
            o, n = bytes_both(cand, plain=e["category"] == "plain_scripts")
        except Exception:
            continue
        if o > slot >= n:
            rows["inventory_now_fit"].append({"id": eid, "category": e["category"], "english": e["original"], "current": e["original"],
                                              "candidate": cand, "hold": (e.get("holds") or {}).get("primary_reason"),
                                              "slot_bytes": slot, "new_budget_bytes": slot, "new_budget_chars": slot - 1,
                                              "candidate_bytes_old": o, "candidate_bytes_new": n,
                                              "note": "bytes only: pixel width, layout and the hold reason are not re-proved"})

    for bn, lo, hi in (("018", 400, 408),):
        P = json.load(open(ROOT / f"work/gym3/batches/{bn}.json", encoding="utf-8"))
        Fz = json.load(open(ROOT / f"work/gym3/filled/{bn}.json", encoding="utf-8"))["translations"]
        for e in P["entries"]:
            if lo <= int(e["id"].split("_")[3]) <= hi:
                ja = Fz.get(e["id"])
                rows["shortened_not_byte_bound"].append({"id": e["id"], "english": e["en"], "current": ja, "slot_bytes": e["limits"]["slot_bytes"],
                                                         "limit": f"{e['limits'].get('max_lines')} lines x {e['limits'].get('max_line_px')}px",
                                                         "note": "PLAYTEST_NOTES: explanation cut for the line limit, not for bytes; the slot relocates"})
    for eid in ("tbl_ability_descriptions_00161_A357EE", "tbl_ability_descriptions_00250_A360FB"):
        g, batch, e, ja, skip = prepared[eid]
        rows["shortened_not_byte_bound"].append({"id": eid, "english": e["en"], "current": ja, "slot_bytes": e["limits"]["slot_bytes"],
                                                 "limit": "1 description line (pixel width)",
                                                 "note": "PLAYTEST_NOTES: one-line frame. Bytes are not the limit; a 6px space (was 10px) gains 4px per space"})
    out = {"generated_by": "work/font/now_fit.py", "rule": __doc__.split("Budget rule.")[1].split("Sources")[0].strip(),
           "counts": {k: len(v) for k, v in rows.items()}, **rows}
    (ROOT / "work/font/now_fit.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out["counts"]))


if __name__ == "__main__":
    main()
