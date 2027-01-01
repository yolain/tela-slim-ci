import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import bz2
import lzma
import tarfile
import time

sha = os.environ['SHA']
short = sha[:7]
label = os.environ['LABEL']
date = dt.datetime.now(dt.timezone.utc).isoformat()
up = 'https://github.com/sfumato-ai/tela'
tree = f'{up}/tree/{sha}'
versions = {'cu128': '12.8', 'cu134': '13.4'}


def variant(cuda, sm):
    major = versions[cuda][:2]
    return dict(cuda=cuda, sm=sm, filename=f'tela-slim-{label}-{cuda}-sm{sm}.tar.xz',
                runtime=[f'{lib}64_{major}.dll' for lib in ('cublasLt', 'cudart')])


def pack():
    v = variant(os.environ['CUDA_TAG'], os.environ['SM'])
    root = Path('tela')
    stage = root/'stage'
    third = root/'native/third_party'
    for p in stage.rglob('*'):
        if p.is_file():
            print(p, p.stat().st_size)
            if p.name in ('tela_w4a4.dll', 'tela_w4a4.lib'):
                p.unlink()
                continue
            if p.suffix.lower() == '.dll' and not re.fullmatch(
                    r'tela.dll|av(codec|format|util)-[0-9]+\.dll', p.name):
                raise ValueError(p)
            if p.stat().st_size > 10*1024**2 and p.name not in ('tela.dll', 'tela.exe'):
                raise ValueError(f'Review large file: {p}')
    for lib in ('avcodec', 'avformat', 'avutil'):
        [dll] = (stage/'bin').glob(lib+'-*.dll')
    report = subprocess.run([str((stage/'bin/tela.exe').resolve()), 'doctor', '--json'], cwd=stage,
                            capture_output=True)
    print(report.stdout, report.stderr)
    data = json.loads(report.stdout)
    if (report.returncode not in (0, 1) or not data['media']['codec_gazer']
            or data['build']['cuda_toolkit'] != versions[v['cuda']]):
        raise ValueError('Doctor failed')
    shutil.copy(root/'LICENSE', stage)
    licenses = stage/'licenses'
    licenses.mkdir()
    shutil.copy("Apache-2.0.txt", licenses)
    shutil.copy(root/'THIRD_PARTY_NOTICES.txt', licenses)
    for p in third.glob('*/LICENSE*'):
        shutil.copy(p, licenses/(p.parent.name+'-'+p.name))
    info = f"SHA={sha}\nUTC={date}\nCUDA={v['cuda']}\nSM={v['sm']}\nRuntime={','.join(v['runtime'])}\n"
    (stage/'BUILD_INFO.txt').write_text(info)
    (stage/'NOTICE.txt').write_text(f"""Unofficial build of {up}, no affiliation or endorsement.
{info}See LICENSE and licenses/THIRD_PARTY_NOTICES.txt for CUTLASS, nlohmann/json,
utf8proc, Qwen tokenizer and other notices. CUDA runtimes supplied separately.
FFmpeg 5.1 avcodec, avformat and avutil are replaceable shared libraries
under LGPL 2.1 or later. Source: ffmpeg-5.1.tar.xz in this release.
Patch: {tree}/native/third_party/ffmpeg_gazer
Build: {tree}/scripts/build_codec_gazer.sh
""")
    archive(stage, v['filename'])


def archive(stage, filename):
    # Keep both PE binaries within the same dictionary to share CUDA code.
    filters = [dict(id=lzma.FILTER_LZMA2, preset=4, dict_size=256 << 20)]
    with lzma.open(filename, 'wb', filters=filters) as stream:
        with tarfile.open(fileobj=stream, mode='w|') as tar:
            for path in sorted(stage.iterdir()):
                tar.add(path, arcname=path.name)


def test_archive():
    v = variant(os.environ['CUDA_TAG'], os.environ['SM'])
    with tarfile.open(v['filename'], 'r:xz') as tar:
        tar.extractall('verify', filter='data')

    def inventory(root):
        return {p.relative_to(root): hashlib.sha256(p.read_bytes()).digest()
                for p in root.rglob('*') if p.is_file()}

    if inventory(Path('tela/stage')) != inventory(Path('verify')):
        raise ValueError('Extracted files differ')


def verify(p, sm, cuda):
    required = {'LICENSE', 'NOTICE.txt', 'BUILD_INFO.txt', 'bin/tela.exe', 'bin/tela.dll',
                'licenses/THIRD_PARTY_NOTICES.txt', 'licenses/ffmpeg_gazer-LICENSE.LGPL-2.1'}
    with tarfile.open(p, 'r:xz') as tar:
        for item in tar:
            name = item.name
            if (not (item.isfile() or item.isdir()) or name.startswith('/') or '..' in name.split('/')
                    or ':' in name or chr(92) in name or re.search('(?:cublaslt|cudart)64_', name, re.I)):
                raise ValueError(name)
            if name in required:
                if not item.isfile() or not item.size:
                    raise ValueError(name)
                required.remove(name)
            if name == 'BUILD_INFO.txt':
                info = tar.extractfile(item).read().decode().splitlines()
                if not {f'SHA={sha}', f'SM={sm}', f'CUDA={cuda}'}.issubset(info):
                    raise ValueError(f'Wrong package metadata in {p}')
            if name == 'LICENSE' and tar.extractfile(item).read() != Path('LICENSE').read_bytes():
                raise ValueError('Review upstream LICENSE change')
    if required:
        raise ValueError(required)


