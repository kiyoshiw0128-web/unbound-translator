#!/usr/bin/env python3
"""Regenerates work/gym6/SELECTION.md (method + maps per segment + COUNTS.md). Run after GYM=gym6 work/gym3/report_counts.py."""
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
head = """# gym6 selection: badges 4-6 (Stage A)

Same method as work/gym3/SELECTION.md (static script walk per map, region-name map sets, ROM-text evidence). Differences:

1. **Gym order** from ROM text: badge lines `scr_1F17835` Fall Badge / Mel / Fallshore City (4), `scr_1F17E86` Battery Badge / Galavan /
   Dehara City (5), `scr_1F184CD` Ring Badge / Big Mo / Antisis City (6). ROM badge-line order is Leaf, Vision, Wings, Fall, Battery, Ring,
   Swamp, Time (Polder, Redwood = 7, 8), and the Gym Leader boards list Dresco, Crater, Blizzard, Fallshore, Dehara, Antisis, Polder, Redwood.
2. **Routes** (`routes.json`, evidence listed there): Route 9 -> Tehl Town -> Route 10 -> Fallshore (4); Route 11 -> Epidimy / Tarmigan Town
   (Mega Evolution, Thundercap Mt., Shadow Base) -> Route 12 -> Dehara (5); Route 13/14 + Ruins of Void (needs Surf) -> Vivill Town ->
   Great Desert -> Gurun Town -> Route 16 -> Antisis (6). Leader / town per segment is firm; the side areas are judgement calls (see report).
3. **Scope** = story/dialogue text referenced from the scripts of those maps + trainer names for the new trainer ids. Menus, names, items,
   moves, abilities were finished in gym3 (`ui_scope: false`).
4. **Excluded**: everything gym3 already translated (7,577 ids: filled answers + PokeAPI prefills), the 2,403 applied entries, 3 keep-English
   credits, the 7 crash-related entries, no-text entries.
5. **seg3b (gym3 backfill)**: entries whose pointer owner lies 65-256 bytes after a parser stop inside a gym3 map and that no gym3 or
   gym6 map decodes (`ref_tier: "C"`, guessed; gym3 used a 64-byte window). 29 entries are left after exclusions.
6. Batch context shows gym3's Japanese for neighbouring lines (`ja_applied`), so tone and names carry over.

## Maps per segment (map ids are `map_<group>_<index>`)
"""
out = [head]
for s, lab in sel["meta"]["segments"].items():
    out.append(f"\n### {s}: {lab}\n")
    for nm, ids in sorted(by[s].items()):
        out.append(f"- {nm}: {len(ids)} map(s) ({', '.join(ids[:14])}{' ...' if len(ids) > 14 else ''})")
    if not by[s]:
        out.append("- (no maps: entries come from the gym3 maps)")
out.append("\n")
out.append((W / "COUNTS.md").read_text())
(W / "SELECTION.md").write_text("\n".join(out))
print("SELECTION.md written")
