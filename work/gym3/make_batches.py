#!/usr/bin/env python3
"""Stage A: turn work/gym3/selection.json into translator batches.

 1. Validate every PokeAPI ja-hrkt value through the same checks as check_batch.py (controlfix + fit);
    accepted ones are written to prefilled.json and NOT given to translators.
 2. Split the rest into work/gym3/batches/NNN.json (<=120 entries, bounded source size).
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gymlib import (CM, DEX_SPECIES_CATEGORY, DIALOGUE_CATEGORIES, BATTLE_LINE_PX, FIELD_LINE_PX, GYM, ROOT, SHARED, W, STRICT_LINE_CATEGORIES,  # noqa: E402
                    glossary, line_widths, load_prepared, load_selection, make_pipeline_entry, postcheck, prior_translations,
                    precheck, run_controlfix, strip_dex_suffix)
from lib.gen3_font import text_pixel_width  # noqa: E402
from lib.pcs_text import Charmap  # noqa: E402
from lib.translation_tokens import strip_hma_quotes  # noqa: E402

BATCH_MAX = 120
BATCH_MAX_CHARS = 26000
IT = Charmap("it")

prep = load_prepared()
sel = load_selection()
recs = sel["entries"]
inv = {e["id"]: e for e in json.loads((ROOT / "out/phase7/ja_full_localization_inventory.json").read_text())["entries"]}


def en_px(e):
    t = strip_hma_quotes(e["original"]).replace("\\l", "\n").replace("\\n", "\n")
    try:
        return max(text_pixel_width(l, IT) for l in t.split("\n"))
    except Exception:  # noqa: BLE001
        return 0


def limits_for(r, e):
    cat = e["category"]
    en_lines = max((len([l for l in p.split("\n") if l]) for p in
                    strip_hma_quotes(e["original"]).replace("\\l", "\n").replace("\\p", "\n\n").split("\n\n")), default=1)
    lim = {"slot_bytes": e["byte_length"]}
    if e["id"] in RAM_COPY:
        lim["ram_copy_capacity_bytes"] = RAM_COPY[e["id"]]["capacity"]  # game code copies this string into a fixed RAM buffer (FF included)
    if not r["can_relocate"]:
        lim["hard_max_bytes"] = e["byte_length"]  # incl. FF terminator; 1 byte per kana; tokens cost bytes too
    if cat == "battle_messages":
        lim.update(renderer="battle window", max_line_px=BATTLE_LINE_PX, max_lines=max(en_lines, 2))
    elif cat in DIALOGUE_CATEGORIES:
        lim.update(renderer="field dialogue", max_line_px=FIELD_LINE_PX)
    elif cat in STRICT_LINE_CATEGORIES:
        lim.update(renderer="description box", max_lines=en_lines)
    else:
        lim.update(renderer="menu/label (soft px limit)")
    return lim


def glossary_hits(e):
    src = e.get("translation_source") or ""
    out = []
    for a, b, term in glossary().matches(src, e["category"], entry_id=e["id"]):
        out.append({"en": src[a:b], "ja": term.target_for(e["category"])})
    return out


def draft_to_placeholders(draft, placeholders):
    """Controlfixed earlier draft -> flowing text with the batch's placeholders (None if the tokens do not line up)."""
    import re
    from lib.translation_tokens import token_spans, LAYOUT_TOKENS
    t = draft.replace("[japanese]", "").replace("[latin]", "")
    t = re.sub(r"\\[nlp]|\n", " ", t)
    spans = [x for x in token_spans(t) if x[2] not in LAYOUT_TOKENS]
    if len(spans) != len(placeholders):
        return None
    out, last = [], 0
    for (a, b, tok), ph in zip(spans, placeholders):
        if tok != ph["token"]:
            return None
        out.append(t[last:a])
        out.append(ph["placeholder"])
        last = b
    out.append(t[last:])
    return re.sub(r" {2,}", " ", "".join(out)).strip()


