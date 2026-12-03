#!/usr/bin/env python3
"""Make the Google Play feature graphic (1024x500) and the 512x512 store icon
from the app's own icon (mobile/assets/icon.png). Needs Pillow and the Inter
font (falls back to DejaVu Sans).
Usage: python3 make-play-graphics.py <output dir>
"""
import os
import sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ICON = os.path.join(HERE, '..', '..', 'assets', 'icon.png')
OUT = sys.argv[1] if len(sys.argv) > 1 else '.'
os.makedirs(OUT, exist_ok=True)


def font(names, size):
    for n in names:
        for d in ('/usr/share/fonts/opentype/inter', '/usr/share/fonts/truetype/dejavu',
                  '/Library/Fonts', '/System/Library/Fonts/Supplemental'):
            p = os.path.join(d, n)
            if os.path.exists(p):
                return ImageFont.truetype(p, size)
    return ImageFont.load_default()


icon = Image.open(ICON).convert('RGB')

# 512x512 Play icon: same artwork as the app icon.
icon.resize((512, 512), Image.LANCZOS).save(os.path.join(OUT, 'icon.png'))

# Feature graphic: the brain-and-fork mark from the icon, the name, one line.
W, H = 1024, 500
w, h = icon.size
fg = Image.new('RGB', (W, H), icon.getpixel((int(w * 0.20), int(h * 0.14))))  # icon's own background
mark = icon.crop((int(w * 0.20), int(h * 0.14), int(w * 0.80), int(h * 0.72)))  # mark only, no wordmark
mark = mark.resize((340, int(340 * mark.height / mark.width)), Image.LANCZOS)
fg.paste(mark, (70, (H - mark.height) // 2))

d = ImageDraw.Draw(fg)
title = font(['Inter-Bold.otf', 'DejaVuSans-Bold.ttf'], 74)
line = font(['Inter-Medium.otf', 'DejaVuSans.ttf'], 34)
x = 460
d.text((x, 150), 'SavoryMind', font=title, fill=(17, 24, 39))
for i, t in enumerate(['Bookings, menu margins,', 'reviews and staff for', 'your restaurant']):
    d.text((x, 250 + i * 46), t, font=line, fill=(75, 85, 99))
fg.save(os.path.join(OUT, 'featureGraphic.png'))
print('wrote', os.path.join(OUT, 'icon.png'), os.path.join(OUT, 'featureGraphic.png'))
