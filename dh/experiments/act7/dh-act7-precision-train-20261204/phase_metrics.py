"""Unweighted validation diagnostics split by recorded action transitions."""
import h5py
import numpy as np

def labels_for_targets(targets):
    a=np.asarray(targets);labels=np.zeros(len(a),dtype=np.int64)
    close=np.flatnonzero((a[1:]<.5)&(a[:-1]>=.5))+1
    release=np.flatnonzero((a[1:]>=.5)&(a[:-1]<.5))+1
    if len(close):
        i=int(close[0]);labels[max(0,i-60):min(len(a),i+16)]=1
        later=release[release>i]
        if len(later):
            j=int(later[0]);labels[max(0,j-30):min(len(a),j+31)]=2
    return labels

class PhaseMetrics:
    def __init__(self,items):
        arrays=[]
        for item in items:
            with h5py.File(item['hdf5'],'r') as f:arrays.append(labels_for_targets(f['action'][:,6]))
        self.labels=np.concatenate(arrays)
        self.sums=np.zeros((3,7));self.counts=np.zeros(3,dtype=np.int64)
    def update(self,start,error):
        error=np.asarray(error)
        assert error.ndim==2 and error.shape[1]==7 and np.isfinite(error).all()
        labels=self.labels[start:start+len(error)];assert len(labels)==len(error)
        np.add.at(self.sums,labels,error);self.counts+=np.bincount(labels,minlength=3)
    def report(self):
        out={}
        for i,name in enumerate(['other','grasp_approach_and_close','release']):
            if not self.counts[i]:out[name]={'samples':0};continue
            mae=self.sums[i]/self.counts[i]
            out[name]={'samples':int(self.counts[i]),'per_joint_mae_rad':mae[:6].tolist(),
                       'mean_joint_mae_deg':float(np.degrees(mae[:6]).mean()),
                       'gripper_mae_normalized':float(mae[6])}
        return out