def snippet(e, n=130):
    t = (e.get("translation_source") or strip_hma_quotes(e["original"])).replace("\n", " ")
    return t if len(t) <= n else t[: n - 1] + "…"


# ---- neighbour index ------------------------------------------------------------------------------
by_addr = sorted(prep.values(), key=lambda e: int(e["address"], 16))
pos = {e["id"]: i for i, e in enumerate(by_addr)}
tables = defaultdict(list)
for e in prep.values():
    if e.get("table_name"):
        tables[(e["category"], e["table_name"])].append(e)
for v in tables.values():
    v.sort(key=lambda e: e["table_index"])
tpos = {e["id"]: (k, i) for k, v in tables.items() for i, e in enumerate(v)}
mapscan = json.loads((SHARED / "mapscan.json").read_text())
included = sel["meta"]["included_maps"]
map_entries = defaultdict(list)
for k in included:
    for i in mapscan[k]["refs"]:
        map_entries[mapscan[k]["name"]].append(i)
for n in map_entries:
    map_entries[n] = sorted(set(map_entries[n]), key=lambda i: int(prep[i]["address"], 16))


RAM_COPY = json.loads((SHARED / "ram_copy_capacity.json").read_text(encoding="utf-8"))["entries"]
prior_ja = prior_translations(sel["meta"].get("prior_rounds", []))  # earlier rounds' answers: neighbours show them as ja_applied


def neighbour(i):
    e = prep[i]
    row = {"id": i, "en": snippet(e, 90)}
    p = inv[i]
    if p["status"] == "APPLIED_JAPANESE":
        row["ja_applied"] = p["candidate_japanese"].replace("[japanese]", "").replace("[latin]", "").replace("\n", "")[:70]
    elif i in prior_ja:
        ja = prior_ja[i][1]
        row["ja_applied"] = (" ".join(ja) if isinstance(ja, list) else ja)[:70]
    return row


def context_for(i, r):
    e = prep[i]
    if i in tpos and r["via"] != "map_script":
        k, n = tpos[i]
        seq = tables[k]
        prev = [neighbour(x["id"]) for x in seq[max(0, n - 2):n]]
        nxt = [neighbour(x["id"]) for x in seq[n + 1:n + 3]]
        return {"prev": prev, "next": nxt}
    if r["maps"]:
        name = r["maps"][0]
        seq = map_entries.get(name)
        if seq and i in seq:
            n = seq.index(i)
            return {"prev": [neighbour(x) for x in seq[max(0, n - 2):n]], "next": [neighbour(x) for x in seq[n + 1:n + 3]]}
    n = pos[i]
    return {"prev": [neighbour(x["id"]) for x in by_addr[max(0, n - 2):n]],
            "next": [neighbour(x["id"]) for x in by_addr[n + 1:n + 3]]}


def row_for(i, r):
    e = prep[i]
    en_full = e.get("translation_source") or ""
    row = {
        "id": i, "category": e["category"], "group": r["group"], "subgroup": r["subgroup"], "segment": r["segment"],
        "maps": r["maps"], "ref_tier": r.get("ref_tier"),
        "en": en_full,
        "placeholders": e.get("semantic_token_placeholders") or [],
        "en_raw": strip_hma_quotes(e["original"]),
        "limits": limits_for(r, e),
        "glossary": glossary_hits(e),
        "context": context_for(i, r),
    }
    if r.get("trainers"):
        ti = sel["trainer_info"]
        row["speaker_hint"] = "trainer battle text; trainer(s): " + ", ".join(ti.get(str(t), f"#{t}") for t in r["trainers"])
    if r.get("prior_draft") and not r.get("fa_segments"):
        d = draft_to_placeholders(r["prior_draft"], row["placeholders"])
        if d:
            row["prior_draft"] = d
    if r.get("pokeapi_rejected"):
        row["pokeapi_value_rejected"] = r["pokeapi_rejected"]
    if r.get("pokeapi_verified"):
        row["pokeapi_value_verified"] = r["pokeapi_verified"]  # official ja-hrkt text that already passes the checker: copy it as ja
    px = en_px(e)
    row["en_px"] = px
    if r.get("fa_segments"):
        row["fa_segments"] = r["fa_segments"]
        row["ja_segments"] = [""] * len(r["fa_segments"])
    else:
        row["ja"] = ""
    row["skip"] = ""
    row["can_relocate"] = r["can_relocate"]
    if not r["can_relocate"]:
        row["reloc_note"] = r["reloc_note"]
    return row


