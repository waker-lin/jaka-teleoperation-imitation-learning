import unittest
import numpy as np
from grasp_arrival import GraspArrivalGate

class LinearKinematics:
    def pose(self,q):
        a=q[3];r=np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]])
        return np.asarray(q[:3])*1000.,r

class ArrivalTests(unittest.TestCase):
    def setUp(self):self.g=GraspArrivalGate(LinearKinematics());self.t=1_000_000_000
    def call(self,a,q,t):return self.g.step(a,q,int(t),int(t))
    def test_arm_goal_frozen_and_gripper_open_while_approaching(self):
        a=np.array([.02,0,0,0,0,0,0.]);out,_=self.call(a,np.zeros(6),self.t)
        self.assertEqual(out[6],1.)
        a[0]=.04;out,_=self.call(a,np.zeros(6),self.t+50_000_000)
        self.assertEqual(out[0],.02);self.assertEqual(out[6],1.)
    def test_close_only_after_distinct_settled_measurements(self):
        a=np.zeros(7);q=np.zeros(6)
        for dt in [0,50,100,150]:
            out,_=self.call(a,q,self.t+dt*1_000_000);self.assertEqual(out[6],1.)
        out,info=self.call(a,q,self.t+200_000_000)
        self.assertEqual(out[6],0.);self.assertEqual(info['event'],'arrival_confirmed_close')
    def test_duplicate_measurements_do_not_confirm_dwell(self):
        a=np.zeros(7);q=np.zeros(6);self.call(a,q,self.t);self.call(a,q,self.t+50_000_000)
        for dt in [60,80,100]:
            out,_=self.g.step(a,q,self.t+50_000_000,self.t+dt*1_000_000)
            self.assertEqual(out[6],1.)
    def test_motion_and_orientation_prevent_closing(self):
        a=np.zeros(7)
        for i in range(8):
            q=np.zeros(6);q[0]=.002 if i%2 else 0
            out,_=self.call(a,q,self.t+i*50_000_000);self.assertEqual(out[6],1.)
        self.g=GraspArrivalGate(LinearKinematics())
        for i in range(8):
            q=np.zeros(6);q[3]=.1
            out,_=self.call(a,q,self.t+i*50_000_000);self.assertEqual(out[6],1.)
    def test_open_request_cancels_pending_grasp_and_preserves_release(self):
        a=np.zeros(7);self.call(a,np.zeros(6),self.t)
        a[6]=1.;a[0]=.01;out,info=self.call(a,np.zeros(6),self.t+50_000_000)
        np.testing.assert_array_equal(out,a);self.assertEqual(info['event'],'model_cancelled_close')
    def test_unreachable_arrival_times_out_open(self):
        a=np.array([.02,0,0,0,0,0,0.]);self.call(a,np.zeros(6),self.t)
        with self.assertRaisesRegex(ValueError,'timeout'):
            self.call(a,np.zeros(6),self.t+3_000_000_001)
    def test_after_close_policy_motion_and_release_are_preserved(self):
        a=np.zeros(7)
        for i in range(5):self.call(a,np.zeros(6),self.t+i*50_000_000)
        a[0]=.01;out,_=self.call(a,np.zeros(6),self.t+250_000_000)
        np.testing.assert_array_equal(out,a)
        a[6]=1.;out,_=self.call(a,np.zeros(6),self.t+300_000_000)
        np.testing.assert_array_equal(out,a)
    def test_freshness_and_finiteness_not_bypassed(self):
        with self.assertRaises(ValueError):self.g.step(np.zeros(7),np.zeros(6),self.t,self.t+100_000_001)
        a=np.zeros(7);a[0]=float('nan')
        with self.assertRaises(ValueError):self.call(a,np.zeros(6),self.t)

if __name__=='__main__':unittest.main()
