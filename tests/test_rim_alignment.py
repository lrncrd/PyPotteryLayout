"""Rim (diameter) lines found and aligned across a grid row. Run: python tests/test_rim_alignment.py (or pytest)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PIL import Image, ImageDraw

import backend_logic as bl


def drawing(rim_y, size=(1000, 600), mode='RGB', gap=0, tilt=0, ornament_above=False):
    """A pot sketch: a profile on the left, the rim line at rim_y (optionally broken or tilted), stippling."""
    img = Image.new(mode, size, (255, 255, 255, 0) if mode == 'RGBA' else 'white')
    d = ImageDraw.Draw(img)
    ink = (0, 0, 0, 255) if mode == 'RGBA' else 'black'
    if rim_y is not None:
        if gap:
            d.line([(50, rim_y), (500, rim_y)], fill=ink, width=3)
            d.line([(500 + gap, rim_y), (950, rim_y)], fill=ink, width=3)
        else:
            d.line([(50, rim_y), (950, rim_y + tilt)], fill=ink, width=3)
    d.line([(60, rim_y or 100), (200, 550)], fill=ink, width=8)  # profile
    for x in range(600, 900, 9):  # stippling: many dots in a row are not a line
        for y in range(300, 500, 9):
            d.point((x, y), fill=ink)
    if ornament_above:  # a handle or spout drawn above the rim, narrower than the pot
        d.arc([400, 20, 600, 180], 0, 180, fill=ink, width=3)
    return img


def test_find_rim_line():
    assert abs(bl.find_rim_line(drawing(120)) - 120) <= 2
    assert abs(bl.find_rim_line(drawing(120, gap=8)) - 120) <= 2  # line broken by the scan or the axis
    assert abs(bl.find_rim_line(drawing(120, tilt=6)) - 123) <= 5  # slightly tilted scan
    assert abs(bl.find_rim_line(drawing(250, ornament_above=True)) - 250) <= 2  # not the spout above
    assert abs(bl.find_rim_line(drawing(120, mode='RGBA')) - 120) <= 2  # transparent PNG (PyPotteryTrace)
    assert bl.find_rim_line(drawing(None)) is None  # fragment without rim
    assert bl.find_rim_line(Image.new('RGB', (300, 200), 'white')) is None


def test_grid_row_puts_rims_on_one_level():
    data = [{'img': drawing(y, size=(400, h)), 'name': f'{i}.png'} for i, (y, h) in enumerate([(40, 300), (150, 300), (None, 200)])]
    for d in data:
        d['rim_y'] = bl.find_rim_line(d['img'])
    for align, expected in ((True, 150 - 40), (False, 0)):
        page = bl.place_images_grid(data, (1400, 800), (1, 3), 20, 10, align_rims=align)[0][0]
        rims = [bl.find_rim_line(page.crop((x, 0, x + 400, 800))) for x in (90, 500)]
        assert rims[0] == rims[1] if align else rims[1] - rims[0] == 150 - 40, (align, rims, expected)


if __name__ == '__main__':
    test_find_rim_line()
    test_grid_row_puts_rims_on_one_level()
    print('ok')
