#!/usr/bin/env python3
"""Rev0 authored Display focus/navigation audit; no XBE or asset modifications.

Continuation of 98c0fb3. Original R3_Menu.anm CRC32 DD278B55.
This identifies the root timeline's authored focus states, not a live
highlight/visibility proof. Do not install input interception from this alone.

Retail loader evidence (VAs in 34903733.xbe, CRC32 83A9CDC8):
  1AFE80 calls 1B2400, 1B09B0, 1B0B40 and 1AFB40 in that order
  (the latter through the animation loader wrapper 1AFCB0).
  1B2340 reads three DWORDs and a fixed array of 32 DWORDs;
  runtime button records have stride 144, serialized records 140.
  1B09B0 reads the command-group start-index list.
  1B0B40 / 1B07A0 read 16-byte command records.
  1AFB40 reads the animation count, allocates 60-byte records, and
  iterates them in stream order. 1B2070 reads a keyframe metadata list;
  1B1C80 reads two DWORDs, a count, that many button indices and one
  trailing DWORD. The root list is animation 0 (45 entries).
  1B0D00 copies commands into the execution queue and substitutes the
  caller's animation index when the copied target at +4 is negative.
  1B1B00 dispatches type 5 to a direct keyframe seek, type 6 to a
  label-index seek. The authored command table actually has NO type 6
  entries. Display Up/Down use type 5 with target -1 (context animation).
  The type 7 commands accompany navigation; their audible effects are
  not verified here.

Retail archive evidence:
  0x4992C: 191 button descriptors, stream parameters 4 and 32.
  0x501AC: 392 command-group start indices.
  0x507D0: 1566 commands (including 392 type-0 terminators).
  0x569B4: 67 animations, first/root metadata list has 45 entries.
  0x57198: first animation chunk, 0x1A9, 45 keyframes.

These are original asset coordinates, not screen coordinates. Root
animation 0 is a qualified static candidate for the cursor sampler;
the visual highlight object, timing/visibility and actual Xbox input
dispatch must still be checked before installing a native hook.

Run:
  python tools/audit_neo_display_navigation.py source/Rev0/neo.zip source/Rev0/34903733.xbe
"""
import argparse
from collections import Counter
from pathlib import Path
import struct
import zipfile
import zlib

from audit_neo_focus_labels import ENTRY, labels, native

