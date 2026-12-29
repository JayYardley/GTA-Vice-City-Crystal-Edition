#!/usr/bin/env python3
"""Link Rev0 native menu gates into separate caller-reserved RX/RW banks.

Build-time component, not a complete Crystal Config or playable test.
No retail XBE read, no inferred free-space address, no automatic installation.
"""
import argparse
import hashlib
import json
import struct
import subprocess
import tempfile
from pathlib import Path

PHYSICAL = (0x1830FE, 0x18311D, 0x183131, 0x183145, 0x183159,
            0x1831F1, 0x18320B, 0x18321F, 0x183233, 0x183247,
            0x18325B, 0x183279, 0x183292, 0x1832AB)
EXCLUDED = (0x184573, 0x184FB9, 0x18507F)
EVENTS = ((0x184AAC, 0x18557D, 'ce_rev0_display_radar_event'),
          (0x184AC5, 0x1855A1, 'ce_rev0_display_hud_event'))
ENTRY = 'ce_rev0_neo_input_gate'
STATE = ('ce_neo_owner', 'ce_neo_actions', 'ce_neo_display_event_policy')
CODE = (ENTRY, *(s for _, _, s in EVENTS))
PAGE = 4096
# Conservative Xbox virtual-address ceiling, not a RAM budget.
LIMIT = 0x4000000
NATIVE = Path(__file__).resolve().with_name('native')


def need(ok, message):
    if not ok:
        raise ValueError(message)


def call(site, target):
    return b'\xe8' + struct.pack('<i', target - site - 5)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def run(*args):
    return subprocess.check_output(args, stderr=subprocess.STDOUT, text=True)


def link(text_va, data_va, native=NATIVE):
    for va in (text_va, data_va):
        need(type(va) is int and 0x10000 <= va <= LIMIT-PAGE and
             va % PAGE == 0, 'Bank VA must be page-aligned and in range')
        need(all(not va <= s < va+PAGE for s in
                 (*PHYSICAL, *EXCLUDED, *(s for s, _, _ in EVENTS),
                  0x1832E8, 0x18557D, 0x1855A1)), 'Bank intersects native code')
    need(text_va != data_va, 'RX and RW banks must be separate pages')
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        objects = []
        for source in ('neo_input_gate_rev0.S', 'neo_display_event_rev0.S'):
            obj = t/(source+'.o')
            run('as', '--32', str(native/source), '-o', str(obj))
            objects.append(str(obj))
        elf = t/'gates.elf'
        script = t/'gates.ld'
        script.write_text('SECTIONS {\n'
                          f' .text {text_va:#x} : {{ *(.text) }}\n'
                          f' .data {data_va:#x} : {{ *(.data) }}\n'
                          ' .bss : { *(.bss) *(COMMON) }\n'
                          ' /DISCARD/ : { *(.note.GNU-stack) }\n'
                          ' ASSERT(SIZEOF(.text) <= 4096, "text overflow")\n'
                          ' ASSERT(SIZEOF(.data) == 12, "unexpected state")\n'
                          ' ASSERT(SIZEOF(.bss) == 0, "unexpected BSS")\n'
                          '}\n', encoding='ascii')
        run('ld', '-m', 'elf_i386', '-T', str(script), '--no-undefined',
            '-o', str(elf), *objects)
        symbols = {}
        for line in run('nm', '-g', '--defined-only', str(elf)).splitlines():
            address, kind, name = line.split()
            need(name not in symbols and name in (*CODE, *STATE),
                 'Unexpected global symbol: '+name)
            symbols[name] = (int(address,16), kind)
        need(set(symbols) == set((*CODE, *STATE)), 'Missing gate symbol')
        blobs = []
        for section in ('.text', '.data'):
            out = t/(section[1:]+'.bin')
            run('objcopy', '-O', 'binary', '-j', section, str(elf), str(out))
            blobs.append(out.read_bytes())
    text, data = blobs
    need(0 < len(text) <= PAGE and data == bytes(12), 'Invalid linked bank')
    for name in CODE:
        address, kind = symbols[name]
        need(kind == 'T' and text_va <= address < text_va+len(text),
             'Code symbol not in RX bank')
    need(len({symbols[n][0] for n in CODE}) == 3, 'Aliased code entries')
    for i, name in enumerate(STATE):
        need(symbols[name] == (data_va+4*i, 'D'), 'Incorrect state layout')
    addresses = {k:v[0] for k,v in symbols.items()}
    bindings = [(s,0x1832E8,ENTRY) for s in PHYSICAL] + list(EVENTS)
    hooks = [{'va':s,'expected':call(s,old).hex(),
              'replacement':call(s,addresses[name]).hex(),'symbol':name}
             for s,old,name in bindings]
    manifest = dict(schema=1, reference_crc32='83A9CDC8',
                    status='linked-gates-only', activation='stock-zero-state',
                    install_ready=False, symbols=addresses,
                    banks=[dict(name='text.bin',va=text_va,size=len(text),
                                permission='RX',sha256=sha(text)),
                           dict(name='data.bin',va=data_va,size=len(data),
                                permission='RW',sha256=sha(data))],
                    hooks=hooks,
                    untouched=[dict(va=s,expected=call(s,0x1832E8).hex())
                               for s in EXCLUDED])
    return manifest,text,data


