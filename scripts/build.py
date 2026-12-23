"""Render the explicit public catalog with Quarto in an isolated directory."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from html import escape, unescape
from pathlib import Path

from shelf import layout

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ('shelf.css', 'library.js', 'landscape.svg', 'green.svg')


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
    sources = {'index.qmd': '', 'about.qmd': ''}
    images = ['profile.jpg']
    for entry in json.loads((ROOT / 'public.json').read_text()):
        name = entry['source']
        if not re.fullmatch(r'posts/[^./]+/index\.qmd', name) or name in sources:
            raise ValueError(name)
        sources[name] = entry['field']
        for image in entry['images']:
            if not re.fullmatch(r'[\w-]+\.(png|jpg|webp)', image):
                raise ValueError(image)
            images.append(str(Path(name).with_name(image)))
    for name in sources:
        copy(name, project)
        path = project / name
        # Keep the last horizontal rule separate as in the published article.
        if name.startswith('posts/250515_무작위_'):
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
        pages[url] = parse((ROOT / name).read_text(), rendered, field)

    icons = json.loads((ROOT / 'assets/icons.json').read_text())
    posts = sorted((k for k in pages if pages[k]['field']),
                   key=lambda k: pages[k]['date'], reverse=True)
    for url in pages:
        dest = out / url
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(layout(url, pages, posts, icons))

    listing = [dict(listing='/index.html', items=['/' + url for url in posts])]
    index = [dict(objectID=url, href=url, title=p['title'], section='', text=p['text'])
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
        subprocess.run([sys.executable, 'scripts/check-rendered-site.py',
                        '--project', str(ROOT), '--site', str(out)], check=True)
        if dest.exists():
            for f in dest.rglob('*'):
                if f.is_symlink() or (f.is_file() and not (out / f.relative_to(dest)).is_file()):
                    raise SystemExit('출력 폴더에 별도 파일이 있습니다. 새 빈 폴더를 지정하세요. ' + str(f))
        shutil.copytree(out, dest, dirs_exist_ok=True)


if __name__ == '__main__':
    main()
