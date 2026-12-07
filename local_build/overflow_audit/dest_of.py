#!/usr/bin/env python3
"""Resolve r0 (the destination) at string-copy call sites found by code_refs.py and print the code around them.

    ~/dev/tools/capvenv/bin/python local_build/overflow_audit/dest_of.py ROM.gba CODE.json OUT.json [--show]

The function start is the nearest `push {..., lr}` before the call. From there the code is decoded linearly and
registers are tracked as constants (literal loads, movs/adds/subs/lsls imm), `sp+N`, or unknown. Linear decoding
ignores branches, so a resolved value is a lead, confirmed by reading the printed code (--show).
"""
import json
import sys
from pathlib import Path

from capstone import CS_ARCH_ARM, CS_MODE_THUMB, Cs
from capstone.arm import ARM_OP_IMM, ARM_OP_MEM, ARM_OP_REG

COPY = {"StringCopy", "StringAppend", "StringCopyN", "StringAppendN", "StringExpandPlaceholders", "StringCopy10",
        "StringCopyPadded"}


def func_start(rom, at):
    for a in range(at - 2, max(0, at - 4096), -2):
        if rom[a + 1] == 0xB5:  # push {..., lr}
            return a
    return None


def resolve(md, rom, call):
    start = func_start(rom, call)
    if start is None:
        return None, "no function start", []
    regs, lines, frame = {}, [], None
    for ins in md.disasm(rom[start:call + 4], 0x08000000 + start):
        lines.append(f"{ins.address:08x}  {ins.mnemonic} {ins.op_str}")
        if ins.address - 0x08000000 >= call:
            break
        m, ops = ins.mnemonic, ins.operands
        r = [ins.reg_name(o.reg) for o in ops if o.type == ARM_OP_REG]
        if m == "sub" and r == ["sp"] and ops[-1].type == ARM_OP_IMM:
            frame = ops[-1].imm
            continue
        if not r:
            if m.startswith("bl"):
                for k in ("r0", "r1", "r2", "r3"):
                    regs.pop(k, None)
            continue
        d = r[0]
        if m.startswith("ldr") and ops[1].type == ARM_OP_MEM and ins.reg_name(ops[1].mem.base) == "pc":
            lit = (((ins.address + 4) & ~3) + ops[1].mem.disp) & 0x1FFFFFF
            regs[d] = int.from_bytes(rom[lit:lit + 4], "little")
        elif m in ("movs", "mov") and ops[1].type == ARM_OP_IMM:
            regs[d] = ops[1].imm
        elif m in ("movs", "mov") and ops[1].type == ARM_OP_REG:
            regs[d] = "sp+0" if r[1] == "sp" else regs.get(r[1])
        elif m in ("adds", "add", "subs", "sub") and ops[-1].type == ARM_OP_IMM:
            base = regs.get(r[1] if len(r) > 1 else d) if (len(r) < 2 or r[1] != "sp") else "sp+0"
            imm = ops[-1].imm * (-1 if m.startswith("sub") else 1)
            if isinstance(base, int):
                regs[d] = base + imm
            elif isinstance(base, str) and base.startswith("sp+"):
                regs[d] = f"sp+{int(base[3:]) + imm}"
            else:
                regs[d] = None
        elif m in ("lsls",) and ops[-1].type == ARM_OP_IMM and isinstance(regs.get(r[-1]), int):
            regs[d] = regs[r[-1]] << ops[-1].imm
        elif m.startswith("str") or m.startswith("cmp") or m.startswith("tst") or m == "push":
            pass
        else:
            regs[d] = None
    v = regs.get("r0")
    return (hex(v) if isinstance(v, int) else v), f"frame={frame}", lines[-28:]


def main(rom_path, code_path, out_path, show=False):
    rom = Path(rom_path).read_bytes()
    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
    md.detail = True
    rows = [r for r in json.loads(Path(code_path).read_text(encoding="utf-8"))
            if r["kind"] == "CALL" and r["callee"] in COPY and r["ja_len"] > r["en_len"]]
    out = []
    for r in rows:
        call = int(r["at"], 16) & 0x1FFFFFF
        dest, note, lines = resolve(md, rom, call)
        out.append({**r, "dest_r0": dest, "note": note})
        print(f"{r['callee']:<24} r0={dest!s:<12} {note:<10} {r['id']} en={r['en_len']} ja={r['ja_len']} call={r['at']} {r['en'][:30]!r}")
        if show:
            print("\n".join("    " + l for l in lines))
    Path(out_path).write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")


if __name__ == "__main__":
    main(*sys.argv[1:4], show="--show" in sys.argv)
