"""Redraw the worn glyphs of font1 as clean shapes, in the same place and at the same size (512x512 atlas)."""
import numpy as np, cv2
from txd import decode

ROWS = {5: {11: '\u2665', 13: '$', 14: '[', 15: ']'},          # heart and money sign
        9: '0123456789:abcde', 10: 'fghijklmnopqrstu', 11: 'vwxyz\u00e0\u00e1\u00e2\u00e4\u00e6\u00e7\u00e8\u00e9\u00ea\u00eb\u00ec',
        12: '\u00ed\u00ee\u00ef\u00f2\u00f3\u00f4\u00f6\u00f9\u00fa\u00fb\u00fc\u00df\u00f1\u00bf\'.'}
CH = 40                                                   # cell is 32 x 40

def clean(cell):
    """cell: alpha of one glyph. returns the redrawn alpha"""
    pad = 4
    big = cv2.resize(np.pad(cell, pad).astype(np.float32), None, fx=8, fy=8, interpolation=cv2.INTER_CUBIC)
    m = (big >= 128).astype(np.uint8) * 255
    m = cv2.medianBlur(m, 13)                             # knocks off ragged bumps, leaves the slots open
    cs, hier = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    if hier is None: return cell
    outer = [c for c, h in zip(cs, hier[0]) if h[3] < 0 and cv2.contourArea(c) > 64 * 3]
    # the median filter removes all the wear, so what is still enclosed is part of the letter
    inner = [c for c, h in zip(cs, hier[0]) if h[3] >= 0 and cv2.contourArea(c) > 64 * 2]
    out = np.zeros_like(m)
    poly = lambda c: cv2.approxPolyDP(c, 4.0, True)       # straight edges (half an atlas pixel)
    for c in outer: cv2.fillPoly(out, [poly(c)], 255)
    for c in inner: cv2.fillPoly(out, [poly(c)], 0)
    out = cv2.resize(out, None, fx=.125, fy=.125, interpolation=cv2.INTER_AREA)
    return out[pad:-pad, pad:-pad]

def redraw(a):
    out = a.copy()
    for row, chars in ROWS.items():
        for col in (chars if isinstance(chars, dict) else range(len(chars))):
            y0, y1, x0 = row * CH - 2, min(row * CH + CH - 2, 512), col * 32
            out[y0:y1, x0:x0+32] = clean(a[y0:y1, x0:x0+32])
    return out
