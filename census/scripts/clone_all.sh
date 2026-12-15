#!/bin/bash
# Shallow clone with disk guard: stops if root has < 14 GB free.
B=/root/cain-work/v6-evolution-20261215; cd $B/clones
clone(){ n="$1"; [ -d "$n/.git" ] && exit 0
 free=$(df --output=avail -BG / | tail -1 | tr -dc 0-9); [ "$free" -lt 14 ] && { echo "GUARD $n"; exit 255; }
 for t in 1 2 3; do GIT_LFS_SKIP_SMUDGE=1 GIT_TERMINAL_PROMPT=0 git clone -q --depth 1 "https://github.com/cainstudio/$n" "$n" 2>/tmp/null.$$ && { rm -f /tmp/null.$$; echo "OK $n"; exit 0; }; rm -rf "./$n"; sleep $((t*3)); done
 echo "FAIL $n $(head -c 200 /tmp/null.$$)"; rm -f /tmp/null.$$; }
export -f clone
python3 -c "
import json
for l in open('$B/census/repos.jsonl'): print(json.loads(l)['name'])" | nice -n 15 xargs -P 2 -I{} bash -c 'clone "$1"' _ {} 
echo DONE; du -sh $B/clones; df -h /
