"""Goes through the choreography of films without drawing anything: finds mistakes in it within seconds.

    python tools/dry.py bareup_rave [more films]
    python tools/dry.py all

It says how many moments a film has, how many cuts, and which effects are in it. Only for films with a choreography (film.json: "code": "file:function")."""
import subprocess
import sys

from common import film, films, run


def one(name):
    f = film(name)
    if f["pages"]:
        return print(f"{name}: paints its pictures itself, there is no choreography to go through")
    s = films.open_film(f).c.score
    from xmas.stage import cut
    before, cuts, found = None, 0, set()
    for i in range(s.n):
        rows, extra = s.controls(i)
        now = rows[0].copy()
        cuts += before is not None and bool(cut(before, now))
        before = now
        found |= set(extra)
    print(f"{name}: {s.n} moments, {cuts} cuts, effects: {' '.join(sorted(found)) or 'none'}", flush=True)


def main():
    names = sys.argv[1:]
    if not names:
        sys.exit(__doc__)
    if names == ["all"]:
        names = list(films.films())
    if len(names) == 1:
        return one(names[0])
    bad = [n for n in names if subprocess.run([sys.executable, __file__, n]).returncode]      # every film in a process of its own
    sys.exit(f"Not in order: {', '.join(bad)}" if bad else 0)


if __name__ == "__main__":
    run(main)
