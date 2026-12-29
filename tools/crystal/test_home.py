"""PAL/JPN builds: saves in the disc's own title folder keep the running data's layout.  usage: test_home.py <built.xbe>
(run through port/run11.py with the target's environment)"""
import sys, struct, json
exec(open('/tmp/w/test_saveui.py').read().split('# ---- signing')[0])
home = S['home_list']
g = G()
built = g.e.r8(home)
check('the build names its own list', built in (1, 2), built)
for data in (0, 1):
    g = G(data); g.run('newgame_stub')
    check('1.%d data: a new game belongs to the disc\'s own list' % data, g.e.r8(S['game_list']) == built - 1, g.e.r8(S['game_list']))
BUF, SIZE = STACK + 0x40000, STACK + 0x40000 + 0x9000
for data, size in enumerate((0x8620, 0x8628)):
    g = G(data); g.e.w8(S['view'], built - 1)
    block = b'SCR\0' + P32(size + 0x200) + P32(size) + bytes(range(256)) * ((size + 0x200) // 256 + 1)
    g.e.uc.mem_write(BUF, block[:size + 0x200]); g.e.w32(SIZE, 0x1234)
    g.run('save_retarget', args=(BUF, SIZE), pop=False) if False else g.e.call(S['save_retarget'], args=(BUF, SIZE), max_ins=4000000)
    check('1.%d data saved to the disc\'s own list is not converted' % data,
          bytes(g.e.uc.mem_read(BUF, size + 0x200)) == block[:size + 0x200] and g.e.r32(SIZE) == 0x1234 and g.e.r8(S['game_list']) == built - 1)
print('ALL PASS', n_ok)
