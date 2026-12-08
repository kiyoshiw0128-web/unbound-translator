#!/usr/bin/env python3
"""Round `rest` Stage A selection: everything still English after gym3+gym6+gym8.

    GYM=rest .venv/bin/python work/rest/select_rest.py

Writes work/rest/selection.json (same schema as work/gym3/select_targets.py output, so make_batches.py / check_batch.py / build.py
work unchanged) and work/rest/excluded.json (every id that is NOT given to a translator, with the rule that removed it).

Segments (translation can stop after any of them):
  A  main-story reachable dialogue: missions, side/shared NPC scripts, Unbound-written battle/field system messages
  B  Pokedex species category + description (official-dex style; PokeAPI ja-hrkt text is attached as a hint)
  C  post-game facilities (Battleground, Battle Frontier/Tower/Circus/Mine, Tomb of Borrius, Lost Tunnel, Frozen Heights)
  D  trainer names + short menu/label words and FireRed-origin UI strings that are visibly used
Rules are plain tables below; each exclusion carries the rule name so a reviewer can re-promote a group by editing one line.
"""
import bisect
import collections
import hashlib
import json
import os
import re
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "work/gym3"))
sys.path.insert(0, str(ROOT / "work/rest"))
os.environ.setdefault("GYM", "rest")
from frtext import fr_origins, norm  # noqa: E402
from gymlib import load_prepared, prior_translations  # noqa: E402
from lib.fa_control import parse_raw_segments  # noqa: E402
from lib.pokeapi_localizer import CATEGORY_SPECS, PokeAPILocalizer, apply_pokeapi_translations  # noqa: E402

SHARED = ROOT / "work/gym3"
W = ROOT / "work/rest"
PRIOR_ROUNDS = ["gym3", "gym6", "gym8"]
SEGMENTS = {
    "A": "main-story dialogue: missions, side/shared NPC scripts, Unbound battle/field system messages",
    "B": "Pokedex species category + description",
    "C": "post-game facilities: Battleground, Battle Frontier/Tower/Circus/Mine, Tomb of Borrius, Lost Tunnel, Frozen Heights",
    "D": "trainer names + short menu/label words + FireRed-origin UI strings visibly used",
}

prep = load_prepared()
inv = {e["id"]: e for e in json.loads((ROOT / "out/phase7/ja_full_localization_inventory.json").read_text())["entries"]}
scan = json.loads((SHARED / "mapscan.json").read_text())
rom = (ROOT / "rom/unbound.gba").read_bytes()
base = (ROOT / "out/unbound-ja-phase6-cleanup-batch04.gba").read_bytes()
assert hashlib.md5(base).hexdigest() == "ddaa2cff9931d0d0b71f3eab5fb685b9"
inj = runpy.run_path(str(ROOT / "005_hybrid_injector.py"))
FRO = fr_origins()

# ------------------------------------------------------------------ tables (the heuristics, in one place)
POSTGAME_MAPS = {"Battleground", "Battle Frontier", "Battle Tower", "Battle Circus", "Battle Mine", "Tomb of Borrius",
                 "Lost Tunnel", "Frozen Heights"}
POSTGAME_RE = re.compile(r"Battle Frontier|Battleground|Battle Tower|Battle Circus|Battle Mine|Battle Sands|Tomb of Borrius|"
                         r"Lost Tunnel|Ring Challenge|Frozen Heights|Facility Head|Frontier Brain|\\d+ BP\\b|\\bBP:|Battle Points", re.I)
# pointer_texts tables (owner address of the first pointer word) that belong to the post-game battle facilities
FACILITY_OWNERS = [(0xA6EFD0, 0xA70178), (0xA762F4, 0xA76610), (0xA6D2B4, 0xA6D970), (0xA6B700, 0xA6B9F0), (0xA0FDD8, 0xA0FE20),
                   (0xA13488, 0xA13504), (0x9E6DB8, 0x9E6DC0), (0x9E97C4, 0x9E97FC), (0xA05AF8, 0xA05B18)]
EASYCHAT_ADDR = (0x3E7F28, 0x3ECB48)          # easy-chat / mail word list, 878 words (+ the group instruction strings below)
EASYCHAT_FR = "src/data/easy_chat/"
CREDITS_ADDR = (0x41D100, 0x41DFFF)
JUNK_ADDR = (0xF00000, 0x1E00000)             # PCS-decoded data/graphics, no sentence there (all 40 sampled strings are noise)
# FireRed features that need hardware/partners or secret bases Unbound does not have: excluded when EVERY FR origin is in this set
LEFTOVER_FILES = ("src/union_room_message.c", "src/data/decoration/", "data/scripts/cable_club.inc", "data/scripts/mystery_event_club.inc",
                  "src/mystery_event_msg.c", "data/mystery_event_msg.s", "src/trainer_tower_sets.c", "data/text/pokedude.inc", "data/text/teachy_tv.h",
                  "src/data/text/teachy_tv.h", "data/text/eon_ticket.inc", "data/text/braille.inc")
