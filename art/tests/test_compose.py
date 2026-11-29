"""Tests of the compose step with made-up arrays. They need no Blender and no render."""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import compose_layers as cl
from town_config import COMPOSE


def crop(value=40, h=40, w=60):
    return np.full((h, w, 3), value, dtype=np.int16)


class ComposeTests(unittest.TestCase):
    def test_light_layer_of_equal_crops_is_all_black(self):
        self.assertEqual(int(cl.light_layer(crop(), crop()).max()), 0)

    def test_light_layer_of_a_brighter_square_gives_the_square_minus_the_floor(self):
        on = crop()
        on[10:20, 15:30] += 50
        layer = cl.light_layer(on, crop())
        self.assertTrue((layer[10:20, 15:30] == 50 - COMPOSE['light_floor']).all())
        layer[10:20, 15:30] = 0
        self.assertEqual(int(layer.max()), 0)

    def test_light_layer_does_not_wrap_around_where_the_on_crop_is_darker(self):
        on = crop(10).astype(np.uint8)
        off = crop(200).astype(np.uint8)
        self.assertEqual(int(cl.light_layer(on, off).max()), 0)

    def test_object_layer_of_a_changed_square_has_full_alpha_inside_and_none_far_outside(self):
        on = crop()
        on[10:20, 15:30] = 200
        layer = cl.object_layer(on, crop())
        self.assertEqual(layer.shape[2], 4)
        self.assertTrue((layer[10:20, 15:30, 3] == 255).all())
        self.assertEqual(int(layer[35, 55, 3]), 0)
        self.assertEqual(int(layer[35, 55, :3].max()), 0)
        self.assertTrue((layer[10:20, 15:30, :3] == 200).all())

    def test_trim_moves_x_and_y_by_the_right_values(self):
        on = crop()
        on[10:20, 15:30] += 50
        frames, box = cl.trim([cl.light_layer(on, crop())], [100, 200, 60, 40])
        self.assertEqual(box, [115, 210, 15, 10])
        self.assertEqual(frames[0].shape[:2], (10, 15))

    def test_trim_of_an_empty_layer_returns_nothing(self):
        self.assertEqual(cl.trim([cl.light_layer(crop(), crop())], [0, 0, 60, 40]), (None, None))

    def test_an_object_that_touches_the_crop_border_fails_the_edge_check(self):
        on = crop()
        on[0:40, 0:20] = 200
        share = cl.edge_share(cl.cut_light(on, crop(), 'source-over'), [100, 200, 60, 40], (960, 540))
        self.assertGreater(share, COMPOSE['edge_touch_max'])

    def test_a_change_at_the_edge_level_does_not_fail_the_edge_check(self):
        weak = crop() + COMPOSE['edge_level']
        for blend in ('lighter', 'source-over'):
            self.assertEqual(cl.edge_share(cl.cut_light(weak, crop(), blend), [100, 200, 60, 40], (960, 540)), 0.0)
            self.assertEqual(cl.edge_share(cl.cut_light(weak + 1, crop(), blend), [100, 200, 60, 40], (960, 540)), 1.0)

    def test_a_side_on_the_canvas_edge_is_not_part_of_the_edge_check(self):
        on = crop()
        on[14:26, 0:10] = 200
        mask = cl.cut_light(on, crop(), 'source-over')
        self.assertEqual(cl.edge_share(mask, [0, 200, 60, 40], (960, 540)), 0.0)
        self.assertGreater(cl.edge_share(mask, [5, 200, 60, 40], (960, 540)), 0.0)

    def test_taper_fades_each_open_side_and_keeps_a_side_on_the_canvas_edge(self):
        ramp = cl.taper((40, 60), [0, 200, 60, 40], (960, 540), 4)
        self.assertEqual(float(ramp[20, 0]), 1.0)                # the left side is the canvas edge
        self.assertEqual(float(ramp[20, 59]), 0.0)
        self.assertEqual(float(ramp[20, 57]), 0.5)
        self.assertEqual(float(ramp[0, 30]), 0.0)
        self.assertEqual(float(ramp[20, 30]), 1.0)

    def test_fade_scales_the_light_of_a_light_layer_and_the_alpha_of_an_object_layer(self):
        ramp = cl.taper((40, 60), [100, 200, 60, 40], (960, 540), 4)
        light = cl.fade(np.full((40, 60, 3), 100, dtype=np.uint8), ramp)
        self.assertEqual((int(light[20, 0, 0]), int(light[20, 2, 0]), int(light[20, 30, 0])), (0, 50, 100))
        thing = cl.fade(np.full((40, 60, 4), 200, dtype=np.uint8), ramp)
        self.assertEqual((int(thing[20, 0, 3]), int(thing[20, 2, 3]), int(thing[20, 30, 3])), (0, 100, 200))
        self.assertEqual((int(thing[20, 0, 0]), int(thing[20, 2, 0])), (0, 200))      # no color where alpha is 0

    def test_sheet_of_24_frames_of_10_by_20_has_7_columns_and_4_rows(self):
        self.assertEqual(cl.sheet_grid(24, 10, 20), (7, 4))
        frames = [np.full((20, 10, 3), i, dtype=np.uint8) for i in range(24)]
        pixels, cols, rows = cl.sheet(frames)
        self.assertEqual((pixels.shape, cols, rows), ((80, 70, 3), 7, 4))
        self.assertTrue((pixels[20:40, 30:40] == 10).all())      # frame 10: column 3, row 1

    def test_a_loop_whose_sheet_is_too_large_keeps_each_second_frame(self):
        frames = [np.full((20, 10, 3), i, dtype=np.uint8) for i in range(24)]
        self.assertEqual(cl.thin_out(frames, limit=80)[1], 1)
        kept, step = cl.thin_out(frames, limit=60)
        self.assertEqual((step, len(kept), int(kept[1][0, 0, 0])), (2, 12, 2))

    def test_stacking_a_light_layer_on_its_off_crop_gives_the_on_crop_within_the_floor(self):
        rng = np.random.default_rng(1)
        off = rng.integers(0, 120, (40, 60, 3)).astype(np.int16)
        on = np.clip(off + rng.integers(0, 100, (40, 60, 3)), 0, 255).astype(np.int16)
        layer = cl.light_layer(on, off)
        stacked = np.clip(off + layer.astype(np.int16), 0, 255)
        self.assertLessEqual(int(np.abs(stacked - on).max()), COMPOSE['light_floor'])

    def test_image_path_uses_the_lot_folder_and_lower_case(self):
        self.assertEqual(cl.image_path(dict(id='News.SM_Beacon.green', lot='News', kind='status_lamp')),
                         'layers/news/sm_beacon.green.png')
        self.assertEqual(cl.image_path(dict(id='Line.Wide.B_News-P_News.blue', lot='Street', kind='line')),
                         'layers/street/wide.b_news-p_news.blue.png')


if __name__ == '__main__':
    unittest.main()
