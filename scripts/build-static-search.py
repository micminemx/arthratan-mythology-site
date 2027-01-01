import html
import json
import pathlib
import re
from collections import Counter
import discovery_scope as ds

ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'
OUT = ROOT / 'search'
OUT.mkdir(exist_ok=True)


def esc(value):
    return html.escape(str(value or ''), quote=True)


def slug(value):
    value = re.sub(r'[^a-zA-Z0-9]+', '-', str(value)).strip('-').lower()
    return value[:100] or 'record'


manifest = json.load(open(DATA / 'search-index.json', encoding='utf-8'))
records = []
for shard in manifest['shards']:
    payload = json.load(open(ROOT / shard['path'].lstrip('/'), encoding='utf-8'))
    records.extend(payload['records'])

records.sort(key=lambda r: (-int(r.get('rank_priority', 0)), r.get('title', '').casefold(), r.get('id', '')))
for r in records:
    ds.require_public(r['snippet'])
counts = Counter(r['type'] for r in records)
assert len(records) == manifest['meta']['records']
assert len({r['id'] for r in records}) == len(records)

from build_codex import page as layout, hero
# Regular anchors keep every destination visible in the static publication.
names = {'living-canon':'Canon guides', 'book':'Book chapters', 'character':'Characters',
         'clan':'Clans', 'concept':'Concepts', 'zubaida':'Zubaida transmissions',
         'divine':'Divine v144', 'hgl':'Hypergendered Logic', 'myth':'Myths',
         'crossscaling':'Crossscaling', 'provenance':'Source indexes'}
options=['<option value="">All collections</option>', '<option value="passages">Full book text</option>']
options += [f'<option value="{key}">{name} ({counts[key]})</option>' for key,name in names.items()]
cards, quick = [], []
for r in records:
    kind = names[r['type']]
    name, url = esc(r['title']), esc(r['route'])
    words = esc(' '.join(r['keywords']+[r['source_id'],r['type']]))
    aliases = esc(json.dumps(r['aliases'], ensure_ascii=False))
    label = ds.visible(kind,r['canon_status'])
    # Expose the source category for readers while retaining precise status for clients.
    cards.append(f'''<article class="record" data-type="{r['type']}" data-status="{esc(r['canon_status'])}" data-words="{words}" data-aliases="{aliases}">
<small>{esc(label)}</small><h2><a href="{url}">{name}</a></h2><p class="snippet">{esc(r["snippet"])}</p></article>''')
    quick.append([r['title'],r['route'],label,r['aliases']])
# Keep exact-name discovery for worked cases. These destinations point
# straight to evidence rather than reviving retired character profiles.
for case in ds.illustrations.values():
    quick.append([case['name'],case['target'],ds.passage_label(case['target']),[]])
quick.extend([[t,path,ds.passage_label(path),[]] for t,path,_ in json.loads((DATA/'book-headings.json').read_text('utf8'))])
ds.require_public(json.dumps(quick,ensure_ascii=False))
(DATA/'quick-search.json').write_text(json.dumps(quick,ensure_ascii=False,separators=(',',':')),encoding='utf8')
intro=hero('Discovery','Search the Codex','Look up a name, a clan or a rule. Choose full book text to find the exact passage in Arthitean God v75.','archive-scholars')
status_options = [
    '<option value="">All statuses</option>',
    '<option value="canon">Current canon (v75)</option>',
    '<option value="transmission">Dated transmissions</option>',
    '<option value="legacy">Legacy archives</option>',
    '<option value="noncanon">Non-canon examples &amp; analysis</option>',
]
body=f'''<main id="results">{intro}<div class="wide room">
<form class="tools" role="search" method="get" action="/search/">
<input id="q" name="q" type="search" placeholder="Try Branch Clan Rank, Rhayhara or Kanto" aria-label="Words to find">
<select id="kind" name="type" aria-label="Collection">{''.join(options)}</select>
<select id="status-filter" name="status" aria-label="Canon status">{''.join(status_options)}</select><button type="submit">Search</button></form>
<p id="result-count" role="status">{len(records):,} records</p>
<a id="deep" href="/book/" hidden>Search inside the book →</a>
<noscript>JavaScript is optional. All {len(records)} records are present below. Use Find in your browser to search the list.</noscript>
<div id="records">{''.join(cards)}</div><button type="button" hidden class="more">Show more results</button></div></main>'''
page=layout('/search/', 'Search the Codex', 'Find a character, clan, concept, myth, chapter or archival record.',body,'Library','archive-scholars',target='results')


plain = [
    '# Arthitean Codex unified search index',
    f'# {len(records)} records; JavaScript not required',
    '# Format: title | type | canon_status | route | aliases | source/data path',
    '# Canonical site: https://arthratanmythology.com/ · '+ds.RULE,
    '',
]
for r in records:
    plain.append(' | '.join([
        str(r.get('title','')).replace('\n',' '),
        str(r.get('type','')),
        str(r.get('canon_status','')),
        str(r.get('route','')),
        '; '.join(r.get('aliases',[])).replace('\n',' '),
        str(r.get('source_path','')),
    ]))

opensearch = '''<?xml version="1.0" encoding="UTF-8"?>
<OpenSearchDescription xmlns="http://a9.com/-/spec/opensearch/1.1/">
  <ShortName>Arthitean Codex</ShortName>
  <Description>Search Arthratan mythology across the source-preserving Arthitean Codex.</Description>
  <InputEncoding>UTF-8</InputEncoding>
  <Url type="text/html" template="https://arthratanmythology.com/search/?q={searchTerms}"/>
</OpenSearchDescription>
'''

(OUT / 'index.html').write_text(page, encoding='utf-8',newline='')
(OUT / 'index.txt').write_text('\n'.join(plain) + '\n', encoding='utf-8',newline='')
(OUT / 'opensearch.xml').write_text(opensearch, encoding='utf-8',newline='')

assert 'Dyvane Redalious' in page
assert 'href="/characters/dyvane-redalious/"' in page
assert f'All {len(records)} records are present below.' in page
assert 'highlightText' in (ROOT/'codex.js').read_text('utf8') and '<mark>' not in page
assert 'NONCANON analytical record.' in page
assert 'canonical-narrative' in page
assert len(plain) == len(records) + 5
print(f'generated static /search/ with {len(records)} initial-HTML records')
