import json, re, unicodedata, pathlib, collections, os, html
import discovery_scope as ds
ROOT=pathlib.Path(__file__).resolve().parents[1]
D=ROOT/'data'
SOURCE_COMMIT=os.environ.get('SEARCH_SOURCE_COMMIT') or os.environ.get('GITHUB_SHA') or 'unspecified-build-snapshot'

def load(n): return json.load(open(D/n,encoding='utf-8'))
def norm(s):
    return re.sub(r'\s+',' ',unicodedata.normalize('NFKC',ds.clean(s)).replace('’',"'")).strip()
def snippet(s,n=200):
    s=norm(s); return s if len(s)<=n else s[:n].rsplit(' ',1)[0]+'…'
def tokens(s):
    return re.findall(r"[\w’'-]+", unicodedata.normalize('NFKC',s).lower())
def keyword_terms(*parts, limit=30):
    stop={'the','and','for','with','from','that','this','into','their','they','are','was','were','have','has','had','not','but','all','its','his','her','our','you','your','within','through','while','where','which','when','what','than','then','been','being','also','each','every','only','more','most','can','could','would','should','will','may','might','does','did','such','any','one','two','three','four','page','section','source','canon','how','who','she','him','even','about','gives','far','take','per','same','both','becomes','past','others','other','there','these','those','them','over','under','after','before','between','because','without','still','very','just','make','made','makes','gets','get'}
    c=collections.Counter()
    for p in parts:
      for t in tokens(norm(p)):
       if (len(t)>=3 or re.fullmatch(r'(?:tt|tff|pf|h|z|ag|ah|aj|ak)[0-9]{1,2}', t)) and t not in stop and not t.isdigit(): c[t]+=1
    return [w for w,_ in c.most_common(limit)]
def html_text(raw):
    raw=re.sub(r'(?is)<(script|style)\b.*?</\1>',' ',raw)
    raw=re.sub(r'(?i)<br\s*/?>','\n',raw)
    raw=re.sub(r'(?i)</(?:p|li|h[1-6]|section|article|div)>','\n',raw)
    raw=re.sub(r'(?s)<[^>]+>',' ',raw)
    return norm(html.unescape(raw))
def html_title(raw,fallback):
    m=re.search(r'(?is)<h1[^>]*>(.*?)</h1>',raw) or re.search(r'(?is)<title[^>]*>(.*?)</title>',raw)
    return html_text(m.group(1)) if m else fallback

records=[]
def add(**r):
    r['title']=norm(r.get('title'))
    r['aliases']=[norm(x) for x in r.get('aliases',[]) if norm(x)]
    r['snippet']=snippet(r.get('snippet',''))
    r['keywords']=list(dict.fromkeys([norm(x).lower() for x in r.get('keywords',[]) if norm(x)]))[:100]
    r['canon_status']=norm(r.get('canon_status') or 'canonical-source-or-dossier')
    r.pop('provenance',None)
    records.append(r)

chars=load('characters.json')['characters']
for c in chars:
    body=json.dumps(c,ensure_ascii=False)
    add(id='character:'+c['slug'], type='character', title=c['name'], aliases=c.get('aliases',[])+c.get('titles',[]), route=f"/characters/{c['slug']}/", source_id=c['slug'], source_path='/data/characters.json', snippet=c.get('summary') or body, keywords=keyword_terms(c['name'],body))

for s in load('divine.json')['sections']:
    text=[]
    for b in s.get('blocks',[]):
      if b.get('type')=='p': text.append(b.get('text',''))
      elif b.get('type')=='table':
       for row in b.get('rows',[]):
        for cell in row: text.append(cell.get('t','') if isinstance(cell,dict) else str(cell))
    full=' '.join(text)
    div_aliases=['Cosmic Bidding War','bidding war'] if s['order']+1 in (42,61) else []
    add(id='divine:'+s['id'], type='divine', title=s['title'], aliases=div_aliases, route=f"/divine/{s['order']+1:03d}/", source_id=s['id'], source_path='/data/divine.json', snippet=full, keywords=keyword_terms(s['title'],full,limit=60)+[x.lower() for x in div_aliases])

