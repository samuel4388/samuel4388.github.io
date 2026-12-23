"""Korean library layout. All links are relative, including links to article images."""
import json
from html import escape as esc
from posixpath import dirname, relpath

FIELDS = {'수학': ('m', '#355e91'), '언어': ('l', '#965032'), '생각': ('n', '#755584')}
SOCIAL = '<a href="https://github.com/samuel4388">GitHub</a><a href="https://x.com/sam458755">X</a>'
FACEBOOK = 'https://www.facebook.com/profile.php?id=100007849175784'


def tag(post, icons):
    code, color = FIELDS[post['field']]
    return f'<span class="rowtag" style="--topic:{color}">{icons[code]}{post["field"]}</span>'


def date(post):
    value = post['date']
    return f'<time datetime="{value}">{value.replace("-", ". ")}</time>'


def home(pages, posts, icons):
    entries = {}
    rows = []
    for url in posts:
        p = pages[url]
        entries[url] = [p['field'], p['categories'], ' '.join([p['title'], p['field'], p['text'], *p['categories']])]
        rows.append(f'''<a href="{esc(url)}" class="row" data-key="{esc(url)}">
{tag(p, icons)}<div><h3>{esc(p["title"])}</h3><p>{esc(p["excerpt"])}</p></div>{date(p)}</a>''')
    data = json.dumps(entries, ensure_ascii=False).replace('<', r'\u003c')
    filters = ['<button data-topic="" aria-pressed="true" class="on">전체</button>']
    for name in FIELDS:
        count = sum(pages[k]['field'] == name for k in posts)
        filters.append(f'<button data-topic="{name}" aria-pressed="false">{name}<small>{count}</small></button>')
    categories = sorted({c for k in posts for c in pages[k]['categories']})
    menu = ''.join(f'<option value="{esc(c)}">{esc(c)}</option>' for c in categories)
    first = posts[-1]
    feature = pages[first]
    matches = ''.join(
        f'<a class="page-match" hidden href="{url}" data-content="{esc(pages[url]["title"]+" "+pages[url]["text"])}">'
        f'{esc(pages[url]["title"])}</a>' for url in ('index.html', 'about.html'))
    return f'''<div class="intro">
<div class="copy"><h1>개념 서재 <i>&amp;</i> 생각 노트</h1>{pages["index.html"]["body"]}</div>
<img class="land" src="assets/landscape.svg" alt=""></div>
<div class="tools flex">
<div class="topics">{"".join(filters)}</div>
<select id="category" aria-label="세부 분류"><option value="">전체 분류</option>{menu}</select>
<label class="find">{icons["glass"]}<input type="search" id="search" aria-label="서재 검색"
placeholder="제목과 본문 검색" autocomplete="off"><kbd>/</kbd></label></div>
<div class="results split"><div>
<div class="filterstate" hidden><span role="status"></span><button class="clear">전체 보기</button></div>
{matches}
<section class="group"><div class="head"><h2>최근 글</h2><span>{len(rows)}</span></div>
{"".join(rows)}</section><p class="empty" hidden>일치하는 글이 없습니다.</p></div>
<aside class="feature"><h2 class="pick">{icons["mark"]}서재의 첫 글</h2>
<a href="{esc(first)}"><img class="plate" src="assets/green.svg" alt="영역 D와 경계 곡선 C">
<div>{tag(feature, icons)}<h3>{esc(feature["title"])}</h3>
<p>{esc(feature["excerpt"])}</p><span class="jump">글 읽기{icons["arrow"]}</span></div></a></aside></div>
<script type="application/json" id="library-data">{data}</script>'''


def article(url, pages, posts, icons, href):
    p = pages[url]
    anchors = ''.join(f'<a href="#{esc(key)}">{title}</a>' for key, title in p['heads'])
    toc = (f'<aside class="toc"><div class="aside-title">목차</div>{anchors}</aside>'
           f'<details class="menu"><summary>목차</summary>{anchors}</details>') if anchors else ''
    cats = ''.join(f'<a class="category" href="{href("index.html")}#category={esc(c)}">{esc(c)}</a>'
                   for c in p['categories'])
    others = [k for k in posts if k != url and pages[k]['field'] == p['field']]
    others.sort(key=lambda k: len(set(p['categories']).intersection(pages[k]['categories'])), reverse=True)
    links = ''.join(f'<a href="{href(k)}"><b>{esc(pages[k]["title"])}</b>'
                    f'<small>{pages[k]["field"]} · {date(pages[k])}</small></a>' for k in others[:2])
    return f'''<article class="{"concept" if anchors else "note"}">
<div class="article-head"><div class="meta">{tag(p, icons)}{date(p)}</div>
<h1>{esc(p["title"])}</h1><div class="tags">{cats}</div></div>
<div class="read">{toc}<div class="prose">{p["body"]}<div class="end" aria-hidden="true">⁂</div></div>
<aside class="related"><div class="aside-title">함께 읽기</div>{links}</aside></div></article>'''


def layout(url, pages, posts, icons):
    def href(path):
        return esc(relpath(path, dirname(url) or '.'))

    def nav(path, name, cls):
        active = ' aria-current="page"' if path == url else ''
        return f'<a href="{href(path)}" class="{cls}"{active}>{name}</a>'

    title = esc(pages[url]['title'])
    back = f'<a href="{href("index.html")}" class="back">{icons["back"]}서재로</a>'
    if url == 'index.html':
        content = home(pages, posts, icons)
    elif url == 'about.html':
        content = f'''{back}<article class="about"><img src="profile.jpg" alt="프로필 사진">
<h1>{title}</h1><div class="prose">{pages[url]["body"]}</div>
<div class="contacts"><a href="{FACEBOOK}">Facebook</a>{SOCIAL}</div>
<a class="jump" href="index.html">서재 둘러보기{icons["arrow"]}</a></article>'''
    else:
        content = back + article(url, pages, posts, icons, href)

    return f'''<!doctype html>
<html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} · 사무엘의 서재</title>
<link rel="stylesheet" href="{href("styles.css")}">
<link rel="stylesheet" href="{href("assets/shelf.css")}">
<script defer src="{href("assets/library.js")}"></script></head>
<body><div class="book" id="frame">
<header id="top"><div class="wrap flex">
<a class="logo" href="{href("index.html")}">{icons["logo"]}사무엘의 서재</a>
<nav aria-label="사이트 메뉴">{nav("index.html","서재","home")}{nav("about.html","소개","about-link")}
<a class="glass flex" href="{href("index.html")}#search" aria-label="글 검색">{icons["glass"]}</a>
</nav></div></header>
<main class="wrap">{content}</main>
<footer class="flex wrap"><div class="social">{SOCIAL}</div>
<a class="flex" href="#top">맨 위로{icons["up"]}</a></footer>
</div></body></html>
'''
