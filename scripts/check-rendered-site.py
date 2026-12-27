"""Check the actual output against the public source list, including TeX and fragments."""
import argparse
import html
import json
import posixpath
import re
import unicodedata
from html.parser import HTMLParser
from pathlib import Path
from build import plain, site_version
from shelf import ALIASES, topics
from urllib.parse import unquote, urlsplit


def check(condition, context):
    if not condition:
        raise ValueError(context)


def normalized(path):
    return unicodedata.normalize('NFC', str(path))


def check_references(text, slugs):
    # Also cover plain addresses, unused Markdown references and embedded search data.
    for _ in range(5):
        decoded = normalized(unquote(html.unescape(text)))
        if decoded == text:
            break
        text = decoded
    else:
        raise ValueError('주소 인코딩을 확인하세요.')
    text = text.replace('\\', '/')
    check(not re.search(r'file://|/Users/|/private/|(?:localhost|127\.0\.0\.1|\[::1\])'
                        r'|samuel4388\.github\.io', text, re.I), '로컬 주소 또는 고정된 사이트 주소')
    for slug in re.findall(r'(?<![\w-])posts/([\w-]+)|\.\./([\w-]+)/index\.html', text):
        check((slug[0] or slug[1]) in slugs, '공개 목록 밖의 글 주소')