# VA, size, CRC32, obtained independently from the clean Rev0 binary.
REGIONS = (
    (0x1AFE80, 0xB0, 0xB96B7826),
    (0x1B2340, 0x60, 0xF26F4909),
    (0x1B2400, 0x110, 0x72C85E87),
    (0x1B09B0, 0x80, 0x94478C72),
    (0x1B0B40, 0x90, 0x1F769CD0),
    (0x1B07A0, 0x80, 0x7F825F4B),
    (0x1AFB40, 0x150, 0x19767298),
    (0x1B2070, 0x180, 0x4D77ECF3),
    (0x1B1C80, 0xF0, 0xC3858522),
    (0x1B0D00, 0xC0, 0xE8FA9FF4),
    (0x1B1B00, 0x164, 0x4E480967),
)
BUTTONS, GROUPS, COMMANDS, ANIMATIONS = 0x4992C, 0x501AC, 0x507D0, 0x569B4
ROOT_CHUNK = 0x57198
ROWS = {40: "Brightness", 41: "Trails", 42: "Subtitles", 43: "Radar", 44: "HUD"}
# source frame, physical button ordinal, descriptor, group, target frame
EXPECTED = (
    (40, 77, 168, 52, 44), (40, 74, 165, 55, 41),
    (41, 77, 175, 45, 40), (41, 74, 172, 48, 42),
    (42, 77, 180, 40, 41), (42, 74, 177, 43, 43),
    (43, 77, 185, 35, 42), (43, 74, 182, 38, 44),
    (44, 77, 190, 30, 43), (44, 74, 187, 33, 40),
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def words(data, offset, count):
    require(0 <= offset <= len(data) and 0 <= count <= (len(data)-offset)//4,
            f"Out-of-bounds stream read at {offset:#x}")
    return struct.unpack_from(f"<{count}i", data, offset)


def region(data, start, end, expected):
    require(0 <= start < end <= len(data), "Invalid asset region")
    require(zlib.crc32(data[start:end]) == expected,
            f"Asset region mismatch at {start:#x}")


def native_navigation(data):
    native(data)
    def u(p):
        return struct.unpack_from("<I", data, p)[0]
    base, count, table = u(0x104), u(0x11C), u(0x120)
    sections = [(u(p+4), u(p+12), u(p+16))
                for p in range(table-base, table-base+56*count, 56)]
    for va, length, expected in REGIONS:
        for start, raw, size in sections:
            if start <= va and va+length <= start+size:
                off = raw+va-start
                region(data, off, off+length, expected)
                break
        else:
            raise ValueError(f"Unmapped native region {va:#x}")


def tables(data):
    labels(data)
    for start, end, crc in (
        (BUTTONS, GROUPS, 0x94CAB311),
        (GROUPS, COMMANDS, 0x473281A0),
        (COMMANDS, ANIMATIONS, 0x13B518BA),
    ):
        region(data, start, end, crc)
    require(words(data, BUTTONS, 3) == (191, 4, 32), "Button header")
    require(BUTTONS+12+191*140 == GROUPS, "Button table length")
    buttons = [words(data, BUTTONS+12+i*140, 35) for i in range(191)]
    require(words(data, GROUPS, 1) == (392,), "Group count")
    require(GROUPS+4+392*4 == COMMANDS, "Group table length")
    starts = words(data, GROUPS+4, 392)
    require(words(data, COMMANDS, 1) == (1566,), "Command count")
    require(COMMANDS+4+1566*16 == ANIMATIONS, "Command table length")
    commands = [words(data, COMMANDS+4+i*16, 4) for i in range(1566)]
    require(Counter(c[0] for c in commands) ==
            {0:392, 1:88, 2:158, 3:66, 4:20, 5:222, 7:258, 12:362},
            "Command type histogram")
    require(starts[0] == 0 and all(a < b for a,b in zip(starts, starts[1:]))
            and starts[-1] < len(commands), "Invalid group offsets")
    groups = [commands[a:b] for a,b in zip(starts, starts[1:]+(len(commands),))]
    require(all(g and g[-1][0] == 0 and all(c[0] != 0 for c in g[:-1])
                for g in groups), "Invalid group terminator")
    return buttons, groups


def root_frames(data):
    require(words(data, ANIMATIONS, 2) == (67, 45), "Animation/root count")
    p, frames = ANIMATIONS+8, {}
    for i in range(45):
        label, index, count = words(data, p, 3)
        require(index == i and 0 <= count <= 191, f"Root frame {i}")
        require(p+16+count*4 <= ROOT_CHUNK, "Root metadata overflow")
        buttons = words(data, p+12, count)
        require(all(0 <= b < 191 for b in buttons), "Root button index")
        group, = words(data, p+12+count*4, 1)
        require(0 <= group < 392, "Root frame command group")
        frames[i] = label, buttons, group
        p += 16+count*4
    require(p == ROOT_CHUNK-8 and words(data,p,2) == (-1,-1),
            "Root metadata end/parent fields")
    require(words(data, ROOT_CHUNK, 4) == (0x1A9,0x12FE4,0x1003FFFF,45),
            "Root animation chunk")
    for i in range(39,45):
        require(frames[i][0] == i+90, f"Root Display label mismatch: {i}")
    return frames


def transitions(buttons, groups, frames):
    result = []
    for frame, ordinal, descriptor, group, target in EXPECTED:
        _, bindings, _ = frames[frame]
        matches = [i for i in bindings if buttons[i][0] == ordinal]
        require(matches == [descriptor], f"Ambiguous input at frame {frame}")
        row = buttons[descriptor]
        require(row[3] == group, "Unexpected slot-zero group")
        seeks = [c for c in groups[group] if c[0] == 5]
        require(len(seeks) == 1 and seeks[0][1:3] == (-1,target),
                "Unexpected contextual keyframe seek")
        result.append((frame, ordinal, target, descriptor, group))
    return result


def audit(data):
    buttons, groups = tables(data)
    return transitions(buttons, groups, root_frames(data))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("xbe", type=Path)
    args = parser.parse_args()
    with zipfile.ZipFile(args.archive) as archive:
        result = audit(archive.read(ENTRY))
    native_navigation(args.xbe.read_bytes())
    for frame, button, target, descriptor, group in result:
        print(f"{ROWS[frame]:10} {'Up' if button == 77 else 'Down':4} -> "
              f"{ROWS[target]:10} (root 0: {frame}->{target}; "
              f"button {descriptor}, group {group})")
    print("PASS: authored Display navigation and clean native regions.")
    print("No live focus/visibility, sound or hook qualification is implied.")
