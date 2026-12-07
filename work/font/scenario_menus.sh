#!/bin/bash
# Start-menu tour for one ROM: cube, report(save), trainer card, game settings (+ pages). usage: scenario_menus.sh ROM OUTDIR
# frame numbers assume the mash in shots.lua until 14390 (bridge_check drive.lua timing); the tour then closes everything and reopens the menu itself
cd "$(dirname "$0")/../.."
python3 - "$1" "$2" <<'PY'
import subprocess, sys, os
rom, out = sys.argv[1:3]
ev = []; shots = [14400]
t = 14440
def press(mask, wait=70, shot=True):
    global t
    ev.append(f"{t}:{mask}")
    if shot: shots.append(t + 50)
    t += wait
A, B, RIGHT, LEFT, UP, DOWN, R, L = 1, 2, 16, 32, 64, 128, 256, 512
def item(k, extra=None):
    press(B, 60, False); press(B, 60, False); press(B, 60, False)   # back out to the overworld
    press(START, 90, False)                                          # open the start menu
    for _ in range(4): press(LEFT, 30, False)                        # the menu remembers its cursor
    for _ in range(k): press(RIGHT, 40, False)
    press(A, 110)
    if extra: extra()
START = 8
item(0)
item(1)
item(2)
def pages():
    for _ in range(4): press(R, 60)
    for _ in range(2): press(DOWN, 40)
    press(DOWN, 40)
item(3, pages)
env = dict(os.environ, UBX_MASH_UNTIL="14390", UBX_EVENTS=",".join(ev), UBX_END=str(t + 20), UBX_SHOTS=",".join(map(str, shots)))
subprocess.run([os.path.join("work/font/shots.sh"), rom, out], env=env, check=True)
print("shots", shots)
PY
