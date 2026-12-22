#!/bin/bash
# Runs on each CircleCI machine. Renders every Nth frame of the video in render.json into out/, 4 single thread processes.
# A crash only costs the missing frames, they are tried again up to 3 times. Fails if any frame is still missing.
cd "$(dirname "$0")/../.."; PY=${PY:-python}; P=${PROCS:-4}; mkdir -p out; export DN=BALANCED
cp -rT funny-kit/kit /tmp/kit; cp -rT funny-kit/kit2 /tmp/kit2
# Blender counts the cores of the whole host, not our 4, so the thread count has to be set by hand (only in this copy)
cat >> /tmp/kit/docs/tin/cast.py <<'P'

_new_scene = new_scene
def new_scene(*a, **k):
    sc = _new_scene(*a, **k); sc.render.threads_mode = 'FIXED'; sc.render.threads = int(os.environ.get('THREADS', 1)); return sc
P
grep -q '^import.*\bos\b' /tmp/kit/docs/tin/cast.py || sed -i '1,/^import/{s/^import/import os\nimport/}' /tmp/kit/docs/tin/cast.py
read -r DIR SCRIPT S R FRAMES < <($PY - <<'P'
import json, os, math
c = json.load(open('render.json')); k = int(os.environ.get('CIRCLE_NODE_INDEX', 0)); n = int(os.environ.get('CIRCLE_NODE_TOTAL', 1))
T = json.load(open(os.path.join(c['dir'], 'TIMELINE.json')))
fr = [int(x) for x in c['frames'].split(',')] if c.get('frames') else list(range(1, math.ceil(T['length'] * T['fps']) + 1))
print(c['dir'], c['script'], c['samples'], c['res'], ','.join(map(str, fr[k::n])))
P
)
T0=$(date +%s)
for try in 1 2 3; do
  M=(); for f in ${FRAMES//,/ }; do [ -f "$(printf 'out/%04d.png' $f)" ] || M+=($f); done; [ ${#M[@]} = 0 ] && break
  for p in $(seq 0 $((P-1))); do
    L=; for ((i=p; i<${#M[@]}; i+=P)); do L+=${L:+,}${M[i]}; done
    [ -n "$L" ] && FRAMES=$L $PY "$DIR/$SCRIPT" -- "$PWD/out" $S $R 2>&1 | grep --line-buffered -E '^frame|Error|Traceback|Killed' &
  done; wait
done
rm -f out/*_tmp.png; W=$(tr ',' '\n' <<< "$FRAMES" | grep -c .); G=$(ls out | grep -c png)
echo "rendered $G of $W frames in $(( $(date +%s) - T0 )) s"; [ "$G" = "$W" ]
