"""Regression checks for data integrity and scientific comparisons in all four modes."""
import csv,json,math,struct,sys,tempfile,time,unittest
from pathlib import Path
from uuid import uuid4
from contextlib import ExitStack
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'host'))
from experiment_plan import compile_plan
from experiment_runner import Workbench
from experiment_records import Capture
from experiment_link import SimSerial,Wire

def request(mode='01'):
    return dict(mode=mode,sample_id='review',upper=[1],lower=[1],
                stimulus=dict(mv=5000,wave='continuous',duration_ms=100))

class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name).resolve()
        self.wb=Workbench(self.root);self.wb.connect('simulation');self.owner=str(uuid4())
    def tearDown(self):
        self.wb.shutdown();self.tmp.cleanup()
    def run_with(self,device,req=None):
        self.wb.disconnect();self.wb.wire=Wire(device)
        self.wb.device=dict(self.wb.wire.info(),source='simulation',port=None)
        path=self.root/self.wb.start(req or request(),self.owner,False)
        until=time.monotonic()+6
        while time.monotonic()<until:
            state=self.wb.state_for(self.owner)['run']
            if state['status'] in ('completed','error','fault','stopped'):return path,state
            time.sleep(.01)
        self.fail('No terminal state')
    def test_voltage_limit_and_reproducible_scan_order(self):
        q=request();q['stimulus']['mv']=9000;compile_plan(q)
        for mv in (9001,12000):
            q['stimulus']['mv']=mv
            with self.assertRaises(ValueError):compile_plan(q)
        q=request('03');q.update(scan=True,scan_order='random',random_seed=12,repeat=2)
        a=compile_plan(q);b=compile_plan(q)
        pairs=lambda p:[(s['top'],s['bottom']) for s in p['actions']]
        self.assertEqual(pairs(a),pairs(b));self.assertEqual(len(set(pairs(a))),70)
        self.assertEqual(len(a['actions']),140)
        q['random_seed']=13;self.assertNotEqual(pairs(a),pairs(compile_plan(q)))
    def test_invalid_quality_or_source_never_completes(self):
        for bits,clear in ((2,0),(128,0),(0,32)):
            class Bad(SimSerial):
                changed=False
                def _packet(s,kind,payload):
                    if kind==1 and not s.changed:
                        flags=struct.unpack_from('<I',payload,32)[0]
                        if flags&1:
                            payload=bytearray(payload);struct.pack_into('<I',payload,32,(flags|bits)&~clear);s.changed=True
                    super()._packet(kind,payload)
            with self.subTest(bits=bits,clear=clear):
                _,state=self.run_with(Bad());self.assertEqual(state['status'],'error')
                self.assertEqual(state['done'],0)
    def test_wrong_valid_voltage_is_rejected(self):
        class Bad(SimSerial):
            def _packet(s,kind,payload):
                if kind==1 and struct.unpack_from('<I',payload,32)[0]&1:
                    payload=bytearray(payload);struct.pack_into('<I',payload,36,5300)
                super()._packet(kind,payload)
        _,state=self.run_with(Bad());self.assertEqual(state['status'],'error');self.assertIn('75 mV',state['detail'])
    def test_missing_pulse_is_not_success(self):
        class Missing(SimSerial):
            def _packet(s,kind,payload):
                if kind==1:
                    payload=bytearray(payload)
                    from runtime_protocol import CONTEXT
                    pulse=CONTEXT.unpack_from(payload,12)[2]
                    if pulse==2:
                        flags=struct.unpack_from('<I',payload,32)[0];struct.pack_into('<I',payload,32,flags&~1)
                super()._packet(kind,payload)
        q=request();q['stimulus']=dict(mv=5000,wave='pulse',period_ms=400,duty=50,count=3)
        _,state=self.run_with(Missing(),q);self.assertEqual(state['status'],'error');self.assertIn('脉冲',state['detail'])
    def test_terminal_error_counters_are_not_ignored(self):
        class Counter(SimSerial):
            def _packet(s,kind,payload):
                if kind==2 and struct.unpack_from('<H',payload,8)[0]==5:
                    payload=bytearray(payload);struct.pack_into('<I',payload,len(payload)-4,1)
                super()._packet(kind,payload)
        _,state=self.run_with(Counter());self.assertEqual(state['status'],'fault')
        self.assertEqual((state['observed_upper'],state['observed_lower']),(0,0))
    def test_two_valid_frames_do_not_complete_a_pulse(self):
        class TooShort(SimSerial):
            valid=0
            def _packet(s,kind,payload):
                if kind==1 and struct.unpack_from('<I',payload,32)[0]&1:
                    s.valid+=1
                    if s.valid>2:
                        payload=bytearray(payload);flags=struct.unpack_from('<I',payload,32)[0]
                        struct.pack_into('<I',payload,32,flags&~1)
                super()._packet(kind,payload)
        _,state=self.run_with(TooShort());self.assertEqual(state['status'],'error');self.assertIn('4 帧',state['detail'])
    def test_real_manual_resume_requires_a_new_confirmation(self):
        q=request('02');q['steps']=[dict(kind='segment',**q['stimulus']),dict(kind='manual'),dict(kind='segment',**q['stimulus'])]
        self.wb.start(q,self.owner,False)
        until=time.monotonic()+5
        while time.monotonic()<until:
            if self.wb.state_for(self.owner)['run']['status']=='manual':break
            time.sleep(.01)
        self.assertEqual(self.wb.state_for(self.owner)['run']['status'],'manual')
        # No physical device: change metadata only to exercise the USB confirmation boundary.
        self.wb.device['source']='usb'
        try:
            with self.assertRaisesRegex(ValueError,'重新确认'):self.wb.resume(self.owner,dict(ohm=1000))
            self.wb.resume(self.owner,dict(ohm=1000,confirmed=True))
        finally:self.wb.device['source']='simulation'
        while self.wb.state_for(self.owner)['run']['status'] not in ('completed','error') and time.monotonic()<until:time.sleep(.01)
        self.assertEqual(self.wb.state_for(self.owner)['run']['status'],'completed')
    def test_start_refreshes_stale_device_state(self):
        class NotReady(SimSerial):
            def _packet(s,kind,payload):
                if kind==3:
                    payload=bytearray(payload);struct.pack_into('<HBB',payload,4,12,0,1)
                super()._packet(kind,payload)
        self.wb.wire.close();self.wb.wire=Wire(NotReady())
        with self.assertRaises(ValueError):self.wb.start(request(),self.owner,False)
        self.assertFalse(list(self.root.rglob('experiment.json')))

