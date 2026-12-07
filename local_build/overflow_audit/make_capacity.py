#!/usr/bin/env python3
"""Write work/gym3/ram_copy_capacity.json: entries the game copies into a fixed RAM buffer, with the buffer's capacity.

    .venv/bin/python local_build/overflow_audit/make_capacity.py

Two sources, both from the overflow audit (.audit/unbound-ja-bridge-crash.tsv):
  * every script `bufferstring N, ptr` (opcode 0x85) in the English ROM whose ptr is an extracted entry:
    N=0 -> gStringVar1 (32 bytes), N=1 -> gStringVar2 (20), N=2 -> gStringVar3 (20); the smallest use wins.
  * every `loadpointer 0, ptr; callasm 0x09EB59D1` (name box): StringExpandPlaceholders into a 36-byte stack buffer
    (sub sp,#0x44 at 0x9EB59D4, buffer sp+0x20); each FD placeholder counts as a 7-character name (+5 bytes).
  * MANUAL: copies found by disassembly (C code copying a ROM string into a smaller buffer).
"sources" (when present) names the pointer words whose string is copied; other words of the same entry may point at a
different (e.g. longer, printed-only) string after local_build/post_build_reverts.py. Capacity counts the FF terminator; it is the room left for this string (bytes already in the buffer subtracted).
When the English string is already longer than the buffer (four bufferstring uses; the copy spills into the next
gStringVar and the game runs that way), the English length is the capacity: Japanese may not spill further.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STRING_VARS = {0: (32, "gStringVar1"), 1: (20, "gStringVar2"), 2: (20, "gStringVar3")}

MANUAL = {
    "scr_1F0EF10": (8, "gSaveBlock2.playerName", "StringCopy at 0x09EC7A2F, new-game code 0x1EC7A0C (boy default 'Francis')"),
    "scr_1F0EF18": (8, "gSaveBlock2.playerName", "StringCopy at 0x09EC7A2F, new-game code 0x1EC7A0C (girl default 'Fresia')"),
    "scr_1F0EF1F": (8, "gSaveBlock1.rivalName", "StringCopy at 0x09EC7A48 (rival default 'Ace')"),
    **{i: (8, "BoxPokemon.otName (7 B, no FF stored)",
            "SetMonData(MON_DATA_OT_NAME) at 0x09ED8342 from in-game trade table 0x1FB7074 (+4); StringCompare at 0x09ED80AC",
            [f"0x{p:X}" for p in ps])
       for i, ps in {"scr_1F15C64": (0x1FB72D0, 0x1FB72F8, 0x1FB7320), "scr_1F164B9": (0x1FB7348, 0x1FB7370, 0x1FB7398),
                     "scr_1F16D88": (0x1FB73C0, 0x1FB73E8, 0x1FB7410), "scr_1F17512": (0x1FB7438, 0x1FB7460, 0x1FB7488),
                     "scr_1F17ADA": (0x1FB74B0, 0x1FB74D8, 0x1FB7500), "scr_1F18108": (0x1FB7528, 0x1FB7550, 0x1FB7578),
                     "scr_1F187A9": (0x1FB75A0, 0x1FB75C8, 0x1FB75F0)}.items()},
    **{i: (11, "gStringVar2 (20 B) with 'rose!'/'fell!' (10 B) appended",
            "ExpandBattleTextBuffPlaceholders stat-change adverb: StringAppend at 0x80D868E / 0x89A32D0 "
            "(cap assumes the Japanese 10-byte rose!/fell!; English 'drastically' 13 B + 'rose!' 6 B fits, so the English ROM fails this one check)")
       for i in ("tbl_battle_messages_00000_883590", "tbl_battle_messages_00001_8835A0", "tbl_battle_messages_00000_A4C603",
                 "tbl_battle_messages_00001_A4C610", "tbl_battle_messages_00224_3FCB41", "tbl_battle_messages_00226_3FCB50")},
    **{i: (10, "gStringVar2 (20 B) after an 11-byte adverb", "ExpandBattleTextBuffPlaceholders stat change")
       for i in ("tbl_battle_messages_00225_3FCB4A", "tbl_battle_messages_00227_3FCB59")},
    "tbl_menu_battle_00003_1F941B4": (10, "gStringVar2/3 (20 B) with a species name (11 B) appended", "StringCopy at 0x09EB728C + StringAppend"),
    "tbl_setting_names_00008_1F4DADB": (20, "settings label slot (20 B, calloc(300)+20*i)",
                                        "StringCopy at 0x09EBCC44, settings page 2 table 0x1FB3800", ["0x1FB3854"]),
    "tbl_menu_pc_00049_4186CD": (7, "PC box name (9 B; 2 digits + FF appended)",
                                 "StringCopy at 0x0808C818 + ConvertIntToDecimalStringN at 0x0808C824, ResetPokemonStorageSystem 'Box'"),
}


def main():
    src = (ROOT / "rom/unbound.gba").read_bytes()
    prep = json.loads((ROOT / "work/gym3/prepared.json").read_text(encoding="utf-8"))["entries"]
    out = {}

    def put(i, cap, dest, copy, sources=None):
        if i in out and out[i]["capacity"] <= cap:
            if sources and "sources" in out[i]:
                out[i]["sources"] = sorted(set(out[i]["sources"]) | set(sources))
            elif not sources:
                out[i].pop("sources", None)
            return
        old = out.get(i, {})
        out[i] = {"capacity": cap, "dest": dest, "copy": copy}
        if sources and (not old or "sources" in old):
            out[i]["sources"] = sorted(set(old.get("sources", [])) | set(sources))

    for e in prep:
        for s in e["pointer_sources"]:
            p = int(s, 16)
            if src[p - 2] == 0x85 and src[p - 1] in STRING_VARS:
                cap, name = STRING_VARS[src[p - 1]]
                en_len = src.index(b"\xff", int(e["address"], 16)) - int(e["address"], 16) + 1
                put(e["id"], max(cap, en_len), name, f"script bufferstring {src[p - 1]} at 0x{p - 2:X}"
                    + (f"; English is {en_len} bytes and already spills" if en_len > cap else ""), [f"0x{p:X}"])
    for e in prep:  # Pokédex category/form records (form-name ptr, description ptr) from 0x1A35450, stride 8
        words = [w for w in e["pointer_sources"] if 0x1A35450 <= int(w, 16) < 0x1A35500 and (int(w, 16) - 0x1A35450) % 8 == 0]
        if words:
            put(e["id"], 12, "Pokédex category stack buffer (11 B + FF)",
                "byte loop at 0x0810582A via 0x0965BBF4 (copies <= 11 B, then FF; a longer Japanese name loses FC16)", words)
    by_addr = {int(e["address"], 16): e for e in prep}
    marker = bytes.fromhex("23D159EB09")  # callasm 0x09EB59D1
    at = src.find(marker)
    while at != -1:
        if src[at - 6:at - 4] == b"\x0f\x00":
            ptr = int.from_bytes(src[at - 4:at], "little") & 0x1FFFFFF
            e = by_addr.get(ptr)
            if e:
                body = src[ptr:src.index(b"\xff", ptr)]
                put(e["id"], 36 - 5 * body.count(0xFD), "name box stack buffer (36 B)",
                    f"loadpointer at 0x{at - 6:X} + callasm 0x09EB59D1 -> StringExpandPlaceholders(sp+0x20)", [f"0x{at - 4:X}"])
        at = src.find(marker, at + 1)
    for i, (cap, dest, copy, *sources) in MANUAL.items():
        put(i, cap, dest, copy, sources[0] if sources else None)
    doc = {"_doc": "Generated by local_build/overflow_audit/make_capacity.py. Entries copied into fixed RAM buffers; "
                   "capacity in bytes including FF. Enforced by work/gym3/check_batch.py (ERROR) and "
                   "local_build/overflow_audit/check_capacity.py (built ROM).",
           "entries": dict(sorted(out.items()))}
    (ROOT / "work/gym3/ram_copy_capacity.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(out)} entries ({len(MANUAL)} manual)")


if __name__ == "__main__":
    main()