def stage_bundle(image, manifest, text, data, offset):
    """Stage both banks and all 16 CALLs atomically in a working image.

    Internal integrated-builder primitive, not a complete XBE installer.
    Caller must qualify the controller and reserve separate RX/RW banks,
    verify input identity/section permissions and refresh affected digests.
    offset(va, size) must map a qualified file-backed region. No disk writes.
    State remains zero; this cannot enable Crystal Config by itself.
    """
    need(manifest['status']=='linked-gates-only' and
         manifest['install_ready'] is False, 'Unexpected manifest')
    symbols = manifest['symbols']
    banks = manifest['banks']
    need(len(banks)==2 and 0<len(text)<=PAGE and data==bytes(12),
         'Unexpected bank sizes or initial state')
    spans = []

    def add(va, before, after):
        pos = offset(va,len(before))
        need(type(pos) is int and 0 <= pos <= len(image)-len(before) and
             image[pos:pos+len(before)] == before, f'Signature mismatch at {va:#x}')
        end = pos+len(before)
        need(all(end<=old or pos>=last for old,last,_ in spans), 'Overlapping raw mappings')
        spans.append((pos,end,after))

    for bank,blob,name,perm in zip(banks,(text,data),('text.bin','data.bin'),('RX','RW')):
        va = bank['va']
        need(type(va) is int and 0x10000<=va<=LIMIT-PAGE and va%PAGE==0 and
             bank==dict(name=name,va=va,size=len(blob),permission=perm,sha256=sha(blob)),
             'Invalid bank manifest')
        add(va,bytes(len(blob)),blob)
    tv,dv = (bank['va'] for bank in banks)
    need(tv!=dv and all(tv<=symbols[n]<tv+len(text) for n in CODE) and
         len({symbols[n] for n in CODE})==3 and
         all(symbols[n]==dv+4*i for i,n in enumerate(STATE)), 'Invalid symbol placement')
    expected_hooks = [(s,0x1832E8,ENTRY) for s in PHYSICAL]+list(EVENTS)
    need(manifest['hooks'] == [dict(va=s,expected=call(s,old).hex(),
         replacement=call(s,symbols[name]).hex(),symbol=name)
         for s,old,name in expected_hooks], 'Hook list mismatch')
    checks = [(s,call(s,old),call(s,symbols[name])) for s,old,name in expected_hooks]
    checks.extend((s,call(s,0x1832E8),None) for s in EXCLUDED)
    for va,before,after in checks:
        need(all(not bank<=va<bank+PAGE for bank in (tv,dv)), 'Bank intersects CALL')
        add(va,before,after)
    out = bytearray(image)
    for pos,end,after in spans:
        if after is not None:
            out[pos:end] = after
    return bytes(out)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--text-va', type=lambda x:int(x,0), required=True)
    p.add_argument('--data-va', type=lambda x:int(x,0), required=True)
    p.add_argument('output', type=Path, help='new directory for linked bundle')
    args = p.parse_args()
    manifest, text, data = link(args.text_va,args.data_va)
    args.output.mkdir(exist_ok=False)
    (args.output/'text.bin').write_bytes(text)
    (args.output/'data.bin').write_bytes(data)
    (args.output/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
    print(f'Linked {len(text)} RX bytes, {len(data)} RW bytes, 16 guarded CALLs; not installed.')


if __name__ == '__main__':
    main()
