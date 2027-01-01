"""Check exported discovery surfaces without changing the working tree.

Usage: python scripts/check-discovery.py ai|site|search|routes
Each workflow checks only the outputs owned by the corresponding generator.
Raw contact information should never appear in a validation error.
"""
from collections import Counter
import hashlib
import json
import re
import sys
from urllib.parse import urlsplit
from xml.etree import ElementTree

import discovery_scope as ds


def path(name):
    return ds.ROOT / name.lstrip('/')


def public(name):
    text = path(name).read_text('utf8')
    ds.require_public(text)
    return text


def load(name):
    return json.loads(public(name))


def checked_file(entry):
    # Hash actual bytes before decoding, so a shard with only newline
    # differences cannot silently disagree with its published metadata.
    raw = path(entry['path']).read_bytes()
    assert len(raw) == entry['bytes'], entry['path']
    assert hashlib.sha256(raw).hexdigest() == entry['sha256'], entry['path']
    text = raw.decode('utf8')
    ds.require_public(text)
    return text


def verify_rows(rows, key, status='canon_status', *, site=False, ai=False):
    # The AI corpus also has 43 source dossiers. Check the complete set of
    # profile routes separately to avoid counting two records as two people.
    index = {}
    for row in rows:
        if (ai and row['type'] == 'character') or row.get('id','').startswith('living:'):
            continue
        route = urlsplit(row[key]).path
        assert route not in ds.illustrations, 'Retired example surfaced as a profile'
        index[route] = row
    # The route directory also includes stand-alone legacy articles with
    # no wiki entry. Only search and A-Z should list profiles exclusively.
    if key != 'url':
        assert set(ds.wiki) == {u for u in index if re.fullmatch(r'/(?:characters|clans)/[^/]+/', u)}
    for url, item in ds.wiki.items():
        assert index[url][status] == ds.profile(item), url
    assert index['/characters/kartus-vaeloria/'][status] == 'Archive profile'
    for guide in ds.load('canon-v75.json')['sections']:
        assert index[guide['route']][status] == ds.guide(guide['slug']), guide['id']
    for ident, date in ds.dates.items():
        row = index['/zubaida/' + ident + '/']
        assert row[status] == 'Transmission · ' + date
        if not site:
            assert row['source_date'] == date and row['reading_number'] == ds.numbers[ident]
    if not site:
        for number in range(1, 80):
            label = index[f'/book/{number:02d}/'][status]
            if number in (76, 78, 79):
                assert label == 'Non-canon example'
            elif number in (2, 3):
                assert 'Non-canon example at the opening' in label
            elif number in ds.MIXED_CHAPTERS:
                assert 'Rules and non-canon examples' in label
            else:
                assert label == 'v75 book'


def ai():
    meta = load('ai/index.json')
    lines = checked_file(meta['corpus']).splitlines()
    rows = [json.loads(line) for line in lines]
    assert len(rows) == meta['record_count'] == len({x['id'] for x in rows})
    assert Counter(r['type'] for r in rows) == meta['counts']
    # Shards and the combined stream must contain the same records, exactly once.
    shards = Counter()
    for entry in meta['shards']:
        parts = checked_file(entry).splitlines()
        assert len(parts) == entry['records']
        shards.update(parts)
    assert shards == Counter(lines)
    for entry in meta['entities']:
        assert json.loads(checked_file(entry))['scope_note'].endswith(ds.RULE)
    for name in ('ai/index.txt', 'ai/README.md'):
        assert ds.RULE in public(name)
    numbers = []
    for row in rows:
        text = row['full_text']
        ds.require_public(text)
        assert row['canon_status'] and row['scope_note'] == ds.RULE
        assert hashlib.sha256(text.encode('utf8')).hexdigest() == row['text_sha256']
        if row['type'] == 'book':
            numbers.extend(map(int, re.findall(r'(?m)^¶(\d+)\b', text)))
        if row['type'] == 'zubaida':
            assert text == ds.body(path(row['source_locator']).read_text('utf8'))
    assert meta['counts']['book'] == 79 and meta['book']['paragraphs'] == 9955
    assert sorted(numbers) == list(range(1, 9956))
    verify_rows(rows, 'canonical_route', ai=True)
    return len(rows)


def site():
    rows = [x for group in load('data/site-index.json')['a_to_z'].values() for x in group]
    verify_rows(rows, 'target_url', 'status', site=True)
    return len(rows)


def search():
    rows = []
    for shard in load('data/search-index.json')['shards']:
        records = load(shard['path'])['records']
        assert len(records) == shard['records']
        rows.extend(records)
    verify_rows(rows, 'route')
    quick = {(title, url): label for title, url, label, _ in load('data/quick-search.json')}
    assert not any(u in ds.illustrations for _, u in quick)
    for example in ds.illustrations.values():
        assert 'Non-canon example' in quick[example['name'], example['target']]
    by_url = {url: label for (_, url), label in quick.items()}
    for ident, date in ds.dates.items():
        assert by_url[f'/zubaida/{ident}/'] == 'Transmission · ' + date
    for name in ('search/index.html', 'search/index.txt'):
        public(name)
    return len(rows)


def routes():
    manifest = load('data/static-route-manifest.json')
    rows = manifest['routes']
    paths = {item['url'] for item in rows}
    assert len(paths) == len(rows) == manifest['count']
    sitemap = ElementTree.fromstring(public('sitemap.xml'))
    locations = [elem.text for elem in sitemap.findall('.//{*}loc')]
    assert len(locations) == len(paths)
    assert set(locations) == {manifest['origin'] + u for u in paths}
    assert all(path(u + 'index.html').is_file() for u in paths)
    verify_rows(rows, 'url')
    for name in ('llms.txt', 'llms-full.txt'):
        text = public(name)
        assert text.count('## Reading scope') == 1 and ds.RULE in text
        assert '/ai/shards/book.jsonl' in text and '/data/static-route-manifest.json' in text
    return len(rows)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Validation requires Python assertions')
    modes = {'ai': ai, 'site': site, 'search': search, 'routes': routes}
    for mode in sys.argv[1:] or modes:
        print(f'{mode} passed for {modes[mode]()} records')