class Links(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.urls = []
        self.ids = set()
        self.rows = []
        self.feed(text)
        self.close()

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == 'script':
            check(values.get('src') in ('assets/library.js', '../../assets/library.js')
                  or (values.get('id') == 'library-data' and values.get('type') == 'application/json'),
                  '예상하지 못한 스크립트')
        check(tag not in ('form', 'textarea', 'iframe', 'base'), '공개 화면의 입력 폼 또는 삽입 요소')
        if values.get('id'):
            key = normalized(values['id'])
            check(key not in self.ids, key)
            self.ids.add(key)
        if tag == 'a' and values.get('data-key'):
            self.rows.append(values['href'])
        if tag == 'img':
            check('alt' in values, values)
        for key in ('src', 'href', 'srcset'):
            if values.get(key):
                self.urls.append(values[key])


def validate(site, root):
    items = json.loads((root / 'public.json').read_text())
    posts = {p['source'][:-4] + '.html': p for p in items}
    pages = set(posts) | {'index.html', 'about.html'}
    images = {'profile.jpg'} | {
        str(Path(p['source']).with_name(name)) for p in items for name in p['images']
    }
    assets = {'assets/' + name for name in (
        'ellipses.svg', 'shelf.css', 'library.js', 'mark.svg', 'favicon.svg'
    )}
    expected = {'list.html', 'site-version.json'} | pages | images | assets | {'styles.css', 'search.json', 'listings.json'}
    files = {normalized(p.relative_to(site)) for p in site.rglob('*') if p.is_file()}
    check(files == expected, sorted(files ^ expected))
    check((site / 'site-version.json').read_text() == site_version(site), '공개 파일 지문 불일치')
    for name in images | assets | {'styles.css'}:
        check((site / name).read_bytes() == (root / name).read_bytes(), name)

    texts = {url: (site / url).read_text() for url in pages | {'list.html'}}
    slugs = {Path(url).parent.name for url in posts}
    for name in ('listings.json', 'search.json'):
        check_references((site / name).read_text(), slugs)
    links = {url: Links(text) for url, text in texts.items()}
    listing = json.loads((site / 'listings.json').read_text())
    search = json.loads((site / 'search.json').read_text())
    check(len(search) == len(pages) and {x['href'] for x in search} == pages, 'search')
    site_name = next(x['title'] for x in search if x['href'] == 'index.html')
    check(site_name == '사무엘의 수리 언어 블로그', '홈 이름')
    titles = {x['href']: x['title'] for x in search}
    titles['list.html'] = '글 목록'
    for url, text in texts.items():
        tab = site_name if url == 'index.html' else f'{titles[url]} · {site_name}'
        head = text.split('</head>', 1)[0]
        check(re.findall(r'<title>(.*?)</title>', head) == [html.escape(tab)], url)
        check(f'<meta name="application-name" content="{site_name}">' in head and
              f'<meta property="og:site_name" content="{site_name}">' in head and
              f'<meta property="og:title" content="{html.escape(tab)}">' in head, url)
        asset_dir = posixpath.relpath('assets', posixpath.dirname(url) or '.')
        favicon = f'{asset_dir}/favicon.svg'
        check(f'<link rel="icon" type="image/svg+xml" sizes="any" href="{favicon}">' in head, url)
        header = text.split('</header>', 1)[0]
        check(f'<source media="(prefers-reduced-motion: no-preference)" srcset="{asset_dir}/mark.svg">'
              in header, url)
        check(f'<img src="{favicon}" alt="" width="34" height="34"></picture>{site_name}</a>'
              in header, url)
    check(plain(texts['index.html'].split('<h1>', 1)[1].split('</h1>', 1)[0]) == site_name,
          '홈 제목')
    order = links['list.html'].rows
    check(links['index.html'].rows == order[:5], 'home')
    check(len(order) == len(posts) and set(order) == posts.keys(), 'rows')
    check(listing == [{'listing': '/index.html', 'items': ['/' + k for k in order]}], 'listing')
    data, aliases = json.loads(texts['list.html'].split('id="library-data">')[1].split('</script>')[0])
    check(data.keys() == posts.keys(), 'index')
    all_tags = set()
    dates = []
    for url in order:
        raw = (root / posts[url]['source']).read_text()
        date = re.search(r'^date: (\d{4}-\d{2}-\d{2})$', raw, re.M)[1]
        dates.append(date)
        field = posts[url]['field']
        cats = re.search(r'^categories: \[(.*?)\]', raw, re.M)
        categories = [s.strip() for s in cats[1].split(',') if s.strip()] if cats else []
        labels = topics(dict(field=field, categories=categories))
        all_tags.update(labels)
        title = re.search(r'^title: (.+)$', raw, re.M)[1].strip().strip('"')
        prose = texts[url].split('<div class="prose">', 1)[1].split('<div class="end"', 1)[0]
        body = plain(re.sub(r'</(p|h2|li)>', ' ', prose))
        check(next(x for x in search if x['href'] == url) ==
              dict(objectID=url, href=url, title=title, section='', text=body, tags=labels), url)
        check(data[url] == [labels, ' '.join([title, body, *labels, *categories])], url)
        check(f'<time datetime="{date}">' in texts[url], url)
    check(aliases == {k: v for k, v in ALIASES.items() if v in all_tags}, 'tag aliases')
    check(dates == sorted(dates, reverse=True), 'dates')

    internal = math = 0
    external = set()
    used = set()
    for url, text in texts.items():
        raw = '' if url == 'list.html' else (root / (url[:-5] + '.qmd')).read_text()
        check_references(raw, slugs)
        check_references(text, slugs)
        original = [s.strip() for _, s in re.findall(r'(\$\$?)(.+?)\1', raw, re.S)]
        rendered = [html.unescape(s).strip() for s in
                    re.findall(r'<annotation encoding="application/x-tex">(.*?)</annotation>', text, re.S)]
        check(original == rendered and len(original) == text.count('<math ') and '<merror' not in text, url)
        math += len(rendered)
        for target in links[url].urls:
            parsed = urlsplit(target)
            if parsed.scheme or parsed.netloc:
                check(parsed.scheme == 'https', target)
                external.add(target)
                continue
            name = normalized(posixpath.normpath(posixpath.join(posixpath.dirname(url), unquote(parsed.path)))) if parsed.path else url
            check(name in files, (url, target))
            anchor = normalized(unquote(parsed.fragment))
            if anchor.startswith('tag='):
                check('data-tag="' + anchor[4:] + '"' in texts[name], target)
            elif anchor and not (name=='list.html' and anchor=='search'):
                check(anchor in links[name].ids, (url, target))
            internal += 1
            used.add(name)
    check(images <= used, images - used)
    print(f'검사 통과 · 문서 {len(texts)}개 · 글 {len(posts)}편 · 내부 링크와 자원 {internal}건'
          f' · 외부 주소 {len(external)}개 · 원본 이미지 {len(images)}개 · 수식 {math}개')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--site', type=Path, required=True)
    parser.add_argument('--project', type=Path, required=True)
    args = parser.parse_args()
    validate(args.site, args.project)