def gh(*args):
    return subprocess.check_output(['gh', *args], text=True).strip()


def release_notes(old, highlights=None):
    # PREVIOUS comes from the preceding slim release's manifest, not HEAD^.
    if not old:
        releases = json.loads(gh('api', '--paginate', '--slurp',
                                 'repos/sfumato-ai/tela/releases?per_page=100'))
        stable = sorted((r for page in releases for r in page
                         if not r['draft'] and not r['prerelease']
                         and re.fullmatch(r'v\d+\.\d+\.\d+', r['tag_name'])),
                        key=lambda r: r['published_at'], reverse=True)
        for r in stable:
            tag = r['tag_name']
            status = gh('api', f'repos/sfumato-ai/tela/compare/{tag}...{sha}?per_page=1',
                        '--jq', '.status')
            if status == 'ahead':
                old = tag
                break
    if old == sha:
        changes = 'Rebuilt from the same upstream commit. No source changes.'
    elif not old:
        changes = 'First slim build. No earlier upstream release was found.'
    else:
        diff = f'{old}...{sha}'
        pages = json.loads(gh('api', '--paginate', '--slurp',
                              f'repos/sfumato-ai/tela/compare/{diff}?per_page=100'))
        if pages[0]['status'] != 'ahead':
            raise ValueError('Invalid release comparison range')
        commits = [c for page in pages for c in page['commits']]
        base = f'upstream {old}' if old.startswith('v') else f'the previous slim build (`{old[:7]}`)'
        count = len(commits)
        link = f"[View {count} {'commit' if count == 1 else 'commits'} since {base}]({up}/compare/{diff})"
        lines = []
        recent = list(reversed(commits))
        picks = []
        for kind in ('feat', 'fix', 'perf'):
            match = next((c for c in recent if re.match(kind + r'[(!:]', c['commit']['message'])), None)
            if match:
                picks.append(match)
        picks.extend(c for c in recent if c not in picks)
        for c in picks[:3]:
            title = c['commit']['message'].partition('\n')[0].strip() or c['sha'][:7]
            title = re.sub(r'([\\\[\]<>])', r'\\\1', title[:110])
            lines.append(f"- [{title}]({up}/commit/{c['sha']})")
        changes = (highlights or '\n'.join(lines)) + '\n\n' + link
    return f"""## What's new

{changes}

---

{date[:10]} · [Upstream `{short}`]({up}/commit/{sha}) · Unofficial Windows x64 build · cu128 / cu134 · SM 86 / 89 / 120

CUDA runtimes and model weights are not included. [BSL 1.1]({up}/blob/{sha}/LICENSE) permits qualifying personal, noncommercial academic and nonprofit use, and production use below USD 1M in Total Finances, subject to exclusions. Other production use requires a commercial license."""


def publish():
    started = time.monotonic()
    def mark(message):
        print(f'[{time.monotonic()-started:.1f}s] {message}', flush=True)

    variants = []
    for cuda in versions:
        for sm in ('86', '89', '120'):
            v = variant(cuda, sm)
            p = Path(v['filename'])
            mark(f'Verifying {p}')
            verify(p, sm, cuda)
            v.update(size=p.stat().st_size, sha256=hashlib.sha256(p.read_bytes()).hexdigest())
            variants.append(v)
    mark('Writing manifest and release notes')
    Path('manifest.json').write_text(json.dumps(dict(sha=sha, tag=os.environ['TAG'], label=label, date=date, variants=variants), indent=2))
    tag = os.environ['TAG']
    Path('notes.md').write_text(release_notes(os.getenv('PREVIOUS')), encoding='utf-8')
    mark('Downloading FFmpeg source')
    src = 'ffmpeg-5.1.tar.bz2'
    subprocess.run(['curl', '-fsSL', '--retry', '2', '--connect-timeout', '10', '--max-time', '60', 'https://ffmpeg.org/releases/'+src, '-o', src], check=True)
    if hashlib.sha256(Path(src).read_bytes()).hexdigest() != '32b56fb01ce90d452958ae25e91c9564abf49ed5453c127bec23c63e530aa8fa':
        raise ValueError(src)
    mark('Compressing verified FFmpeg source')
    with bz2.open(src, 'rb') as source, lzma.open('ffmpeg-5.1.tar.xz', 'wb') as target:
        shutil.copyfileobj(source, target)
    title = tag if tag.startswith('v') else tag[:10]
    files = [v['filename'] for v in variants] + ['ffmpeg-5.1.tar.xz', 'manifest.json']
    mark('Checking existing releases')
    tags = gh('release', 'list', '--limit', '1000', '--json', 'tagName', '--jq', '.[].tagName').splitlines()
    mark('Uploading assets')
    if tag in tags:
        gh('release', 'upload', tag, *files, '--clobber')
        gh('release', 'edit', tag, '--title', title, '--notes-file', 'notes.md', '--draft=false', '--latest')
    else:
        gh('release', 'create', tag, *files,
           '--title', title, '--latest', '--notes-file', 'notes.md')
    mark('Published')


if __name__ == '__main__':
    {'pack': pack, 'publish': publish, 'test': test_archive}[sys.argv[1]]()