class CaptureMathTests(unittest.TestCase):
    def sample(self,raw,when,good=True,pulse=1):
        return dict(session=1,packet_sequence=when//1000,sequence=when//1000,drdy=when//1000,
            time_us=when,sample=pulse,pattern=1,stage='pulse' if good else 'off_guard',upper_mask=1 if good else 0,
            lower_mask=1,routes_confirmed=1,flags=1 if good else 0,voltage_mv=5000 if good else 0,
            adc_status=0x11f,raw=[raw]*5)
    def test_known_baseline_sd_and_integral_for_codes_and_amperes(self):
        for cal in (None,dict(measured=True,offset_codes=[90]*5,amps_per_code=[.001]*5)):
            with self.subTest(calibrated=bool(cal)),tempfile.TemporaryDirectory() as td,ExitStack() as closers:
                plan=compile_plan(request());step=plan['actions'][0]
                cap=Capture(Path(td)/'run',plan,request(),dict(source='usb'),cal,1)
                for f in cap.files:closers.callback(f.close)
                for raw,when,good in ((100,0,False),(102,1000,False),(111,2000,True),(115,3000,True)):
                    cap.record(self.sample(raw,when,good),step)
                cap.completed.add(1);cap.finish('completed','known numbers')
                with (cap.path/'steps.csv').open(encoding='utf-8-sig') as f:row=next(csv.DictReader(f))
                unit='A' if cal else 'code';factor=.001 if cal else 1
                self.assertAlmostEqual(float(row['B01_baseline_subtracted_mean_'+unit]),12*factor)
                self.assertAlmostEqual(float(row['B01_sample_sd_'+unit]),math.sqrt(8)*factor)
                self.assertAlmostEqual(float(row['B01_valid_window_integral_'+unit+'_s']),.000023 if cal else .113)
                self.assertEqual(row['observed_valid_pulses'],'1')
    def test_incomplete_training_repeat_is_not_given_a_delta(self):
        with tempfile.TemporaryDirectory() as td,ExitStack() as closers:
            q=request('04');q.update(group='untrained',read_repeat=2,read_wave=q['stimulus'],readouts=[dict(name='A',upper=[1],lower=[1])])
            plan=compile_plan(q);cap=Capture(Path(td)/'run',plan,q,dict(source='simulation'),None,1)
            for f in cap.files:closers.callback(f.close)
            for i,step in enumerate(plan['actions'][:3]):
                cap.record(self.sample(100+i,1000+i*1000),step);cap.completed.add(step['index'])
            result=cap.finish('stopped','partial')['analysis']['training'][0]
            self.assertEqual((result['n_before'],result['n_after']),(2,1))
            self.assertIsNone(result['delta']);self.assertFalse(result['comparison_complete'])

if __name__=='__main__':unittest.main()
