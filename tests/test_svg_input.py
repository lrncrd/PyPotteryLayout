"""SVG drawings as input. Run: python tests/test_svg_input.py (or pytest).

The pixels of an SVG are drawn by the browser (rasterizeSvg in app.js): here a blank image stands in for them."""
import io
import os
import sys
import tempfile
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PIL import Image

import app
import backend_logic as bl

NS = 'xmlns="http://www.w3.org/2000/svg"'
# Same class name and same clip id in both drawings, as two exports of the same program have
DRAWING = ('<svg ' + NS + ' viewBox="0 0 100 50"><defs><style>.cls-1{fill:#c00;}</style>'
           '<clipPath id="c"><rect width="50" height="50"/></clipPath></defs>'
           '<rect class="cls-1" clip-path="url(#c)" width="100" height="50"/></svg>')


def png(size):
    buffer = io.BytesIO()
    Image.new('RGB', size, 'white').save(buffer, 'PNG')
    buffer.seek(0)
    return buffer


def load(*drawings, pixels_per_cm=118):
    with tempfile.TemporaryDirectory() as folder:
        for i, (text, size) in enumerate(drawings):
            path = os.path.join(folder, f'{i}.svg')
            with open(path, 'w', encoding='utf-8') as f:
                f.write(text)
            with open(path + '.raster', 'wb') as f:
                f.write(png(size).getvalue())
        return bl.load_images_with_info(folder, pixels_per_cm=pixels_per_cm)


def test_size_px_is_one_to_one_and_mm_follows_the_scale():
    px, mm = load((DRAWING, (100, 50)), (f'<svg {NS} width="20mm" height="10mm"/>', (236, 118)), pixels_per_cm=50)
    assert px['img'].size == (100, 50) and mm['img'].size == (100, 50)  # 2 x 1 cm at 50 px/cm
    assert [round(float(v)) for v in mm['svg'].get('viewBox').split()] == [0, 0, 76, 38]  # 20 x 10 mm in CSS px


def test_svg_export_keeps_vectors_apart():
    data = bl.scale_images(load((DRAWING, (100, 50)), (DRAWING, (100, 50))), 2)
    _, pages = bl.place_images_grid(data, (500, 200), (1, 2), 10, 10)
    page = app.inject_svg_overlay(pages[0], show_margin_border=True, page_width=500, page_height=200, margin=10)
    assert '<image' not in page
    assert page.count('stroke-width="2"') == 1  # the overlay goes on the page, not in every drawing
    drawings = ET.fromstring(page).findall('{http://www.w3.org/2000/svg}svg')
    assert [(d.get('width'), d.get('height')) for d in drawings] == [('200', '100')] * 2
    for i in (0, 1):
        for name in (f'.d{i}-cls-1{{fill:#c00;}}', f'class="d{i}-cls-1"', f'id="d{i}-c"', f'url(#d{i}-c)'):
            assert page.count(name) == 1, name


def test_bad_svg_is_reported_at_upload():
    app.app.config['UPLOAD_FOLDER'] = tempfile.mkdtemp()
    good = io.BytesIO(DRAWING.encode())
    r = app.app.test_client().post('/api/upload-images', data={
        'images': [(io.BytesIO(b'not an svg'), 'bad.svg'), (good, 'good one.svg'), (io.BytesIO(DRAWING.encode()), 'no pixels.svg')],
        'svg_rasters': [(png((9, 9)), 'bad.svg'), (png((100, 50)), 'good one.svg')]}).get_json()
    assert [f['name'] for f in r['files']] == ['good_one.svg'] and len(r['errors']) == 2, r


if __name__ == '__main__':
    for name, test in list(globals().items()):
        if name.startswith('test_'):
            test()
            print('ok', name)