# ---- PokeAPI prefill validation ----------------------------------------------------------------------
pre_ok, pre_bad = {}, {}
NORMALISE = [("ヴァ", "バ"), ("ヴィ", "ビィ"), ("ヴ", "ブ"), ("・", "‧")]  # glyphs missing from the kana page (U+2027 is in the table)


def normalise(v):
    for a, b in NORMALISE:
        v = v.replace(a, b)
    return v


for i, r in recs.items():
    if "pokeapi" in r:
        r["pokeapi_raw"] = r["pokeapi"]
        r["pokeapi"] = normalise(r["pokeapi"])
        if prep[i]["category"] == DEX_SPECIES_CATEGORY:
            r["pokeapi"] = strip_dex_suffix(r["pokeapi"])  # the Pokédex prints the ポケモン suffix as its own string
cand = [(i, r) for i, r in recs.items() if "pokeapi" in r]
entries, rows = [], {}
for i, r in cand:
    rows[i] = row_for(i, r)
    ja = r["pokeapi"]
    errs = precheck(rows[i], prep[i], ja)
    if errs:
        pre_bad[i] = "; ".join(errs)
        continue
    entries.append(make_pipeline_entry(prep[i], rows[i], ja))
print("prefill candidates", len(cand), "prechecked ok", len(entries))
fixed, _ = run_controlfix(entries)
for e in entries:
    i = e["id"]
    ja = recs[i]["pokeapi"]
    errs, warns, info = postcheck(rows[i], prep[i], ja, fixed.get(i))
    errs = [x for x in errs if not x.startswith("glossary:")]  # official PokeAPI name wins over generic glossary words
    if errs:
        pre_bad[i] = "; ".join(errs)
    else:
        pre_ok[i] = {"ja": ja, "source": "PokeAPI ja-hrkt", "bytes": info.get("bytes"), "relocates": bool(info.get("relocates"))}
if sel["meta"].get("prefill_as_hint"):
    # round `rest`: a validated PokeAPI value is offered as a hint, not injected, so a build with no answers stays byte-identical to the previous release
    for i, v in pre_ok.items():
        recs[i]["pokeapi_verified"] = v["ja"]
        recs[i].pop("pokeapi", None)
    pre_ok = {}
dropped_pokedex = []
for i, why in pre_bad.items():
    recs[i]["pokeapi_rejected"] = recs[i].pop("pokeapi") + "  (" + why + ")"
    if recs[i]["subgroup"] == "pokedex_prefill_only":
        dropped_pokedex.append(i)
for i in dropped_pokedex:
    del recs[i]
print("pokedex entries dropped (PokeAPI text did not fit, Pokedex is not in the requested scope):", len(dropped_pokedex))
print("prefilled accepted", len(pre_ok), "rejected", len(pre_bad))
(W / "prefilled.json").write_text(json.dumps({"entries": pre_ok, "rejected": pre_bad, "pokedex_dropped": dropped_pokedex, "normalisation": NORMALISE}, ensure_ascii=False, indent=1))

# ---- batches -------------------------------------------------------------------------------------------
todo = [(i, r) for i, r in recs.items() if i not in pre_ok]
SUB_ORDER = {"scripts": 0, "plain_scripts": 0, "gendered_dialogue_fragments": 0, "battle": 1, "menu": 2, "mission": 3,
             "trainer_names": 4, "names": 5, "descriptions": 6, "pokedex_prefill_only": 7}


