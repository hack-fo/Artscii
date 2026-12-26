"""Many small pictures of a film on one sheet, drawn from the code (no finished film needed). Good for looking at a design while it is being made.

    python tools/contact.py bareup_rave sheet.jpg                         72 pictures, spread over the film
    python tools/contact.py bareup_rave sheet.jpg --bars "64 64.5 65"     just these bars of the song
    python tools/contact.py bareup_rave sheet.jpg --from 64 --to 66       spread between these bars
    python tools/contact.py bareup_rave sheet.jpg --from 64 --step 1      one picture after the other, to look at a movement
    --n 72   how many    --cols 12   in a row    --w 180   how wide each is    --cores 4   so many processes

Every picture has the bar of the song in its corner."""
import argparse
import time
from multiprocessing import get_context
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from common import film, films, run


def work(job):
    f, ks, w = job
    d = films.open_film(f)
    out = []
    for k in ks:
        d.begin()
        im = Image.fromarray(np.ascontiguousarray(d.picture(k, 6)[[2, 0, 1]].transpose(1, 2, 0))).resize((w, w * 16 // 9), Image.LANCZOS)
        p, t = ImageDraw.Draw(im), f"{(d.t0 + k / f['fps']) * films.BPM[f['song']] / 240:.2f}"
        p.rectangle((0, 0, 7 * len(t) + 2, 11), fill=(0, 0, 0))
        p.text((2, 0), t, fill=(255, 255, 0))
        out.append(np.asarray(im))
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("film")
    p.add_argument("out", type=Path)
    p.add_argument("--n", type=int, default=72)
    p.add_argument("--bars")
    p.add_argument("--from", dest="a", type=float)
    p.add_argument("--to", dest="b", type=float)
    p.add_argument("--step", type=int)
    p.add_argument("--cols", type=int, default=12)
    p.add_argument("--w", type=int, default=180)
    p.add_argument("--cores", type=int, default=4)
    q = p.parse_args()
    t, f = time.time(), film(q.film)
    films.ready(f)
    bar, n = 240 / films.BPM[f["song"]] * f["fps"], films.length(f)       # pictures in a bar, in the film
    if f["pages"]:
        d = films.open_film(f)
        b0 = d.t0 * f["fps"] / bar
    else:
        b0 = (f["cut"] or f["bars"])[0]
    if q.bars:
        ks = [round((float(v) - b0) * bar) for v in q.bars.split()]
    elif q.step:
        ks = [round(((q.a if q.a is not None else b0) - b0) * bar) + j * q.step for j in range(q.n)]
    else:
        a, b = q.a if q.a is not None else b0, q.b if q.b is not None else b0 + n / bar
        ks = [round((a + (b - a) * (j + .5) / q.n - b0) * bar) for j in range(q.n)]
    ks = [min(max(k, 0), n - 1) for k in ks]
    jobs = [(f, [int(v) for v in g], q.w) for g in np.array_split(ks, q.cores) if len(g)]
    with get_context("spawn").Pool(len(jobs)) as pool:
        P = [v for r in pool.map(work, jobs, chunksize=1) for v in r]
    h, w, cols = q.w * 16 // 9, q.w, min(q.cols, len(P))
    sheet = np.zeros((-(-len(P) // cols) * (h + 4), cols * (w + 4), 3), np.uint8)
    for j, v in enumerate(P):
        r, c = divmod(j, cols)
        sheet[r * (h + 4):r * (h + 4) + h, c * (w + 4):c * (w + 4) + w] = v
    Image.fromarray(sheet).save(q.out, quality=92)
    print(f"{q.out}: {len(P)} pictures, {sheet.shape[1]} x {sheet.shape[0]}, {time.time() - t:.0f} s")


if __name__ == "__main__":
    run(main)
