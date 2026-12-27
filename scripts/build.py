"""Render the explicit public catalog with Quarto in an isolated directory."""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from html import escape, unescape
from pathlib import Path

from shelf import layout, topics

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ('shelf.css', 'library.js', 'ellipses.svg', 'mark.svg', 'favicon.svg')


def site_version(folder):
    """Identify the exact static release without a build date or local metadata."""
    hashes = {}
    for path in folder.rglob('*'):
        if path.is_file():
            name = unicodedata.normalize('NFC', path.relative_to(folder).as_posix())
            if name != 'site-version.json':
                if name in hashes or path.is_symlink():
                    raise ValueError('공개 파일 경로를 확인하세요.')
                hashes[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    payload = json.dumps(hashes, sort_keys=True, separators=(',', ':')).encode()
    return json.dumps({'sha256': hashlib.sha256(payload).hexdigest()}) + '\n'


# Only the rendering copy is decorated. The actual QMD and SQLite body stay raw.
def prepare_lines(text, plan):
    if not plan:
        return text, {}
    lines = text.split('\n')
    changed = range(len(lines)-1) if plan == 'all' else set(plan)
    # A terminal newline is a real empty editor line in a new note.
    protected = set()
    boundary = set()
    fenced = None
    for i, line in enumerate(lines):
        marker = re.match(r'^ {0,3}(`{3,}|~{3,})', line)
        if fenced:
            protected.add(i)
            if marker and marker[1].startswith(fenced):
                fenced = None
        elif marker:
            fenced = marker[1]
            protected.add(i)
        elif re.match(r'^(?:    |\t)', line):
            protected.add(i)
    # Preserve line endings *inside* math (notably aligned/cases) and code.
    for m in re.finditer(r'(?<!\\)(\$\$?)(.+?)(?<!\\)\1|`[^`]+`', text, re.S):
        if '\n' not in m[0]:
            continue
        start = text.count('\n',0,m.start())
        end = start + m[0].count('\n')
        protected.update(range(start,end+1))
    for i,line in enumerate(lines):
        if re.match(r'^ {0,3}(?:#{1,6}\s|---\s*$|\$\$|!\[)',line):
            boundary.add(i)
    prefix = 'BLOGSPACER'
    while prefix in text:
        prefix += 'Z'
    gaps = {}
    output = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip() and i not in protected:
            j = i + 1
            while j < len(lines) and not lines[j].strip() and j not in protected:
                j += 1
            count = sum(1 for n in range(max(0,i-1),min(j,len(lines)-1)) if n in changed)
            count = min(count,j-i)
            if count and not (i and re.match(r'^\s*(?:[-*+]|\d+[.)])\s',lines[i-1]) and
                              j < len(lines) and re.match(r'^\s*(?:[-*+]|\d+[.)])\s',lines[j])):
                marker = prefix+str(len(gaps))+'END'
                gaps[marker] = count
                output.extend(['',marker,''])
            else:
                output.extend(lines[i:j])
            i = j
            continue
        if (i in changed and i+1<len(lines) and lines[i+1].strip()
            and i not in protected and i+1 not in protected
            and i not in boundary and i+1 not in boundary
            and not line.endswith(('  ','\\'))):
            line += '  '
        output.append(line)
        i += 1
    return '\n'.join(output), gaps


def finish_lines(html, gaps):
    if not gaps:
        return html
    prefix = next(iter(gaps)).split('0END')[0]
    seen = set()
    def spacer(m):
        key=m[1]
        if key not in gaps:
            return m[0]
        seen.add(key)
        count=gaps[key]
        return f'<div class="line-space" aria-hidden="true" data-lines="{count}" style="height:{count}lh"></div>'
    result = re.sub(r'<p>('+prefix+r'[0-9]+END)</p>', spacer,html)
    if len(seen)!=len(gaps):
        raise ValueError('빈 줄 변환을 확인하세요.')
    return result


def plain(value):
    value = re.sub(r'<annotation .*?</annotation>', '', value, flags=re.S)
    return ' '.join(unescape(re.sub(r'<[^>]+>', '', value.replace('<br>', ' '))).split())


def parse(source, rendered, field):
    header = source.split('\n---', 1)[0]

    def value(name):
        match = re.search('^' + name + r':[ \t]*(.*)$', header, re.M)
        return match[1].strip().strip('"') if match else ''

    body = rendered.split('</header>', 1)[1].split('<script', 1)[0].split('</body>', 1)[0].strip()
    body = re.sub(r'(<math display="block".*?</math>)',
                  r'<span class="equation" tabindex="0">\1</span>', body, flags=re.S)
    body = re.sub(r'(<math display="inline".*?</math>)',
                  r'<span class="math inline">\1</span>', body, flags=re.S)

    # Preserve TeX line endings in HTML annotations without literal trailing spaces.
    body = re.sub(r'(<annotation encoding="application/x-tex">.*?</annotation>)',
                  lambda m: re.sub(r' +(?=\n)', lambda spaces: '&#32;' * len(spaces[0]), m[0]),
                  body, flags=re.S)

    def add_alt(m):
        image, caption = m.groups()
        if ' alt=' not in image:
            image = image.replace('<img ', '<img alt="' + escape(plain(caption)) + '" ', 1)
        return image + '<figcaption>' + caption + '</figcaption>'

    body = re.sub(r'(<img [^>]*>\s*(?:</p>)?\s*)<figcaption>(.*?)</figcaption>',
                  add_alt, body, flags=re.S)
    headings = re.findall(r'<section id="([^"]+)"[^>]*>\s*<h[23][^>]*>(.*?)</h[23]>', body, re.S)
    lines = re.split(r'<br\s*/?>|</?p>', re.sub(r'<figure.*?</figure>', '', body, flags=re.S))
    excerpt = next((plain(s) for s in lines if '<math' not in s and len(plain(s)) > 18
                    and 'Sheldon Ross' not in s and not plain(s).startswith(('Chapter ', 'Example '))), '')
    return dict(title=value('title'), date=value('date'), field=field, body=body, heads=headings,
                categories=[v.strip() for v in value('categories').strip('[]').split(',') if v.strip()],
                excerpt=excerpt[:85].rstrip() + ('…' if len(excerpt) > 85 else ''),
                text=plain(re.sub(r'</(p|h2|li)>', ' ', body)))


def copy(name, dest):
    src = ROOT / name
    if not src.is_file() or src.resolve() != src or not src.is_relative_to(ROOT):
        raise ValueError(name)
    target = dest / name
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, target)


