import json,unittest,struct,socket,tempfile
from pathlib import Path
import numpy as np
from dh_act_boundary import select_action,send_action,seed_measured_startup,validate_trial_duration,MAX_POLICY_AGE_NS
class BoundaryTests(unittest.TestCase):
 def test_bounded_trial_duration(self):
  for value in ('10','30','60'):self.assertEqual(validate_trial_duration(value),float(value))
  for value in ('0','-1','61','nan','inf'):
   with self.assertRaises(ValueError):validate_trial_duration(value)
 def record(self,action=None):return dict(input_ns=1_000_000_000,command_authority=False,action_chunk_raw=np.tile([0,0,0,0,0,0,.5] if action is None else action,(60,1)).tolist())
 def test_seven_channels_and_horizon(self):
  a,i,raw=select_action(self.record(),1_100_000_000);self.assertEqual(i,3);self.assertEqual(a.shape,(7,));self.assertEqual(raw,.5)
 def test_expired_and_future(self):
  for now in (999_999_999,1_000_000_000+MAX_POLICY_AGE_NS+1):
   with self.assertRaises(ValueError):select_action(self.record(),now)
 def test_bad_dimensions_nonfinite_and_envelope(self):
  for chunk in (np.zeros((60,12)),np.full((60,7),np.nan),np.tile([7,0,0,0,0,0,0],(60,1))):
   r=self.record();r['action_chunk_raw']=chunk.tolist()
   with self.assertRaises(ValueError):select_action(r,1_000_000_000)
 def test_gripper_bounded_projection(self):
  for v,expected in ((-.01,0),(1.01,1)):
   a,_,raw=select_action(self.record([0,0,0,0,0,0,v]),1_000_000_000);self.assertEqual(a[6],expected);self.assertEqual(raw,v)
  for v in (-.021,1.021):
   with self.assertRaises(ValueError):select_action(self.record([0,0,0,0,0,0,v]),1_000_000_000)
 def test_measured_startup_seed(self):
  class Adapter:
   last_sequence=4
   def apply_joint_position(self,q):self.q=list(q);return True
  a=Adapter();self.assertEqual(seed_measured_startup(a,[.1]*6),4);self.assertEqual(a.q,[.1]*6)
  for q in ([0]*7,[float('nan')]*6):
   with self.assertRaises(ValueError):seed_measured_startup(a,q)
 def test_real_unix_dh_wire_and_arm_boundary(self):
  class Adapter:
   def apply_joint_position(self,arm,**kw):self.arm=list(arm);self.kw=kw;return True
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)/'dh';rx=socket.socket(socket.AF_UNIX,socket.SOCK_DGRAM);rx.bind(str(p));tx=socket.socket(socket.AF_UNIX,socket.SOCK_DGRAM)
   try:
    ad=Adapter();send_action(ad,tx,p,np.array([.1,.2,.3,.4,.5,.6,.75]),observation_ns=1_000_000_000,now_ns=1_010_000_000)
    self.assertEqual(struct.unpack('<Qq',rx.recv(16)),(1_250_000_000,1000));self.assertEqual(ad.arm,[.1,.2,.3,.4,.5,.6])
   finally:rx.close();tx.close()
 def test_failed_arm_publish_never_sends_dh(self):
  class Adapter:
   def apply_joint_position(self,*_,**kw):return False
  class DH:
   def sendto(self,*_):raise AssertionError('must not command DH after arm failure')
  with self.assertRaises(RuntimeError):send_action(Adapter(),DH(),'unused',np.zeros(7),observation_ns=1,now_ns=1)
class BinaryWireTests(unittest.TestCase):
 def test_regression_values_use_native_accepted_binary_targets(self):
  class Adapter:
   def apply_joint_position(self,*args,**kw):return True
  class Socket:
   def sendto(self,data,path):self.data=data
  for value,expected in [(0.,0),(.25,0),(.499,0),(.5,1000),(.76,1000),(.999,1000),(1.,1000)]:
   sock=Socket();target=send_action(Adapter(),sock,'unused',np.array([0]*6+[value]),observation_ns=1_000_000_000,now_ns=1_010_000_000)
   self.assertEqual(target,expected)
   self.assertEqual(struct.unpack('<Qq',sock.data),(1_250_000_000,expected))

if __name__=='__main__':unittest.main()
