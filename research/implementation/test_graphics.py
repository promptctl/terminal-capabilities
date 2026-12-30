"""Challenge a graphics decision and its recorded receiver separately."""
from base64 import b64decode, b64encode
from copy import deepcopy
import zlib
import unittest

from graphics_read import compare, load, read


class Graphics(unittest.TestCase):
    def test_retained(self):
        for result in ('E163c','E163d'):
            self.assertTrue(all(read(load(result)).values()))

    def test_reasons_and_results_are_independent(self):
        saved = load('E163c')
        saved['cases']['kittens'][1]['correct'] = dict(id=72,code='OK',result='ok')
        saved['cases']['sixels'][2]['placement']['kind'] = 'preview'
        saved['cases']['parts'][-1]['plan']['operation']='image.iterm.single'
        tested = read(saved)
        self.assertFalse(tested['kitty attribution quiet'])
        self.assertFalse(tested['sixel filter'])
        self.assertFalse(tested['inline joined'])

    def test_raster_and_failed_controls(self):
        sixel, kitty, inline = (load(name) for name in ('E72','E73d','E74'))
        cases = load('E163c')['cases']
        broken = deepcopy(sixel)
        broken['trials'][3]['rows'][1]['pixels']=broken['trials'][3]['rows'][0]['pixels']
        self.assertFalse(compare(cases, broken, kitty, inline)['sixel fixed'])
        kitty['runs']['direct']['child']['quiet']['scrolled']['quartz']['marker']=[0,0,255]
        with self.assertRaisesRegex(ValueError,'independent Kitty raster excluded'):
            compare(cases,sixel,kitty,inline)

    def test_moved_tile_with_equal_pixel_counts(self):
        sixel, kitty, inline = (load(name) for name in ('E72','E73d','E74'))
        six = sixel['trials'][0]
        for row in six['rows'][1:-1]:
            rgba = zlib.decompress(b64decode(row['pixels']))
            width = row['width'] * 4
            moved = b''.join(rgba[i+width-192:i+width] + rgba[i:i+width-192] for i in range(0,len(rgba),width))
            row['pixels'] = b64encode(zlib.compress(moved)).decode()
        self.assertFalse(compare(load('E163c')['cases'], sixel, kitty, inline)['sixel enabled'])
