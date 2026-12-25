(() => {
  const q = document.querySelector('#search');
  const previous = new URLSearchParams(location.hash.slice(1));
  if (!q) {
    document.querySelectorAll('.menu a').forEach(link => {
      link.onclick = () => { link.closest('details').open = false; };
    });
    if (document.querySelector('.hero') && (location.hash === '#search' ||
        ['category','q','topic','tag'].some(x=>previous.has(x)))) location.replace('list.html'+location.hash);
    return;
  }
  const [data, aliases] = JSON.parse(document.querySelector('#library-data').textContent);
  const buttons = Array.from(document.querySelectorAll('[data-tag]'));
  const norm = s=>s.normalize('NFC').trim().toLowerCase().replace(/\s+/g,' ');
  const rows = Array.from(document.querySelectorAll('[data-key]')).map(a=>{
    const [tags,text] = data[a.dataset.key];
    return [a.closest('.row'),tags,norm(text)];
  });
  let selected = [];
  function update(save) {
    const terms = norm(q.value).split(' ').filter(Boolean);
    let n = 0;
    for(const [row,tags,text] of rows) {
      row.hidden = !selected.every(t=>tags.includes(t)) || !terms.every(s=>text.includes(s));
      if(!row.hidden)n++;
    }
    for(const btn of buttons) {
      const active = btn.dataset.tag ? selected.includes(btn.dataset.tag) : !selected.length;
      btn.setAttribute('aria-pressed',active);
      btn.classList.toggle('on',active);
    }
    document.querySelector('#count').textContent = (selected.join(' + ') || '전체 글')+'　/　'+n+'편';
    document.querySelector('#none').hidden = n!==0;
    if(save) {
      const h=new URLSearchParams();
      selected.forEach(t=>h.append('tag',t));
      if(q.value)h.set('q',q.value);
      try {history.replaceState(null,'',location.href.split('#')[0]+'#'+h)} catch {}
    }
  }
  function read() {
    if (location.hash === '#top') return;
    const params=new URLSearchParams(location.hash.slice(1));
    selected=[...new Set(['tag','category','topic'].flatMap(k=>params.getAll(k))
      .map(t=>aliases[t]||t).filter(t=>t && buttons.some(b=>b.dataset.tag===t)))];
    q.value=params.get('q')||'';
    update(false);
    if(location.hash==='#search')q.focus();
  }
  for(const b of buttons)b.onclick=()=>{
    const t=b.dataset.tag;
    selected=!t?[]:selected.includes(t)?selected.filter(x=>x!==t):[...selected,t];
    update(true);
  };
  document.querySelector('#clear').onclick=()=>{selected=[];q.value='';update(true);q.focus()};
  q.oninput=()=>update(true);
  addEventListener('hashchange',read);
  addEventListener('pageshow',read);
  addEventListener('keydown',e=>{
    if(e.key==='/' && document.activeElement!==q && !e.ctrlKey && !e.metaKey){e.preventDefault();q.focus()}
  });
  read();
})();
