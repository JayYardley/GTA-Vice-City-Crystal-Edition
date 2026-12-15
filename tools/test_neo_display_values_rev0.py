"""Host-only fixture for the actual selection_bindings function.

Run: python tools/test_neo_display_values_rev0.py
No GDB, original XBE or Xbox is needed. Synthetic memory only.
For actual runtime candidates, source capture_neo_display_rev0.py
in attached GDB and use ce-neo-capture-values 44 hud-values.json
on the settled stock HUD row. Repeat on Radar (43), changing each
setting in the stock UI and keeping matching screenshots.
No visual remap or installed hook is qualified by this test.
"""
import ast
import struct
from pathlib import Path

source = Path(__file__).with_name('capture_neo_display_rev0.py').read_text(encoding='utf-8')
node = next(n for n in ast.parse(source).body
            if isinstance(n, ast.FunctionDef) and n.name == 'selection_bindings')
MAIN = 0x5A4B68
R, ROOT, SCENE, BASE, COUNT = 0x10000, 0x20000, 0x30000, 0x40000, 330
mem = {}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def word(a):
    return mem[a]


def raw(a, n):
    if n == 1:
        return bytes([word(a)])
    return struct.pack('<16I', *(word(a+i) for i in range(0, n, 4)))


def checked_list(table, count, stride):
    require(0 < count <= 4096 and word(table+4) == count and
            word(table+12) == stride, 'bad list')
    return word(table)


def child_snapshot(frame, index):
    return dict(resource=R, root=ROOT, scene=SCENE, child=BASE+index*0x110,
                count=COUNT, frame=frame, index=index)


def obj(a):
    mem[a], mem[a+8] = 2, 4
    for i in range(0, 64, 4):
        mem[a+0x10+i] = i


def setup():
    mem.clear()
    mem[R+8], mem[0x90000], mem[0x90004], mem[0x9000c] = 0x90000, ROOT, 67, 60
    for off, idx, count, current, child in [(0x108,1,3,2,20),(0x110,2,2,0,21)]:
        rec, table, keys = ROOT+idx*60, 0x91000+idx*0x100, 0xa0000+idx*0x100
        mem[MAIN+off], mem[MAIN+off+4] = rec+4, 0x1234
        mem[rec+4], mem[table], mem[table+4], mem[table+12] = table, keys, count, 8
        mem[rec+0x14] = keys+current*8
        mem[rec+0x18] = 0 if current == count-1 else keys+(current+1)*8
        mem[rec+0x1c] = keys+(count-1)*8
        mem[rec+0x20], mem[rec+0x34], mem[rec+0x38] = BASE+child*0x110, 0, child
        obj(mem[rec+0x20])
    for i in (303,304,310,311):
        obj(BASE+i*0x110)
    mem[0x440E7C] = mem[MAIN+0x8C] = 2
    mem[0x440E7A] = mem[MAIN+0x90] = 1


# Extract the actual function, without registering GDB commands on the host.
exec(compile(ast.Module(body=[node], type_ignores=[]), '<selection_bindings>', 'exec'))


def run():
    return selection_bindings(child_snapshot(44,7), word, raw, checked_list, child_snapshot)


def main():
    setup()
    result = run()
    assert result['radar']['direct_root_child'] == 20
    assert result['hud']['direct_root_child'] == 21
    assert result['radar_consistent'] and result['hud_consistent']
    assert [c['index'] for c in result['label_candidates']] == [303,304,310,311]
    mem[0x440E7A] = 0
    assert not run()['hud_consistent']
    setup()
    mem[ROOT+2*60+0x20] = 0xb0000
    obj(0xb0000)
    assert run()['hud']['direct_root_child'] is None
    for address, value in [(MAIN+0x108,ROOT+4),(MAIN+0x110,ROOT+60+4),
                           (MAIN+0x108,ROOT+60+8),(ROOT+60+0x14,0),
                           (ROOT+60+0x18,1),(ROOT+60+0x1c,0),
                           (ROOT+60+4,0),(ROOT+60+0x20,1)]:
        setup()
        mem[address] = value
        try:
            run()
        except ValueError:
            pass
        else:
            raise AssertionError(hex(address))
    setup()

    def bad_child(frame, index):
        child = child_snapshot(frame,index)
        if index == 304:
            child['child'] += 4
        return child
    try:
        selection_bindings(child_snapshot(44,7), word, raw, checked_list, bad_child)
    except ValueError:
        pass
    else:
        raise AssertionError('wrong candidate identity accepted')
    print('PASS: matching values, nested scenes, inconsistent HUD, 8 invalid bindings, candidate mismatch')


if __name__ == '__main__':
    main()
