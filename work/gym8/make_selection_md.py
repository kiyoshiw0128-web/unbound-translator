#!/usr/bin/env python3
"""Regenerates work/gym8/SELECTION.md (method + maps per segment + COUNTS.md). Run after GYM=gym8 work/gym3/report_counts.py."""
import collections
import json
from pathlib import Path

W = Path(__file__).resolve().parent
sel = json.loads((W / "selection.json").read_text())
inc = sel["meta"]["included_maps"]
by = collections.defaultdict(lambda: collections.defaultdict(list))
for k, v in sorted(inc.items()):
    nm = v["name"] if not k.startswith("map_000_") else "shared interiors (group 0)"
    by[v["segment"]][nm].append(k.replace("map_", ""))
extra = sel["meta"].get("extra_ids", {})
head = """# gym8 selection: badges 7-8, Victory Road / League / Hall of Fame (Stage A)

Same method as work/gym3/SELECTION.md and work/gym6/SELECTION.md (static script walk per map, region-name map sets, ROM-text evidence). Differences:

1. **Gym order** from ROM text: badge lines `scr_1F187AF` / `scr_1F18A19` / `scr_1F18A6C` Swamp Badge / Tessy / Polder Town (7), `scr_1F190BE` /
   `scr_1F1919E` Time Badge / Benjamin / Redwood Village (8, "conquer all eight Gyms"). Redwood is last: `scr_1F0C46E` ("the sooner you beat the Gym
   there, the sooner you can challenge the Pokemon League"), `scr_1F5906A` ("always meant to be challenged last"), `scr_1F1EAC7` ("all that's left
   ... is the Pokemon League"). Boards `scr_1F1EF6D` ... and signs `scr_1F722A6` (Polder), `scr_1F72465` (Redwood) agree with the order Dresco, Crater,
   Blizzard, Fallshore, Dehara, Antisis, Polder, Redwood.
2. **Routes** (`routes.json`, evidence listed there): Route 16 -> Route 17 -> Seaport City -> S.S. Marine (S.S. Ticket, `scr_1F69E6C`) -> Polder Town /
   Cootes Bog / Magnolia Town / Safari Zone (7); Magnolia Fields -> Redwood Village, Redwood Forest <-> Cube Corp. <-> Crystal Peak, Rift Cave / Cube
   Space / Distortion World (8, with the Aklove / Cube plot); Gurun Town -> Route 18 "Victory Ascent" -> Victory Road -> Pokemon League (Elite Four,
   Champion, Hall of Fame room) (league). Leader / town per segment is firm; where the Aklove / Cube plot sits is a judgement call (see routes.json note).
   Entries that several segments reference are filed under the earliest segment (e.g. the Crystal Peak climb text shared with Cootes Bog is seg7).
3. **Scope** = story/dialogue text referenced from the scripts of those maps + trainer names for the new trainer ids + 4 Hall of Fame screen strings
   that no map script references (`routes.json` `extra_ids`, a hook added to `select_targets.py`; no effect on gym3 / gym6). Menus, names, items,
   moves, abilities were finished in gym3 (`ui_scope: false`).
4. **Excluded**: everything gym3 and gym6 already translated (10,328 ids: filled answers + PokeAPI prefills), the 2,403 applied entries, 3 keep-English
   credits, the 7 crash / bridge-helper entries (RAM-copy capacities are also enforced by the checker), no-text entries.
5. **Left out on purpose**: Hidden Grotto, Underwater, Battleground (addressed to "Champ", post-game), Battle*, Tomb of Borrius, Old Map, Island Cave,
   Navel Rock, Six Island, Lost Tunnel.
6. Batch context shows gym3's and gym6's Japanese for neighbouring lines (`ja_applied`), so tone and names carry over.

## Maps per segment (map ids are `map_<group>_<index>`)
"""
out = [head]
for s, lab in sel["meta"]["segments"].items():
    out.append(f"\n### {s}: {lab}\n")
    for nm, ids in sorted(by[s].items()):
        out.append(f"- {nm}: {len(ids)} map(s) ({', '.join(ids[:14])}{' ...' if len(ids) > 14 else ''})")
out.append("\n")
out.append((W / "COUNTS.md").read_text())
(W / "SELECTION.md").write_text("\n".join(out))
print("SELECTION.md written")
