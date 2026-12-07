#!/usr/bin/env python3
"""Find Thumb code that loads a Japanese string pointer from a literal pool and say where the pointer goes.

    ~/dev/tools/capvenv/bin/python local_build/overflow_audit/code_refs.py ROM.gba JA.json SYMS.ld OUT.json

JA.json is ja_strings.py output. SYMS.ld is CFRU's BPRE.ld (FireRed function addresses). For every pointer word
of a Japanese string, every `ldr rD, [pc, #imm]` within 1 KB before it that targets the word is a load site.
From each site the analyser walks forward (straight line, at most 40 instructions) tracking which registers hold
the string pointer, and stops at the first of:
  CALL   a bl/blx (direct, or via a `bx rN` veneer whose rN came from a literal) with the pointer in r0-r3
  STORE  the pointer is written to memory
  LOST   every copy of the pointer is overwritten, or a branch/return ends the straight-line path
For CALLs into a string copy (StringCopy, StringAppend, ...) with the pointer as the source (r1), the destination
r0 is resolved when it was loaded from a literal pool in the same walk.
"""
import json
import re
import sys
from pathlib import Path

from capstone import CS_ARCH_ARM, CS_MODE_THUMB, Cs
from capstone.arm import ARM_OP_IMM, ARM_OP_MEM, ARM_OP_REG

COPIES = {"StringCopy", "StringAppend", "StringCopyN", "StringAppendN", "StringExpandPlaceholders", "StringCopy10",
          "StringCopyPadded"}


def load_syms(path):
    syms = {}
    for m in re.finditer(r"^\s*(\w+)\s*=\s*(0x[0-9A-Fa-f]+)", Path(path).read_text(), re.M):
        syms[int(m.group(2), 16) & ~1] = m.group(1)
    return syms


def ldr_sites(rom, p):
    out = []
    for a in range(max(0, (p - 1024) & ~1), p, 2):
        h = rom[a] | rom[a + 1] << 8
        if h >> 11 == 0b01001 and ((a + 4) & ~3) + (h & 0xFF) * 4 == p:
            out.append((a, (h >> 8) & 7))
    return out


def walk(md, rom, site, reg, syms):
    held = {reg}
    lits = {}  # reg -> literal value loaded in this walk
    code = rom[site:site + 200]
    n = 0
    for ins in md.disasm(code, 0x08000000 + site):
        n += 1
        if n > 40:
            return {"kind": "LOST", "why": "40 instructions", "at": hex(ins.address)}
        m, ops = ins.mnemonic, ins.operands
        regs = [ins.reg_name(o.reg) for o in ops if o.type == ARM_OP_REG]
        if ins.address == 0x08000000 + site:
            continue
        if m in ("bl", "blx"):
            tgt = ops[0].imm if ops and ops[0].type == ARM_OP_IMM else None
            callee = syms.get(tgt & ~1) if tgt else None
            if tgt and callee is None:
                off = (tgt & 0x1FFFFFF)
                h = rom[off] | rom[off + 1] << 8
                if h & 0xFF87 == 0x4700:  # bx rN veneer
                    rn = "r%d" % ((h >> 3) & 0xF) if ((h >> 3) & 0xF) < 13 else None
                    v = lits.get(rn)
                    if v is not None:
                        tgt = v
                        callee = syms.get(v & ~1)
            args = sorted(r for r in held if r in ("r0", "r1", "r2", "r3"))
            if not args:
                return {"kind": "LOST", "why": "call without the pointer", "at": hex(ins.address),
                        "callee": callee or (hex(tgt) if tgt else None)}
            res = {"kind": "CALL", "at": hex(ins.address), "callee": callee or (hex(tgt) if tgt else "?"), "args": args}
            if callee in COPIES:
                res["dest"] = hex(lits["r0"]) if "r0" in lits else None
            return res
        if m.startswith("b") and m not in ("bic", "bics") or m in ("pop",) and "pc" in regs:
            return {"kind": "LOST", "why": "branch " + ins.op_str, "at": hex(ins.address)}
        if m.startswith("str") or m == "push" or m.startswith("stm"):
            src = regs if m == "push" or m.startswith("stm") else regs[:1]
            if any(r in held for r in src):
                return {"kind": "STORE", "at": hex(ins.address), "ins": f"{m} {ins.op_str}"}
            continue
        if m.startswith("ldr") and ops[1].type == ARM_OP_MEM and ins.reg_name(ops[1].mem.base) == "pc":
            d = regs[0]
            held.discard(d)
            lit = ((ins.address + 4) & ~3) + ops[1].mem.disp
            lits[d] = int.from_bytes(rom[(lit & 0x1FFFFFF):(lit & 0x1FFFFFF) + 4], "little")
            continue
        if m in ("mov", "movs", "adds", "add", "subs", "sub", "lsls", "lsrs", "ldr", "ldrb", "ldrh", "ldrsh", "ldrsb",
                 "ands", "orrs", "eors", "muls", "neg", "negs", "mvns", "asrs", "adcs", "sbcs", "rsbs") and regs:
            d = regs[0]
            if m in ("mov", "movs") and len(ops) == 2 and ops[1].type == ARM_OP_REG and regs[1] in held:
                held.add(d)
            elif m in ("adds", "add") and len(regs) >= 2 and regs[-1] in held and len(ops) == 3 and ops[2].type == ARM_OP_IMM:
                held.discard(d)  # pointer + offset: a different string position, stop tracking
            else:
                held.discard(d)
            lits.pop(d, None)
            if not held:
                return {"kind": "LOST", "why": f"overwritten by {m} {ins.op_str}", "at": hex(ins.address)}
    return {"kind": "LOST", "why": "decode stopped", "at": None}


def main(rom_path, ja_path, syms_path, out_path):
    rom = Path(rom_path).read_bytes()
    ja = json.loads(Path(ja_path).read_text(encoding="utf-8"))
    syms = load_syms(syms_path)
    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
    md.detail = True
    out = []
    for x in ja:
        for s in x["pointer_sources"]:
            p = int(s, 16)
            for site, rd in ldr_sites(rom, p):
                r = walk(md, rom, site, "r%d" % rd, syms)
                out.append({"id": x["id"], "category": x["category"], "en": x["en"], "en_len": x["en_len"],
                            "ja_len": x["ja_len"], "pool": s, "site": hex(site), **r})
    Path(out_path).write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")
    from collections import Counter
    c = Counter((r["kind"], r.get("callee") if r["kind"] == "CALL" else None) for r in out)
    for k, v in c.most_common(60):
        print(v, k)


if __name__ == "__main__":
    main(*sys.argv[1:5])