for pg in load('hgl-pages.json')['pages']:
    text=pg['text']; lines=[norm(x) for x in text.splitlines() if norm(x)]
    hgl_static=ROOT/'hgl'/f"{pg['page']:03d}"/'index.html'
    hgl_route=f"/hgl/{pg['page']:03d}/" if hgl_static.exists() else '/hgl/'
    add(id=f"hgl:{pg['page']}", type='hgl', title=f"Hypergendered Logic — page {pg['page']}", aliases=[], route=hgl_route, source_id=str(pg['page']), source_path='/data/hgl-pages.json', snippet=' '.join(lines[:8]), keywords=keyword_terms(text))

zi=load('zubaida-index.json'); srcdir=ROOT/'sources'/'zubaida'; existing={p.stem for p in srcdir.glob('*.txt')}; source_ids=[x for x in zi['ids'] if x in existing]
assert set(source_ids)==existing and len(source_ids)==179, len(source_ids)
for pos,id_ in enumerate(source_ids,1):
    raw=ds.body((srcdir/f'{id_}.txt').read_text(encoding='utf-8',errors='strict'))
    ds.require_public(raw)
    lines=[norm(x) for x in raw.splitlines() if norm(x)]
    heading=next((x for x in lines if re.match(r'(?i)^(session|transmission|imperial transmission|arthratan|the )',x)), lines[0] if lines else id_)
    if heading.startswith('From:'): heading=next((x for x in lines if x.lower().startswith('session')), f'Zubaida transmission {pos}')
    item=zi.get('recent',{}).get(id_,{})
    heading=item.get('title',heading)
    if id_=='19fde8f7e92ec8da':
        heading='Hand-drawn comic pages: Inzra and Annaris (4 missing attachments)'
        extra_kw=['reading 46','missing attachments','img_1038.heic','img_1039.heic','img_1041.heic','img_1042.heic','heic']
    else:
        extra_kw=[]
    add(id='zubaida:'+id_, type='zubaida', title=heading[:240], aliases=[f'Transmission {pos}',item.get('date','')] if item else ([f'Reading 46', '№ 46'] if id_=='19fde8f7e92ec8da' else []), route=f"/zubaida/{id_}/", source_id=id_, source_path=f"/sources/zubaida/{id_}.txt", snippet=raw, keywords=keyword_terms(heading,raw,limit=40)+extra_kw, canon_status='primary-canonical-evidence')

for s in load('new-canon.json').get('sections',[]):
    body=' '.join(s.get('body',[])); route={'negative-rewrite':'/#negative-rewrite','arthitean-states':'/#arthiteans','metagovernance':'/#scaling'}.get(s['id'],'/#scaling')
    if s['id'].startswith('rhayhara-'):
        route='/canon/rhayhara/'
    add(id='living:'+s['id'], type='living-canon', title=s['title'], aliases=[], route=route, source_id=s['id'], source_path='/data/new-canon.json', snippet=body, keywords=keyword_terms(s['title'],s.get('kicker',''),body), canon_status='governing-canon')

EXTRA_ALIASES = {
    'imperial-time': ['whole-verse dilation', 'time dilation', 'superseded dilation rule', 'empire time law'],
    'branch-clan-rank': ['zero', 'last place', 'no branches', 'unranked clan', 'BCR'],
    'rank-eaters': ["Qai'lyth", 'Qailyth', 'Royal ancestry', 'Mid-Ranked floor', 'inherit'],
    'outer-deities': ['TT1', 'TT2', 'TT3', 'TT4', 'TT5', 'TT6', 'outer-deityhood'],
    'arthiteans': ['baseline anatomy', 'comparison plates', 'Human vs Arthitean', 'anatomy plates'],
}
for s in load('canon-v75.json')['sections']:
    body=' '.join(x['heading']+' '+' '.join(x['paragraphs']) for x in s['sections'])
    aliases=s['aliases']+[s['category']]+EXTRA_ALIASES.get(s['slug'],[])
    add(id='v75:'+s['id'], type='living-canon', title=s['title'], aliases=aliases, route=s['route'], source_id=s['id'], source_path='/data/canon-v75.json', snippet=s['summary'], keywords=keyword_terms(s['title'],' '.join(aliases),body,limit=80), canon_status='governing-canon')

