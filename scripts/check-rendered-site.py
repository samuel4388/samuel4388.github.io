"""Check the actual output against the public source list, including TeX and fragments."""
import argparse
import html
import json
import posixpath
import re
import unicodedata
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit


def check(condition, context):
    if not condition:
        raise ValueError(context)


def normalized(path):
    return unicodedata.normalize('NFC', str(path))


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
        if values.get('id'):
            key = normalized(values['id'])
            check(key not in self.ids, key)
            self.ids.add(key)
        if tag == 'a' and values.get('data-key'):
            self.rows.append(values['href'])
        if tag == 'img':
            check('alt' in values, values)
        for key in ('src', 'href'):
            if values.get(key):
                self.urls.append(values[key])


def validate(site, root):
    items = json.loads((root / 'public.json').read_text())
    posts = {p['source'][:-4] + '.html': p for p in items}
    pages = set(posts) | {'index.html', 'about.html'}
    images = {'profile.jpg'} | {
        str(Path(p['source']).with_name(name)) for p in items for name in p['images']
    }
    assets = {'assets/' + name for name in ('landscape.svg', 'green.svg', 'shelf.css', 'library.js')}
    expected = pages | images | assets | {'styles.css', 'search.json', 'listings.json'}
    files = {normalized(p.relative_to(site)) for p in site.rglob('*') if p.is_file()}
    check(files == expected, sorted(files ^ expected))
    for name in images | assets | {'styles.css'}:
        check((site / name).read_bytes() == (root / name).read_bytes(), name)

    texts = {url: (site / url).read_text() for url in pages}
    links = {url: Links(text) for url, text in texts.items()}
    listing = json.loads((site / 'listings.json').read_text())
    search = json.loads((site / 'search.json').read_text())
    check(len(search) == len(pages) and {x['href'] for x in search} == pages, 'search')
    order = links['index.html'].rows
    check(len(order) == len(posts) and set(order) == posts.keys(), 'rows')
    check(listing == [{'listing': '/index.html', 'items': ['/' + k for k in order]}], 'listing')
    data = json.loads(texts['index.html'].split('id="library-data">')[1].split('</script>')[0])
    check(data.keys() == posts.keys(), 'index')
    dates = []
    for url in order:
        raw = (root / posts[url]['source']).read_text()
        date = re.search(r'^date: (\d{4}-\d{2}-\d{2})$', raw, re.M)[1]
        dates.append(date)
        field = posts[url]['field']
        check(data[url][0] == field and '</svg>' + field + '</span>' in texts[url], url)
        check(f'<time datetime="{date}">' in texts[url], url)
    check(dates == sorted(dates, reverse=True), 'dates')

    internal = math = 0
    external = set()
    used = set()
    for url, text in texts.items():
        raw = (root / (url[:-5] + '.qmd')).read_text()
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
            if anchor.startswith('category='):
                check('value="' + anchor[9:] + '"' in texts[name], target)
            elif anchor:
                check(anchor in links[name].ids, (url, target))
            internal += 1
            used.add(name)
    check(images <= used, images - used)
    print(f'검사 통과 · 문서 {len(pages)}개 · 글 {len(posts)}편 · 내부 링크와 자원 {internal}건'
          f' · 외부 주소 {len(external)}개 · 원본 이미지 {len(images)}개 · 수식 {math}개')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--site', type=Path, required=True)
    parser.add_argument('--project', type=Path, required=True)
    args = parser.parse_args()
    validate(args.site, args.project)
