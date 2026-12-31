"""Summarize paginated object sizes without logging object names or credentials."""
import json
import os
from pathlib import Path
import subprocess

variants = [f'{cuda}-sm{sm}' for cuda in ('cu128','cu134') for sm in ('86','89','120')]
totals = {v: 0 for v in variants}
total = cache = count = 0
token = None
while True:
    cmd = ['aws', 's3api', 'list-objects-v2', '--bucket', os.environ['R2_BUCKET'],
           '--endpoint-url', os.environ['R2_ENDPOINT'], '--no-paginate', '--output', 'json']
    if token:
        cmd.extend(['--continuation-token', token])
    result = subprocess.run(cmd, capture_output=True)
    if result.returncode:
        raise SystemExit('R2 listing failed. Check bucket permissions and endpoint.')
    page = json.loads(result.stdout)
    for item in page.get('Contents', []):
        size = item['Size']
        total += size
        if item['Key'].startswith('tela-slim/'):
            cache += size
            count += 1
            variant = item['Key'].split('/')[1]
            if variant in totals:
                totals[variant] += size
    if not page.get('IsTruncated'):
        break
    token = page['NextContinuationToken']

summary = ['## R2 cache usage', '', '| Variant | MB |', '|---|---:|']
summary += [f'| {v} | {n/1e6:.2f} |' for v, n in totals.items()]
summary += ['', f'Cache: **{cache/1e9:.4f} GB** ({count} objects).',
            f'Bucket: **{total/1e9:.4f} GB** ({total/1e8:.1f}% of 10 GB).',
            'Point-in-time storage only. Other buckets and monthly billing are excluded.']
print('\n'.join(summary))
Path(os.environ['GITHUB_STEP_SUMMARY']).write_text('\n'.join(summary))
if total >= 8_000_000_000:
    print('::warning::R2 bucket at or above 8 GB. Review retention before the next build.')
if not cache:
    raise SystemExit('No cache entries found under expected prefix')