# All chapters and clan dossiers have stable static URLs.
BOOK_EXTRA = {
    27: ['Orven', 'TT1', 'TT2', 'TT3', 'TT4', 'TT5', 'TT6'],
    43: ['Vaelkarion', 'Rank Eater'],
    56: ['baseline anatomy', 'comparison plate', 'comparison plates', 'Human vs Arthitean', 'anatomy plates', 'image4', 'image5'],
    79: ['Vaelkarion', 'Salth', 'Meris', 'Sera', 'Ressa'],
}
for i, chapter in enumerate(load('book-v75.json')['chapters'], 1):
    heads = [''.join(run[0] for run in b[2]) for b in chapter['blocks'] if b[1] in ('Heading2','Heading3')]
    extra_b = BOOK_EXTRA.get(i, [])
    add(id=f'book:{i}',type='book',title=chapter['title'],aliases=extra_b,route=f'/book/{i:02}/',source_id=str(i),source_path='/data/book-v75.json',snippet=' · '.join(heads) or chapter['title'],keywords=keyword_terms(*heads,*extra_b,limit=80)+[x.lower() for x in extra_b],canon_status='Arthitean God v75')
for dataset in ('clans.json','clans-supplemental.json'):
    for c in load(dataset)['clans']:
        add(id='clan:'+c['id'],type='clan',title=c['name'],route='/clans/'+c['id']+'/',aliases=[],source_id=c['id'],source_path='/data/'+dataset,snippet=' '.join(c.get('doctrine') or []) if isinstance(c.get('doctrine'),list) else c.get('doctrine') or c['name'],keywords=keyword_terms(json.dumps(c,ensure_ascii=False)),canon_status='clan dossier')
# Keep each wiki route unique, including the existing dossiers.
by_route={rec['route']:rec for rec in records}
wiki=load('wiki.json')
for item in wiki:
    path=item['url']
    kind='character' if path.startswith('/characters/') else 'clan'
    if path in by_route:
        rec=by_route[path]
        rec['aliases']=list(dict.fromkeys(rec['aliases']+[norm(item['name'])]+[norm(a) for a in item['aliases']]))
        rec['snippet']=snippet(item['lead'])
    else:
        add(id=kind+':'+item['slug'],type=kind,title=item['name'],route=path,
            aliases=item['aliases'],source_id=item['slug'],source_path='/data/wiki.json',
            snippet=item['lead'],keywords=keyword_terms(item['name'],item['kind'],*item['paragraphs']),canon_status=item['kind'])
assert len({r['route'] for r in records if r['type'] in ('character','clan')})==len(wiki)
# Match inventory titles to their published routes, including accented names.
inventory={c['name']:c for d in load('global-concept-inventory.json')['domains'].values() for c in d['concepts']}
for concept_page in sorted((ROOT/'concepts').glob('*/index.html')):
    title=html_title(concept_page.read_text('utf8'),concept_page.parent.name)
    c=inventory[title]
    add(id='entry:'+c['concept_id'],type='concept',title=title,aliases=c['aliases'],route='/concepts/'+concept_page.parent.name+'/',source_id=c['concept_id'],source_path='/data/global-concept-inventory.json',snippet=c['definition'],keywords=keyword_terms(title,c['definition']),canon_status=c['status'])
