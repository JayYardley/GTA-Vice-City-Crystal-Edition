"""The game's own HUD ring code (0x11B288..0x11B526) run for real, then the N."""
import sys, struct, math
exec(open('/tmp/w/test_radar.py').read().split("# geometry measured")[0])
for W, H in ((640, 480), (1280, 720)):
    m = M(); seen = []
    m.w32(0x2C090C, W); m.w32(0x2C0908, H)
    ebp = STACK - 0x800; m.u.reg_write(UC_X86_REG_EBP, ebp); m.u.reg_write(UC_X86_REG_ESP, ebp - 0x200)
    m.u.reg_write(UC_X86_REG_EBX, 0)
    m.w32(ebp - 0x200, 0)
    m.w32(0x519B20, m.stock_tex())
    raster_at = []
    m.u.hook_add(UC_HOOK_CODE, lambda uc, a, s, _: raster_at.append((m.states.get(1), [struct.unpack('<ffffIff', uc.mem_read(0x39BC38 + i * 0x1C, 0x1C)) for i in range(4)])), None, begin=0x12EEA6, end=0x12EEA6)
    try:
        m.u.emu_start(0x11B288, 0x11B526, count=20_000_000)
    except UcError as e:
        print('stopped', e, hex(m.reg(UC_X86_REG_EIP))); continue
    check(m.reg(UC_X86_REG_EIP) == 0x11B526 and m.reg(UC_X86_REG_ESP) == ebp - 0x200 + 0, 'HUD code runs through, stack level (%x)' % (m.reg(UC_X86_REG_ESP) - (ebp - 0x200)))
    check(len(raster_at) == 2 and all(r == raster_at[0][0] and r != m.stock_ras for r, _ in raster_at), 'both passes draw our ring')
    for r, v in raster_at:
        xs = [p[0] for p in v]; ys = [p[1] for p in v]
        print(W, H, 'quad x %.1f..%.1f y %.1f..%.1f colour %08X' % (min(xs), max(xs), min(ys), max(ys), v[0][4]))
    xs = [p[0] for p in raster_at[1][1]]; ys = [p[1] for p in raster_at[1][1]]
    cx, cy, rx, ry = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, (max(xs) - min(xs)) / 2, (max(ys) - min(ys)) / 2
    m.draws = []; m.north(cx, cy - ry + 6)
    v = m.draws[1][1]
    print('   crystal x %.1f..%.1f y %.1f..%.1f' % (min(p[0] for p in v), max(p[0] for p in v), min(p[1] for p in v), max(p[1] for p in v)))
print('%d passed, %d failed' % (P, F))
