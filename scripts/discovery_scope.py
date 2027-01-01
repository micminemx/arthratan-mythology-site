"""One source of editorial scope for search, A–Z, route lists and AI retrieval.

Only derived representations pass through this module. No function changes
a historical page or the underlying source file.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'
RULE = ('Arthitean God v75 governs conflicting accounts. Worked examples and simulations '
        'illustrate rules. Do not report their outcomes as historical events. Cite a '
        'transmission by date and attribute standings to its own register. Profiles '
        'and guides are summaries. Use the book for the underlying rule. Crossscaling '
        'is noncanon analysis. The openings of chapters 2 and 3 are invented. '
        'Chapters 10, 14, 27, 34, 35, 38, 40, 42, 43, 44, 50, 52, 60, 65, 66, 74, 75 and 77 '
        'mix rules and examples. Chapters 76, 78 and 79 are non-canon examples.')
ADDRESS = re.compile(r"(?i)(?:mailto:)?[\w.!#$%&'*+/=?^_{}|~-]+@[\w.-]+\.[a-z]{2,}")
HEADER = re.compile(r'(?im)^[ \t>]*(?:from|to|cc|bcc|reply-to|subject|sent|date|'
                    r'message[- ]id|thread[- ]id|received|return-path|mime-version|'
                    r'content-type|delivered-to|x-google-[\w-]+)[ \t]*:[^\r\n]*')
ENVELOPE = '[NON-QUOTED ZUBAIDA TRANSMISSION]'


def load(name):
    return json.loads((DATA / name).read_text('utf8'))


def clean(text):
    """Drop contacts before extracting words, headings or snippets."""
    return ADDRESS.sub('', str(text or ''))


def body(text):
    # Historic files sometimes carry an explicit delimiter. Match at the
    # envelope boundary only, never at a quotation later in the prose.
    if ENVELOPE in text[:2000]:
        text = text.partition(ENVELOPE)[2]
    return clean(HEADER.sub('', text)).strip()


def require_public(text):
    if ADDRESS.search(text) or HEADER.search(text) or ENVELOPE in text:
        raise ValueError('Found a contact or mail header in a generated export')


wiki = {x['url']: x for x in load('wiki.json')}
illustrations = load('illustrations.json') if (DATA / 'illustrations.json').is_file() else {}
reading_index = load('zubaida-index.json')
sessions = load('zubaida-sessions.json')
dates = {parts[0]:sessions['codec']['dates'][int(parts[1], 36)]
         for parts in (line.split('\t') for line in sessions['t'].splitlines()) if parts}
reading_ids = [sid for sid in reading_index['ids']
               if (ROOT/'sources'/'zubaida'/(sid+'.txt')).is_file()]
assert set(reading_ids) == set(dates), 'Check reading dates against source registry'
numbers = {sid:i for i,sid in enumerate(reading_ids,1)}
EXAMPLE_TARGETS = {v['target'] for v in illustrations.values()}


MIXED_CHAPTERS = {10, 14, 27, 34, 35, 38, 40, 42, 43, 44, 50, 52, 60, 65, 66, 74, 75, 77}
MIXED_PREFIXES = tuple(f'/book/{n:02}/' for n in sorted({2, 3} | MIXED_CHAPTERS))


def guide(slug):
    # Old scenario URLs now lead to guides explaining the governing rule.
    if slug == 'mythic-extents':
        return 'Legacy term · v75 guide'
    return 'v75 guide'


def chapter(number):
    number=int(number)
    if number in {76,78,79}:
        return 'Non-canon example'
    if number in {2,3}:
        return 'v75 book · Non-canon example at the opening'
    if number in MIXED_CHAPTERS:
        return 'v75 book · Rules and non-canon examples'
    return 'v75 book'


def profile(item):
    kind = item.get('kind','')
    if 'simulat' in kind.lower():
        return 'Non-canon example · Simulation'
    if item.get('group')=='Examples' or re.search('illustrative|worked example',kind,re.I):
        return 'Non-canon example'
    if re.search('historical|earlier',kind,re.I):
        return 'Historical account'
    if item.get('group')=='Archive' or 'transmission' in kind.lower():
        return 'Archive profile'
    if item.get('refs'):
        return 'Profile with book sources'
    return 'Archive profile'


def scope(kind, url, ident='', fallback=''):
    if kind in ('character','clan','wiki'):
        return profile(wiki[url]) if url in wiki else 'Archive profile'
    if kind=='book':
        return chapter(url.split('/')[2])
    if kind in ('living-canon','canon'):
        if ident.startswith('living:'):
            return 'Earlier explanation'
        return guide(ident.removeprefix('v75:') if ident else url.split('/')[2])
    if kind=='zubaida':
        sid=url.split('/')[2]
        return 'Transmission · '+dates[sid]
    return {'divine':'Divine v144 archive','hgl':'HGL archive','myth':'canonical-narrative',
            'crossscaling':'noncanon-analytical','provenance':'provenance-discovery',
            'masterpage':'Reference guide'}.get(kind,fallback or 'Reference entry')


def visible(kind, status):
    """Short category labels in both full search and four-column quick search."""
    if status=='noncanon-analytical':
        return 'NONCANON analytical record.'
    if status=='NON_CANONICAL_EXPLANATORY_CONJECTURE':
        return 'Earlier conjecture'
    if status.startswith('Transmission ·') or status in ('Divine v144 archive','HGL archive'):
        return status
    if status in ('canonical-narrative','provenance-discovery','v75 guide','v75 book'):
        return kind
    if status in ('CANON','SYSTEMIC_RULE','canonical-glossary'):
        return kind
    return kind+' · '+status


PASSAGE_SCOPE=load('passage-scope.json')
def passage_label(path):
    if path.startswith('/hgl/'):
        return 'Non-canon example · HGL'
    if path.partition('#p')[2] in PASSAGE_SCOPE or path in EXAMPLE_TARGETS or path.startswith(('/book/76/','/book/78/','/book/79/')):
        return 'Non-canon example · Book'
    if path.startswith(MIXED_PREFIXES):
        return chapter(path.split('/')[2])
    return 'Book passage'


def metadata(kind, url, ident, fallback=''):
    status=scope(kind,url,ident,fallback)
    row={'canon_status':status}
    if kind=='zubaida':
        sid=url.split('/')[2]
        row.update(source_date=dates[sid],reading_number=numbers[sid])
    return row
