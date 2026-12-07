#!/usr/bin/env python3
"""Stage C build: clean ROM + the 2,403 applied entries (inventory) + the translations of one or more rounds -> out/unbound-ja-<last round>-nofont.gba
(single-byte kana: the ROM only displays correctly after local_build/font/font_patch.py; run work/font/build.sh for the whole pipeline)

    .venv/bin/python work/gym3/build.py --dry-run                 # everything except writing the ROM
    .venv/bin/python work/gym3/build.py                           # real build of round gym3 (all filled batches + prefilled names)
    GYM=gym6 .venv/bin/python work/gym3/build.py --sets gym3,gym6 # rounds are cumulative: gym3 answers + gym6 answers (work/gym6/build.sh)
    .venv/bin/python work/gym3/build.py --filled DIR --pristine DIR --no-prefill --batches good   # proof run
GYM (env) only picks the scratch dir (work/$GYM/build) and the proper-noun overlay; --sets names the rounds that are applied.

Pipeline (the project's own tools, in order):
  rebuild base JA ROM from rom/unbound.gba + inventory. Texts are encoded as single-byte kana (lib/ja_kana_page.py). The
     recorded payload hashes belong to the old two-page bytes, so the check is: the old encoder still reproduces
     them, and every entry decodes to the same text as the string in out/unbound-ja-phase6-cleanup-batch04.gba
     (MD5 ddaa2cff.., read from that ROM), at the same placement.
  -> check every filled batch (check_batch.evaluate = 004 controlfix --target-lang ja + fit checks)
  -> 005_hybrid_injector.py on the base ROM with --fail-on-no-space (relocation into vetted FF space)
  -> verify: injector stats clean, every new text reads back, nothing outside the new slots / relocation targets /
     pointer words differs from the base ROM (so the 2,403 existing entries are untouched).
Entries that fail the checker are left English and listed; use --strict to stop instead.
"""
import argparse
import hashlib
import json
import runpy
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_batch import evaluate, load_filled  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "local_build/font"))
import textcheck  # noqa: E402
from gymlib import (CM, DEX_SPECIES_CATEGORY, DEX_SUFFIX, DEX_SUFFIX_ID, ROOT, W, injector, load_prepared,  # noqa: E402
                    make_pipeline_entry, run_controlfix, strip_dex_suffix)

SOURCE_MD5 = "9cad8e771940e7f7094d13911552cef0"
BASE_MD5 = "ddaa2cff9931d0d0b71f3eab5fb685b9"
BATCH04 = ROOT / "out/unbound-ja-phase6-cleanup-batch04.gba"
EXTRA_OWNERS = {  # same note as local_build/rebuild_from_inventory.py
    "scr_1F1A9C6": ["0x1E74C91", "0x1E74CEE", "0x1E74D4B", "0x1E74DA8", "0x1E74E05"],
    "scr_1F1A9C9": ["0x1E74CBB", "0x1E74D18", "0x1E74D75", "0x1E74DD2", "0x1E74E2F"],
}


def md5(b):
    return hashlib.md5(b).hexdigest()


