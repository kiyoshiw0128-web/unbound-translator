#!/bin/bash
# Superseded: the encoding is single-byte kana now, so the two-page ROM out/unbound-ja-gym6.gba (md5 7e28d591...)
# cannot be rebuilt from this tree any more (check out an earlier commit for that). The same inputs, 2,403 inventory
# + gym3 + gym6 answers, now build with work/font/build.sh -> out/unbound-ja-font.gba.
exec "$(dirname "$0")/../font/build.sh" "$@"
