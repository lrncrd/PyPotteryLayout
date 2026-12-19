"""With the margin border on, no text touches it. Run: python tests/test_border_padding.py (or pytest)."""
import io
import os
import sys
import tempfile
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PIL import Image, ImageDraw

import app

MARGIN, STRIP = 50, 15  # no ink allowed in the STRIP px inside the border


def test_texts_stay_away_from_the_border():
    app.app.config.update(UPLOAD_FOLDER=tempfile.mkdtemp(), OUTPUT_FOLDER=tempfile.mkdtemp())
    client = app.app.test_client()
    images = []
    for i in range(4):
        drawing = Image.new('RGB', (400, 300), 'white')
        ImageDraw.Draw(drawing).ellipse([50, 50, 350, 250], outline='black', width=4)
        images.append((io.BytesIO(), f'v{i}.png'))
        drawing.save(images[i][0], 'PNG')
        images[i][0].seek(0)
    client.post('/api/upload-images', data={'images': images})
    client.post('/api/upload-metadata', data={'metadata': (io.BytesIO(b'id,US\nv0,1\nv1,1\nv2,193\nv3,193\n'), 'm.csv')})
    for mode in ('grid', 'puzzle'):
        for position in ('top_left', 'top_right', 'bottom_left', 'bottom_right'):
            for size in (18, 60):
                r = client.post('/api/preview', json={
                    'mode': mode, 'pageSize': '1200x1600', 'showMarginBorder': True, 'marginPx': MARGIN, 'sortBy': 'US',
                    'showPrimarySortHeader': True, 'pageBreakOnPrimaryChange': True, 'primaryBreakType': 'divider',
                    'tablePosition': position, 'tableFontSize': size}).get_json()
                page = Image.open(io.BytesIO(client.get(r['preview_urls'][0]).data)).convert('L')
                near, far = MARGIN + 5, MARGIN + STRIP
                w, h = page.size
                for strip in ((near, near, far, h - near), (w - far, near, w - near, h - near),
                              (near, near, w - near, far), (near, h - far, w - near, h - near)):
                    assert page.crop(strip).getextrema()[0] > 128, (mode, position, size, strip)


def test_plate_number_bottom_right_goes_above_the_scale_bar():
    """The plate number at bottom right used to be written over the '5 cm' of the scale bar."""
    bar_img, bar_svg = app.backend_logic.create_scale_bar(5, 118, 1)
    page = app.inject_svg_overlay('<svg></svg>', scale_bar_data=bar_svg, page_width=1200, page_height=1600, margin=50,
                                  table_num_data={'number': 1, 'position': 'bottom_right', 'size': 18, 'prefix': 'Tav.'})
    bar_top = 1600 - 50 - bar_svg['height']
    plate = next(t for t in ET.fromstring(page).iter('text') if t.text == 'Tav. 1')
    plate_baseline = float(plate.get('y'))
    assert plate_baseline < bar_top, (plate_baseline, bar_top)


if __name__ == '__main__':
    test_texts_stay_away_from_the_border()
    test_plate_number_bottom_right_goes_above_the_scale_bar()
    print('ok')