REST_SUB_ORDER = {"system_messages": 0, "map_script": 1, "scripts": 2, "script_table": 3, "gendered_dialogue_fragments": 4,
                  "dex_species": 0, "dex_description": 1,
                  "postgame_script": 0, "postgame_keyword": 1, "postgame_table": 2,
                  "trainer_names": 0, "ui_strings": 1, "labels": 2}
BY_SEGMENT = sel["meta"].get("order") == "segment"    # round `rest`: batches follow segment A,B,C,D so translation can stop after any of them
BATCH_MAX_BY_SUB = sel["meta"].get("batch_max_by_subgroup", {})


def sort_key(item):
    i, r = item
    if BY_SEGMENT:
        return (r["segment"], REST_SUB_ORDER.get(r["subgroup"], 9), r["maps"][0] if r["maps"] else "", int(prep[i]["address"], 16))
    seg = r["segment"] or "zzz"
    is_story = r["group"] == "story"
    return (0 if is_story else 1, seg if is_story else "", SUB_ORDER.get(r["subgroup"], 9) if not is_story else 0,
            r["maps"][0] if (is_story and r["maps"]) else "", prep[i]["category"], int(prep[i]["address"], 16))


todo.sort(key=sort_key)
batch_dir = W / "batches"
batch_dir.mkdir(exist_ok=True)
for f in batch_dir.glob("*.json"):
    f.unlink()
batches, cur, chars = [], [], 0
for i, r in todo:
    row = row_for(i, r)
    n = len(row["en_raw"]) + 60
    key = (r["segment"],) if BY_SEGMENT else (r["group"], r["segment"] if r["group"] == "story" else None)
    cap = BATCH_MAX_BY_SUB.get(r["subgroup"], BATCH_MAX) if BY_SEGMENT else BATCH_MAX
    if cur and (len(cur) >= cap or chars + n > BATCH_MAX_CHARS or cur_key != key
                or (BY_SEGMENT and cur_sub != r["subgroup"] and len(cur) >= 60)):
        batches.append(cur)
        cur, chars = [], 0
    if not cur:
        cur_key, cur_sub = key, r["subgroup"]
    cur.append(row)
    chars += n
if cur:
    batches.append(cur)
manifest = []
for n, rowsb in enumerate(batches, 1):
    name = f"{n:03d}"
    head = {"batch": name, "instructions": f"work/{GYM}/TRANSLATOR.md",
            "fill": "ja (normal entries) or ja_segments (entries with fa_segments). Set skip='reason' only if impossible. Do not edit any other field.",
            "fa_rule": "fa_segments = fixed display lines/waits: ja_segments needs exactly one string per item, same order, tokens kept inside their segment, empty stays empty.",
            "context_rule": "context.prev/next are ROM/table neighbours (adjacency only, not a proven scene order); ja_applied = existing Japanese to match in tone/terms."}
    body = ",\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in rowsb)
    (batch_dir / f"{name}.json").write_text(json.dumps(head, ensure_ascii=False)[:-1] + ',"entries":[\n' + body + "\n]}\n")
    c = Counter((r["group"], r["segment"] or "-", r["subgroup"]) for r in rowsb)
    manifest.append({"batch": name, "entries": len(rowsb), "mix": {"/".join(k): v for k, v in c.items()}})
(W / "batches_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1))
print("batches", len(batches), "entries to translate", len(todo))

# ---- id lists per group (targets.json) ---------------------------------------------------------------------
tg = {"story": defaultdict(list), "ui": defaultdict(list), "prefilled": sorted(pre_ok), "ui_skipped_pokedex_dropped": dropped_pokedex}
for i, r in recs.items():
    if i in pre_ok:
        continue
    if r["group"] == "story":
        tg["story"][r["segment"]].append(i)
    else:
        tg["ui"][r["subgroup"]].append(i)
(W / "targets.json").write_text(json.dumps({"story": tg["story"], "ui": tg["ui"], "prefilled": tg["prefilled"],
                                            "pokedex_dropped": dropped_pokedex,
                                            "excluded": {k: v for k, v in sel["excluded"].items() if k != "out_of_scope"}},
                                           ensure_ascii=False, indent=0))
