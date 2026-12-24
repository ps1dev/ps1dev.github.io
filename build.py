#!/usr/bin/env python3
"""Build tools.psx.dev into _site/: the landing page, the showcase page and the sitemap.

    python3 build.py            check every entry and build
    python3 build.py --check    check every entry only

One file per project in showcase/entries/<id>.toml, one picture beside it. The fields are
documented in showcase/README.md. Python 3.11 or later, nothing to install.
"""
import html
import json
import re
import shutil
import struct
import sys
import tomllib
from pathlib import Path
from urllib.parse import quote, urlsplit

ROOT = Path(__file__).resolve().parent
SHOWCASE = ROOT / 'showcase'
OUT = ROOT / '_site'
REPO = 'https://github.com/ps1dev/ps1dev.github.io'

# The pages for search engines to know about. The tools deploy from their own repositories.
URL = 'https://tools.psx.dev/'
PAGES = ['', 'showcase/', 'redux/', 'timweb/', 'timweb/manual/', 'loopy/', 'clutter/', 'clutter/manual/',
         'shell-patcher/']

# What the page shows before anyone touches the filters: 'all', 'none', 'some' or 'mostly'.
DEFAULT_AI = 'all'

KINDS = {'game': 'Games', 'demo': 'Demos', 'engine': 'Engines'}
AI = {'none': 'None', 'some': 'Some', 'mostly': 'Mostly'}
REQUIRED = {'name', 'author', 'kind', 'about', 'url', 'licence', 'ai', 'image', 'image_alt'}
CREDITS = {'based_on': 'Based on', 'includes': 'Includes', 'built_with': 'Built with'}
OPTIONAL = {'author_url', 'ai_note', 'play', 'play_note', 'watch', 'added', *CREDITS}
# How the emulator page wants each kind of file named.
PLAY_PARAMS = {'.ps-exe': 'exe', '.exe': 'exe', '.cue': 'cue', '.iso': 'iso', '.zip': 'bundle'}
MAX_IMAGE = 600_000


def is_url(value):
    if not isinstance(value, str):
        return False
    parts = urlsplit(value)
    return parts.scheme in ('http', 'https') and bool(parts.netloc) and not re.search(r'[\s"<>]', value)


def image_size(path):
    data = path.read_bytes()
    if data[:8] == b'\x89PNG\r\n\x1a\n':
        return struct.unpack('>II', data[16:24])
    if data[:2] == b'\xff\xd8':
        pos = 2
        while pos + 9 < len(data):
            while pos + 2 < len(data) and data[pos + 1] == 0xff:  # fill bytes before a marker
                pos += 1
            marker, length = data[pos + 1], struct.unpack('>H', data[pos + 2:pos + 4])[0]
            if 0xc0 <= marker <= 0xcf and marker not in (0xc4, 0xc8, 0xcc):
                height, width = struct.unpack('>HH', data[pos + 5:pos + 9])
                return width, height
            pos += 2 + length
    raise ValueError('not a PNG or a JPEG')


def play_link(value):
    param = next((p for ext, p in PLAY_PARAMS.items() if urlsplit(value).path.lower().endswith(ext)), None)
    if not param:
        raise ValueError(f'play must end in one of {", ".join(PLAY_PARAMS)}')
    if not is_url(value):
        f = SHOWCASE / 'play' / value
        if not re.fullmatch(r'[A-Za-z0-9._-]+', value) or not f.is_file() or f.is_symlink():
            raise ValueError(f'play is neither a URL nor a file in showcase/play: {value}')
        value = f'/showcase/play/{value}'
    return f'/redux/?{param}={quote(value, safe="/:")}&fullscreen'


def load(path):
    """Returns (entry, problems)."""
    problems = []
    try:
        entry = tomllib.loads(path.read_text(encoding='utf-8'))
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as e:
        return None, [str(e)]
    if not re.fullmatch(r'[a-z0-9-]+', path.stem):
        problems.append('the file name may only have a-z, 0-9 and dashes')
    problems += [f'missing: {k}' for k in sorted(REQUIRED - entry.keys())]
    problems += [f'unknown field: {k}' for k in sorted(entry.keys() - REQUIRED - OPTIONAL)]
    for key in sorted((REQUIRED | OPTIONAL) - {'added', *CREDITS}):
        if key in entry and (not isinstance(entry[key], str) or not entry[key].strip()):
            problems.append(f'{key} must be text')
    if problems:
        return None, problems
    if entry['kind'] not in KINDS:
        problems.append(f'kind must be one of {", ".join(KINDS)}')
    if entry['ai'] not in AI:
        problems.append(f'ai must be one of {", ".join(AI)}')
    if entry['ai'] != 'none' and 'ai_note' not in entry:
        problems.append('ai_note is required unless ai is "none": say what it was used for')
    for key in ('url', 'author_url', 'watch'):
        if key in entry and not is_url(entry[key]):
            problems.append(f'{key} must be an http(s) URL')
    for key in CREDITS:
        credit = entry.get(key)
        if credit is not None and not (isinstance(credit, dict) and credit.keys() == {'name', 'url'} and
                                       isinstance(credit['name'], str) and is_url(credit['url'])):
            problems.append(f'{key} must be {{ name = "...", url = "https://..." }}')
    image = SHOWCASE / 'entries' / entry['image']
    if '/' in entry['image'] or not image.is_file() or image.is_symlink():
        problems.append(f'no such picture beside the entry: {entry["image"]}')
    else:
        try:
            entry['size'] = image_size(image)
            if entry['size'][0] < 320:
                problems.append('the picture must be at least 320 pixels wide')
        except (ValueError, struct.error) as e:
            problems.append(f'{entry["image"]}: {e}')
        if image.stat().st_size > MAX_IMAGE:
            problems.append(f'the picture is over {MAX_IMAGE // 1000} kB')
    if 'play' in entry:
        try:
            entry['play_href'] = play_link(entry['play'])
        except ValueError as e:
            problems.append(str(e))
    entry['id'] = path.stem
    return entry, problems


