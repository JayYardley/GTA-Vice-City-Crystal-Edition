"""Host-only page batching fixture. No guest, GDB or XBE execution."""
from pathlib import Path
import runpy
import sys
import types
import unittest


def load_capture():
    class Command:
        def __init__(self, *args):
            pass
    stub = types.SimpleNamespace(Command=Command, COMMAND_USER=0)
    prior = sys.modules.get('gdb')
    sys.modules['gdb'] = stub
    try:
        return runpy.run_path(str(Path(__file__).with_name('capture_neo_display_rev0.py')))
    finally:
        if prior is None:
            del sys.modules['gdb']
        else:
            sys.modules['gdb'] = prior


MODULE = load_capture()
BATCH = MODULE['capture_page']
INDICES = MODULE['PAGE_CANDIDATES']


def make_report(frame, index, raster):
    return dict(schema=1, original_crc32='83A9CDC8', raster=raster,
                owner=dict(frame=frame, index=index, child=0x1000+index*272,
                           resource=1, scene=2, root=3, keys=4, count=400,
                           root_flags=0, root_time_bits=5),
                debugger_thread=(1, 1, 0), menu_dimensions=[640, 480],
                samples=[], status='unsupported-type-hidden-or-cached')


class BatchTests(unittest.TestCase):
    def test_page(self):
        calls = []
        def capture(frame, index, raster):
            calls.append(index)
            return make_report(frame, index, raster)
        for raster in ((640,480), (720,576), (1280,720)):
            calls.clear()
            result = BATCH(44,raster,INDICES,capture)
            self.assertEqual(calls,list(INDICES))
            self.assertEqual(len(result['captures']),16)
            self.assertEqual(result['status'],'candidate-only')
            self.assertEqual(result['common']['owner']['frame'],44)
            self.assertNotIn('child',result['common']['owner'])
            self.assertEqual(result['captures'][0]['status'],'unsupported-type-hidden-or-cached')

    def test_invalid(self):
        for indices in ((), (7,7), (-1,), (4096,), (True,), tuple(range(33))):
            with self.assertRaises(ValueError):
                BATCH(44,(640,480),indices,lambda *a: self.fail('unexpected capture'))
        for frame,raster in ((39,(640,480)),(45,(640,480)),(44,(0,480)),(44,(640,))):
            with self.assertRaises(ValueError):
                BATCH(frame,raster,(7,),lambda *a: self.fail('unexpected capture'))

    def test_changed_snapshot(self):
        for field in ('resource','scene','root','keys','count','root_flags','root_time_bits',
                      'debugger_thread','menu_dimensions','schema','original_crc32','raster','frame','index'):
            calls = []
            def capture(frame,index,raster):
                calls.append(index)
                result = make_report(frame,index,raster)
                if index == 8:
                    target = result if field in result else result['owner']
                    target[field] = None
                return result
            with self.assertRaises(ValueError):
                BATCH(44,(640,480),(7,8,9),capture)
            self.assertEqual(calls,[7,8])

    def test_capture_failure(self):
        calls = []
        def capture(frame,index,raster):
            calls.append(index)
            if index == 8:
                raise ValueError('breakpoint failure')
            return make_report(frame,index,raster)
        with self.assertRaisesRegex(ValueError,'breakpoint failure'):
            BATCH(44,(640,480),(7,8,9),capture)
        self.assertEqual(calls,[7,8])


if __name__ == '__main__':
    unittest.main()
