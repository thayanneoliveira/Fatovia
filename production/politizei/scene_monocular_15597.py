"""Exact Annex A of Lei 15.597/2026 in an illustrative service counter."""
import hashlib
import math
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw
from .hybrid2d import W, H, CREAM, GREEN, INK, PALE, TEAL, box, circle, ease, label, line, person

SCRIPT = 'ca0641712c9ed2fa1c1e6f46faa15e11630241cdde915765430b39a5f4221f75'
ASSET_SHA256 = '442e29a449018c921086b803713884d50252b9ca102019f7d624a037298e9639'
ASSET = Path(__file__).resolve().parents[2] / 'assets/reel/lei-15597-dou-anexo-a.png'


@lru_cache(maxsize=4)
def official_sign(width):
    from io import BytesIO
    raw = ASSET.read_bytes()
    if hashlib.sha256(raw).hexdigest() != ASSET_SHA256:
        raise ValueError('official Lei 15.597 signage asset changed')
    with Image.open(BytesIO(raw)) as original:
        if original.size != (1390, 1079) or original.mode != 'RGB':
            raise ValueError('official annex geometry changed')
        return original.resize((width, round(width * original.height / original.width)),
                               Image.Resampling.LANCZOS)


def make_official_scene(plan):
    if plan['script_sha256'] != SCRIPT or set(plan['visuals']) != {'fila', 'placa', 'contexto', 'balcao', 'cidade'}:
        raise ValueError('official annex scene belongs to this reviewed episode only')
    signs = {w: official_sign(w) for w in (330, 365, 420, 460)}
    def scene(t, kind, dt):
        # Neutral, fictional service counter. No logo of a real service is shown.
        img = Image.new('RGB', (W, H), '#e6e8d9')
        d = ImageDraw.Draw(img)
        d.rectangle((0, 1110, W, H), fill='#c5cdbd')
        for x in range(-340, 1650, 270):
            line(d, [(540, 1110), (x, H)], '#bdc5b6', 3)
        box(d, (56, 428, 442, 1030), '#c9d9c9', 17, '#697f73', 4)
        box(d, (74, 451, 423, 1008), '#dce5d7', 12)
        line(d, [(245, 452), (245, 1008)], '#bccdc0', 6)
        sign_center = {'contexto': 685, 'balcao': 295}.get(kind, 764)
        box(d, (sign_center-257, 492, sign_center+257, 579), GREEN, 15)
        label(d, 'ATENDIMENTO', sign_center, 535, 480, 46, CREAM)
        if kind != 'fila' or t >= 3.25:
            width = {'placa': 420, 'contexto': 460, 'balcao': 330}.get(kind, 365)
            sign = signs[width]
            x, y = round(sign_center - width / 2), (607 if kind == 'contexto' else 620)
            box(d, (x-14, y-14, x+width+14, y+sign.height+14), '#f8f5e9', 12, '#74867c', 4)
            img.paste(sign, (x, y))
        # Floor-level adult proportions, no eye covering or disability cue beyond the actual sign.
        # A short approach and hand movement are in-scene rather than zooming the caption.
        approach = ease(dt / 2.7)
        if kind == 'fila':
            x = 262 + 121 * approach
            person(d, x, 702, 1.59, '#a96e50', '#376e64', '#392d2b', dt,
                   'walk' if dt < 2.7 else 'wait', adult_proportions=True)
        else:
            # The move continues into the explanation then settles at the counter.
            x = (762 if kind == 'balcao' else 218 if kind == 'contexto' else 250) + 49 * approach
            hand = (x + 113 + 60 * ease(dt / 2), 939 - 18 * math.sin(min(dt, 3) * math.pi / 3))
            person(d, x, 705, 1.58, '#a96e50', '#376e64', '#392d2b', dt,
                   'consider', hand=hand, adult_proportions=True)
        box(d, (550, 982, 1080, 1324), TEAL, 13, GREEN, 5)
        box(d, (528, 969, 1080, 1007), '#253c35', 9)
        line(d, [(563, 1254), (1050, 1254)], PALE, 4)

        return img
    return scene
