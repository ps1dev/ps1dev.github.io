#!/usr/bin/env python3
"""Check the addresses our sites give to search engines, on the live sites.

    python3 tools/check-urls.py            every site in SITES
    python3 tools/check-urls.py URL...     only these sitemaps

Every address in a sitemap must answer 200 without a redirect and stay inside the
sitemap's own folder, since other people's pages may live next to it. A page that
names a canonical address must name itself. A sitemap index is followed.
Nothing to install.
"""
import html
import http.client
import re
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser

SITES = [
    'https://psx-spx.consoledev.net/dev/sitemap.xml',
    'https://learn.consoledev.net/sitemap.xml',
    'https://pcsx-redux.consoledev.net/sitemap.xml',
    'https://tools.psx.dev/sitemap.xml',
    'https://psxsplash.github.io/sitemap.xml',
]
TRIES = 3


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


OPENER = urllib.request.build_opener(NoRedirect)


def get(url):
    """(status, body). Only network errors and 5xx answers are tried again."""
    status, body = 'no answer', ''
    for attempt in range(TRIES):
        if attempt:
            time.sleep(5 * attempt)
        try:
            request = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (ps1dev link check)'})
            with OPENER.open(request, timeout=30) as r:
                return r.status, r.read().decode('utf-8', 'replace')
        except urllib.error.HTTPError as e:
            status = e.code
            if e.code < 500:
                break
        except (OSError, http.client.HTTPException) as e:
            status = str(e) or type(e).__name__
    return status, body


class Canonical(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.found = []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'link' and attrs.get('rel') == 'canonical':
            self.found.append(attrs.get('href'))


def check_page(url):
    status, body = get(url)
    if status != 200:
        return [f'{url} answers {status}']
    return [f'{url} has the canonical address {c}' for c in Canonical(body).found if c != url]


def check_site(sitemap, pool):
    status, body = get(sitemap)
    if status != 200:
        return [f'{sitemap} answers {status}']
    urls = [html.unescape(u.strip()) for u in re.findall(r'<loc>(.*?)</loc>', body, re.S)]
    if '<sitemapindex' in body:
        return [p for u in urls for p in check_site(u, pool)] or ([] if urls else [f'{sitemap} lists no sitemaps'])
    base = sitemap.rsplit('/', 1)[0] + '/'
    problems = [f'{sitemap} lists no pages'] if not urls else []
    problems += [f'{sitemap} lists {u}, outside its own folder' for u in urls if not u.startswith(base)]
    for found in pool.map(check_page, [u for u in urls if u.startswith(base)]):
        problems += found
    print(f'{sitemap}: {len(urls)} pages, {len(problems)} problems')
    return problems


def main():
    problems = []
    with ThreadPoolExecutor(4) as pool:
        for sitemap in sys.argv[1:] or SITES:
            problems += check_site(sitemap, pool)
    for p in problems:
        print(p, file=sys.stderr)
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