def rebuild_base(prep):
    source = (ROOT / "rom/unbound.gba").read_bytes()
    assert md5(source) == SOURCE_MD5, "rom/unbound.gba is not the expected source ROM"
    batch04 = BATCH04.read_bytes()
    assert md5(batch04) == BASE_MD5, f"{BATCH04.name} is not the recorded batch04 ROM"
    inv = json.loads((ROOT / "out/phase7/ja_full_localization_inventory.json").read_text(encoding="utf-8"))
    applied = [e for e in inv["entries"] if e["status"] == "APPLIED_JAPANESE"]
    assert len(applied) == 2403
    payloads = textcheck.inventory_payloads(applied, injector())
    # The Pokédex prints the category and then the suffix string (scr_415F8F). The inventory's pokedex_species texts still end in
    # ポケモン (recorded in the inventory and in batch04); the ROM gets them without it. Only `new` changes: the hash check and the
    # batch04 comparison below still use the recorded text. `dex_stripped` is the exact set of ids this touches.
    dex_stripped = set()
    for e in applied:
        if e["category"] != DEX_SPECIES_CATEGORY:
            continue
        text = e["candidate_japanese"]  # "[japanese]かえんポケモン[latin]"
        head, tail = (text[:-len("[latin]")], "[latin]") if text.endswith("[latin]") else (text, "")
        if strip_dex_suffix(head) != head:
            dex_stripped.add(e["id"])
            payloads[e["id"]] = (payloads[e["id"]][0],
                                 textcheck.inventory_payloads([{**e, "candidate_japanese": strip_dex_suffix(head) + tail}], injector())[e["id"]][1])
    rom = bytearray(source)
    footprint = []  # byte ranges owned by the 2,403 existing entries
    for e in applied:
        v = e["applied_rom_verification"]
        old_payload, payload = payloads[e["id"]]
        assert hashlib.sha256(old_payload).hexdigest() == v["payload_sha256"], e["id"]  # the old encoder still reproduces the inventory
        pos, slot, dest = int(e["source"]["address"], 16), e["source"]["byte_length"], int(v["destination_offset"], 16)
        if v["placement"] == "IN_PLACE":
            assert len(payload) <= slot
            assert batch04[pos:pos + len(old_payload)] == old_payload
            rom[pos:pos + slot] = payload.ljust(slot, b"\xff")
            footprint.append((pos, pos + slot))
        else:
            assert batch04[dest:dest + len(old_payload)] == old_payload
            assert source[dest:dest + len(old_payload)] == b"\xff" * len(old_payload), e["id"]  # the shorter payload leaves free bytes
            rom[dest:dest + len(payload)] = payload
            footprint.append((dest, dest + len(payload)))
            for p in EXTRA_OWNERS.get(e["id"], e["pointer_ownership"]["recorded_sources"]):
                p = int(p, 16)
                assert source[p:p + 4] == (pos + 0x08000000).to_bytes(4, "little")
                rom[p:p + 4] = (dest + 0x08000000).to_bytes(4, "little")
                footprint.append((p, p + 4))
        # the decoded text at this placement must equal what the batch04 ROM says (decoded from the ROMs, not from the inputs)
        at = pos if v["placement"] == "IN_PLACE" else dest
        was, now = textcheck.c_string(batch04, at), textcheck.c_string(bytes(rom), at)
        if e["id"] in dex_stripped:  # the one intended difference: batch04 text = new text + the suffix
            assert textcheck.decoded_old(was) == textcheck.decoded_new(now) + DEX_SUFFIX, f"dex category is not batch04 minus {DEX_SUFFIX}: {e['id']}"
        else:
            assert textcheck.same_text(was, now), f"decoded text changed: {e['id']}"
    print(f"inventory: {len(applied)} entries re-encoded, {sum(len(o) for o, _ in payloads.values())} -> "
          f"{sum(len(n) for _, n in payloads.values())} bytes, decoded text identical to batch04 except {len(dex_stripped)} Pokédex categories without {DEX_SUFFIX}")
    return bytes(rom), footprint


