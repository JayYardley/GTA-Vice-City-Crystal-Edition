"""One press in, one press out: the Display page's row going live opens Crystal Config; closing it sends one B."""
import sys, struct, capstone
from menu_harness import *
from unicorn.x86_const import *
src = open('test_p90.py').read()
a = src.index('HEAP = 0x30000000'); b = src.index('def u16(')
xbe = open(sys.argv[1], 'rb').read(); cs = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
def tgt(e, at): return int(next(cs.disasm(bytes(e.uc.mem_read(at, 5)), at)).op_str, 16)
exec(src[a:b])
n_ok = 0
def check(name, cond, detail=''):
    global n_ok
    assert cond, (name, detail); n_ok += 1; print('PASS', name)
log = []
def fresh():
    e = game(); scene(e)
    entry = tgt(e, 0x5D50F6)
    e.fn[0x5D5D47] = lambda e: log.append(('post', e.r32(0x5D4070)))
    def button(e):                                          # the menu's button routine ends in ret 4
        sp = e.reg(UC_X86_REG_ESP); back = e.r32(sp)
        log.append(('button', e.reg(UC_X86_REG_EDX), e.reg(UC_X86_REG_EAX), e.r32(sp + 4)))
        e.uc.reg_write(UC_X86_REG_ESP, sp + 4); e.w32(sp + 4, back)
    e.fn[0x1832E8] = button
    e.w8(0x600FF0, 0); e.w8(0x600FF1, 0)
    return e, entry
def frame(e, entry, live=1, popup=0, page=(6, 6), row=0x28):
    log.clear(); e.w32(0x5D4080, live); e.w32(0x5D4230, popup); e.w32(0x5D4410, row); e.w32(0x5A5218, page[0]); e.w32(0x5A521C, page[1]); e.w32(0x5D4070, 0)
    e.call(entry, max_ins=20000)
    return list(log)
OPEN = [('post', 4)]; IDLE = [('post', 0)]; BACK = [('button', 5, 0x5A4B68, 0x80), ('post', 0)]
e, en = fresh()
check('page not live yet: nothing pressed', [frame(e, en, live=0) for _ in range(3)] == [IDLE] * 3)
r = frame(e, en); check('first live frame presses A', r == OPEN, r)
check('open: nothing more', [frame(e, en, popup=1) for _ in range(5)] == [IDLE] * 5 and frame(e, en, popup=2) == IDLE)
r = frame(e, en); check('closed: one B to the menu', r == BACK, r)
check('... only one, while the page lingers', [frame(e, en) for _ in range(20)] == [IDLE] * 20)
check('page left', [frame(e, en, live=0) for _ in range(12)] == [IDLE] * 12)
check('entering again opens again', frame(e, en) == OPEN)
e, en = fresh(); frame(e, en)
check('if it will not open, no B and no second try: the page is the player\'s', [frame(e, en) for _ in range(20)] == [IDLE] * 20)
e, en = fresh(); frame(e, en); frame(e, en, popup=1)
check('a short gap after closing does not reopen', frame(e, en, live=0) == IDLE and frame(e, en) == BACK)
e, en = fresh(); frame(e, en); frame(e, en, popup=1)
check('page gone with it open: no B', frame(e, en, live=0, page=(0, 6)) == IDLE and frame(e, en, live=0, page=(0, 0)) == IDLE)
check('... and the next visit starts fresh', frame(e, en) == OPEN)
e, en = fresh()
check('other rows, other pages: nothing', frame(e, en, row=0x2A) == IDLE and frame(e, en, page=(3, 3)) == IDLE)
e, en = fresh(); scene(e, 0x99)
check('a mod menu of its own: nothing', frame(e, en) == IDLE)
# ---------------------------------------------------------------- Start: from Crystal Config straight back to the game
NOW, WAS = 0x44108C, 0x4410BA
class L(list): pass
STATE, st = 0x600E00, L()
def start(popup=2, now=1, was=0, open_=1, paused=1, credits=0, busy=0):
    e, en = fresh(); frame(e, en); frame(e, en, popup=1)
    st.clear()
    e.fn[0x5E7CCB] = lambda e: st.append('flush')
    def save(e):                                            # stdcall: one argument, taken off by the callee
        sp = e.reg(UC_X86_REG_ESP); back = e.r32(sp); st.append('save'); e.uc.reg_write(UC_X86_REG_ESP, sp + 4); e.w32(sp + 4, back)
    e.fn[0x183851] = save
    def reset(e): st.append(('popup reset', e.reg(UC_X86_REG_EAX))); e.w32(0x5D4230, 0)
    e.fn[0x5D52EB] = reset
    e.fn[0x18928B] = lambda e: e.uc.reg_write(UC_X86_REG_EAX, STATE)
    e.fn[0x1853B5] = lambda e: (st.append(('end menu', e.reg(UC_X86_REG_ECX))), e.w8(0x5A4BB4, 0))
    e.w8(0x5A4BB4, open_); e.w8(0x5A4BD9, paused); e.w8(0x5A4BFC, credits); e.w32(STATE + 0x10, 0)
    e.uc.mem_write(NOW, struct.pack("<h", now)); e.uc.mem_write(WAS, struct.pack("<h", was))
    if busy: e.call(0x620E2D, args=(0,))                   # ctl_capture: waiting for a new button
    st.after = frame(e, en, popup=popup)
    return e, en


