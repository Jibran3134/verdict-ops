"""Bounded offline source capture for verdict evaluation; never treat paraphrases as quotations."""

import argparse
import asyncio
import hashlib
import io
import json
import re
import time
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import httpx
from protego import Protego

USER_AGENT = 'VerdictOps/0.1 (academic verdict-source verification)'


class Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ignored = 0
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style', 'nav', 'header', 'footer', 'aside'):
            self.ignored += 1
        if tag in ('p', 'div', 'section', 'li', 'h1', 'h2', 'h3', 'pre') and not self.ignored:
            self.parts.append('\n')

    def handle_endtag(self, tag):
        if tag in ('script', 'style', 'nav', 'header', 'footer', 'aside'):
            self.ignored = max(0, self.ignored - 1)

    def handle_data(self, data):
        if not self.ignored:
            self.parts.append(data)


def excerpt(text, context):
    terms = set(re.findall(r'[a-z]{4,}', context.lower())) - {'paraphrase', 'source', 'about', 'that', 'with', 'from', 'this', 'which', 'their', 'says', 'when'}
    paragraphs = [p.strip() for p in text.splitlines() if len(p.split()) >= 20]
    selected = max(paragraphs or [text], key=lambda p: len(terms & set(re.findall(r'[a-z]{4,}', p.lower()))))
    words = selected.split()
    best = max(range(max(1, len(words) - 19)), key=lambda i: len(terms & set(re.findall(r'[a-z]{4,}', ' '.join(words[i:i + 20]).lower()))))
    return ' '.join(words[best:best + 20])


async def capture(sources, output):
    if output.exists():
        raise ValueError('Capture snapshot exists; choose another output instead of overwriting evidence')
    output.mkdir(parents=True)
    hosts = {}
    for source in sources:
        if source['evidence_id'].startswith('web_'):
            hosts.setdefault(urlsplit(source['url']).netloc, []).append(source)
    semaphore = asyncio.Semaphore(4)

    async def host_capture(host, entries):
        async with semaphore:
            async with httpx.AsyncClient(timeout=25, follow_redirects=True, max_redirects=5,
                                          trust_env=False, headers={'User-Agent': USER_AGENT}) as client:
                try:
                    robots = await client.get('https://' + host + '/robots.txt')
                    if robots.status_code == 404:
                        policy = Protego.parse('User-agent: *\nDisallow:\n')
                    elif robots.status_code == 200:
                        policy = Protego.parse(robots.text[:512000])
                    else:
                        raise ValueError(f'Cannot verify robots policy: HTTP {robots.status_code}')
                    delay = max(1.05, policy.crawl_delay(USER_AGENT) or 0)
                    if delay > 30:
                        raise ValueError('Crawl delay exceeds bounded capture allowance')
                except (httpx.HTTPError, ValueError) as exc:
                    for source in entries:
                        write(source, {'status': 'policy_unavailable', 'error': str(exc)[:400]})
                    return
                for source in entries:
                    url = source['url']
                    if not policy.can_fetch(url, USER_AGENT):
                        write(source, {'status': 'robots_disallowed'})
                        continue
                    await asyncio.sleep(delay)
                    started = time.perf_counter()
                    try:
                        async with client.stream('GET', url) as response:
                            response.raise_for_status()
                            data = bytearray()
                            async for block in response.aiter_bytes():
                                data.extend(block)
                                if len(data) > 2_000_000:
                                    raise ValueError('Source exceeds 2MB capture bound')
                            content_type = response.headers.get('content-type', '')
                            if 'pdf' in content_type:
                                from pypdf import PdfReader

                                text = '\n'.join(p.extract_text() or '' for p in PdfReader(io.BytesIO(data)).pages)
                            else:
                                try:
                                    text = bytes(data).decode('utf-8')
                                except UnicodeDecodeError:
                                    text = bytes(data).decode(response.encoding or 'cp1252', errors='replace')
                                if 'application/json' in content_type:
                                    parsed_json = json.loads(text)
                                    if isinstance(parsed_json, dict) and isinstance(parsed_json.get('info'), dict):
                                        info = parsed_json['info']
                                        text = '\n'.join(str(info.get(k) or '') for k in ('name', 'summary', 'description'))
                                if 'html' in content_type:
                                    parser = Text()
                                    parser.feed(text)
                                    text = ''.join(parser.parts)
                            text = '\n'.join(' '.join(line.split()) for line in text.splitlines() if line.strip())
                            if len(text.strip()) < 50:
                                raise ValueError('Insufficient extracted source text')
                            # Full raw captures stay in ignored runtime; only a bounded quotation is exported.
                            stem = source['evidence_id'].split('#')[0]
                            (output / (stem + '.body')).write_bytes(data)
                            parsed = urlsplit(url)
                            canonical = urlunsplit((parsed.scheme.lower(), parsed.netloc.lower(), parsed.path.rstrip('/'), parsed.query, ''))
                            write(source, {'status': 'retrieved', 'http_status': response.status_code,
                                           'final_url': str(response.url), 'bytes': len(data), 'content_type': content_type,
                                           'body_sha256': hashlib.sha256(data).hexdigest(),
                                           'text_sha256': hashlib.sha256(text.encode()).hexdigest(),
                                           'verified_excerpt': excerpt(text, source['workbook_context']),
                                           'card_id': 'card_' + hashlib.sha256(canonical.encode()).hexdigest()[:16],
                                           'verification_scope': 'URL and bounded original excerpt retrieved; workbook claims/labels not automatically endorsed',
                                           'elapsed_seconds': time.perf_counter() - started})
                    except (httpx.HTTPError, ValueError, ImportError) as exc:
                        write(source, {'status': 'capture_failed', 'error': str(exc)[:400]})

    def write(source, result):
        result = {'evidence_id': source['evidence_id'], 'url': source['url'],
                  'captured_at_utc': datetime.now(timezone.utc).isoformat(), **result}
        (output / (source['evidence_id'].split('#')[0] + '.json')).write_text(json.dumps(result, indent=2), encoding='utf-8')
        print(source['evidence_id'], result['status'], flush=True)

    await asyncio.gather(*(host_capture(host, entries) for host, entries in hosts.items()))
    return [json.loads(p.read_text(encoding='utf-8')) for p in sorted(output.glob('*.json'))]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sources', type=Path)
    parser.add_argument('--output', type=Path, required=True, help='Ignored runtime raw-capture directory')
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    results = asyncio.run(capture(json.loads(args.sources.read_text(encoding='utf-8')), args.output))
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(results, indent=2) + '\n', encoding='utf-8')
    print('Captured', len(results), 'source verification outcomes')


if __name__ == '__main__':
    main()
