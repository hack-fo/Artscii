import os as _os; WORK = _os.environ.get("XMAS_WORK", ".")                # folders of the workshop, see tools/README.txt
import json, collections, sys
S=WORK + '/fo/raw/'
b=json.load(open(S+'q1.json'))['elements']; o=json.load(open(S+'q2.json'))['elements']
print('buildings', len(b), collections.Counter(e['type'] for e in b))
c=collections.Counter(e.get('tags',{}).get('building') for e in b); print(c.most_common(25))
print('with levels', sum('building:levels' in e['tags'] for e in b), 'height', sum('height' in e['tags'] for e in b), 'roof shape', collections.Counter(e['tags'].get('roof:shape') for e in b).most_common(8), 'colour', sum('building:colour' in e['tags'] for e in b))
named=[(e['tags'].get('name'), e['tags'].get('building'), e['tags'].get('building:levels'), e['tags'].get('height')) for e in b if 'name' in e['tags']]
print(len(named), 'named:', named[:140])
print('others', collections.Counter(e['type'] for e in o))
for k in ('highway','natural','man_made','leisure','landuse'):
    print(k, collections.Counter(e['tags'][k] for e in o if k in e.get('tags',{})).most_common(22))
