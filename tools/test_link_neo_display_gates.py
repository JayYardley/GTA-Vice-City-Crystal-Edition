"""Build and test actual assembly payloads against a synthetic call map."""
import copy
import struct
import unittest
import link_neo_display_gates as g


class GateLink(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m, cls.text, cls.data = g.link(0x5d5000, 0x655000)

    def fixture(self):
        base = 0x180000
        b = bytearray(b'\xcc'*0x6000) + bytearray(0x2000)
        for site in (*g.PHYSICAL,*g.EXCLUDED):
            b[site-base:site-base+5] = g.call(site,0x1832E8)
        for site,old,_ in g.EVENTS:
            b[site-base:site-base+5] = g.call(site,old)
        return bytes(b), lambda va,n: {0x5d5000:0x6000,0x655000:0x7000}.get(va,va-base)

    def test_link_and_relocate(self):
        m,t,d = self.m,self.text,self.data
        self.assertFalse(m['install_ready'])
        self.assertEqual(len(t),111)
        self.assertEqual(d,bytes(12))
        self.assertEqual(len(m['hooks']),16)
        self.assertEqual(m['banks'][0]['sha256'],g.sha(t))
        # Verify every actual linked native tail jump, not only hook CALLs.
        tails = {0x1e:0x1832e8,0x4a:0x1855a1,0x50:0x18557d,0x68:0x1855a1}
        for start,expected in tails.items():
            self.assertEqual(t[start],0xe9)
            self.assertEqual(0x5d5000+start+5+struct.unpack_from('<i',t,start+1)[0],expected)
        m2,t2,d2 = g.link(0x610000,0x680000)
        self.assertNotEqual(t,t2)
        self.assertEqual(d,d2)
        for start,expected in tails.items():
            self.assertEqual(0x610000+start+5+struct.unpack_from('<i',t2,start+1)[0],expected)
        for pos,off in ((7,0),(21,4),(46,8),(55,8),(96,8)):
            self.assertEqual(struct.unpack_from('<I',t2,pos)[0],0x680000+off)
        for h in m2['hooks']:
            op = bytes.fromhex(h['replacement'])
            self.assertEqual(h['va']+5+struct.unpack_from('<i',op,1)[0],m2['symbols'][h['symbol']])

    def test_call_staging(self):
        b,offset = self.fixture()
        out = g.stage_bundle(b,self.m,self.text,self.data,offset)
        expected = bytearray(b)
        expected[0x6000:0x6000+len(self.text)] = self.text
        for h in self.m['hooks']:
            i = offset(h['va'],5)
            expected[i:i+5] = bytes.fromhex(h['replacement'])
        self.assertEqual(out,bytes(expected))
        for site in g.EXCLUDED:
            i = offset(site,5)
            self.assertEqual(out[i:i+5],b[i:i+5])
        for site in (*g.PHYSICAL,*g.EXCLUDED,*(s for s,_,_ in g.EVENTS)):
            # Reject a changed opcode OR displacement at each guard.
            for j in range(5):
                bad = bytearray(b)
                bad[offset(site,5)+j] ^= 1
                frozen = bytes(bad)
                with self.assertRaises(ValueError):
                    g.stage_bundle(bad,self.m,self.text,self.data,offset)
                self.assertEqual(bad,frozen)
        with self.assertRaises(ValueError):
            g.stage_bundle(out,self.m,self.text,self.data,offset)
        bad = copy.deepcopy(self.m)
        bad['hooks'].pop()
        with self.assertRaises(ValueError):
            g.stage_bundle(b,bad,self.text,self.data,offset)

    def test_bank_guards(self):
        b,offset = self.fixture()
        for pos in (0x6000,0x7000):
            dirty = bytearray(b)
            dirty[pos] = 1
            frozen = bytes(dirty)
            with self.assertRaises(ValueError):
                g.stage_bundle(dirty,self.m,self.text,self.data,offset)
            self.assertEqual(dirty,frozen)
        with self.assertRaises(ValueError):
            g.stage_bundle(b,self.m,self.text[:-1]+b'\x00',self.data,offset)
        with self.assertRaises(ValueError):
            g.stage_bundle(b,self.m,self.text,b'\x01'+bytes(11),offset)
        with self.assertRaises(ValueError):
            g.stage_bundle(b,self.m,self.text,self.data,lambda va,n:0x6000)

    def test_reject_bank_addresses(self):
        for a,b in ((0x610000,0x610000),(0x610001,0x680000),
                    (0x183000,0x680000),(0x610000,0x184000),
                    (0x610000,0x4000000),(0x0,0x680000)):
            with self.assertRaises(ValueError):
                g.link(a,b)


if __name__ == '__main__':
    unittest.main()
