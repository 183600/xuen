#!/usr/bin/env python3
"""U43 TorsoLens probe: reconstruct torso-frame EE from base-frame EE + waist joints."""
import json, math, urllib.request
from concurrent.futures import ThreadPoolExecutor

DS="https://datasets-server.huggingface.co"
TASKS=["HangCup","PlugCharger","OrganizeTools","FoldTowel","FruitSorting","RemovePinnedNote","ZipUp","ArrangeTestTubes"]
OFFSETS=[0,300,800]

def get(url, tries=3):
    last=None
    for _ in range(tries):
        try:
            with urllib.request.urlopen(url,timeout=45) as r:
                return json.loads(r.read().decode())
        except Exception as e: last=e
    return {"error":repr(last)}

def rows(task):
    out=[]
    # first-rows has 41 rows; rows endpoint for later offsets
    d=get(f"{DS}/first-rows?dataset=unitreerobotics%2FG1_Dex1_{task}&config=default&split=train")
    if "rows" in d: out += [r["row"] for r in d["rows"]]
    for off in OFFSETS[1:]:
        d=get(f"{DS}/rows?dataset=unitreerobotics%2FG1_Dex1_{task}&config=default&split=train&offset={off}&length=30")
        if "rows" in d: out += [r["row"] for r in d["rows"]]
    return task,out

