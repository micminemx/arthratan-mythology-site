/* Keep legacy fragment readers working at the original root URL. Their styles,
   data and scripts (including the transmission reader) stay in the old shell. */
(() => {
  const one = s => document.querySelector(s);
  const all = s => [...document.querySelectorAll(s)];
  const classic = one('#classic');
  const hasReader = () => classic && location.hash.length > 1 && !['#content','#top','#home'].includes(location.hash);
  const query = new URLSearchParams(location.search);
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
  const list=one('#filter-list');
  if (list) {
    const pick=one('#filter-kind'), count=one('#filter-total');
    const clean=v=>v.normalize('NFKD').toLowerCase().replace(/['‘’\u0300-\u036f]/g,'').replace(/[^a-z0-9]+/g,' ').trim();
    const cards=all('.index-card').map(node=>({
      node, hay:clean([...node.children].map(x=>x.textContent).join(' ')+' '+node.dataset.also)
    }));
    const apply=()=>{
      const terms=clean(list.value).split(' ');
      let visible=0;
      for (const {node,hay} of cards) {
        node.hidden=!!(pick.value && node.dataset.group!==pick.value) || !terms.every(t=>hay.includes(t));
        if (!node.hidden) visible++;
      }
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
  const filter=one('#kind'), count=one('#result-count'), next=one('.more'), out=one('#records');
  const records=all('.record').map(node=>({
    node,t:fold(node.querySelector('h2').textContent),a:JSON.parse(node.dataset.aliases).map(fold),
    b:fold(node.dataset.words+' '+node.querySelector('.snippet').textContent),cat:node.dataset.type
  }));
  let passages, revision=0, shown, matches=[], timer;
  function loadBook() {
    if (!passages) passages=fetch('/data/book-v75.json').then(r=>r.json()).then(({chapters})=>{
      const rows=[];
      chapters.forEach((c,i)=>{
        function unpack(block) {
          if(block[0]==='image') return;
          if(block[0]==='table') {block[1].flat(2).forEach(unpack);return;}
          const [n,,runs]=block, text=runs.map(x=>x[0]).join('');
          rows.push({t:'',a:[],b:fold(text),cat:'passages',text,title:c.title+' · ¶'+n,url:'/book/'+String(i+1).padStart(2,'0')+'/#p'+n});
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
    const id=++revision, value=search.value.trim(), q=fold(value), words=q.split(' '), cat=filter.value;
    const url=new URL(location.href);
    for (const [k,v] of [['q',value],['type',cat]]) v?url.searchParams.set(k,v):url.searchParams.delete(k);
    history.replaceState(null,'',url);
    let input=records.filter(r=>!cat || cat===r.cat);
    if (cat==='passages') {
      count.textContent='Opening the book…';
      try {input=await loadBook();}
      catch {count.textContent='The book could not load. Open the book from the Library or try again.';passages=null;return;}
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
  search.oninput=()=>{clearTimeout(timer);timer=setTimeout(run,100);};
  search.form.onsubmit=e=>{e.preventDefault();clearTimeout(timer);run();};
  filter.onchange=run;
  run();
})();