# FireRed features that may or may not be reachable in Unbound: not translated now, listed in held_back
HELD_FILES = ("src/data/text/quest_log.h", "data/text/help_system.inc", "data/text/fame_checker.inc", "data/text/new_game_intro.inc",
              "src/keyboard_text.c", "src/naming_screen.c", "data/text/pokedex_rating.inc")
LINK_RE = re.compile(r"wireless|link partner|link will|communication (?:standby|error)|WONDER (?:CARD|NEWS)|MYSTERY (?:GIFT|EVENT)|e-Reader|"
                     r"Union Room|BERRY CRUSH|Pokémon JUMP|BERRY-PICKING|cable club|adapter|battery|Trainers within range|"
                     r"1M sub-circuit|Game Freak|Trainer Tower|POKé DUDE|STAMP|HOENN|sub-circuit", re.I)
GAME_CORNER_KEEP = ("CeladonCity_GameCorner",)  # Unbound edited the Game Corner prize list (Klefki 5 000 Coins), so its vanilla slot-machine text is live
CRASH = json.loads((ROOT / "work/gym8/selection.json").read_text())["meta"]["crash_excluded"]
HOOPA_RULE = "gendered words + Hoopa bridge text, formerly crash isolation (batch 077)"
TOK = re.compile(r"\[[^\]]*\]")
ODD = re.compile("[ÀÁÂÃÄÅÇÈÉÊËÌÍÎÏÑÒÓÔÕÖØÙÚÛÜŒŸ]")
DIALOGUE = {"scripts", "plain_scripts", "gendered_dialogue_fragments", "pointer_texts"}

# ------------------------------------------------------------------ universe
applied = {i for i, e in inv.items() if e["status"] == "APPLIED_JAPANESE"}
keep_en = {i for i, e in inv.items() if e["status"] == "KEEP_ENGLISH_APPROVED"}
slots = sorted((int(prep[i]["address"], 16), int(prep[i]["address"], 16) + prep[i]["byte_length"]) for i in applied)
starts = [a for a, _ in slots]


def overlaps_applied(e):
    a = int(e["address"], 16)
    b = a + e["byte_length"]
    k = bisect.bisect_right(starts, a) - 1
    return any(0 <= j < len(slots) and slots[j][0] < b and a < slots[j][1] for j in (k, k + 1))


prior = prior_translations(PRIOR_ROUNDS)
batched = {}
for g in PRIOR_ROUNDS:
    for f in (ROOT / "work" / g / "batches").glob("*.json"):
        for r in json.loads(f.read_text(encoding="utf-8"))["entries"]:
            batched[r["id"]] = g

attr = collections.defaultdict(set)       # id -> map keys
trainer_ids = set()
for k, v in scan.items():
    for i in v["refs"]:
        attr[i].add(k)
    for t in v.get("trainers", []):
        trainer_ids.add(t & 0x7FFF)
iv = sorted((a, b) for v in scan.values() for a, b in v.get("iv", []))
ivs = [a for a, _ in iv]
gaps = sorted(int(off, 16) for v in scan.values() for off in v.get("gaps", {}))


def owner_decoded(p):
    j = bisect.bisect_right(ivs, p) - 1
    return j >= 0 and iv[j][0] <= p < iv[j][1]


def owner_after_parser_stop(p, w=64):
    j = bisect.bisect_right(gaps, p) - 1
    return j >= 0 and 0 <= p - gaps[j] <= w


def reloc_info(e):
    a = int(e["address"], 16)
    src = [int(x, 16) for x in (e.get("pointer_sources") or [])]
    if e.get("no_relocation") or e["category"] == "pointer_texts" or not src:
        return False, "fixed slot" if not src else ("no_relocation" if e.get("no_relocation") else "pointer_texts")
    if not all(inj["current_pointer_matches"](base, s, 0x08000000 + a) for s in src):
        return False, "pointer owners do not match on base ROM"
    if not all(inj["plausible_pointer_source"](base, s) for s in src):
        return False, "implausible pointer owner"
    return True, "relocatable"


def t0(e):
    return TOK.sub("", e.get("translation_source") or "")


def fr_origin(e):
    return FRO.get(norm(e.get("translation_source") or ""), set())


def under(files, o):
    return any(o == f or (f.endswith("/") and o.startswith(f)) for f in files)


