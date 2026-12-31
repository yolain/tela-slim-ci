"""Build the public download index from published GitHub release metadata."""
import json
import os
from pathlib import Path
import re
import subprocess

TAG = re.compile(r'v\d+\.\d+\.\d+|\d{4}-\d\d-\d\d(?:-\d{6})?|build-(?:[0-9a-f]{7}|\d{8}-\d{6})')
PACKAGE = re.compile(r'tela-slim-(?:v\d+\.\d+\.\d+-)?(?:\d{8}-\d{6}|[0-9a-f]{7})-(cu128|cu134)-sm(86|89|120)\.(?:tar\.xz|zip)')
EXPECTED = {(cuda, sm) for cuda in ('cu128', 'cu134') for sm in ('86', '89', '120')}


def catalog(releases, required=''):
    rows = {}
    for r in releases:
        tag = r['tag_name']
        if r['draft'] or r['prerelease'] or not TAG.fullmatch(tag):
            continue
        assets = []
        variants = set()
        for a in r['assets']:
            match = PACKAGE.fullmatch(a['name'])
            if not match:
                continue
            if (a['state'] != 'uploaded' or a['size'] <= 0 or
                    not re.fullmatch('sha256:[a-f0-9]{64}', a.get('digest') or '')):
                raise ValueError(f'Unverified asset in {tag}')
            variants.add(match.groups())
            assets.append({k: a[k] for k in ('name', 'size', 'digest', 'browser_download_url')})
        if variants != EXPECTED or len(assets) != len(EXPECTED):
            raise ValueError(f'Incomplete or duplicate variants in {tag}')
        row = {k: r[k] for k in ('tag_name', 'name', 'published_at', 'html_url', 'draft', 'prerelease')}
        row['assets'] = sorted(assets, key=lambda a: a['name'])
        rows[tag] = row
    if required and required not in rows:
        raise ValueError(f'Missing expected release {required}')
    return sorted(rows.values(), key=lambda r: r['published_at'], reverse=True)


if __name__ == '__main__':
    endpoint = f"repos/{os.environ['GITHUB_REPOSITORY']}/releases?per_page=100"
    pages = json.loads(subprocess.check_output(['gh', 'api', '--paginate', '--slurp', endpoint]))
    rows = catalog((r for page in pages for r in page), os.getenv('REQUIRED_TAG'))
    Path('releases.json').write_text(json.dumps(rows, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(f'{len(rows)} releases, {sum(len(r["assets"]) for r in rows)} packages')
