"""One-shot read-only GDB capture of a Rev0 authored Display child.

Source in Python-enabled GDB attached to a paused emulator:
  source tools/capture_neo_display_rev0.py
  ce-neo-capture 44 7 640 480 source/Rev0/34903733.xbe hud-7.json

No native calls, guest data writes or XBE changes. Requires hardware
breakpoints supported by the remote target. Stop on errors; no auto-resume.
The output is diagnostic evidence, never a native focus or visibility proof.
"""
import hashlib
import itertools
import json
import math
from pathlib import Path
import struct
import zlib
import gdb

MAIN = 0x5A4B68
OUTER, OUTER_END = 0x182F43, 0x182F48
CHILD, CHILD_END = 0x1AA057, 0x1AA05C
RAW = (0x1AC6BB, 0x1ACA46)
POST = 0x1E5052
SCRATCH = 0x5AAA44
SIGNATURES = {
    0x182F40: 'ff7704e8d8c90200',
    OUTER_END: '5656e889710100',
    0x1A9EE0: '83ec2053558b6c242c',
    0x1AA00A: '8bf08b85b40000008d3cc6',
    0x1AA04A: '8b068d4c2410518d5424245250e844f7ffff',
    0x1DC8C0: '8b4424048b480485c974038b00c333c0c3',
    CHILD: 'e844f7ffff83c60883c40c',
    0x1AC6B4: '8b0d44aa5a0051e8b07b0200',
    0x1ACA3F: '8b0d44aa5a0051e825780200',
    0x1AC6CC: '6840a55a006a04',
    0x1ACA57: '6840a55a006a04',
    0x1E4DE7: '8b3d2cba2c008b471083c70c',
    0x1E504D: 'e80e2dffff8b472883c404',
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(address, size):
    require(0 < address <= 0xFFFFFFFF and 0 < size <= 0x10000
            and address + size <= 0x100000000, 'Invalid read span')
    return bytes(gdb.selected_inferior().read_memory(address, size))


def u(address):
    require(not address & 3, 'Unaligned DWORD')
    return struct.unpack('<I', read(address, 4))[0]


def reg(name):
    return int(gdb.parse_and_eval('$' + name)) & 0xFFFFFFFF


def slist(ptr, count, stride):
    require(ptr and not ptr & 3 and 0 < count <= 4096
            and u(ptr+4) == count and u(ptr+8) >= count
            and u(ptr+12) == stride, 'SList header mismatch')
    base = u(ptr)
    require(base and not base & 3 and base + count*stride <= 0x100000000,
            'Invalid SList storage')
    return base


def snapshot(frame, index):
    require(u(MAIN) == 0x2B2690 and read(MAIN+0x4C, 1) != b'\0'
            and u(MAIN+0x6B0) == u(MAIN+0x6B4) == 6, 'Not settled main Display')
    resource = u(MAIN+4)
    require(resource and not u(resource) & 2, 'Resource busy')
    queue = u(resource+0x20)
    require(queue and u(queue+0x400) == u(queue+0x404) == 0, 'Pending commands')
    labels = slist(u(resource+0xC), 151, 16)
    for i in range(129, 135):
        require(u(labels+i*16) == 2 and u(labels+i*16+8) == i-90, 'Label mismatch')
    for offset, ordinal, payload in ((0x10,77,190),(0x14,74,187),
                                    (0x20,72,186),(0x24,73,164),(0x48,82,10)):
        require(u(MAIN+offset) == ordinal and u(labels+ordinal*16) == 3
                and u(labels+ordinal*16+8) == payload, 'Button label mismatch')
    root = slist(u(resource+8), 67, 60)
    keys = slist(u(root+4), 45, 8)
    cur = keys+frame*8
    require(u(root+0x14) == cur and u(root+0x1C) == keys+44*8
            and u(root+0x18) == (0 if frame == 44 else cur+8), 'Root cursor mismatch')
    scene = u(root+0x20)
    require(u(root+0x34) == u(root+0x38) == 0xFFFFFFFF
            and scene == u(resource+0x24) and u(scene) == 1
            and not u(scene+8) & 1, 'Root scene mismatch')
    count = u(scene+0xB4)
    require(0 <= index < count <= 4096, 'Child index out of range')
    children = slist(u(scene+0xB0), count, 0x110)
    pointers = slist(u(root+0x24), count, 4)
    states = slist(u(root+0x2C), count, 0xA0)
    child = children + index*0x110
    require(child == u(pointers+index*4) == u(states+index*0xA0+4),
            'Child mapping mismatch')
    return dict(resource=resource, root=root, keys=keys, scene=scene,
                child=child, count=count, frame=frame, index=index,
                root_flags=u(root), root_time_bits=u(root+0xC))


def run_to(sites, thread=None):
    """Install only bounded, temporary hardware breakpoints for this phase."""
    owned = []
    try:
        for address, condition in sites.items():
            bp = gdb.Breakpoint('*%#x' % address,
                                type=gdb.BP_HARDWARE_BREAKPOINT, internal=True)
            owned.append(bp)
            if condition:
                bp.condition = condition
        gdb.execute('continue', to_string=True)
        pc = reg('pc')
        require(pc in sites and (thread is None or gdb.selected_thread().ptid == thread),
                'Unexpected stop or debugger thread; capture aborted')
        return pc
    finally:
        for bp in owned:
            if bp.is_valid():
                bp.delete()


def inside(sp, outer):
    return 0 < outer-sp <= 0x100000


def raw_packet(site):
    sp = reg('esp')
    packet, count, transform, flags = struct.unpack('<4I', read(sp,16))
    require(packet == u(SCRATCH) and packet and not packet & 3
            and 2 <= count <= 254 and count % 2 == 0
            and (site != RAW[0] or count == 254), 'Invalid raw packet')
    data = read(packet, count*36)
    xyz = [struct.unpack_from('<3f', data, i*36) for i in range(count)]
    require(all(math.isfinite(x) for v in xyz for x in v), 'Nonfinite raw vertex')
    bounds = [list(map(min,zip(*xyz))), list(map(max,zip(*xyz)))]
    return dict(site=site, packet=packet, count=count, transform=transform,
                flags=flags, raw_bounds=bounds,
                sha256=hashlib.sha256(data).hexdigest()), data


def envelope(bounds, matrices, viewport, raster):
    x,y,w,h,z0,z1 = viewport
    rw,rh = raster
    require(0 <= x < rw and 0 <= y < rh and 0 < w <= rw-x
            and 0 < h <= rh-y and 0 <= z0 <= z1 <= 1, 'Invalid viewport')
    points = []
    for v in itertools.product(*zip(*bounds)):
        q = (*v, 1.0)
        for m in matrices:
            q = tuple(sum(q[k]*m[k*4+j] for k in range(4)) for j in range(4))
        a,b,c,d = q
        if not all(map(math.isfinite,q)) or d <= 1e-6 or abs(a)>d or abs(b)>d or not 0<=c<=d:
            return None  # conservative clipped/invalid corner
        points.append((x+(a/d+1)*w/2, y+(1-b/d)*h/2))
    return [min(p[0] for p in points), min(p[1] for p in points),
            max(p[0] for p in points), max(p[1] for p in points)]


def project(raw, data, raster):
    packet, count = raw['packet'], raw['count']
    desc = u(0x5AB478)+0x5AC2F8
    require(desc <= 0xFFFFFFFF-0x3B and reg('edi') == desc+0xC
            and u(0x2CBA2C) == desc and u(desc)&0xFFFF == count
            and u(desc+4) == packet and u(desc+8) == 36
            and u(desc+0xC) == raw['flags']|0x18 and u(desc+0x30) == 4
            and u(desc+0x34) == 0x5AA540 and u(desc+0x38) == count
            and u(SCRATCH) == packet and read(packet,count*36) == data,
            'Descriptor/packet mismatch at post-FVF')
    fvf = u(0x2CB500)
    require(fvf == (0x142 if raw['flags']&1 else 0x42), 'FVF mismatch')
    dev = u(0x286BE8)
    require(dev and not dev&3 and dev <= 0xFFFFFFFF-0xEF7, 'Invalid device')
    matrices = [struct.unpack('<16f', read(dev+off,64)) for off in (0xDE0,0xC60,0xCA0)]
    viewport = struct.unpack('<4I2f', read(dev+0xEE0,24))
    require(all(math.isfinite(x) for m in matrices for x in m)
            and all(math.isfinite(x) for x in viewport), 'Nonfinite matrix/viewport')
    return dict(fvf=fvf, device=dev, descriptor=desc, matrices=matrices,
                viewport=viewport, candidate_bounds=envelope(raw['raw_bounds'],matrices,viewport,raster))


def begin_capture():
    require(not any(bp.enabled for bp in (gdb.breakpoints() or ())),
            'Disable other breakpoints before capture')
    for va, signature in SIGNATURES.items():
        expected = bytes.fromhex(signature)
        require(read(va,len(expected)) == expected, 'Live instruction mismatch at %#x' % va)
    # The operator must already be on the desired, settled Display row.
    run_to({OUTER: None})
    thread = gdb.selected_thread().ptid
    outer_sp = reg('esp')
    return thread, outer_sp


def direct_child_slot(snap, child_sp, at_entry=True):
    # EBP is the parent scene, ESI the current 8-byte draw-list entry,
    # EDI the one-past-end pointer. EAX carries the child only at entry.
    scene, child, count = snap['scene'], snap['child'], snap['count']
    require(reg('ebp') == scene and reg('esp') == child_sp,
            'Not the qualified direct scene traversal')
    base = slist(u(scene+0xB8), count, 8)
    pos = reg('esi')
    require(base <= pos < base+count*8 and (pos-base)%8 == 0
            and reg('edi') == base+count*8
            and u(pos) == u(child_sp) == child
            and (not at_entry or reg('eax') == child),
            'Draw-list slot mismatch')
    return (pos-base)//8


def new_report(snap, raster, thread):
    result = dict(schema=1, original_crc32='83A9CDC8', owner=snap,
                  raster=raster, debugger_thread=thread,
                  menu_dimensions=[u(0x2C0908),u(0x2C090C)],
                  samples=[], status='candidate-only')
    return result


def capture_child(snap, raster, thread, outer_sp):
    frame,index,child = snap['frame'],snap['index'],snap['child']
    result = new_report(snap,raster,thread)
    child_sp = reg('esp')
    require(inside(child_sp,outer_sp) and u(child_sp) == child
            and snapshot(frame,index) == snap, 'Lost child scope')
    slot = direct_child_slot(snap, child_sp)
    result['draw_slot'] = slot
    result['type'] = u(child)
    result['flags'] = u(child+8)
    done = {CHILD_END:'$esp == %#x' % child_sp,
            OUTER_END:'$esp == %#x' % outer_sp}
    if result['type'] != 2 or not result['flags']&4 or u(child+0xB8):
        result['status'] = 'unsupported-type-hidden-or-cached'
        result['cache'] = u(child+0xB8) if result['type']==2 else None
        require(run_to(done,thread) == CHILD_END,'Unexpected outer return')
        require(snapshot(frame,index) == snap and direct_child_slot(snap, child_sp, False) == slot,
                'Owner or traversal changed at child return')
        return result
    pending = None
    for _ in range(128):
        # At most four simultaneous hardware breakpoints. On a missing
        # projection, preserve the raw event rather than manufacturing bounds.
        sites = {CHILD_END:done[CHILD_END], RAW[0]:None, RAW[1]:None}
        sites[POST if pending is not None else OUTER_END] = (
            None if pending is not None else done[OUTER_END])
        pc = run_to(sites,thread)
        if pc == CHILD_END:
            require(snapshot(frame,index) == snap and direct_child_slot(snap, child_sp, False) == slot,
                    'Owner or traversal changed at child return')
            if pending is not None:
                pending[0]['projection_error'] = 'No matching post-FVF before child return'
            if not result['samples']:
                result['status'] = 'no-qualified-strip-path'
            return result
        require(pc != OUTER_END and inside(reg('esp'),child_sp),
                'Escaped child stack scope')
        if pc in RAW:
            if pending is not None:
                pending[0]['projection_error'] = 'Next raw batch before post-FVF'
            pending = raw_packet(pc)
            result['samples'].append(pending[0])
        else:
            try:
                pending[0]['projection'] = project(*pending,raster)
            except (ValueError,gdb.error) as error:
                pending[0]['projection_error'] = str(error)
            pending = None
    raise ValueError('Capture event limit exceeded; no complete report')



def capture(frame, index, raster):
    thread,outer_sp = begin_capture()
    snap = snapshot(frame,index)
    require(reg('edi') == MAIN and u(outer_sp) == snap['resource'],
            'Draw is not the qualified main resource')
    child = snap['child']
    pc = run_to({CHILD:'$ebp == %#x && *(unsigned int*)$esp == %#x' % (snap['scene'],child),
                 OUTER_END:'$esp == %#x' % outer_sp},thread)
    if pc == OUTER_END:
        result = new_report(snap,raster,thread)
        result['status'] = 'child-not-dispatched'
        return result
    return capture_child(snap,raster,thread,outer_sp)


class Capture(gdb.Command):
    def __init__(self):
        super().__init__('ce-neo-capture',gdb.COMMAND_USER)

    def invoke(self, argument, from_tty):
        self.dont_repeat()
        args = gdb.string_to_argv(argument)
        require(len(args)==6, 'Usage: ce-neo-capture FRAME INDEX WIDTH HEIGHT ORIGINAL_XBE NEW_JSON')
        frame,index,w,h = map(int,args[:4])
        require(40<=frame<=44 and 0<=index<4096 and 0<w<=4096 and 0<h<=4096,
                'Invalid frame, index or raster')
        original = Path(args[4]).read_bytes()
        require(len(original)==3067904 and zlib.crc32(original)==0x83A9CDC8,
                'Original Rev0 identity mismatch')
        output = Path(args[5])
        require(not output.exists(), 'Refusing to overwrite capture')
        report = capture(frame,index,(w,h))
        with output.open('x',encoding='utf-8') as f:
            json.dump(report,f,indent=2,allow_nan=False)
            f.write('\n')
        gdb.write('Saved candidate capture; guest remains stopped: '+str(output)+'\n')


PAGE_CANDIDATES = (7, 8, *range(300, 305), *range(307, 312), 0, 1, 4, 5)


def capture_page(frame, raster, indices, capture_one):
    """Repeated draws, not a single frame or a visibility qualification."""
    indices = tuple(indices)
    require(40 <= frame <= 44 and len(raster) == 2
            and all(0 < n <= 4096 for n in raster), 'Invalid frame or raster')
    require(0 < len(indices) <= 32 and len(set(indices)) == len(indices)
            and all(type(i) is int and 0 <= i < 4096 for i in indices),
            'Invalid or duplicate child indices')
    common = None
    reports = []
    for index in indices:
        report = capture_one(frame, index, raster)
        owner = report['owner']
        require(report['schema'] == 1 and report['original_crc32'] == '83A9CDC8'
                and report['raster'] == raster
                and owner['frame'] == frame and owner['index'] == index,
                'Unexpected capture identity at child %d' % index)
        key = dict(owner={k: v for k, v in owner.items() if k not in ('child', 'index')},
                   child_base=owner['child']-index*0x110,
                   debugger_thread=report['debugger_thread'],
                   menu_dimensions=report['menu_dimensions'])
        require(common is None or key == common,
                'Display snapshot changed at child %d; batch rejected' % index)
        common = key
        reports.append(report)
    return dict(schema=1, kind='display-page-repeated-draws',
                original_crc32='83A9CDC8', raster=raster, frame=frame,
                status='candidate-only', indices=indices, common=common,
                captures=reports)


class PageCapture(gdb.Command):
    def __init__(self):
        super().__init__('ce-neo-capture-page', gdb.COMMAND_USER)

    def invoke(self, argument, from_tty):
        self.dont_repeat()
        args = gdb.string_to_argv(argument)
        require(len(args) in (5, 6),
                'Usage: ce-neo-capture-page FRAME WIDTH HEIGHT ORIGINAL_XBE NEW_JSON [INDEX,INDEX,...]')
        frame,w,h = map(int,args[:3])
        indices = tuple(map(int,args[5].split(','))) if len(args) == 6 else PAGE_CANDIDATES
        original = Path(args[3]).read_bytes()
        require(len(original)==3067904 and zlib.crc32(original)==0x83A9CDC8,
                'Original Rev0 identity mismatch')
        output = Path(args[4])
        require(not output.exists(), 'Refusing to overwrite capture')
        report = capture_page(frame,(w,h),indices,capture)
        with output.open('x',encoding='utf-8') as f:
            json.dump(report,f,indent=2,allow_nan=False)
            f.write('\n')
        gdb.write('Saved repeated-draw candidate page; guest remains stopped: '+str(output)+'\n')


def capture_frame(frame, raster, indices):
    """Observe requested direct child dispatches within one outer draw."""
    indices = tuple(indices)
    require(40 <= frame <= 44 and len(raster) == 2
            and all(0 < n <= 4096 for n in raster), 'Invalid frame or raster')
    require(0 < len(indices) <= 32 and len(set(indices)) == len(indices)
            and all(type(i) is int and 0 <= i < 4096 for i in indices),
            'Invalid or duplicate child indices')
    thread,outer_sp = begin_capture()
    snaps = [snapshot(frame,i) for i in indices]
    first = snaps[0]
    common = {k:v for k,v in first.items() if k not in ('child','index')}
    base = first['child']-first['index']*0x110
    require(reg('edi') == MAIN and u(outer_sp) == first['resource'],
            'Draw is not the qualified main resource')
    require(all({k:v for k,v in snap.items() if k not in ('child','index')} == common
                and snap['child'] == base+snap['index']*0x110 for snap in snaps),
            'Inconsistent initial child mapping')
    by_child = {snap['child']:snap for snap in snaps}
    dimensions = [u(0x2C0908),u(0x2C090C)]
    condition = '$ebp == %#x && (' % first['scene'] + ' || '.join(
        '*(unsigned int*)$esp == %#x' % child for child in by_child) + ')'
    captures = []
    seen = set()
    slot = -1
    for _ in range(65):
        pc = run_to({CHILD:condition, OUTER_END:'$esp == %#x' % outer_sp},thread)
        if pc == OUTER_END:
            require(all(snapshot(frame,i) == snap for i,snap in zip(indices,snaps))
                    and [u(0x2C0908),u(0x2C090C)] == dimensions,
                    'Display identity changed before outer return')
            return dict(schema=1,kind='display-page-single-outer-draw',
                        original_crc32='83A9CDC8',raster=raster,frame=frame,
                        status='candidate-only',indices=indices,common=common,
                        debugger_thread=thread,menu_dimensions=dimensions,
                        captures=captures,not_dispatched=[i for i in indices if i not in seen])
        require(len(captures) < 64, 'Direct dispatch limit exceeded')
        child = u(reg('esp'))
        require(child in by_child, 'Unexpected selected child')
        snap = by_child[child]
        report = capture_child(snap,raster,thread,outer_sp)
        require(report['draw_slot'] > slot and report['owner'] == snap
                and report['menu_dimensions'] == dimensions,
                'Out-of-order traversal or changed owner')
        slot = report['draw_slot']
        seen.add(snap['index'])
        captures.append(report)
    raise ValueError('Outer draw did not finish')


class FrameCapture(gdb.Command):
    def __init__(self):
        super().__init__('ce-neo-capture-frame', gdb.COMMAND_USER)

    def invoke(self, argument, from_tty):
        self.dont_repeat()
        args = gdb.string_to_argv(argument)
        require(len(args) in (5,6),
                'Usage: ce-neo-capture-frame FRAME WIDTH HEIGHT ORIGINAL_XBE NEW_JSON [INDEX,INDEX,...]')
        frame,w,h = map(int,args[:3])
        indices = tuple(map(int,args[5].split(','))) if len(args)==6 else PAGE_CANDIDATES
        original = Path(args[3]).read_bytes()
        require(len(original)==3067904 and zlib.crc32(original)==0x83A9CDC8,
                'Original Rev0 identity mismatch')
        output = Path(args[4])
        require(not output.exists(), 'Refusing to overwrite capture')
        report = capture_frame(frame,(w,h),indices)
        with output.open('x',encoding='utf-8') as f:
            json.dump(report,f,indent=2,allow_nan=False)
            f.write('\n')
        gdb.write('Saved single-draw candidate page; guest remains stopped: '+str(output)+'\n')


Capture()
PageCapture()
FrameCapture()

# Physical Neo dispatcher, deliberately distinct from programmatic callers.
NAV_DISPATCH = 0x1832E8
NAV_RETURNS = {site+5: button for site, button in (
    (0x1830FE,4),(0x18311D,1),(0x183131,5),(0x183145,2),
    (0x183159,3),(0x1831F1,0),(0x18320B,1),(0x18321F,2),
    (0x183233,3),(0x183247,4),(0x18325B,5),(0x183279,6),
    (0x183292,7),(0x1832AB,8))}
NAV_GUARDS = {
    0x182E52: 'e8bb4800003930750e385e6074098bdee86902000033db385e4d5b74078b068bceff50145ec9c3',
    NAV_DISPATCH: '558bec51518b480485c9741f8b4490108945f88b45088945fc8d45f85068b332180051e8d0c1020083c40cc9c20400',
    0x1830D0: '5657e894b5ffff803800',
}


def navigation_target(frame, direction):
    require(type(frame) is int and 40 <= frame <= 44
            and direction in ('up','down'), 'Invalid Display transition')
    return 40+(frame-40+(-1 if direction == 'up' else 1))%5


def capture_navigation(frame, direction, raster):
    """Observe one physical navigation dispatch and the next main draw.

    Require the normal top-object poll caller, not the separate late poll.
    No automatic input injection, guest writes or transition retries.
    """
    target = navigation_target(frame,direction)
    require(len(raster)==2 and all(type(n) is int and 0<n<=4096 for n in raster),
            'Invalid raster')
    require(not any(bp.enabled for bp in (gdb.breakpoints() or ())),
            'Disable other breakpoints before capture')
    guards = dict(SIGNATURES)
    guards.update(NAV_GUARDS)
    for ret in NAV_RETURNS:
        site = ret-5
        guards[site] = (b'\xe8'+struct.pack('<i',NAV_DISPATCH-ret)).hex()
    for va, signature in guards.items():
        expected = bytes.fromhex(signature)
        require(read(va,len(expected)) == expected, 'Live instruction mismatch at %#x' % va)
    condition = '$eax == %#x' % MAIN
    run_to({NAV_DISPATCH:condition})
    thread = gdb.selected_thread().ptid
    sp = reg('esp')
    ret = u(sp)
    button = 0 if direction=='up' else 1
    require(reg('eax') == reg('ebx') == MAIN and ret in NAV_RETURNS
            and NAV_RETURNS[ret] == reg('edx') == button and u(sp+4)==0x80
            and u(sp+16)==0x182E67, 'Unexpected input or nonstandard physical poll caller')
    before = snapshot(frame,7)
    dimensions = [u(0x2C0908),u(0x2C090C)]
    # Do not filter out further MAIN dispatcher calls by physical return
    # address: extra programmatic events must also invalidate this trace.
    pc = run_to({NAV_DISPATCH:condition,OUTER:'$edi == %#x' % MAIN},thread)
    require(pc == OUTER, 'Additional main dispatch before draw; retry with one press')
    after = snapshot(target,7)
    identity = ('resource','root','keys','scene','child','count','index')
    require(reg('edi') == MAIN and u(reg('esp')) == before['resource']
            and all(before[k]==after[k] for k in identity)
            and [u(0x2C0908),u(0x2C090C)]==dimensions,
            'Owner or dimensions changed during transition')
    return dict(schema=1,kind='display-native-navigation',status='candidate-only',
                original_crc32='83A9CDC8',raster=raster,menu_dimensions=dimensions,
                debugger_thread=thread,direction=direction,button=button,
                physical_callsite=ret-5,poll_return=0x182E67,before=before,after=after)


class NavigationCapture(gdb.Command):
    def __init__(self):
        super().__init__('ce-neo-capture-navigation',gdb.COMMAND_USER)

    def invoke(self, argument, from_tty):
        self.dont_repeat()
        args = gdb.string_to_argv(argument)
        require(len(args)==6,
                'Usage: ce-neo-capture-navigation FRAME up|down WIDTH HEIGHT ORIGINAL_XBE NEW_JSON')
        frame,w,h = int(args[0]),int(args[2]),int(args[3])
        original = Path(args[4]).read_bytes()
        require(len(original)==3067904 and zlib.crc32(original)==0x83A9CDC8,
                'Original Rev0 identity mismatch')
        output = Path(args[5])
        require(not output.exists(),'Refusing to overwrite capture')
        report = capture_navigation(frame,args[1],(w,h))
        with output.open('x',encoding='utf-8') as f:
            json.dump(report,f,indent=2,allow_nan=False)
            f.write('\n')
        gdb.write('Saved native navigation candidate; guest remains stopped: '+str(output)+'\n')


NavigationCapture()

# Selection animation lookup uses the existing 67-entry animation list.
# No full-file audit: the recorded baseline is immutable; live handler bytes
# and same-draw ownership remain checked.
VALUE_GUARDS = {
    0x184A9D: '3b05bc003d007511e858ecffff8bf0e8cc0a0000e9fd030000'
              '3b05c0003d007511e83fecffff8bd0e8d70a0000e9e4030000',
}


def selection_bindings(snap, word, raw, checked_list, child_snapshot):
    """Identify actual selection animation/scene objects, not labels by guess.

    Called while stopped at the qualified outer draw. Return only raw
    candidates; do not authorize an object mutation or native call.
    """
    root = checked_list(word(snap['resource']+8), 67, 60)
    require(root == snap['root'], 'Animation list changed')
    child_base = snap['child'] - snap['index']*0x110
    require(child_base > 0 and child_base+snap['count']*0x110 <= 0x100000000,
            'Invalid child extent')

    def object_info(ptr):
        require(ptr and not ptr&3, 'Invalid object')
        return dict(address=ptr, type=word(ptr), flags=word(ptr+8),
                    matrix_words=list(struct.unpack('<16I',raw(ptr+0x10,64))))

    def selection(offset):
        ptr = word(MAIN+offset)
        # 0x1B04C0 consumes the inline animation at record+4, not
        # the outer record. Refuse ambiguous or non-list pointers.
        delta = ptr-root-4
        require(0 <= delta < 67*60 and delta%60 == 0 and delta != 0,
                'Selection pointer is not a non-root inline animation')
        record = root+delta
        table = word(record+4)
        require(table and not table&3, 'Invalid keyframe table')
        count = word(table+4)
        keys = checked_list(table,count,8)
        current,next_key,final = (word(record+i) for i in (0x14,0x18,0x1C))
        require(keys <= current <= final == keys+(count-1)*8 and
                (current-keys)%8 == 0 and
                next_key == (0 if current == final else current+8),
                'Invalid selection animation cursor')
        scene = word(record+0x20)
        info = object_info(scene)
        d = scene-child_base
        direct = None
        if 0 <= d < snap['count']*0x110 and d%0x110 == 0:
            direct = d//0x110
            child = child_snapshot(snap['frame'],direct)
            require(child['child'] == scene and child['root'] == root and
                    child['resource'] == snap['resource'] and
                    child['scene'] == snap['scene'], 'Direct scene mismatch')
        return dict(field=offset, pointer=ptr, companion=word(MAIN+offset+4),
                    animation_index=delta//60, keyframe_count=count,
                    current=(current-keys)//8, parent_words=[word(record+0x34),
                    word(record+0x38)], scene=info, direct_root_child=direct)

    radar,hud = selection(0x108),selection(0x110)
    require(radar['pointer'] != hud['pointer'], 'Selection animations alias')
    radar_pref,hud_pref = word(0x440E7C),raw(0x440E7A,1)[0]
    local_radar,local_hud = word(MAIN+0x8C),raw(MAIN+0x90,1)[0]
    # The authored last-two-row text candidates are not certified labels.
    candidates = []
    for index in (303,304,310,311):
        child = child_snapshot(snap['frame'],index)
        require(child['resource'] == snap['resource'] and child['root'] == root and
                child['scene'] == snap['scene'] and child['count'] == snap['count'] and
                child['child'] == child_base+index*0x110, 'Label candidate mismatch')
        candidates.append(dict(index=index, **object_info(child['child'])))
    return dict(radar=radar,hud=hud, native_radar=radar_pref,native_hud=hud_pref,
                local_radar=local_radar,local_hud=local_hud,
                radar_consistent=0<=radar_pref<=2 and radar_pref==local_radar==radar['current'],
                hud_consistent=hud_pref in (0,1) and hud_pref==local_hud and
                               hud['current']==1-hud_pref,
                label_candidates=candidates)