def link(url, text, cls=''):
    cls = f' class="{cls}"' if cls else ''
    return f'<a{cls} href="{html.escape(url)}">{html.escape(text)}</a>'


def card(e):
    esc = html.escape
    author = link(e['author_url'], e['author']) if 'author_url' in e else esc(e['author'])
    note = f' <span class="note">{esc(e["ai_note"])}</span>' if 'ai_note' in e else ''
    credits = ''.join(f'<p class="credit">{label} {link(e[key]["url"], e[key]["name"])}.</p>'
                      for key, label in CREDITS.items() if key in e)
    play = ''
    if 'play_href' in e:
        play = link(e['play_href'], 'Run in the browser', 'play')
    elif 'watch' in e:
        play = link(e['watch'], 'Watch in the browser', 'play')
    play_note = f'<p class="credit">{esc(e["play_note"])}</p>' if 'play_note' in e else ''
    width, height = e['size']
    return f'''    <li class="card" id="entry-{e['id']}" data-ai="{e['ai']}" data-kind="{e['kind']}">
      <a class="shot" href="{esc(e['url'])}" tabindex="-1"><img src="shots/{esc(quote(e['image']))}" alt="{esc(e['image_alt'])}" width="{width}" height="{height}" loading="lazy"></a>
      <div class="body">
        <h2>{link(e['url'], e['name'])}</h2>
        <p class="by">{e['kind'].capitalize()} by {author}</p>
        <p class="ai ai-{e['ai']}"><b>AI use: {AI[e['ai']].lower()}.</b>{note}</p>
        <p>{esc(e['about'])}</p>
        {credits}{play_note}
        <p class="links">{play}{link(e['url'], 'Project page')}<span class="lic">{esc(e['licence'])}</span></p>
      </div>
    </li>'''


def filters(name, title, options, current):
    buttons = ''.join(
        f'<button type="button" data-filter="{name}" data-value="{v}" aria-pressed="{str(v == current).lower()}">'
        f'{t} <span class="n">{n}</span></button>' for v, t, n in options)
    return f'<div class="group" role="group" aria-label="{title}"><span class="label">{title}</span>{buttons}</div>'


def fill(template, values):
    values = {'SITES': (ROOT / 'sites.html').read_text(encoding='utf-8'), **values}
    return re.sub(r'\{\{(\w+)\}\}', lambda m: values[m.group(1)], template.read_text(encoding='utf-8'))


def for_search_engines():
    locs = ''.join(f'  <url><loc>{URL}{p}</loc></url>\n' for p in PAGES)
    (OUT / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n'
                                     '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                     f'{locs}</urlset>\n', encoding='utf-8')
    (OUT / 'robots.txt').write_text(f'User-agent: *\nAllow: /\n\nSitemap: {URL}sitemap.xml\n', encoding='utf-8')


def showcase(entries):
    count = lambda key, value: sum(e[key] == value for e in entries)
    bars = (filters('ai', 'AI use', [('all', 'All', len(entries))] + [(k, t, count('ai', k)) for k, t in AI.items()],
                    DEFAULT_AI) +
            filters('kind', 'Kind', [('all', 'All', len(entries))] + [(k, t, count('kind', k)) for k, t in KINDS.items()],
                    'all'))
    values = {'FILTERS': bars, 'CARDS': '\n'.join(card(e) for e in entries),
              'FORM': f'{REPO}/issues/new?template=showcase.yml', 'REPO': REPO, 'DEFAULT_AI': json.dumps(DEFAULT_AI)}
    page = fill(SHOWCASE / 'page.html', values)
    (OUT / 'showcase' / 'shots').mkdir(parents=True)
    (OUT / 'showcase' / 'index.html').write_text(page, encoding='utf-8')
    for e in entries:
        shutil.copy(SHOWCASE / 'entries' / e['image'], OUT / 'showcase' / 'shots')
    if (SHOWCASE / 'play').is_dir():
        shutil.copytree(SHOWCASE / 'play', OUT / 'showcase' / 'play')


def main():
    entries, failed = [], False
    # A symlink in a copied tree would resolve to its target's bytes in the built artifact.
    for links in (SHOWCASE / 'entries', SHOWCASE / 'play'):
        for p in sorted(links.rglob('*')) if links.is_dir() else []:
            if p.is_symlink():
                failed = True
                print(f'{p.relative_to(ROOT)}: symbolic links are not allowed here', file=sys.stderr)
    for path in sorted((SHOWCASE / 'entries').glob('*.toml')):
        entry, problems = load(path)
        for p in problems:
            failed = True
            print(f'{path.relative_to(ROOT)}: {p}', file=sys.stderr)
        if entry and not problems:
            entries.append(entry)
    if failed:
        return 1
    print(f'{len(entries)} entries, all fine')
    if '--check' in sys.argv[1:]:
        return 0
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir()
    shutil.copy(ROOT / 'CNAME', OUT)
    # Files served as they are at the root, such as the proof of ownership for search consoles.
    shutil.copytree(ROOT / 'static', OUT, dirs_exist_ok=True)
    (OUT / 'index.html').write_text(fill(ROOT / 'index.html', {}), encoding='utf-8')
    for_search_engines()
    showcase(sorted(entries, key=lambda e: e['name'].lower()))
    print(f'built {OUT}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
