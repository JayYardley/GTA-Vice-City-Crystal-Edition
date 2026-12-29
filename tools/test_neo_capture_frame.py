"""Host mock tests for direct-child scope and single outer draw traversal."""
import unittest
from unittest.mock import patch
from test_neo_capture_page import load_capture

MODULE = load_capture()
FRAME = MODULE['capture_frame']
SLOT = MODULE['direct_child_slot']
G = FRAME.__globals__


class FrameTests(unittest.TestCase):
    def simulate(self, sequence, mutate=False):
        state = {'current': None, 'begin': 0, 'ended': False}
        def begin():
            state['begin'] += 1
            return (1,1,0), 0x9000
        def snap(frame,index):
            return dict(frame=frame,index=index,child=0x10000+index*0x110,
                        resource=0x8000,scene=0x20000,count=400,
                        root_time_bits=int(mutate and state['ended']))
        def run(sites,thread):
            self.assertEqual(set(sites),{G['CHILD'],G['OUTER_END']})
            self.assertIn('$ebp == 0x20000',sites[G['CHILD']])
            if not sequence:
                state['ended'] = True
                return G['OUTER_END']
            state['current'] = sequence.pop(0)
            return G['CHILD']
        def read(addr):
            if addr == 0x9000: return 0x8000
            if addr == 0x2C0908: return 640
            if addr == 0x2C090C: return 480
            if addr == 0x8F00: return snap(44,state['current'][0])['child']
            raise AssertionError(addr)
        def child(owner,raster,thread,outer):
            return dict(owner=owner,draw_slot=state['current'][1],menu_dimensions=[640,480],
                        status='candidate-only')
        with patch.dict(G,dict(begin_capture=begin,snapshot=snap,run_to=run,u=read,
                               reg=lambda n:G['MAIN'] if n=='edi' else 0x8F00,
                               capture_child=child)):
            result = FRAME(44,(640,480),(7,8,9))
        self.assertEqual(state['begin'],1)
        return result

    def test_draw_order_and_missing(self):
        r = self.simulate([(8,2),(7,4),(8,5)])
        self.assertEqual([c['owner']['index'] for c in r['captures']],[8,7,8])
        self.assertEqual(r['not_dispatched'],[9])
        self.assertEqual(r['status'],'candidate-only')
        self.assertEqual(self.simulate([])['not_dispatched'],[7,8,9])

    def test_scope_loss(self):
        for seq in ([(8,2),(7,1)],[(8,2),(8,2)],[(10,3)],[(7,i) for i in range(65)]):
            with self.assertRaises(ValueError): self.simulate(seq)
        with self.assertRaises(ValueError): self.simulate([(7,1)],True)

    def test_slot(self):
        snap = dict(scene=0x1000,child=0x4000,count=10)
        registers = dict(ebp=0x1000,esp=0x8000,esi=0x2018,edi=0x2050,eax=0x4000)
        memory = {0x10B8:0x3000,0x2018:0x4000,0x8000:0x4000}
        def slist(ptr,count,stride):
            self.assertEqual((ptr,count,stride),(0x3000,10,8))
            return 0x2000
        with patch.dict(SLOT.__globals__,dict(reg=registers.__getitem__,u=memory.__getitem__,slist=slist)):
            self.assertEqual(SLOT(snap,0x8000),3)
            for name in registers:
                old = registers[name]
                registers[name] = old+1
                with self.assertRaises(ValueError): SLOT(snap,0x8000)
                registers[name] = old
            registers['eax'] = 0
            self.assertEqual(SLOT(snap,0x8000,False),3)
            memory[0x2018] = 0
            with self.assertRaises(ValueError): SLOT(snap,0x8000,False)


if __name__ == '__main__':
    unittest.main()
