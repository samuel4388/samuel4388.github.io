"""Public blog renderer. Every index is derived from the supplied pages alone."""
import json
import re
from html import escape as e, unescape
from urllib.parse import quote, unquote
import unicodedata

ALIASES = dict(mathematics='수학', probability='확률론', calculus='미적분학', language='언어',
               linguistics='언어학', life='일상', personal='개인')
SOCIAL='<a href="https://github.com/samuel4388">GitHub</a>　<a href="https://x.com/sam458755">X</a>'
FB='<a href="https://www.facebook.com/profile.php?id=100007849175784">Facebook</a>'

def topics(p):
    return list(dict.fromkeys(ALIASES.get(t,t) for t in [p['field'],*p['categories']] if t))

def target(url):
    path = unicodedata.normalize('NFC',unquote(unescape(url)))
    match = re.fullmatch(r'\.\./([\w-]+)/index\.html',path)
    return 'posts/'+match[1]+'/index.html' if match else None

def connections(pages, posts):
    graph={}
    for path in posts:
        edges=[]
        for val in re.findall(r'<a\b[^>]*?\bhref="([^"]+)"',pages[path]['body']):
            dst=target(val)
            if dst and dst not in posts:
                raise ValueError('미공개 또는 누락된 글로 연결됩니다.')
            if dst in posts and dst!=path and dst not in edges:
                edges.append(dst)
        graph[path]=edges
    return graph

def date(p):
    d=p['date']
    return f'<time datetime="{d}">{d.replace("-",".")}</time>'

def tags(p,base):
    return '<div class="tags">'+''.join(f'<a href="{base}list.html#tag={quote(t)}">{e(t)}</a>' for t in topics(p))+'</div>'

def home(posts, pages):
    year=pages[posts[0]]['date'][:4] if posts else '—'
    first, _, rest = pages['index.html']['title'].partition(' ')
    art=f'''<section class="hero"><div class="herotext"><span class="kicker">MATHEMATICS &amp; LANGUAGE　/　{year}</span>
<h1>{e(first)}<br> {e(rest)}</h1>
<p class="blurb">수학과 언어를 공부하며 쓴 글</p>
<a class="go" href="list.html">글 찾아보기<span class="arrow">↗</span></a></div>
<figure class="cover"><img src="assets/ellipses.svg" alt="겹쳐 회전하는 잉크 블루 타원과 크기가 다른 붉은 원 두 개">
<figcaption><small>FIG. 01</small><small>타원의 회전과 평행이동</small></figcaption></figure></section>'''
    return art+f'''<div class="section flex between"><h2>최근 글<small>{len(posts):02}</small></h2>
<a class="link" href="list.html">전체 글<span class="arrow">↗</span></a></div>'''+rows(posts, pages, False)

def rows(posts, pages, full):
    parts=[]
    for i,key in enumerate(posts if full else posts[:5]):
        p=pages[key]
        link=f'<a class="name" data-key="{e(key)}" href="{e(key)}">{e(p["title"])}</a>'
        title = link + tags(p, '')
        if full:title='<div class="twoline">'+title+'</div>'
        parts.append(f'<div class="row"><small class="num">{len(posts)-i:02}</small>{title}{date(p)}</div>')
    return ''.join(parts) or '<p class="empty">아직 글이 없습니다.</p>'

def listing(posts, pages):
    items={}
    counts={}
    for k in posts:
        p=pages[k]
        labels=topics(p)
        items[k]=[labels,' '.join([p['title'],p['text'],*labels,*p['categories']])]
        for t in labels:counts[t]=counts.get(t,0)+1
    buttons=''.join(f'<button data-tag="{e(t)}" aria-pressed="false">{e(t)}<sup>{counts[t]}</sup></button>'
                    for t in sorted(counts,key=lambda t:(-counts[t],t)))
    payload=json.dumps([items,{k:v for k,v in ALIASES.items() if v in counts}],ensure_ascii=False).replace('<',r'\u003c')
    return f'''<div class="pagehead"><div><span class="kicker">INDEX　/　{len(posts):02}</span><h1>글 목록</h1></div>
<label class="search"><svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="10" cy="10" r="7"/><path d="m15 15 7 7"/></svg><input id="search" type="search" aria-label="제목, 본문, 태그 검색" placeholder="제목, 본문, 태그 검색" autocomplete="off"></label></div>
<div class="topiclist" aria-label="태그를 여러 개 선택하면 모두 포함한 글을 찾습니다"><button data-tag="" aria-pressed="true">전체<sup>{len(posts)}</sup></button>{buttons}</div>
<div class="count flex between"><span role="status" id="count">전체 글　/　{len(posts)}편</span><button id="clear">초기화 ↺</button></div>
<div class="indexgrid" id="results">{rows(posts, pages, True)}</div><p class="empty" id="none" hidden>조건에 맞는 글이 없습니다.</p>
<script type="application/json" id="library-data">{payload}</script>'''

