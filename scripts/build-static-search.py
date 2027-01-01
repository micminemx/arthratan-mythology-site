import html
import json
import pathlib
import re
from collections import Counter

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
    # The historical data shards remain unchanged. Display the reading
    # itself in search results instead of the original mail envelope.
    if r['type']=='zubaida' and r['snippet'].startswith('From:'):
        raw=(ROOT/r['source_path'].lstrip('/')).read_text('utf8')
        body=raw.split('[NON-QUOTED ZUBAIDA TRANSMISSION]')[-1].strip()
        r['snippet']=' '.join(body.split())[:200].rsplit(' ',1)[0]+'…'
        assert '@' not in r['snippet']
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
    label = 'NONCANON analytical record.' if r['type']=='crossscaling' else kind
    if r['canon_status']=='NON_CANONICAL_EXPLANATORY_CONJECTURE':
        label='Earlier conjecture'
    elif r['type'] in ('hgl','divine'):
        label+=' · Archive'
    # Expose the source category for readers while retaining precise status for clients.
    cards.append(f'''<article class="record" data-type="{r['type']}" data-status="{esc(r['canon_status'])}" data-words="{words}" data-aliases="{aliases}">
<small>{label}</small><h2><a href="{url}">{name}</a></h2><p class="snippet">{esc(r["snippet"])}</p></article>''')
    quick.append([r['title'],r['route'],kind,r['aliases']])
quick.extend([[t,path,'Book passage',[]] for t,path,_ in json.loads((DATA/'book-headings.json').read_text('utf8'))])
(DATA/'quick-search.json').write_text(json.dumps(quick,ensure_ascii=False,separators=(',',':')),encoding='utf8')
intro=hero('Discovery','Search the Codex','Look up a name, a clan or a rule. Choose full book text to find the exact passage in Arthitean God v75.','archive-scholars')
body=f'''<main id="results">{intro}<div class="wide room">
<form class="tools" role="search" method="get" action="/search/">
<input id="q" name="q" type="search" placeholder="Try Branch Clan Rank, Rhayhara or Kanto" aria-label="Words to find">
<select id="kind" name="type" aria-label="Collection">{''.join(options)}</select><button type="submit">Search</button></form>
<p id="result-count" role="status">{len(records):,} records</p>
<a id="deep" href="/book/" hidden>Search inside the book →</a>
<noscript>JavaScript is optional. All {len(records)} records are present below. Use Find in your browser to search the list.</noscript>
<div id="records">{''.join(cards)}</div><button type="button" hidden class="more">Show more results</button></div></main>'''
page=layout('/search/', 'Search the Codex', 'Find a character, clan, concept, myth, chapter or archival record.',body,'Library','archive-scholars',target='results')


plain = [
    '# Arthitean Codex unified search index',
    f'# {len(records)} records; JavaScript not required',
    '# Format: title | type | canon_status | route | aliases | source/data path',
    '# Canonical site: https://arthratanmythology.com/',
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