# Masterpages and conceptual ontology indexation
if (D/'masterpages.json').exists():
    for mp in load('masterpages.json').get('masterpages', []):
        cid = mp['id']
        body = ' '.join(mp.get('source_canon', []) + mp.get('formalization', []) + [mp.get('summary', ''), mp.get('explanation', '')])
        title = mp.get('title') or mp.get('name') or cid
        route = f"/masterpages/{cid}/"
        add(id='concept:'+cid, type='concept', title=title, aliases=mp.get('aliases', []), route=route, source_id=cid, source_path='/data/masterpages.json', snippet=mp.get('summary') or body, keywords=keyword_terms(title, body), canon_status='governing-canon-or-formalization')
else:
    for c in load('causal-ontology.json').get('concepts', []):
        body = ' '.join(c.get('canon', []) + c.get('formal', []) + [c.get('summary', ''), c.get('clarification', '')])
        title = c.get('title') or c.get('name') or c.get('id')
        route = '/#negative-rewrite' if 'rewrite' in c['id'] else '/#scaling'
        add(id='concept:'+c['id'], type='concept', title=title, aliases=c.get('aliases', []), route=route, source_id=c['id'], source_path='/data/causal-ontology.json', snippet=c.get('summary') or body, keywords=keyword_terms(title, body), canon_status='governing-canon-or-formalization')

hg=load('hgl-glossary.json')
for e in hg.get('entries',[]):
    body=' '.join([e.get('term',''),e.get('label',''),e.get('signature',''),e.get('definition','')]+e.get('typed_forms',[]))
    add(id='hgl-glossary:'+e['id'], type='concept', title=f"{e['term']} — {e.get('label','HGL glossary')}", aliases=[e.get('term','')], route='/hgl/', source_id=e['id'], source_path='/data/hgl-glossary.json', snippet=e.get('definition',''), keywords=keyword_terms(body), canon_status='canonical-glossary')

# Published narrative + analytical layers. These are discovered from the filesystem so
# concurrent/new Myths and Crossscales do not require a registry edit. Search remains a
# discovery surface: Myth text does not replace primary evidence, and Crossscaling stays noncanon.
publication_counts={}
for dirname,typ in [('myths','myth'),('crossscaling','crossscaling')]:
    root=ROOT/dirname
    pages=[]
    if (root/'index.html').exists(): pages.append((f'{dirname}-index',root/'index.html',f'/{dirname}/'))
    if root.exists():
        pages.extend((p.parent.name,p,f'/{dirname}/{p.parent.name}/') for p in sorted(root.glob('*/index.html')))
    publication_counts[typ]=len(pages)
    for key,p,route in pages:
        raw=p.read_text(encoding='utf-8',errors='replace')
        title=html_title(raw,key.replace('-',' ').title())
        body=html_text(ds.body(raw))
        if typ=='myth':
            boundary='Canonical Myth narrative; verify feats through linked primary evidence.'
            status='canonical-narrative'
        else:
            boundary='CROSSSCALE-ONLY / NONCANON analytical interpretation; benchmark terms are not Arthratan canon.'
            status='noncanon-analytical'
        add(id=f'{typ}:{key}',type=typ,title=title,aliases=[],route=route,source_id=key,source_path='/'+p.relative_to(ROOT).as_posix(),snippet=boundary+' '+body,keywords=keyword_terms(title,boundary,body,limit=40),canon_status=status)

for id_,title,route,path,snip in [('sources:zubaida','Zubaida source archive','/zubaida/','/data/zubaida-index.json','179 source-bearing Zubaida transmissions, each preserved once with exact source text and provenance.'),('sources:divine','Divine v144 source archive','/divine/','/data/divine.json','317 preserved Divine v144 structured source sections, including all source tables.'),('sources:hgl','Hypergendered Logic source archive','/hgl/','/data/hgl-pages.json','293 preserved HGL source pages with a separate structured TOC and explanatory layers.'),('sources:characters','Character encyclopedia','/characters/','/data/characters.json','Structured Arthratan mythology character encyclopedia with aliases, titles, abilities, relationships and source threads.')]:
    add(id=id_,type='provenance',title=title,aliases=[],route=route,source_id=id_,source_path=path,snippet=snip,keywords=keyword_terms(title,snip),canon_status='provenance-discovery')

