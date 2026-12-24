import sys, struct
from PIL import Image, ImageDraw, ImageFont
exec(open('test_cheats.py').read().split('# ---------------------------------------------------------------- opening and closing')[0])
WID = [struct.unpack('<h', bytes(Emu(xbe).uc.mem_read(0x2C48D8 + 0x1A4 + 2 * i, 2)))[0] for i in range(96)]
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf'
def backdrop(W, H):
    im = Image.new('RGB', (W, H))
    d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=(int(120 + 90 * t), int(150 - 30 * t), int(200 - 90 * t)) if t < .55 else (int(80 - 30 * t), int(76 - 30 * t), int(84 - 30 * t)))
    return im.convert('RGBA')
def render(ops, W, H, squeeze=1.0):
    im = backdrop(W, H)
    S = 2
    layer = im.resize((W * S, H * S))
    texts = [o for o in ops if o[0] == 't']
    for o in ops:
        if o[0] == 'r':
            over = Image.new('RGBA', layer.size)
            ImageDraw.Draw(over).rectangle([o[1] * S, o[2] * S, o[3] * S - 1, o[4] * S - 1], fill=o[5])
            layer.alpha_composite(over)
    for _, x, y, sx, sy, col, align, s in texts:
        w = sum(WID[ord(c) - 32] for c in s) * sx
        if align == 'r': x -= w
        if align == 'c': x -= w / 2
        f = ImageFont.truetype(FONT, int(16 * sy * S))
        for c in s:
            adv = WID[ord(c) - 32] * sx
            box = f.getbbox(c)
            gw = max(1, int(f.getlength(c)) + 2)
            g = Image.new('RGBA', (gw, int(22 * sy * S) + 4))
            ImageDraw.Draw(g).text((0, 0), c, font=f, fill=col)
            tw = max(1, int(min(adv * S * 1.02, f.getlength(c) * 1.15)))
            g = g.resize((max(1, int(gw * tw / max(1, f.getlength(c)))), g.height))
            layer.alpha_composite(g, (int(x * S), int(y * S)))
            x += adv
    return layer.resize((W, H), Image.LANCZOS).convert('RGB')

CARS = {130 + i: ('k%02d' % i, t, n) for i, (n, t) in enumerate(
    [('Admiral', 0), ('Banshee', 0), ('BF Injection', 0), ('Blista Compact', 0), ('Bobcat', 0), ('Caddy', 0), ('Cheetah', 0), ('Comet', 0),
     ('Cuban Hermes', 0), ('Deluxo', 0), ('Esperanto', 0), ('FBI Washington', 0), ('Hotring Racer', 0), ('Hotring Racer', 0), ('Infernus', 0),
     ('Sabre Turbo', 0), ('Stinger', 0), ('PCJ 600', 5), ('Predator', 1)])}
DOWN, A, Bk, L3, R3 = 9, 18, 19, 20, 21
def scene(path, W, H, squeeze):
    g = G(W=W, H=H, squeeze=squeeze); g.models(CARS); g.frame(); g.frame(L3, R3); g.frame()
    shots = [render(g.ops, W, H)]
    g.enter('Vehicles'); g.enter('Cars')
    for _ in range(13): g.tap(DOWN)
    shots.append(render(g.ops, W, H))
    g.tap(Bk); g.tap(Bk); g.enter('People'); g.goto('People attack you'); shots.append(render(g.ops, W, H))
    g.tap(Bk); g.enter('World'); g.goto('Green lights'); shots.append(render(g.ops, W, H))
    sheet = Image.new('RGB', (W * 2 + 8, H * 2 + 8), (0, 0, 0))
    for i, s in enumerate(shots): sheet.paste(s, ((i % 2) * (W + 8), (i // 2) * (H + 8)))
    sheet.save(path)
scene('cheat_480.png', 640, 480, 1.0)

def cal_scene(path, W, H):
    g = G(W=W, H=H); g.wf(0x5D4438, 1.0)
    ST = STACK + 0x10100; g.e.w32(ST, 2); g.ops = []
    g.e.call(S['cheat_popup_entry'], args=(ST, 0x1234), max_ins=3000000)
    render(g.ops, W, H).save(path)
cal_scene('cheat_cal_720.png', 1280, 720)
