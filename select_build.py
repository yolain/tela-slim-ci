"""Choose at most one upstream commit per run, in main history order."""
import datetime as dt
import json
import os
from pathlib import Path
import re
import subprocess

UP = 'repos/sfumato-ai/tela'
VERSION = r'v\d+\.\d+\.\d+'
BUMP = re.compile(r'^chore\(release\):\s*bump TELA_VERSION to v?(\d+\.\d+\.\d+)(?:\s|$)', re.I)


def gh(*args):
    return subprocess.check_output(['gh', *args], text=True).strip()


def pages(path):
    return json.loads(gh('api', '--paginate', '--slurp', path))


def choose(previous, head, commits, tags, published, elapsed, force, read_version):
    for commit in commits:
        sha = commit['sha']
        title = commit['commit']['message'].splitlines()[0]
        bump = BUMP.match(title)
        version = tags.get(sha) or ('v'+bump[1] if bump else None)
        if not version:
            continue
        if version in published:
            if sha == head and not force:
                return None
            continue
        if version in tags.values() and tags.get(sha) != version:
            continue  # The tag is authoritative if it points at a later commit.
        if read_version(sha) != version:
            raise ValueError(f'Unexpected TELA_VERSION at {sha} for {version}')
        return sha, version
    if force or (head != previous and elapsed >= 86400):
        return head, ''
    return None


def read_version(sha):
    header = gh('api', '-H', 'Accept: application/vnd.github.raw+json',
                f'{UP}/contents/native/include/tela/version.h?ref={sha}')
    return 'v'+re.search(r'#define\s+TELA_VERSION\s+"([0-9.]+)"', header)[1]


def main():
    now = dt.datetime.now(dt.timezone.utc)
    releases = [r for page in pages(f"repos/{os.environ['GITHUB_REPOSITORY']}/releases?per_page=100")
                for r in page if not r['draft'] and not r['prerelease']]
    published = {r['tag_name'] for r in releases}
    last = max((r for r in releases if re.fullmatch(
        rf'build-(?:[0-9a-f]{{7}}|\d{{8}}-\d{{6}})|\d{{4}}-\d{{2}}-\d{{2}}(?:-\d{{6}})?|{VERSION}', r['tag_name'])),
        key=lambda r: r['published_at'], default=None)
    previous, elapsed = '', 86400
    if last:
        meta = json.loads(gh('release', 'download', last['tag_name'], '-p', 'manifest.json', '-O', '-'))
        previous = meta['sha']
        if not re.fullmatch('[0-9a-f]{40}', previous):
            raise ValueError('Invalid previous SHA')
        elapsed = (now - dt.datetime.fromisoformat(last['published_at'].replace('Z', '+00:00'))).total_seconds()
    head = gh('api', f'{UP}/commits/main', '--jq', '.sha')
    if not re.fullmatch('[0-9a-f]{40}', head):
        raise ValueError('Invalid upstream SHA')
    commits, tags = [], {}
    if previous and previous != head:
        diff = pages(f'{UP}/compare/{previous}...{head}?per_page=100')
        if diff[0]['status'] != 'ahead':
            raise ValueError('Upstream history diverged. Review before publishing.')
        commits = [c for page in diff for c in page['commits']]
        tags = {tag['commit']['sha']: tag['name'] for page in pages(f'{UP}/tags?per_page=100')
                for tag in page if re.fullmatch(VERSION, tag['name'])}
    selected = choose(previous, head, commits, tags, published, elapsed,
                      os.getenv('FORCE') == 'true', read_version)
    out = {'should_build': 'false'}
    if selected:
        sha, version = selected
        stamp = now.strftime('%Y%m%d-%H%M%S')
        day = now.date().isoformat()
        snapshot = day if day not in published else day + now.strftime('-%H%M%S')
        out.update(should_build='true', sha=sha, previous=previous,
                   tag=version or snapshot, label=f'{version}-{stamp}' if version else stamp)
    print(f'Previous {previous}, main {head}, elapsed {elapsed:.0f}s, decision {out}')
    Path(os.environ['GITHUB_OUTPUT']).write_text(''.join(f'{k}={v}\n' for k,v in out.items()))


if __name__ == '__main__':
    main()
