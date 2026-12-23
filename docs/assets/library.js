(() => {
  const $ = selector => document.querySelector(selector);
  const all = selector => Array.from(document.querySelectorAll(selector));
  const search = $('#search');
  if (!search) {
    all('.menu a').forEach(a => a.onclick = () => { $('.menu').open = false; });
    const links = all('.toc a');
    if (links.length) {
      function highlight() {
        const here = links.filter(a => document.getElementById(
          decodeURIComponent(a.hash.slice(1))).getBoundingClientRect().top < innerHeight * .32
        ).pop() || links[0];
        links.forEach(a => a.classList.toggle('on', a === here));
      }
      addEventListener('scroll', highlight, {passive: true});
      highlight();
    }
    return;
  }
  const entries = JSON.parse($('#library-data').textContent);
  const topics = all('[data-topic]');
  const category = $('#category');
  const normalize = value => value.normalize('NFC').toLowerCase().replace(/\s+/g, ' ').trim();
  let topic = '';
  function filter(write = true) {
    const terms = normalize(search.value).split(' ').filter(Boolean);
    const active = !!(terms.length || topic || category.value);
    topics.forEach(button => {
      const on = button.dataset.topic === topic;
      button.setAttribute('aria-pressed', String(on));
      button.classList.toggle('on', on);
    });
    let total = 0;
    all('.row').forEach(row => {
      const [field, cats, body] = entries[row.dataset.key];
      row.hidden = !!(topic && topic !== field) || !!(category.value && !cats.includes(category.value))
        || !terms.every(t => normalize(body).includes(t));
      if (!row.hidden) total++;
    });
    $('.group').hidden = !total;
    $('.head span').textContent = total;
    $('.head h2').textContent = active ? '글 목록' : '최근 글';
    $('.results').classList.toggle('filtered', active);
    $('.feature').hidden = active;
    $('.filterstate').hidden = !active;
    $('.filterstate span').textContent = '검색 결과 ' + total + '편';
    let more = false;
    all('.page-match').forEach(a => {
      a.hidden = !terms.length || !!topic || !!category.value ||
        !terms.every(t => normalize(a.dataset.content).includes(t));
      if (!a.hidden) more = true;
    });
    $('.empty').hidden = !!total || more;
    if (write) {
      const params = new URLSearchParams();
      if (topic) params.set('topic', topic);
      if (category.value) params.set('category', category.value);
      if (terms.length) params.set('q', search.value);
      history.replaceState(null, '', active ? '#' + params : location.pathname + location.search);
    }
  }
  function read() {
    if (location.hash === '#top') return;
    const params = new URLSearchParams(location.hash.slice(1));
    topic = topics.some(x => x.dataset.topic === params.get('topic')) ? params.get('topic') : '';
    category.value = params.get('category') || '';
    if (category.selectedIndex < 0) category.selectedIndex = 0;
    search.value = params.get('q') || '';
    filter(false);
    if (location.hash === '#search') search.focus();
  }
  topics.forEach(button => button.onclick = () => {
    topic = button.dataset.topic;
    category.value = '';
    filter();
  });
  category.onchange = () => { topic = ''; filter(); };
  search.oninput = () => filter();
  $('.clear').onclick = () => { topic = category.value = search.value = ''; filter(); search.focus(); };
  $('.glass').onclick = e => { e.preventDefault(); search.focus(); search.select(); };
  addEventListener('hashchange', read);
  addEventListener('pageshow', read);
  document.addEventListener('keydown', e => {
    if (e.key === '/' && document.activeElement !== search && !e.metaKey && !e.ctrlKey && !e.altKey) {
      e.preventDefault(); search.focus(); search.select();
    }
  });
  read();
})();
