import unittest
from select_build import choose


def commit(sha, title):
    return {'sha': sha, 'commit': {'message': title}}


class Selection(unittest.TestCase):
    def test_interval(self):
        for head, age, expected in [('a', 90000, None), ('b', 86399, None), ('b', 86400, ('b', ''))]:
            self.assertEqual(choose('a', head, [commit(head, 'feat: release gate')],
                                    {}, set(), age, False, None), expected)

    def test_priority(self):
        commits = [commit('b', 'chore(release): bump TELA_VERSION to 0.6.3 (#624)'),
                   commit('c', 'version change'), commit('d', 'other')]
        def pick(published, head='d', age=0):
            return choose('a', head, commits, {'c': 'v0.6.4'}, set(published), age,
                          False, {'b': 'v0.6.3', 'c': 'v0.6.4'}.get)
        self.assertEqual(pick([]), ('b', 'v0.6.3'))
        self.assertEqual(pick(['v0.6.3']), ('c', 'v0.6.4'))
        both = ['v0.6.3', 'v0.6.4']
        self.assertIsNone(pick(both, 'c', 90000))
        self.assertEqual(pick(both, 'd', 90000), ('d', ''))

    def test_mismatch(self):
        with self.assertRaises(ValueError):
            choose('a', 'b', [commit('b', 'release')], {'b': 'v0.6.3'},
                   set(), 0, False, lambda _: 'v0.6.2')