priority={'character':100,'clan':96,'book':76,'concept':90,'living-canon':110,'zubaida':70,'myth':65,'divine':60,'hgl':50,'provenance':40,'crossscaling':35}
for r in records:
    fallback=r['canon_status']
    if fallback=='governing-canon-or-formalization':
        fallback='Reference guide'
    if fallback=='canonical-glossary':
        fallback='HGL archive'
    r.update(ds.metadata(r['type'],r['route'],r['id'],fallback))
    r['rank_priority']=priority.get(r['type'],10)
    if r['canon_status']=='Earlier explanation':
        r['rank_priority']=55
records.sort(key=lambda r:(-r['rank_priority'],r['title'].lower(),r['id']))
counts=collections.Counter(r['type'] for r in records)
meta={'version':3,'task':'SEARCH-003','generated_from_commit':SOURCE_COMMIT,'source_rule':'Discovery index only. Arthitean God v75 governs conflicts. Archives retain historical wording. Myth records are canonical narrative realizations; Crossscaling records are explicitly noncanon analytical surfaces. canon_status is mandatory so retrieval clients can preserve that boundary. Follow route/source_path and linked primary evidence for proof.','normalization':'Unicode NFKC; whitespace collapsed; keywords lowercase token-frequency ranking.','records':len(records),'counts':dict(sorted(counts.items())),'coverage':{'characters':counts['character'],'clans':counts['clan'],'zubaida_source_transmissions':len(source_ids),'divine_sections':len(load('divine.json')['sections']),'hgl_pages':len(load('hgl-pages.json')['pages']),'living_canon_sections':len(load('new-canon.json').get('sections',[]))+len(load('canon-v75.json')['sections']),'causal_concepts':len(load('causal-ontology.json').get('concepts',[])),'hgl_glossary_entries':len(hg.get('entries',[])),'myth_routes':publication_counts.get('myth',0),'crossscaling_routes':publication_counts.get('crossscaling',0)},'validation':{'unique_ids':len({r['id'] for r in records})==len(records),'routes_present':all(r['route'] for r in records),'source_paths_present':all(r['source_path'] for r in records),'source_files_modified':False,'canon_status_present':all(r.get('canon_status') for r in records),'myths_canonical_narrative':all(r.get('canon_status')=='canonical-narrative' for r in records if r['type']=='myth'),'crossscaling_noncanon_boundary':all(r.get('canon_status')=='noncanon-analytical' for r in records if r['type']=='crossscaling')}}
shard_specs=[('characters',{'character'}),('zubaida',{'zubaida'}),('divine',{'divine'}),('hgl',{'hgl'}),('concepts-living',{'concept','living-canon','provenance','clan','book'}),('publications',{'myth','crossscaling'})]
shards=[]
for name,types in shard_specs:
    rs=[r for r in records if r['type'] in types]; path=f'data/search-index-{name}.json'
    encoded=json.dumps({'version':3,'types':sorted(types),'records':rs},ensure_ascii=False,separators=(',',':'))
    ds.require_public(encoded)
    if name=='zubaida':
        assert {r['source_id'] for r in rs}==existing
        for row in rs:
            source=(ROOT/row['source_path'].lstrip('/')).read_text('utf8')
            assert row['snippet']==snippet(ds.body(source)), 'Search preview differs from the public reading'
    (ROOT/path).write_text(encoded,encoding='utf-8',newline='')
    shards.append({'name':name,'path':'/'+path,'types':sorted(types),'records':len(rs)})
meta['shards']=shards
meta['source_rule']=ds.RULE
manifest={'meta':meta,'shards':shards,'record_schema':['id','type','title','aliases','route','source_id','source_path','canon_status','snippet','keywords','rank_priority']}
(D/'search-index.json').write_text(json.dumps(manifest,ensure_ascii=False,separators=(',',':')),encoding='utf-8',newline='')
(D/'search-index-meta.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf-8',newline='')
print(json.dumps(meta,indent=2))