def build(temp, out):
    project = temp / 'input'
    project.mkdir()
    copy('_quarto.yml', project)
    plans, gaps = {}, {}
    sources = {'index.qmd': '', 'about.qmd': ''}
    images = ['profile.jpg']
    for entry in json.loads((ROOT / 'public.json').read_text()):
        if set(entry) - {'source', 'field', 'images', 'enter'}:
            raise ValueError('공개 목록의 필드를 확인하세요.')
        name = entry['source']
        if not re.fullmatch(r'posts/[\w-]+/index\.qmd', name) or name in sources:
            raise ValueError(name)
        sources[name] = entry['field']
        plan = entry.get('enter', [])
        if plan != 'all' and not (isinstance(plan, list) and
                                  all(type(n) is int and n >= 0 for n in plan)):
            raise ValueError('줄바꿈 위치를 확인하세요.')
        plans[name] = plan
        for image in entry['images']:
            if not re.fullmatch(r'[\w-]+\.(png|jpg|webp|pdf|txt)', image):
                raise ValueError(image)
            images.append(str(Path(name).with_name(image)))
    for name in sources:
        copy(name, project)
        path = project / name
        if plans.get(name):
            head, sep, text = path.read_text().partition('\n---\n')
            text, gaps[name] = prepare_lines(text, plans[name])
            path.write_text(head + sep + text)
        # Keep the last horizontal rule separate as in the published article.
        if name.startswith('posts/') and '**.\n---\n\n' in path.read_text():
            path.write_text(path.read_text().replace('**.\n---\n\n', '**.\n\n---\n\n'))
    for name in images:
        copy(name, project)
        copy(name, out)
    for name in ASSETS:
        copy('assets/' + name, out)
    copy('styles.css', out)

    env = dict(os.environ, HOME=str(temp), XDG_CACHE_HOME=str(temp / 'cache'))
    subprocess.run([env['QUARTO_BIN'], 'render', '--no-execute'], cwd=project, env=env, check=True)
    pages = {}
    for name, field in sources.items():
        url = name[:-4] + '.html'
        rendered = (project / '_raw' / url).read_text()
        pages[url] = parse((ROOT / name).read_text(), finish_lines(rendered, gaps.get(name)), field)

    icons = json.loads((ROOT / 'assets/icons.json').read_text())
    posts = sorted((k for k in pages if k.startswith('posts/')),
                   key=lambda k: pages[k]['date'], reverse=True)
    for url in [*pages, 'list.html']:
        dest = out / url
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(layout(url, pages, posts, icons))

    listing = [dict(listing='/index.html', items=['/' + url for url in posts])]
    index = [dict(objectID=url, href=url, title=p['title'], section='', text=p['text'], tags=topics(p))
             for url, p in pages.items()]
    for filename, data in [('listings', listing), ('search', index)]:
        (out / (filename + '.json')).write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n')


def main():
    dest = Path(sys.argv[1]).absolute()
    if dest.is_symlink() or (dest.exists() and not dest.is_dir()):
        raise ValueError(dest)
    with tempfile.TemporaryDirectory(prefix='public-site-') as tmp:
        temp = Path(tmp)
        out = temp / 'output'
        build(temp, out)
        subprocess.run([sys.executable, 'scripts/normalize-build-text.py', str(out)], check=True)
        (out / 'site-version.json').write_text(site_version(out))
        subprocess.run([sys.executable, 'scripts/check-rendered-site.py',
                        '--project', str(ROOT), '--site', str(out)], check=True)
        retired = []
        if dest.exists():
            for f in dest.rglob('*'):
                rel = f.relative_to(dest)
                # Only retire the two old, unchanged illustrations in a reviewed docs build.
                if (dest == ROOT / 'docs' and rel.as_posix() in ('assets/green.svg', 'assets/landscape.svg')
                        and not f.is_symlink() and f.is_file() and not (out / rel).exists()
                        and f.read_bytes() == (ROOT / rel).read_bytes()):
                    retired.append(f)
                    continue
                if f.is_symlink() or (f.is_file() and not (out / rel).is_file()):
                    raise SystemExit('출력 폴더에 별도 파일이 있습니다. 새 빈 폴더를 지정하세요. ' + str(f))
        shutil.copytree(out, dest, dirs_exist_ok=True)
        for f in retired:
            f.unlink()


if __name__ == '__main__':
    main()