def junk(e):
    """PCS bytes decoded from non-text data, or control-byte-only labels (nothing to translate)."""
    a = int(e["address"], 16)
    s = t0(e)
    letters = re.findall(r"[A-Za-z]", s)
    if not letters:
        return "no letters at all"
    if e["category"] in ("pointer_texts", "scripts") and JUNK_ADDR[0] <= a < JUNK_ADDR[1]:
        return "address in PCS-decoded data region 0xF00000-0x1E00000"
    if " " not in s.strip() and (re.search(r"[a-z][A-Z]", s) or re.search(r"[äöüÄÖÜ]", s)):
        return "single mixed-case run (noise)"
    words = re.findall(r"[A-Za-z]{2,}", s)
    if not words:
        return "floor/label codes without a word (F1, B3F, 1F)"
    if ODD.search(s):
        return "control bytes shown as accented letters (Ç, âÁ, Ë ...; earlier rounds skipped these too, the kana page cannot write them)"
    return None


# ------------------------------------------------------------------ classification
excluded = collections.OrderedDict()
held = collections.OrderedDict()


def ex(i, rule, bucket=None):
    (bucket if bucket is not None else excluded).setdefault(rule, []).append(i)


cands = {}
for i, e in prep.items():
    cat = e["category"]
    if i in applied:
        continue
    if i in prior:
        continue
    if i in batched:
        ex(i, "earlier round skipped it on purpose (battle fragments, RAM-copied names, garbled data)")
        continue
    if i in keep_en:
        ex(i, "keep-English approved")
        continue
    if i in CRASH:
        ex(i, HOOPA_RULE, held)  # batch 077: the prologue crash was the default player names overflowing into the gender byte, not these words
        continue
    if overlaps_applied(e):
        ex(i, "overlaps an applied slot")
        continue
    if not (e.get("translation_source") or "").strip():
        ex(i, "no text")
        continue
    o = fr_origin(e)
    if len(norm(e["translation_source"])) < 10:
        o = set()      # short strings coincide with FireRed by chance (names, "Gasp!"): never decide on them
    a = int(e["address"], 16)
    own = [int(p, 16) for p in e.get("pointer_sources", [])]
    seg = sub = None
    roles = []
    maps = []
    via = "unattributed"
    if cat in ("pokedex_species", "pokedex_descriptions"):
        seg, sub = "B", "dex_species" if cat == "pokedex_species" else "dex_description"
        via = "pokedex"
    elif cat == "trainer_names":
        t = e["table_index"]
        if t in trainer_ids:
            seg, sub, via = "D", "trainer_names", "trainerbattle"
        elif e["translation_source"].isupper() and any(x.startswith("src/data/trainers.h") or x.startswith("data/text/trainers.inc") for x in FRO.get(norm(e["translation_source"]), ())):
            ex(i, "FireRed ALL-CAPS trainer-table name (Unbound names are Title case), id never used by any map script")
            continue
        else:
            seg, sub, via = "D", "trainer_names", "unreferenced_id"
    elif cat == "credits_text":
        ex(i, "credits names (person names, nothing to translate)")
        continue
    elif cat in DIALOGUE:
        j = junk(e)
        if j:
            ex(i, "garbage / control-only: " + j)
            continue
        is_attr = i in attr
        if cat == "pointer_texts" and EASYCHAT_ADDR[0] <= a <= EASYCHAT_ADDR[1]:
            ex(i, "easy-chat / mail word list (left out on purpose)")
            continue
        if not is_attr and cat in ("pointer_texts", "gendered_dialogue_fragments") and any(x.startswith(EASYCHAT_FR) for x in FRO.get(norm(e["translation_source"]), ())) \
                and len(t0(e)) < 20 and t0(e).isupper():
            ex(i, "easy-chat / mail word list (left out on purpose)")
            continue
        if not is_attr and cat == "pointer_texts" and CREDITS_ADDR[0] <= a <= CREDITS_ADDR[1] and "[" not in e["translation_source"]:
            ex(i, "FireRed end-credits block (person names and role headings; credits_text was kept English in earlier rounds)")
            continue
        facility = cat == "pointer_texts" and any(lo <= (own[0] if own else 0) <= hi for lo, hi in FACILITY_OWNERS)
        if o and not is_attr and not facility and all(under(LEFTOVER_FILES, x) for x in o):
            ex(i, "FireRed feature absent from Unbound (union room/cable club/mystery gift/decorations/trainer tower/teachy tv)")
            continue
        if o and not is_attr and not facility and LINK_RE.search(e["translation_source"]) and cat == "pointer_texts":
            ex(i, "FireRed link/wireless/Mystery Gift/Berry Crush UI text")
            continue
        if o and not is_attr and not facility and any(under(HELD_FILES, x) for x in o) and all(under(HELD_FILES, x) or x == "src/strings.c" for x in o):
            ex(i, "FireRed feature that may not be reachable (quest log, help, fame checker, naming screen, Pokedex rating)", held)
            continue
        if cat == "scripts" and not is_attr and o and all(x.startswith("map:") for x in o) and not any(g in x for x in o for g in GAME_CORNER_KEEP) \
                and not any(owner_decoded(p) or owner_after_parser_stop(p) for p in own):
            ex(i, "FireRed map-script text (only exists in data/maps/*, Unbound re-uses none of those maps) with an owner no map walk reaches")
            continue
        # ---- segment
        if is_attr:
            names = sorted({scan[k]["name"] for k in attr[i]})
            maps = names
            via = "map_script"
            if any(n in POSTGAME_MAPS for n in names) and not any(n not in POSTGAME_MAPS for n in names):
                seg, sub = "C", "postgame_script"
            else:
                seg, sub = "A", "map_script"
        elif facility:
            seg, sub = "C", "postgame_table"
        elif POSTGAME_RE.search(e["translation_source"]):
            seg, sub = "C", "postgame_keyword"
        elif cat == "pointer_texts":
            short = e["byte_length"] <= 24 and len(t0(e).split()) <= 4
            if o and all(x.startswith("map:") for x in o):
                seg, sub = "A", "script_table"
            elif short or (o and not o <= {"src/battle_message.c"} and e["byte_length"] < 60 and "[" not in e["translation_source"]):
                seg, sub = "D", "labels"
            elif o:
                seg, sub = "D", "ui_strings"
            else:
                seg, sub = "A", "system_messages"   # Unbound-written sentence (not in FireRed): battle/field engine, shown in the main story
        else:
            seg, sub = "A", "scripts" if cat == "scripts" else cat
            if not o and e["byte_length"] <= 14 and len(t0(e).split()) <= 2:
                seg, sub = "D", "labels"
    else:
        ex(i, f"category {cat} not in scope")
        continue
    cands[i] = {"group": "story" if (seg in "AC" and cat in DIALOGUE) else "ui", "subgroup": sub, "segment": seg, "maps": maps,
                "roles": roles, "via": via, "ref_tier": "A" if i in attr else None, "trainers": []}

