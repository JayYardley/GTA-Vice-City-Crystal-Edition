"""Host mock coverage for the guarded physical Display navigation trace."""
import struct
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from test_neo_capture_page import load_capture

MODULE = load_capture()
TRACE = MODULE['capture_navigation']
G = TRACE.__globals__
MAIN, OUTER = G['MAIN'], G['OUTER']


class NavigationTests(unittest.TestCase):
    def simulate(self, frame, direction, mutate=None):
        state = {'phase':0}
        dispatch = G['NAV_DISPATCH']
        button = 0 if direction=='up' else 1
        ret = next(k for k,v in G['NAV_RETURNS'].items() if v==button)
        target = G['navigation_target'](frame,direction)
        signatures = {**G['SIGNATURES'],**G['NAV_GUARDS']}
        for r in G['NAV_RETURNS']:
            signatures[r-5] = (b'\xe8'+struct.pack('<i',dispatch-r)).hex()
        def read(addr,n):
            b = bytes.fromhex(signatures[addr])
            self.assertEqual(len(b),n)
            return b'\0'*n if mutate=='signature' and addr==dispatch else b
        def run(sites,thread=None):
            state['phase'] += 1
            self.assertEqual(sites[dispatch],'$eax == 0x5a4b68')
            if state['phase']==1:
                self.assertIsNone(thread)
                self.assertEqual(len(sites),1)
                return dispatch
            self.assertEqual(thread,(1,1,0))
            self.assertEqual(sites[OUTER],'$edi == 0x5a4b68')
            return dispatch if mutate=='extra' else OUTER
        def reg(n):
            return {'eax':MAIN,'ebx':MAIN+(mutate=='owner_reg'),'edx':button+(mutate=='button'),
                    'esp':0x1000 if state['phase']==1 else 0x2000,'edi':MAIN}[n]
        def u(a):
            return {0x1000:ret+(mutate=='return'),0x1004:0x80+(mutate=='parameter'),
                    0x1010:0x182E67+(mutate=='late_poll'),0x2000:0x9000,
                    0x2C0908:640+(mutate=='raster' and state['phase']==2),0x2C090C:480}[a]
        def snap(f,i):
            self.assertEqual(i,7)
            self.assertEqual(f,frame if state['phase']==1 else target)
            if mutate=='wrong_target' and state['phase']==2:
                raise ValueError('Wrong frame')
            return dict(frame=f,index=i,child=0x4000,resource=0x9000,root=1,keys=2,
                        scene=3+(mutate=='scene' and state['phase']==2),count=400,root_time_bits=f)
        stub = SimpleNamespace(breakpoints=lambda:[],
                               selected_thread=lambda:SimpleNamespace(ptid=(1,1,0)))
        with patch.dict(G,dict(gdb=stub,read=read,run_to=run,reg=reg,u=u,snapshot=snap)):
            return TRACE(frame,direction,(640,480))

    def test_transitions(self):
        for frame in range(40,45):
            for direction in ('up','down'):
                r = self.simulate(frame,direction)
                self.assertEqual(r['before']['frame'],frame)
                self.assertEqual(r['after']['frame'],40+(frame-40+(1 if direction=='down' else -1))%5)
                self.assertEqual(r['status'],'candidate-only')

    def test_reject(self):
        for mutation in ('signature','extra','owner_reg','button','return','parameter',
                         'late_poll','raster','wrong_target','scene'):
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                self.simulate(44,'down',mutation)

    def test_invalid(self):
        for frame,direction,raster in ((39,'down',(640,480)),(44,'left',(640,480)),(44,'down',(0,480))):
            with self.assertRaises(ValueError):
                TRACE(frame,direction,raster)


if __name__=='__main__':
    unittest.main()