class ValueCapture(gdb.Command):
    def __init__(self):
        super().__init__('ce-neo-capture-values',gdb.COMMAND_USER)

    def invoke(self, argument, from_tty):
        self.dont_repeat()
        args = gdb.string_to_argv(argument)
        require(len(args)==2,'Usage: ce-neo-capture-values FRAME NEW_JSON')
        frame = int(args[0])
        require(40<=frame<=44,'Invalid Display frame')
        output = Path(args[1])
        require(not output.exists(),'Refusing to overwrite capture')
        for va, signature in VALUE_GUARDS.items():
            expected = bytes.fromhex(signature)
            require(read(va,len(expected)) == expected,'Live event signature mismatch')
        thread,outer_sp = begin_capture()
        snap = snapshot(frame,7)
        require(reg('edi')==MAIN and u(outer_sp)==snap['resource'],
                'Not the qualified main draw')
        values = selection_bindings(snap,u,read,slist,snapshot)
        require(snapshot(frame,7)==snap and
                selection_bindings(snap,u,read,slist,snapshot)==values,
                'Selection binding changed during capture')
        report = dict(schema=1,kind='display-value-binding-candidates',
                      status='candidate-only',original_crc32='83A9CDC8',
                      owner=snap,debugger_thread=thread,values=values)
        with output.open('x',encoding='utf-8') as f:
            json.dump(report,f,indent=2,allow_nan=False)
            f.write('\n')
        gdb.write('Saved value binding candidates; guest remains stopped: '+str(output)+'\n')


ValueCapture()
