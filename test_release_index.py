import unittest
from release_index import catalog, EXPECTED


def release(tag, date, **fields):
    label = (tag + '-' if tag.startswith('v') else '') + '20261231-122241'
    assets = [dict(name=f'tela-slim-{label}-{cuda}-sm{sm}.tar.xz',
                   size=12, state='uploaded', digest='sha256:' + 'a'*64,
                   browser_download_url='https://example.org/package') for cuda, sm in EXPECTED]
    return dict(tag_name=tag, name=tag, html_url='', published_at=date,
                draft=False, prerelease=False, assets=assets, **fields)


class CatalogTest(unittest.TestCase):
    def test_order_and_filter(self):
        old = release('v0.6.3', '2026-12-30')
        old['assets'].append({'name': 'manifest.json'})
        new = release('2026-12-31', '2026-12-31')
        rows = catalog([old, new, dict(old, draft=True, tag_name='v0.6.5'),
                        dict(old, prerelease=True, tag_name='v0.6.4')])
        self.assertEqual([r['tag_name'] for r in rows], ['2026-12-31', 'v0.6.3'])
        self.assertEqual(len(rows[1]['assets']), 6)

    def test_bad_publication_does_not_replace_index(self):
        row = release('v0.6.3', '2026-12-30')
        with self.assertRaises(ValueError):
            catalog([row], 'v0.6.4')
        row['assets'][0]['digest'] = None
        with self.assertRaises(ValueError):
            catalog([row])
        row['assets'].pop(0)
        with self.assertRaises(ValueError):
            catalog([row])

    def test_display_notes(self):
        body = ('## 本次更新\r\n\r\n- 修复 `--extend` [#677](https://example.org/1)\r\n'
                '- [fix: support \\[CUDA\\]](https://example.org/2)\r\n'
                '\r\n[查看全部 2 条提交](https://example.org/diff)\n\n构建说明')
        row = catalog([release('v0.6.4', '2027-01-01', body=body)])[0]
        self.assertEqual(row['body'], body)
        self.assertEqual(row['changelog'], '• 修复 --extend #677\n• fix: support [CUDA]')

    def test_missing_and_rebuilt_notes(self):
        for body, expected in [(None, ''), ('## 本次更新\n\n重新构建\n\n2026-12-31 · Windows x64 非官方构建', '重新构建')]:
            row = catalog([release('2026-12-31', '2026-12-31', body=body)])[0]
            self.assertEqual(row['changelog'], expected)

    def test_english_highlights(self):
        body = "## What's new\n\n- Added support\n\n[View 39 commits since upstream v0.6.3](https://example.org)\n\n---\n\nDetails"
        self.assertEqual(catalog([release('2026-12-31', '2026-12-31', body=body)])[0]['changelog'], '• Added support')
