#!/usr/bin/env python3
"""Run structural reserve tests against the archived R02 XBE."""
import struct
import unittest
import zlib
from pathlib import Path
import build_injection_reserve as r

ROOT = Path(__file__).resolve().parent.parent


class ReserveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = (ROOT / 'source/Tests/720p-R02-Radar/default.xbe').read_bytes()
        cls.expanded = r.grow(cls.original)

    def test_initial(self):
        self.assertEqual(r.inspect(self.original), 0x1000)
        self.assertEqual(r.inspect(self.expanded), 0x81000)
        self.assertEqual(len(self.expanded), 0x36e000)
        self.assertEqual(zlib.crc32(self.expanded), 0x1875ED29)
        self.assertEqual(zlib.crc32(r.grow(self.expanded, 1024*1024)), 0xB2DD2F51)
        self.assertEqual(self.expanded[r.RAW:r.RAW+r.PAGE], self.original[r.RAW:])
        self.assertFalse(any(self.expanded[r.RAW+r.PAGE:]))
        self.assertEqual(r.grow(self.expanded), self.expanded)

    def test_grow_preserves_injected_bytes(self):
        b = bytearray(self.expanded)
        b[r.RAW+r.PAGE:r.RAW+r.PAGE+4] = b'TEST'
        b[r.SECTION+36:r.SECTION+56] = r.digest(b[r.RAW:])
        b = bytes(b)
        c = r.grow(b, 1024*1024)
        self.assertEqual(r.inspect(c), 0x101000)
        self.assertEqual(c[r.RAW:len(b)], b[r.RAW:])
        self.assertFalse(any(c[len(b):]))

    def test_rejections(self):
        for data, extra in ((self.original, 508*1024),
                            (self.expanded, 512*1024+1),
                            (r.grow(self.expanded, 1024*1024), 512*1024),
                            (self.expanded+b'x', 512*1024),
                            (self.expanded[:-1]+b'x', 512*1024)):
            with self.subTest(extra=extra, length=len(data)):
                with self.assertRaises(ValueError):
                    r.grow(data, extra)
        # Reject a changed title ID and a conflicting virtual range.
        for offset, value in ((0x18C, 0x54540073), (r.TABLE+8, r.VA)):
            b = bytearray(self.expanded)
            struct.pack_into('<I', b, offset, value)
            with self.assertRaises(ValueError):
                r.grow(b)


if __name__ == '__main__':
    unittest.main()
