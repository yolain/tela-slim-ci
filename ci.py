import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import zipfile

sha = os.environ['SHA']
short = sha[:7]
label = os.environ['LABEL']
date = dt.datetime.now(dt.timezone.utc).isoformat()
up = 'https://github.com/sfumato-ai/tela'
tree = f'{up}/tree/{sha}'
versions = {'cu128': '12.8', 'cu134': '13.4'}


def variant(cuda, sm):
    major = versions[cuda][:2]
    return dict(cuda=cuda, sm=sm, filename=f'tela-slim-{label}-{cuda}-sm{sm}.zip',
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
under LGPL 2.1 or later. Source: ffmpeg-5.1.tar.bz2 in this release.
Patch: {tree}/native/third_party/ffmpeg_gazer
Build: {tree}/scripts/build_codec_gazer.sh
""")
    shutil.make_archive(v['filename'][:-4], 'zip', stage)


def gh(*args):
    return subprocess.check_output(['gh', *args], text=True).strip()


def publish():
    variants = []
    for cuda in versions:
        for sm in ('86', '89', '120'):
            v = variant(cuda, sm)
            p = Path(v['filename'])
            with zipfile.ZipFile(p) as z:
                for name in ['LICENSE', 'NOTICE.txt', 'bin/tela.exe', 'bin/tela.dll',
                             'licenses/THIRD_PARTY_NOTICES.txt', 'licenses/ffmpeg_gazer-LICENSE.LGPL-2.1']:
                    if not z.getinfo(name).file_size:
                        raise ValueError(name)
                if any(re.search('(?:cublaslt|cudart)64_', n, re.I) for n in z.namelist()):
                    raise ValueError(p)
                info = z.read('BUILD_INFO.txt').decode().splitlines()
                if not {f'SHA={sha}', f'SM={sm}', f'CUDA={cuda}'}.issubset(info):
                    raise ValueError(f'Wrong package metadata in {p}')
                if z.read('LICENSE') != Path('LICENSE').read_bytes():
                    raise ValueError('Review upstream LICENSE change')
            v.update(size=p.stat().st_size, sha256=hashlib.sha256(p.read_bytes()).hexdigest())
            variants.append(v)
    Path('manifest.json').write_text(json.dumps(dict(sha=sha, tag=os.environ['TAG'], label=label, date=date, variants=variants), indent=2))
    old = os.getenv('PREVIOUS')
    changes = f'Initial snapshot [{short}]({up}/commit/{sha})'
    if old:
        diff = f'{old}...{sha}'
        pages = json.loads(gh('api', '--paginate', '--slurp',
                              f'repos/sfumato-ai/tela/compare/{diff}?per_page=100'))
        commits = [c for page in pages for c in page['commits']]
        changes = f'[{len(commits)} commits]({up}/compare/{diff})\n' + '\n'.join(
            f"- [{c['sha'][:7]}]({c['html_url']})" for c in commits)
    tag = os.environ['TAG']
    kind = f'Tela {tag} (unofficial)' if tag.startswith('v') else 'Main snapshot'
    notes = f"""{kind} · {label}
Unofficial Windows x64 build of [{sha}]({up}/commit/{sha}) · {date}
[Build workflow](https://github.com/{os.environ['GITHUB_REPOSITORY']}/commit/{os.environ['GITHUB_SHA']})
No affiliation with or endorsement by Sfumato AI or ScrapeGraphAI.
SM 86/89/120 × cu128 (12.8) or cu134 (13.4). Supply CUDA DLLs separately.
Model weights excluded. Obtain them under their respective licenses.
[BSL 1.1]({up}/blob/{sha}/LICENSE) permits qualifying personal/non-commercial use,
accredited academic or nonprofit research/education and qualifying entities
with Total Finances below USD 1M, subject to exclusions and conditions.
Other production use requires a commercial license (contact in LICENSE).
FFmpeg 5.1 source attached, [patch]({tree}/native/third_party/ffmpeg_gazer)
and [build script]({tree}/scripts/build_codec_gazer.sh).

{changes}"""
    Path('notes.md').write_text(notes[:120000])
    src = 'ffmpeg-5.1.tar.bz2'
    subprocess.run(['curl', '-fsSL', '--retry', '4', 'https://ffmpeg.org/releases/'+src, '-o', src], check=True)
    if hashlib.sha256(Path(src).read_bytes()).hexdigest() != '32b56fb01ce90d452958ae25e91c9564abf49ed5453c127bec23c63e530aa8fa':
        raise ValueError(src)
    files = [v['filename'] for v in variants] + [src, 'manifest.json']
    tags = gh('release', 'list', '--limit', '1000', '--json', 'tagName', '--jq', '.[].tagName').splitlines()
    if tag in tags:
        gh('release', 'upload', tag, *files, '--clobber')
        gh('release', 'edit', tag, '--notes-file', 'notes.md', '--draft=false', '--latest')
    else:
        gh('release', 'create', tag, *files,
           '--title', f'{kind} · {label}', '--latest', '--notes-file', 'notes.md')


if __name__ == '__main__':
    {'pack': pack, 'publish': publish}[sys.argv[1]]()