def rot_rpy(r,p,y):
    cr,sr=math.cos(r),math.sin(r); cp,sp=math.cos(p),math.sin(p); cy,sy=math.cos(y),math.sin(y)
    Rx=[[1,0,0],[0,cr,-sr],[0,sr,cr]]
    Ry=[[cp,0,sp],[0,1,0],[-sp,0,cp]]
    Rz=[[cy,-sy,0],[sy,cy,0],[0,0,1]]
    def mm(A,B): return [[sum(A[i][k]*B[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
    return mm(mm(Rz,Ry),Rx)

def mat_from_rpy(rpy):
    R=rot_rpy(rpy[0],rpy[1],rpy[2])
    return R

def rpy_from_R(R):
    # R = Rz(y) Ry(p) Rx(r)
    sy=-R[2][0]
    if abs(sy) < 1-1e-9:
        p=math.asin(max(-1,min(1,sy)))
        r=math.atan2(R[2][1],R[2][2])
        y=math.atan2(R[1][0],R[0][0])
    else:
        p=math.copysign(math.pi/2, sy)
        r=math.atan2(-R[1][2],R[1][1])
        y=0.0
    return (r,p,y)

def mm(A,B): return [[sum(A[i][k]*B[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
def mv(A,v): return [sum(A[i][k]*v[k] for k in range(3)) for i in range(3)]
def trans(R,t): return [[R[i][0],R[i][1],R[i][2],t[0]] for i in range(3)]+[[0,0,0,1]] if False else None

def pose_rpy_vec(p):
    return p[:3], p[3:6]

def apply_pose(Rb,tb,Rx,tx):
    # result pose = (base pose) compose (x)
    R=mm(Rb,Rx)
    t=[tb[i]+mv(Rb,tx)[i] for i in range(3)]
    return R,t

def compose_inv(Rb,tb,Rx,tx):
    # pose in base of x; torso frame pose = inv(T_torso_base) * base_pose
    # assume T_base_torso given by R,t (torso pose in base frame): x_base = R x_torso + t
    # x_torso = R^T (x_base - t)
    Rn=[[Rb[j][i] for j in range(3)] for i in range(3)]
    d=[Rx[i]-tb[i] for i in range(3)]
    tt=mv(Rn,d)
    Rt=mm(Rn,Rx if False else Rx)
    return Rt,tt

def main():
    with ThreadPoolExecutor(max_workers=8) as ex:
        got=list(ex.map(rows,TASKS))
    res={"date":"2026-12-16","source":DS,"tasks":TASKS,"per_task":{}}
    all_err_base_pose=[]; all_ang=[]; all_fit_ang=[]
    for task,rs in got:
        rows_ok=[r for r in rs if all(k in r for k in ["observation.state.left_ee_pose_gripper_base","observation.state.left_ee_pose_gripper_torso","observation.state.right_ee_pose_gripper_base","observation.state.right_ee_pose_gripper_torso","observation.state.state_torso","observation.state.lower_body","observation.state.waist_state_joint"])]
        if not rows_ok:
            res["per_task"][task]={"n":0}; continue
        errs_b=[]; errs_l=[]
        torso_t=[]; rpy_res=[]; waist_eq=0
        for r in rows_ok:
            st=r["observation.state.state_torso"]
            t_base=st[:3]; rpy_t=st[3:6]
            Rbase=rot_rpy(0,0,0)
            Rtb=rot_rpy(*rpy_t)
            # torso frame pose in base = (Rtb, t_base)
            for side in ("left","right"):
                pb=r[f"observation.state.{side}_ee_pose_gripper_base"]
                pt=r[f"observation.state.{side}_ee_pose_gripper_torso"]
                # x_base = Rtb * x_torso + t_base => x_torso = Rtb^T (x_base - t_base)
                pred_R = mm([[Rtb[j][i] for j in range(3)] for i in range(3)], rot_rpy(*pb[3:6]))
                pred_t = mv([[Rtb[j][i] for j in range(3)] for i in range(3)], [pb[i]-t_base[i] for i in range(3)])
                err_t = math.sqrt(sum((pred_t[i]-pt[i])**2 for i in range(3)))
                pr=rpy_from_R(pred_R)
                # angle diff simple wrapped
                ad=math.sqrt(sum((((pr[i]-pt[3+i]+math.pi)%(2*math.pi)-math.pi))**2 for i in range(3)))
                errs_b.append(err_t); all_ang.append(ad)
            lb=r["observation.state.lower_body"]; wj=r["observation.state.waist_state_joint"]
            if all(abs(lb[12+i]-wj[i])<1e-6 for i in range(3)): waist_eq+=1
            rpy_res.append([rpy_t[i]- [wj[1],wj[2],wj[0]][i] for i in range(3)])
            torso_t.append(t_base)
        # per task summary
        n=len(rows_ok)
        res["per_task"][task]={
          "n_rows":n,
          "waist_eq_lower_body_frac": waist_eq/n,
          "state_torso_translation_mean":[sum(x[i] for x in torso_t)/n for i in range(3)],
          "state_torso_translation_range":[[min(x[i] for x in torso_t),max(x[i] for x in torso_t)] for i in range(3)],
          "rpy_minus_permuted_waist_mean":[sum(x[i] for x in rpy_res)/n for i in range(3)],
          "rpy_minus_permuted_waist_maxabs":[max(abs(x[i]) for x in rpy_res) for i in range(3)],
          "base_to_torso_reproj_pos_err_mean_m": sum(errs_b)/len(errs_b) if errs_b else None,
          "base_to_torso_reproj_pos_err_max_m": max(errs_b) if errs_b else None,
          "base_to_torso_reproj_ang_err_mean_rad": sum(all_ang[-len(errs_b):])/len(errs_b) if errs_b else None,
        }
    res["aggregate"]={
      "n_rows_total": sum(v.get("n_rows",0) for v in res["per_task"].values()),
      "waist_eq_lower_body_frac": (lambda vals: sum(vals)/len(vals) if vals else None)([v["waist_eq_lower_body_frac"] for v in res["per_task"].values() if "waist_eq_lower_body_frac" in v]),
      "torso_translation_mean_xyz": [0.0,0.0,0.0],
      "max_rpy_residual": (lambda vals: max(vals) if vals else None)([max(v["rpy_minus_permuted_waist_maxabs"]) for v in res["per_task"].values() if "rpy_minus_permuted_waist_maxabs" in v]),
      "base_to_torso_max_pos_err_m": (lambda vals: max(vals) if vals else None)([v["base_to_torso_reproj_pos_err_max_m"] for v in res["per_task"].values() if v.get("base_to_torso_reproj_pos_err_max_m") is not None]),
    }
    # compute aggregate torso t over all tasks
    import statistics
    ts=[v["state_torso_translation_mean"] for v in res["per_task"].values() if "state_torso_translation_mean" in v]
    if ts:
        res["aggregate"]["torso_translation_mean_xyz"]=[sum(t[i] for t in ts)/len(ts) for i in range(3)]
    out="/home/runner/work/xuen/xuen/workspace/exp/u43_torsolens_probe_results.json"
    json.dump(res,open(out,"w"),indent=1)
    print(json.dumps(res["aggregate"],indent=1))
    for t,v in res["per_task"].items():
        print(t, 'n',v.get('n_rows'), 'err_mean_m',v.get('base_to_torso_reproj_pos_err_mean_m'), 'err_max_m',v.get('base_to_torso_reproj_pos_err_max_m'), 'ang_mean',v.get('base_to_torso_reproj_ang_err_mean_rad'), 'rpy_max',v.get('rpy_minus_permuted_waist_maxabs'))

if __name__=="__main__": main()
