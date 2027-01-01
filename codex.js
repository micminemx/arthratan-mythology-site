/* Keep legacy fragment readers working at the original root URL. Their styles,
   data and scripts (including the transmission reader) stay in the old shell. */
(() => {
  const one = s => document.querySelector(s);
  const all = s => [...document.querySelectorAll(s)];
  const classic = one('#classic');
  const hasReader = () => classic && location.hash.length > 1 && !['#content','#top','#home'].includes(location.hash);
  const query = new URLSearchParams(location.search);
  // Older bookmarks should open the same reviewed profiles as full search.
  function openProfile() {
    if (!classic) return false;
    const match=location.hash.match(/^#character:([a-z0-9-]+)$/);
    if (!match && location.hash!=='#characters') return false;
    location.replace('/characters/'+(match?match[1]+'/':''));
    return true;
  }
  if (openProfile()) return;
  if (classic) addEventListener('hashchange',openProfile);
  if (classic && (location.hash === '#search' || (!location.hash && query.has('s')))) {
    location.replace('/search/?q=' + encodeURIComponent(query.get('q') || query.get('s') || ''));
    return;
  }
  if (hasReader()) {
    document.body.replaceChildren(classic.content.cloneNode(true));
    document.body.removeAttribute('class');
    one('a.skip')?.addEventListener('click', event => {
      event.preventDefault();
      one('#main')?.focus();
    });
    one('#edition').remove();
    for (const href of classic.dataset.css.split(' ')) {
      const css = document.createElement('link');
      css.rel = 'stylesheet';
      css.href = '/' + href;
      document.head.append(css);
    }
    for (const src of classic.dataset.scripts.split(' ')) {
      const tag = document.createElement('script');
      tag.async = false;
      tag.src = '/' + src;
      document.body.append(tag);
    }
    addEventListener('hashchange', () => { if (!hasReader()) location.replace('/'); });
    return;
  }
  if (classic) addEventListener('hashchange', () => { if (hasReader()) location.reload(); });
  document.documentElement.classList.add('js');
  const menu = one('.menu75'), nav = one('#main-nav');
  function openMenu(value) {
    nav.classList.toggle('open',value);
    menu.setAttribute('aria-expanded',String(value));
  }
  menu.addEventListener('click', () => openMenu(!nav.classList.contains('open')));
  document.addEventListener('click',e => { if (!e.target.closest('.mast')) openMenu(false); });

  // Exact titles outrank aliases, then title prefixes and multi-word matches.
  // Folding apostrophes lets Qai’lyth, Qai'lyth and Qailyth reach the same entry.
  const fold = s => s.normalize('NFKD').toLowerCase().replace(/[\u0300-\u036f'’‘]/g,'').replace(/[^\p{L}\p{N}]+/gu,' ').trim();
  function rank(title, aliases, body, q, words) {
    if (!q) return 1;
    if (title === q) return 200;
    if (aliases.includes(q)) return 170;
    if (title.startsWith(q)) return 140;
    if (title.includes(q)) return 122;
    const fields = title+' '+aliases+' '+body;
    if (!words.every(w => fields.includes(w))) return 0;
    return 10 + (fields.includes(q) ? 20 : 0) + words.reduce((sum,w) => sum+(title.includes(w)?22:0),0);
  }
  const quick = one('.lookup input'), box = one('.suggestions');
  let dictionary;
  function lookup() {
    if (!dictionary) dictionary = fetch('/data/quick-search.json').then(r => r.json())
      .then(rows => rows.map(([title,url,cat,alias]) => ({title,url,cat,t:fold(title),a:alias.map(fold)})))
      .catch(() => []);
    return dictionary;
  }
  function option(title,href,category) {
    const a = document.createElement('a');
    a.href = href;
    if (category) {
      const small = document.createElement('small');
      small.textContent = category;
      a.append(small);
    }
    a.append(document.createTextNode(title));
    box.append(a);
  }
  async function suggest() {
    const q = fold(quick.value);
    if (!q) { box.hidden=true; return; }
    const rows = await lookup();
    if (fold(quick.value)!==q || document.activeElement!==quick) return;
    const words=q.split(' ');
    box.replaceChildren();
    rows.map(r => [rank(r.t,r.a,fold(r.cat),q,words),r]).filter(([n])=>n)
      .sort((a,b) => b[0]-a[0]).slice(0,5).forEach(([,r])=>option(r.title,r.url,r.cat));
    option('Search all collections →','/search/?q='+encodeURIComponent(quick.value));
    box.hidden=false;
  }
  quick.addEventListener('focus',()=>{lookup(); suggest();});
  quick.addEventListener('input',suggest);
  quick.form.addEventListener('focusout',e=>{if (!quick.form.contains(e.relatedTarget)) box.hidden=true;});
  quick.form.addEventListener('keydown',e=>{
    if (!['ArrowDown','ArrowUp'].includes(e.key) || box.hidden) return;
    const choices=[quick,...box.children];
    e.preventDefault();
    choices[(choices.indexOf(document.activeElement)+(e.key==='ArrowDown'?1:-1)+choices.length)%choices.length].focus();
  });
  document.addEventListener('keydown',e=>{
    if (e.key==='Escape') {
      if (!box.hidden) {quick.focus();box.hidden=true;}
      if (nav.classList.contains('open')) {openMenu(false);menu.focus();}
    }
    if (e.key==='/' && !e.ctrlKey && !e.metaKey && !e.altKey && !e.target.closest('input,textarea,select,[contenteditable]')) {
      e.preventDefault();
      (one('#q')||quick).focus();
    }
  });
  const toc=one('.side details');
  if (toc) {
    const compact=matchMedia('(max-width:730px)');
    toc.open=!compact.matches || !!one('#wing-ladder');
    const headings=all('.side nav a').map(a=>[a,document.getElementById(a.hash.slice(1))]).filter(pair=>pair[1]);
    let current;
    function follow() {
      const active=headings.filter(([,h])=>h.getBoundingClientRect().top<100).at(-1)?.[0];
      if (active===current) return;
      current?.removeAttribute('aria-current');
      current=active;
      current?.setAttribute('aria-current','location');
      if (current && !compact.matches) {
        const side=one('.side');
        if (current.offsetTop<side.scrollTop || current.offsetTop+current.offsetHeight>side.scrollTop+side.clientHeight)
          side.scrollTop=current.offsetTop-120;
      }
    }
    addEventListener('scroll',follow,{passive:true});
    toc.addEventListener('click',e=>{if (compact.matches && e.target.closest('a')) toc.open=false;});
    follow();
    let size=19;
    try { size=Number(localStorage.getItem('codex-font'))||19; } catch {}
    const adjust=delta=>{
      size=Math.min(29,Math.max(16,size+delta));
      document.documentElement.style.setProperty('--reading',size+'px');
    };
    adjust(0);
    for(const btn of all('[data-font]')) btn.onclick=()=>{
      adjust(Number(btn.dataset.font));
      try {localStorage.setItem('codex-font',String(size));} catch {}
    };
    const copy=one('[data-copy]');
    copy.onclick=async()=>{
      try {await navigator.clipboard.writeText(location.href);copy.textContent='Link copied';}
      catch {copy.textContent='Use address bar';}
      setTimeout(()=>copy.textContent='Copy link',1800);
    };
  }
  // Preserve table semantics but display wide rows as labelled groups on
  // phones. Restore the question as well as the column for deep links.
  const tables=all('.scrolltable');
  for (const region of tables) {
    const rows=Array.from(region.querySelector('table').rows);
    rows.slice(1).forEach(row=>Array.from(row.cells).forEach((cell,i)=>{
      cell.dataset.column=rows[0].cells[i]?.textContent.trim()||'';
    }));
    const hint=document.createElement('div');
    hint.className='swipe';hint.textContent='Scroll sideways to see every column.';
    region.before(hint);
    function sizeTable(){
      hint.hidden=region.scrollWidth<=region.clientWidth+1;
    }
    sizeTable();
    if (window.ResizeObserver) new ResizeObserver(sizeTable).observe(region);
  }
  if (location.pathname.startsWith('/book/')) {
    let cues;
    async function context() {
      all('.passage-info').forEach(n=>n.remove());
      const id=location.hash.slice(1);
      if (!/^p\d+$/.test(id)) return;
      const p=document.getElementById(id);
      if (!p || !p.closest('article')) return;
      cues ||= fetch('/data/passage-scope.json').then(r=>r.json()).catch(()=>({}));
      const label=(await cues)[id.slice(1)];
      if (location.hash.slice(1)!==id) return;
      const cell=p.closest('th,td'),parts=[];
      if (label) parts.push(label);
      if (cell?.cellIndex>0 && cell.dataset.column) {
        const row=cell.parentElement;
        parts.push(row.cells[0].textContent.trim(),cell.dataset.column);
      }
      if (!parts.length) return;
      const n=document.createElement('aside');
      n.className='passage-info scope-note';n.textContent=parts.join(' · ');
      p.before(n);
      requestAnimationFrame(()=>n.scrollIntoView({block:'start',inline:'nearest'}));
    }
    addEventListener('hashchange',context);
    if(document.readyState==='complete') context();else addEventListener('load',context,{once:true});
  }
  const list=one('#filter-list');
  if (list) {
    const pick=one('#filter-kind'), count=one('#filter-total');
    const cards=all('.index-card').map((node,i)=>({
      node,i,t:fold(node.querySelector('strong').textContent),a:node.dataset.also.split('|').map(fold),
      hay:fold([...node.children].map(x=>x.textContent).join(' ')+' '+node.dataset.also)
    }));
    list.value=query.get('q')||'';
    if([...pick.options].some(o=>o.value===query.get('group')))pick.value=query.get('group');
    const apply=()=>{
      const q=fold(list.value), terms=q.split(' ');
      let visible=0;
      for (const card of cards) {
        card.score=rank(card.t,card.a,card.hay,q,terms);
        card.node.hidden=!!(pick.value && card.node.dataset.group!==pick.value)||!card.score;
        if (!card.node.hidden) visible++;
      }
      const grid=one('.index-grid');
      if(grid)grid.replaceChildren(...cards.slice().sort((a,b)=>b.score-a.score||a.i-b.i).map(c=>c.node));
      const url=new URL(location.href);
      for(const [key,val] of [['q',list.value.trim()],['group',pick.value]])val?url.searchParams.set(key,val):url.searchParams.delete(key);
      if(url.href!==location.href)history.replaceState(null,'',url);
      count.textContent=visible+' of '+cards.length;
      one('#empty-wiki').hidden=visible!==0;
    };
    list.addEventListener('input',apply);
    pick.addEventListener('change',apply);
    window.addEventListener('pageshow',apply);
    apply();
  }
  const search=one('#q');
  if (!search) return;
  const filter=one('#kind'), statusFilter=one('#status-filter'), count=one('#result-count'), next=one('.more'), out=one('#records');
  const records=all('.record').map(node=>({
    node,t:fold(node.querySelector('h2').textContent),a:JSON.parse(node.dataset.aliases).map(fold),
    b:fold(node.dataset.words+' '+node.querySelector('.snippet').textContent),cat:node.dataset.type,
    status:node.dataset.status||''
  }));
  function matchStatus(status,chosen) {
    if (!chosen) return true;
    if (chosen==='canon') return /^(v75|CANON|canonical-narrative|SYSTEMIC_RULE|Profile with book sources)/i.test(status);
    if (chosen==='transmission') return /^(Transmission|Zubaida)/i.test(status);
    if (chosen==='legacy') return /(archive|Legacy|Historical|Earlier|Reference guide)/i.test(status);
    if (chosen==='noncanon') return /(non-?canon|NON_CANON|noncanon)/i.test(status);
    return true;
  }
  let passages, revision=0, shown, matches=[], timer;
  function loadBook() {
    if (!passages) passages=Promise.all(['/data/book-v75.json','/data/passage-scope.json'].map(u=>fetch(u).then(r=>r.json()))).then(([{chapters},scope])=>{
      const rows=[];
      chapters.forEach((c,i)=>{
        function unpack(block) {
          if(block[0]==='image') return;
          if(block[0]==='table') {block[1].flat(2).forEach(unpack);return;}
          const [n,,runs]=block, text=runs.map(x=>x[0]).join('');
          rows.push({t:'',a:[],b:fold(text),cat:'passages',text,title:(scope[n]?scope[n]+' · ':'')+c.title+' · ¶'+n,url:'/book/'+String(i+1).padStart(2,'0')+'/#p'+n});
        }
        c.blocks.forEach(unpack);
      });
      return rows;
    });
    return passages;
  }
  function makePassage(r) {
    const n=document.createElement('article');
    n.className='record';
    const h=document.createElement('h2'), a=document.createElement('a'), p=document.createElement('p');
    a.href=r.url;a.textContent=r.title;h.append(a);p.className='snippet';p.textContent=r.text;
    n.append(h,p);
    return n;
  }
  // Use text nodes throughout. Queries and source text are never treated as markup.
  function highlightText(node,q) {
    const field=node.querySelector('.snippet'), text=field.textContent;
    field.textContent=text;
    const i=text.toLowerCase().indexOf(q.toLowerCase());
    if (q && i>=0) {
      const mark=document.createElement('mark');
      mark.textContent=text.slice(i,i+q.length);
      field.replaceChildren(text.slice(0,i),mark,text.slice(i+q.length));
    }
  }
  function more() {
    const batch=matches.slice(shown,shown+24);
    const first=shown>0;
    for (const r of batch) {
      const node=r.node||makePassage(r);
      highlightText(node,search.value.trim());
      out.append(node);
    }
    if(first) out.children[shown]?.querySelector('a')?.focus();
    shown+=batch.length;
    next.hidden=shown>=matches.length;
  }
  async function run() {
    const id=++revision, value=search.value.trim(), q=fold(value), words=q.split(' '), cat=filter.value, st=statusFilter?statusFilter.value:'';
    const url=new URL(location.href);
    for (const [k,v] of [['q',value],['type',cat],['status',st]]) v?url.searchParams.set(k,v):url.searchParams.delete(k);
    history.replaceState(null,'',url);
    let input=records.filter(r=>(!cat || cat===r.cat) && matchStatus(r.status,st));
    if (cat==='passages') {
      if (st && st!=='canon') {
        input=[];
      } else {
        count.textContent='Opening the book…';
        try {input=await loadBook();}
        catch {count.textContent='The book could not load. Open the book from the Library or try again.';passages=null;return;}
      }
    }
    if (id!==revision) return;
    matches=input.map(r=>[rank(r.t,r.a,r.b,q,words),r]).filter(([n])=>n)
      .sort((a,b)=>b[0]-a[0]).map(([,r])=>r);
    count.textContent=matches.length?matches.length.toLocaleString()+' '+(matches.length===1?'result':'results'):'No matches. Try a shorter name or choose another collection.';
    out.replaceChildren();shown=0;more();
    const deep=one('#deep');
    deep.hidden=cat==='passages'||!q;
    deep.href='/search/?type=passages&q='+encodeURIComponent(value);
  }
  next.onclick=more;
  search.value=query.get('q')||query.get('s')||'';
  filter.value=query.get('type')||'';
  if(filter.selectedIndex<0) filter.selectedIndex=0;
  if(statusFilter){
    statusFilter.value=query.get('status')||'';
    if(statusFilter.selectedIndex<0) statusFilter.selectedIndex=0;
    statusFilter.onchange=run;
  }
  search.oninput=()=>{clearTimeout(timer);timer=setTimeout(run,100);};
  search.form.onsubmit=e=>{e.preventDefault();clearTimeout(timer);run();};
  filter.onchange=run;
  run();
})();