e, en = start()
check('Start with it open: saved, popup dropped, the menu ended as Resume ends it',
      st == ['save', 'flush', ('popup reset', 0), ('end menu', 0x5A4B68)], st)
check('... with the game\'s own pause delay, and nothing pressed after it', e.r32(STATE + 0x10) == 10 and st.after == IDLE
      and frame(e, en) == IDLE, st.after)
frame(e, en, live=0, page=(0, 0))
check('... and the next visit starts fresh', frame(e, en) == OPEN)
for name, kw in (('still opening', dict(popup=1)), ('Start not down', dict(now=0)), ('Start held from before', dict(was=1)),
                 ('menu already gone', dict(open_=0)), ('front end, not paused', dict(paused=0)), ('credits rolling', dict(credits=1)),
                 ('Start cancelling a button capture', dict(busy=1))):
    start(**kw); check('nothing: ' + name, st == [], st)

# ---------------------------------------------------------------- against the game's own opening code, A not held
def real(pad=0, frames=0):
    e = game(); scene(e); entry = tgt(e, 0x5D50F6)
    for a, v in ((0x5D4080, 1), (0x5D4070, 0), (0x5D4074, pad), (0x5D4410, 0x28), (0x5D4230, 0), (0x5D4418, 0x2D0),
                 (0x5D4414, 0x500), (0x5D441C, 0x3C), (0x5D408C, 0), (0x5A5218, 6), (0x5A521C, 6)):
        e.w32(a, v)
    e.w8(0x600FF0, 0); e.w8(0x600FF1, 0)
    ret = lambda v: (lambda e: e.uc.reg_write(UC_X86_REG_EAX, v))
    e.fn[0x5D56C2] = ret(1)                                  # the row check
    e.fn[0x5D851A] = ret(1); e.fn[0x5D8F4B] = ret(1)         # the popup's resources
    e.fn[tgt(e, 0x5D5E90)] = ret(1)                          # filling in the new popup
    e.fn[0x5D52EB] = ret(0)
    e.call(entry, max_ins=40000)
    first = e.r32(0x5D4230)
    if frames:                      # later frames as the game's reader leaves them once A is up
        for _ in range(frames):
            e.w32(0x5D4080, 1); e.w32(0x5D4070, 0); e.w32(0x5D4074, 0); e.w32(0x5D407C, 0)
            e.call(entry, max_ins=40000)
        return e.r32(0x5D4230)
    return first
check('the game itself opens Crystal Config on the first live frame, with no button held', real() == 1, real())
check('... and with A still held from the press before', real(0x10) == 1, real(0x10))
check('... and it stays up, ready for input, over the next frames', real(frames=3) == 2, real(frames=3))
print('ALL PASS', n_ok)
