"""Synthetic layout tests: no original XBE, no hardware execution."""
import struct
import unittest
import build_neo_gate_smoke as g


def fixture():
    b=bytearray(g.RAW)
    b[:4]=b'XBEH'
    for p,v in ((0x104,g.BASE),(0x108,0x2000),(0x10C,0x5C3460),
                (0x11C,g.COUNT),(0x120,g.BASE+g.OLD),(0x18C,0x5454000F),
                (0x13C,g.BASE+0x1800)):
        g.put(b,p,v)
    for i in range(g.COUNT):
        p=g.OLD+i*g.ENTRY
        r=0x2000+i*0x1000
        b[r:r+16]=bytes([i+1])*16
        struct.pack_into('<9I',b,p,6,g.BASE+r,0x1000,r,16,g.BASE+0x300,0,0,0)
        b[p+36:p+56]=g.digest(b[r:r+16])
    return bytes(b)


class Layout(unittest.TestCase):
    def test_layout(self):
        original=fixture()
        for kib in (4,512):
            with self.subTest(kib=kib):
                out=g.allocate(original,kib)
                s=g.sections(out,g.TABLE,g.NEW_COUNT)
                self.assertEqual(s[-2][1:],(3,g.RW,g.PAGE,g.RAW,g.PAGE))
                self.assertEqual(s[-1][1:],(6,g.RX,kib*1024,g.RAW+g.PAGE,kib*1024))
                self.assertEqual(out[g.TABLE:g.TABLE+g.COUNT*g.ENTRY],
                                 original[g.OLD:g.OLD+g.COUNT*g.ENTRY])
                self.assertEqual(out[0x2000:g.RAW],original[0x2000:])
                self.assertFalse(any(out[g.RAW:]))
                self.assertEqual(out[g.NAMES:g.NAMES+16],b'.crdata\0.crcode\0')
                self.assertEqual(len(out),g.RAW+g.PAGE+kib*1024)
                self.assertEqual(g.u(out,0x10C),g.RX+kib*1024-g.BASE)

    def test_reject(self):
        original=fixture()
        for p,v in ((g.TABLE,1),(g.END-4,1),(0x13C,g.BASE+g.END-1),
                    (0x18C,0x54540073),(g.OLD+20,g.BASE+g.TABLE),
                    (g.OLD+28,g.BASE+g.REFS),(0x2000,0x12345678)):
            with self.subTest(p=p):
                b=bytearray(original)
                g.put(b,p,v)
                with self.assertRaises(ValueError):
                    g.allocate(b)
        for k in (0,5,516,-4,4.0):
            with self.assertRaises(ValueError):
                g.allocate(original,k)
        with self.assertRaises(ValueError):
            g.allocate(g.allocate(original))

    def test_immutable_layout(self):
        original=fixture()
        out=g.allocate(original)
        allowed=((0x10C,0x110),(0x11C,0x124),(g.TABLE,g.END))
        pos=0
        for start,end in allowed:
            self.assertEqual(out[pos:start],original[pos:start])
            pos=end
        self.assertEqual(out[pos:len(original)],original[pos:])


if __name__=='__main__':
    unittest.main()
