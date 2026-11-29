"""Tests of the line graph. They need no Blender and no model files."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import town_graph
from town_config import ROBOT_LOTS, STATION_LOTS


class GraphTests(unittest.TestCase):
    def count(self, key, width):
        return len([x for x in town_graph.GRAPH[key] if x['width'] == width])

    def test_counts_match_the_plan(self):
        self.assertEqual(self.count('edges', 'wide'), 27)
        self.assertEqual(self.count('edges', 'thin'), 21)
        self.assertEqual(self.count('bends', 'wide'), 8)
        self.assertEqual(self.count('bends', 'thin'), 12)

    def test_no_id_twice_inside_one_width(self):
        for width in ('wide', 'thin'):
            ids = [x['id'] for x in town_graph.items(width)]
            self.assertEqual(len(ids), len(set(ids)))

    def test_each_route_starts_and_ends_at_the_right_node(self):
        edges = {(e['width'], e['id']): e for e in town_graph.GRAPH['edges']}
        tables = town_graph.routes()

        def ends(width, ids):
            only = [edges[(width, i)] for i in ids if (width, i) in edges]
            first, last = only[0], only[-1]
            return {first['a'], first['b']}, {last['a'], last['b']}

        self.assertEqual(sorted(tables['robot']), ['0', '1', '2', '3', '4'])
        for bay, lots in tables['robot'].items():
            self.assertEqual(sorted(lots), sorted(ROBOT_LOTS))
            for lot, ids in lots.items():
                start, end = ends('wide', ids)
                self.assertIn(f'P_Hub{bay}', start)
                self.assertIn(f'P_{lot}', end)
        self.assertEqual(sorted(tables['data_in']), sorted(STATION_LOTS))
        for lot, ids in tables['data_in'].items():
            start, end = ends('thin', ids)
            self.assertTrue(any(n.startswith('X_') for n in start))
            self.assertIn(f'D_{lot}', end)
        self.assertEqual(sorted(tables['data_out']), sorted(x for x in STATION_LOTS if x != 'Agency'))
        for lot, ids in tables['data_out'].items():
            start, end = ends('thin', ids)
            self.assertIn(f'D_{lot}', start)
            self.assertIn('D_Agency', end)

    def test_each_route_id_is_an_edge_or_a_bend(self):
        tables = town_graph.routes()
        wide = {x['id'] for x in town_graph.items('wide')}
        thin = {x['id'] for x in town_graph.items('thin')}
        for lots in tables['robot'].values():
            for ids in lots.values():
                self.assertTrue(set(ids) <= wide)
        for table in (tables['data_in'], tables['data_out']):
            for ids in table.values():
                self.assertTrue(set(ids) <= thin)

    def test_route_from_bay_0_to_agency_holds_no_edge_of_lower_street(self):
        lower = {e['id'] for e in town_graph.GRAPH['edges']
                 if e['width'] == 'wide' and e['kind'] == 'street' and all(p[1] < 10 for p in e['points'])}
        self.assertEqual(len(lower), 5)
        self.assertFalse(lower & set(town_graph.route('wide', 'P_Hub0', 'P_Agency')))

    def test_route_from_bay_4_to_news_turns_at_both_middle_junctions(self):
        ids = town_graph.route('wide', 'P_Hub4', 'P_News')
        self.assertIn('J_c7r5.SW', ids)
        self.assertIn('J_c7r0.NE', ids)

    def test_a_branch_holds_two_curves(self):
        for e in town_graph.GRAPH['edges']:
            self.assertEqual(len(e.get('curves', [])), 2 if e['kind'] == 'branch' else 0)


if __name__ == '__main__':
    unittest.main()
