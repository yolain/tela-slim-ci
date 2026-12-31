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
