# tri.sh out.jpg w  then triples on stdin: song/version | bars | code
S=${XMAS_WORK:-.}; cd $S/dev; i=0; while IFS='|' read -r v bars code; do i=$((i+1)); ($S/venv/bin/python tools/air.py ${v%%/*} ${v##*/} $S/fo/tri_$i.jpg $2 9 "$bars" "$code" 2>&1 | grep -E "Error|error|Trace|File|line|pictures" | tail -4) & if [ $((i%4)) = 0 ]; then wait; fi; done; wait
$S/venv/bin/python - "$1" $i <<'PY'
import sys
from PIL import Image
S='${XMAS_WORK:-.}/fo/'; I=[Image.open(S+f'tri_{i+1}.jpg') for i in range(int(sys.argv[2]))]; W=max(i.width for i in I); im=Image.new('RGB',(W,sum(i.height for i in I))); y=0
for i in I: im.paste(i,(0,y)); y+=i.height
im.save(S+sys.argv[1],quality=92); print(im.size)
PY
