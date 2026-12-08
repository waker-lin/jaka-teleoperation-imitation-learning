"""Hold a requested grasp pose until measured motion settles before closing.

This checks robot arrival at the policy pose, not alignment with an object.
It does not localize the object or add a Cartesian position offset.
"""
import math
import numpy as np


class ModelKinematics:
    def __init__(self, config):
        from quest_jaka_sim.simulation import SharedJakaTargetGenerator
        self.generator = SharedJakaTargetGenerator(config)

    def pose(self, q):
        import mujoco
        g = self.generator
        g.ik.data.qpos[g.arm_qpos_ids] = q
        mujoco.mj_forward(g.model, g.ik.data)
        return (g.ik.data.xpos[g.palm_body_id].copy()*1000.,
                g.ik.data.xmat[g.palm_body_id].reshape(3,3).copy())


class GraspArrivalGate:
    POSITION_MM = 3.
    ORIENTATION_DEG = 3.
    TCP_SPEED_MM_S = 10.
    JOINT_SPEED_RAD_S = .05
    SETTLE_NS = 150_000_000
    TIMEOUT_NS = 3_000_000_000

    def __init__(self, kinematics):
        self.kinematics = kinematics
        self.state = 'open'
        self.goal = None
        self.pending_ns = None
        self.settled_ns = None
        self.previous = None
        self.last_speeds = None

    def step(self, policy_action, measured_q, measured_ns, now_ns):
        a = np.asarray(policy_action, dtype=float).copy()
        q = np.asarray(measured_q, dtype=float)
        if a.shape != (7,) or q.shape != (6,) or not np.isfinite(a).all() or not np.isfinite(q).all():
            raise ValueError('invalid grasp arrival state/action')
        if type(measured_ns) is not int or not 0 <= now_ns-measured_ns <= 100_000_000:
            raise ValueError('stale or future grasp arrival measurement')
        position, rotation = self.kinematics.pose(q)
        new_sample = self.previous is None or measured_ns != self.previous[0]
        if self.previous is not None:
            t, old_q, old_position = self.previous
            if measured_ns < t:raise ValueError('grasp measurement timestamp regressed')
            if measured_ns > t:
                dt = (measured_ns-t)/1e9
                self.last_speeds = (float(np.linalg.norm(position-old_position)/dt),
                                    float(np.max(np.abs(q-old_q))/dt)) if dt <= .1 else None
        if new_sample:self.previous = (measured_ns, q.copy(), position.copy())
        info = {'state':self.state, 'object_alignment_verified':False,
                'tcp_offset_base_mm':[0.,0.,0.]}
        if a[6] >= .5:
            if self.state == 'waiting_arrival':info['event']='model_cancelled_close'
            self.state='open';self.goal=None;self.pending_ns=None;self.settled_ns=None
            info['state']=self.state
            return a,info
        if self.state == 'closed':return a,info
        if self.state == 'open':
            self.goal=a[:6].copy();self.goal_pose=self.kinematics.pose(self.goal)
            self.pending_ns=now_ns;self.settled_ns=None;self.state='waiting_arrival'
            info['event']='holding_grasp_pose_before_close'
        target_position,target_rotation=self.goal_pose
        error_mm=float(np.linalg.norm(target_position-position))
        cosine=float(np.clip((np.trace(target_rotation.T@rotation)-1.)/2.,-1.,1.))
        error_deg=math.degrees(math.acos(cosine))
        speeds=self.last_speeds
        arrived=(error_mm<=self.POSITION_MM and error_deg<=self.ORIENTATION_DEG
                 and speeds is not None and speeds[0]<=self.TCP_SPEED_MM_S
                 and speeds[1]<=self.JOINT_SPEED_RAD_S)
        if new_sample:
            if arrived:
                if self.settled_ns is None:self.settled_ns=measured_ns
            else:self.settled_ns=None
        settled=(arrived and self.settled_ns is not None
                 and measured_ns-self.settled_ns>=self.SETTLE_NS)
        info.update(state=self.state,position_error_mm=error_mm,orientation_error_deg=error_deg,
                    measured_tcp_speed_mm_s=None if speeds is None else speeds[0],
                    measured_joint_speed_rad_s=None if speeds is None else speeds[1],
                    frozen_grasp_joint_target_rad=self.goal.tolist(),
                    frozen_tcp_model_mm=target_position.tolist(),
                    pending_ms=(now_ns-self.pending_ns)/1e6)
        if now_ns-self.pending_ns>self.TIMEOUT_NS:
            raise ValueError('grasp arrival timeout before closing: position_error_mm=%.2f orientation_error_deg=%.2f'%(error_mm,error_deg))
        a[:6]=self.goal
        if settled:
            a[6]=0.;self.state='closed';info.update(state='closed',event='arrival_confirmed_close')
        else:a[6]=1.
        return a,info