# ------------------------------------------------------------------ attach facts
for i, r in cands.items():
    e = prep[i]
    r["can_relocate"], r["reloc_note"] = reloc_info(e)
    r["slot_bytes"] = e["byte_length"]
    r["prior_status"] = inv[i]["status"]
    if inv[i].get("candidate_japanese") and inv[i]["status"] != "APPLIED_JAPANESE":
        r["prior_draft"] = inv[i]["candidate_japanese"]
    orig = e["original"][1:-1] if e["original"][:1] == '"' else e["original"]
    if "\\l" in orig:
        a = int(e["address"], 16)
        segs = parse_raw_segments(rom[a:a + e["byte_length"]], rom_offset=a)
        r["fa_segments"] = [{"text": s["text"], "after": s["after_control"]} for s in segs]

pa_ids = [i for i, r in cands.items() if prep[i]["category"] in CATEGORY_SPECS]
loc = PokeAPILocalizer("ja", ROOT / ".cache/pokeapi") if pa_ids else None
shadow = [dict(prep[i]) for i in pa_ids]
tr, ca = apply_pokeapi_translations(shadow, loc, lambda c, t, n: None, workers=8) if shadow else (0, 0)
for e in shadow:
    if e.get("translated"):
        cands[e["id"]]["pokeapi"] = e["translated"]
print("PokeAPI hints for dex:", sum(1 for r in cands.values() if "pokeapi" in r), "of", len(pa_ids))

included = {}
for i, r in cands.items():
    for k in attr.get(i, ()):
        included.setdefault(k, {"segment": r["segment"], "how": "map_script", "name": scan[k]["name"]})
tn_by_idx = {e["table_index"]: e["id"] for e in prep.values() if e["category"] == "trainer_names"}
out = {"meta": {"segments": SEGMENTS, "included_maps": included, "prior_rounds": PRIOR_ROUNDS, "order": "segment", "prefill_as_hint": True,
                "batch_max_by_subgroup": {"dex_description": 150, "dex_species": 150, "trainer_names": 150, "labels": 150},
                "rom_md5": "9cad8e771940e7f7094d13911552cef0", "base_rom_md5": "ddaa2cff9931d0d0b71f3eab5fb685b9", "crash_excluded": CRASH},
       "excluded": {k: v for k, v in excluded.items()}, "held_back": {k: v for k, v in held.items()},
       "entries": cands, "trainer_info": {}}
(W / "selection.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
(W / "excluded.json").write_text(json.dumps({"excluded": excluded, "held_back": held}, ensure_ascii=False, indent=1))
c = collections.Counter((r["segment"], r["subgroup"]) for r in cands.values())
for k, v in sorted(c.items()):
    print(k, v)
print("segments", {s: sum(v for (a, _), v in c.items() if a == s) for s in SEGMENTS}, "total", len(cands))
for k, v in excluded.items():
    print("EXCLUDED", len(v), k)
for k, v in held.items():
    print("HELD", len(v), k)