def article(url,pages,posts,base,graph):
    p=pages[url]
    anchors=''.join(f'<a href="#{e(key)}">{title}</a>' for key,title in p['heads'])
    toc=(f'<aside><span class="kicker">이 글의 목차</span>{anchors}</aside><details class="menu"><summary>목차</summary>{anchors}</details>' if anchors else '')
    forward=graph[url]
    back=[k for k in posts if url in graph[k]]
    def score(k):
        return len(set(topics(p)) & set(topics(pages[k])))
    nearby=sorted((k for k in posts if k!=url and k not in forward+back and score(k)),key=score,reverse=True)[:3]
    def group(title,keys):
        if not keys:return ''
        links=''.join(f'<a href="{base}{e(k)}">↗　{e(pages[k]["title"])}</a>' for k in keys)
        return f'<section class="related"><h3>{title}</h3>{links}</section>'
    return f'''<article><div class="articlehead"><div class="meta"><a class="kicker" href="{base}list.html">← 글 목록</a>{date(p)}</div>
<h1>{e(p['title'])}</h1>{tags(p,base)}</div>
<div class="textgrid {'short' if not toc else ''}">{toc}<div class="prose">{p['body']}<div class="end" aria-hidden="true">⁂</div>
{group("연결된 글",forward)}{group("이 글로 연결되는 글",back)}{group("태그가 겹치는 글",nearby)}</div></div></article>'''

def layout(url, pages, posts, icons):
    graph = connections(pages, posts)
    base='../../' if url.startswith('posts/') else ''
    def nav(path,label):
        selected=' aria-current="page"' if path==url else ''
        return f'<a href="{base}{path}"{selected}>{label}</a>'
    title='글 목록' if url=='list.html' else pages[url]['title']
    if url=='index.html': content=home(posts, pages)
    elif url=='list.html': content=listing(posts, pages)
    elif url=='about.html':
        content=f'''<article class="about"><img src="profile.jpg" alt="프로필 사진"><h1>{e(title)}</h1>
<div class="prose">{pages[url]['body']}</div><p>{FB}　{SOCIAL}</p></article>'''
    else: content=article(url,pages,posts,base,graph)
    site = pages['index.html']['title']
    tab = site if url == 'index.html' else f'{title} · {site}'
    mark = base + 'assets/mark.svg'
    favicon = base + 'assets/favicon.svg'
    return f'''<!doctype html><html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(tab)}</title>
<meta name="application-name" content="{e(site)}">
<meta property="og:site_name" content="{e(site)}">
<meta property="og:title" content="{e(tab)}">
<link rel="icon" type="image/svg+xml" sizes="any" href="{favicon}">
<link rel="stylesheet" href="{base}styles.css"><link rel="stylesheet" href="{base}assets/shelf.css">
<script defer src="{base}assets/library.js"></script></head><body class="a"><div class="wrap">
<header id="top"><a class="logo" href="{base}index.html"><picture>
<source media="(prefers-reduced-motion: no-preference)" srcset="{mark}">
<img src="{favicon}" alt="" width="34" height="34"></picture>{e(site)}</a>
<nav aria-label="사이트 메뉴">{nav("index.html","홈")}{nav("list.html","글 목록")}{nav("about.html","소개")}
<a aria-label="글 검색" href="{base}list.html#search">{icons["glass"]}</a></nav></header>
<main>{content}</main><footer class="foot"><span>{SOCIAL}</span><a href="#top">맨 위로 ↑</a></footer></div></body></html>'''