def diff_ranges(a, b):
    out, i, n = [], 0, len(a)
    step = 1 << 16
    while i < n:
        if a[i:i + step] == b[i:i + step]:
            i += step
            continue
        for j in range(i, min(i + step, n)):
            if a[j] != b[j]:
                if out and out[-1][1] == j:
                    out[-1][1] = j + 1
                else:
                    out.append([j, j + 1])
        i += step
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sets", default="gym3", help="comma separated rounds (work/<name>/{filled,batches,prefilled.json,selection.json}), applied in order")
    ap.add_argument("--filled", help="one directory with filled batch files (proof runs); replaces --sets")
    ap.add_argument("--pristine", help="pristine batch dir for --filled (default: batches/ next to it)")
    ap.add_argument("--batches", help="comma separated batch names (default: every *.json in --filled)")
    ap.add_argument("--no-prefill", action="store_true", help="do not add the PokeAPI ja-hrkt names (work/gym3/prefilled.json)")
    ap.add_argument("--out", help="default: out/unbound-ja-<last round>.gba")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--strict", action="store_true", help="abort when any filled entry fails the checker")
    ap.add_argument("--allow-incomplete", action="store_true", default=True)
    a = ap.parse_args()

    prep = load_prepared()
    print("== base ROM")
    base, footprint = rebuild_base(prep)
    print(f"base = {BATCH04.name} (md5 {BASE_MD5}) with single-byte kana; existing entries own {len(footprint)} ranges")

    # ---- gather translations -----------------------------------------------------------------------------
    translations, excluded = {}, {}
    sources = {}
    if a.filled:
        rounds = [("custom", Path(a.filled), Path(a.pristine or Path(a.filled).parent / "batches"), None)]
    else:
        rounds = [(n, ROOT / "work" / n / "filled", ROOT / "work" / n / "batches", ROOT / "work" / n) for n in a.sets.split(",")]
    for rname, fdir, pdir, rdir in rounds:
        if rdir is not None and not a.no_prefill and (rdir / "prefilled.json").exists():
            pf = json.loads((rdir / "prefilled.json").read_text(encoding="utf-8"))["entries"]
            sel = json.loads((rdir / "selection.json").read_text(encoding="utf-8"))["entries"]
            entries, rows = [], {}
            for i, v in pf.items():
                rows[i] = {"can_relocate": sel[i]["can_relocate"], "reloc_note": sel[i]["reloc_note"], "en_px": 0}
                entries.append(make_pipeline_entry(prep[i], rows[i], v["ja"]))
            fixed, _ = run_controlfix(entries) if entries else ({}, None)
            usable = 0
            for i in pf:
                if fixed.get(i) and fixed[i].get("translated"):
                    assert i not in translations, f"{i} translated by two rounds"
                    translations[i] = fixed[i]["translated"]
                    sources[i] = f"{rname} pokeapi"
                    usable += 1
            print(f"{rname}: prefilled (PokeAPI ja-hrkt): {len(pf)} -> {usable} usable")
        names = a.batches.split(",") if a.batches else sorted(p.stem for p in fdir.glob("*.json"))
        for name in names:
            filled, pristine = load_filled(fdir / f"{name}.json", pdir)
            res = evaluate(pristine, filled, allow_incomplete=True, prep=prep)
            n_ok = 0
            for i, r in res.items():
                if r["status"] == "ok" and "fixed_translated" in r:
                    assert i not in translations, f"{i} translated twice ({sources[i]} and {rname} batch {name})"
                    translations[i] = r["fixed_translated"]
                    sources[i] = f"{rname} batch {name}"
                    n_ok += 1
                elif r["status"] in ("error", "missing"):
                    excluded[i] = r["errors"]
            print(f"{rname} batch {name}: {n_ok} ok, {sum(1 for r in res.values() if r['status'] in ('error','missing'))} rejected, "
                  f"{sum(1 for r in res.values() if r['status'] in ('pending','skipped'))} pending/skipped")
    if excluded:
        for i, e in list(excluded.items())[:20]:
            print(f"  REJECTED {i}: {e[0]}")
        if a.strict:
            sys.exit("strict: checker errors present")
    if not a.filled:
        # The Pokédex draws the category and then this string (" Pokémon", only referenced from the dex code at 0x1058C0).
        # The build owns it, so no round has to translate it (batch 069's scr_415F8F is then optional); an answer that differs is an error.
        row = {"can_relocate": False, "reloc_note": "pointer_texts", "en_px": 0}
        fixed, _ = run_controlfix([make_pipeline_entry(prep[DEX_SUFFIX_ID], row, DEX_SUFFIX)])
        suffix = fixed[DEX_SUFFIX_ID]["translated"]
        assert translations.setdefault(DEX_SUFFIX_ID, suffix) == suffix, \
            f"{DEX_SUFFIX_ID} ({sources.get(DEX_SUFFIX_ID)}) must be {DEX_SUFFIX!r}: the build sets the Pokédex suffix"
        sources.setdefault(DEX_SUFFIX_ID, "build: Pokédex suffix")
    doubled = sorted(i for i, t in translations.items() if prep[i]["category"] == DEX_SPECIES_CATEGORY and strip_dex_suffix(t) != t)
    if doubled:
        sys.exit(f"{len(doubled)} Pokédex categories end in {DEX_SUFFIX} (the dex prints it again): {doubled[:5]} from {sources[doubled[0]]}")
    print(f"== {len(translations)} new translations go to the injector")

    # ---- injector ----------------------------------------------------------------------------------------
    work = W / "build"
    work.mkdir(exist_ok=True)
    (work / "base.gba").write_bytes(base)
    inj_entries = []
    for i, e in prep.items():
        row = dict(e)
        if i in translations:
            row["translated"] = translations[i]
        inj_entries.append(row)
    (work / "inject.json").write_text(json.dumps({"entries": inj_entries}, ensure_ascii=False), encoding="utf-8")
    out = Path(a.out) if a.out else ROOT / f"out/unbound-ja-{rounds[-1][0]}-nofont.gba"  # never the old two-page ROMs; work/font/build.sh adds the font patch
    tmp_out = work / "candidate.gba"
    cmd = [sys.executable, str(ROOT / "005_hybrid_injector.py"), str(work / "base.gba"), str(work / "inject.json"),
           "-o", str(tmp_out), "--target-lang", "ja", "--map-output", str(work / "map.json"), "--fail-on-no-space"]
    if a.dry_run:
        cmd.append("--dry-run")
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stdout[-2500:], r.stderr[-2500:])
        sys.exit("injector failed")
    report = json.loads((work / "map.json").read_text(encoding="utf-8"))
    st = report["stats"]
    keys = ["relocated", "in_place", "unchanged", "skipped_empty", "encode_errors", "skipped_pointer_mismatch",
            "skipped_implausible_pointer", "skipped_no_space", "fixed_truncated", "no_relocation_truncated",
            "skipped_duplicate_fixed", "skipped_unsafe", "skipped_bounds", "ability_descriptions_compacted",
            "runtime_patches", "graphics_patches"]
    print("injector:", {k: st[k] for k in keys})
    bad = [k for k in ("encode_errors", "skipped_pointer_mismatch", "skipped_implausible_pointer", "skipped_no_space",
                       "fixed_truncated", "no_relocation_truncated", "skipped_duplicate_fixed", "skipped_unsafe",
                       "skipped_bounds", "ability_descriptions_compacted", "runtime_patches", "graphics_patches") if st[k]]
    placed = st["relocated"] + st["in_place"]
    if bad:
        sys.exit(f"injector reported problems: { {k: st[k] for k in bad} }")
    if placed != len(translations):
        sys.exit(f"injector placed {placed} of {len(translations)} translations")
    print(f"free space: used {report['used_free_bytes']} bytes, remaining {report['remaining_free_bytes']} bytes")
    if a.dry_run:
        print("DRY RUN OK: no ROM written")
        return

    # ---- verify ----------------------------------------------------------------------------------------------
    rom = tmp_out.read_bytes()
    assert len(rom) == len(base)
    allowed = []
    reloc = {x["id"]: x for x in report["relocations"]}
    inj = injector()
    for i in translations:
        e = prep[i]
        enc = inj["encode_text"](CM, translations[i], plain_script=e["category"] == "plain_scripts")
        addr = int(e["address"], 16)
        if i in reloc:
            x = reloc[i]
            dst = int(x["new_offset"], 16)
            assert rom[dst:dst + len(enc)] == enc, f"relocated text mismatch {i}"
            allowed.append((dst, dst + len(enc)))
            for s in x["pointer_sources"]:
                s = int(s, 16)
                assert rom[s:s + 4] == (0x08000000 + dst).to_bytes(4, "little"), f"pointer mismatch {i}"
                allowed.append((s, s + 4))
        else:
            assert rom[addr:addr + len(enc)] == enc, f"in-place text mismatch {i}"
            allowed.append((addr, addr + e["byte_length"]))
    # shared payloads: the injector points an identical translation's pointers at one relocated copy
    by_new = {int(x["new_offset"], 16): x for x in report["relocations"]}
    addr_of = {i: int(prep[i]["address"], 16) for i in translations}
    ok = bytearray(len(rom))
    for s, t in allowed:
        ok[s:t] = b"\x01" * (t - s)
    diffs = diff_ranges(base, rom)
    for a0, b0 in diffs:
        for p in range(a0 - 3, b0):
            if p < 0 or ok[p] or p + 4 > len(rom):
                continue
            ov = int.from_bytes(base[p:p + 4], "little"); nv = int.from_bytes(rom[p:p + 4], "little")
            x = by_new.get(nv & 0x1FFFFFF)
            if ov == nv or x is None or (ov >> 24) not in (8, 9) or (nv >> 24) not in (8, 9):
                continue
            old = ov & 0x1FFFFFF
            same = [i for i, a1 in addr_of.items() if a1 == old and translations[i] == translations.get(x["id"])]
            if old == int(x["old_offset"], 16) or (x.get("shared_payload") and same):
                ok[p:p + 4] = b"\x01\x01\x01\x01"
    def covered(a0, b0):
        return all(ok[a0:b0])
    stray = [d for d in diffs if not covered(*d)]
    overlap = [d for d in diffs if any(d[0] < b and s < d[1] for s, b in footprint)]
    print(f"diff vs base: {len(diffs)} changed ranges, {sum(b - a for a, b in diffs)} bytes; outside new slots/targets: {len(stray)}; "
          f"touching the 2,403 existing entries: {len(overlap)}")
    if stray or overlap:
        sys.exit(f"UNEXPECTED CHANGES stray={stray[:5]} overlap={overlap[:5]}")
    out.write_bytes(rom)
    print(f"wrote {out}  md5 {md5(rom)}")


if __name__ == "__main__":
    main()
