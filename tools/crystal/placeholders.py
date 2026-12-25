# stylised stand-ins for the readme's screenshots; replace each with a capture of the same name
import os, random
OUT = '/tmp/w/repo/docs/images'
FONT = "font-family='Segoe UI,Helvetica,Arial,sans-serif'"

def shard(cx, cy, s, rot, o):
    pts = [(0, -1.0), (0.38, -0.45), (0.3, 0.75), (0, 1.0), (-0.3, 0.75), (-0.38, -0.45)]
    p = ' '.join('%.0f,%.0f' % (cx + x * s, cy + y * s) for x, y in pts)
    return ("<g transform='rotate(%d %d %d)' opacity='%.2f'><polygon points='%s' fill='url(#gem)'/>"
            "<polyline points='%.0f,%.0f %.0f,%.0f %.0f,%.0f' fill='none' stroke='#f3d9ff' stroke-opacity='.45' stroke-width='2'/></g>"
            % (rot, cx, cy, o, p, cx, cy - s, cx, cy, cx, cy + s))

def card(name, title, sub, w=1600, h=900, split=None):
    r = random.Random(name)
    b = ["<svg xmlns='http://www.w3.org/2000/svg' width='%d' height='%d' viewBox='0 0 %d %d' role='img' aria-label='%s (image to come)'>" % (w, h, w, h, title),
         "<defs><linearGradient id='bg' x1='0' y1='0' x2='1' y2='1'><stop offset='0' stop-color='#14061f'/><stop offset='.55' stop-color='#3a1259'/><stop offset='1' stop-color='#7a1f63'/></linearGradient>"
         "<linearGradient id='gem' x1='0' y1='0' x2='1' y2='1'><stop offset='0' stop-color='#d9a6ff'/><stop offset='1' stop-color='#5b1f9e'/></linearGradient></defs>",
         "<rect width='%d' height='%d' rx='28' fill='url(#bg)'/>" % (w, h)]
    for side in (0, 1):
        for _ in range(5):
            x = r.randint(20, int(w * .17)); x = w - x if side else x
            b.append(shard(x, r.randint(int(h * .55), h - 40), r.randint(int(h * .07), int(h * .24)), r.randint(-35, 35), r.uniform(.25, .7)))
    b.append("<rect x='24' y='24' width='%d' height='%d' rx='16' fill='none' stroke='#ff7ad9' stroke-opacity='.55' stroke-width='3' stroke-dasharray='18 14'/>" % (w - 48, h - 48))
    mid = w / 2
    if split:
        b.append("<line x1='%d' y1='24' x2='%d' y2='%d' stroke='#ff7ad9' stroke-width='4'/>" % (mid, mid, h - 24))
        for k, t in enumerate(split):
            x = w * (.25 + .5 * k)
            b.append("<rect x='%d' y='56' width='360' height='62' rx='31' fill='#14061f' fill-opacity='.75' stroke='#d9a6ff' stroke-width='2'/>" % (x - 180))
            b.append("<text x='%d' y='98' text-anchor='middle' fill='#f3d9ff' font-size='32' %s>%s</text>" % (x, FONT, t))
    cy = h * .46
    plate = min(w * .72, 1100)
    b.append("<rect x='%d' y='%d' width='%d' height='210' rx='20' fill='#14061f' fill-opacity='.82'/>" % (mid - plate / 2, cy - 100, plate))
    b.append("<text x='%d' y='%d' text-anchor='middle' fill='#fff' font-size='72' font-weight='700' letter-spacing='3' %s>%s</text>" % (mid, cy - 8, FONT, title))
    b.append("<text x='%d' y='%d' text-anchor='middle' fill='#ff9be3' font-size='34' %s>%s</text>" % (mid, cy + 58, FONT, sub))
    b.append("<text x='%d' y='%d' text-anchor='middle' fill='#d9a6ff' fill-opacity='.8' font-size='26' letter-spacing='8' %s>IMAGE TO COME</text>" % (mid, h - 56, FONT))
    b.append('</svg>')
    open(os.path.join(OUT, name + '.svg'), 'w').write('\n'.join(b) + '\n')

card('hero', 'CRYSTAL EDITION', 'Grand Theft Auto: Vice City on the original Xbox', 1600, 700)
card('panorama', 'VICE CITY', 'Rooftop panorama', 1600, 520)
card('hd', 'NATIVE 720p', 'The same spot, side by side', split=('Stock 480p', 'Crystal 720p'))
card('world', 'RENDER DISTANCE', 'One rooftop view, two settings', split=('100%', '180%'))
card('hud', 'CRYSTAL HUD', 'Radar, weapon box, crosshair and counters', split=('Stock', 'Crystal'))
card('camera', 'MODERN CAMERA', 'Over-the-shoulder aiming')
card('cutscene', 'CUTSCENES', 'Even bars and boxed subtitles')
card('cheats', 'CHEAT MENU', 'Vehicles, skins, weather and more')
card('menu', 'CRYSTAL CONFIG', 'Every setting, in game')
card('modhub', 'MOD HUB', 'Pick a pack, restart, play')
