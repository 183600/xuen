"""Toy: material-conditioned 3D-perception routing (passive cues + optional active probe).
Pure stdlib. Illustrative parameters, NOT a benchmark result."""
import json, math, random
random.seed(20261214)
TAU=2.0
CUES = {
 'matte_rigid': {
   'stereo':(0.2,0.8,0.01,4.0), 'monodepth':(0.5,1.5,0.02,5.0),
   'shading_normals':(0.4,1.2,0.01,3.0), 'silhouette_prior':(0.8,1.8,0.02,5.0)},
 'specular_metal': {
   'stereo':(1.0,4.0,0.20,15.0), 'monodepth':(1.5,5.0,0.18,18.0),
   'shading_normals':(0.8,2.0,0.06,8.0), 'silhouette_prior':(1.2,2.6,0.10,9.0)},
 'transparent_glass': {
   'stereo':(8.0,3.0,0.25,20.0), 'monodepth':(7.0,3.5,0.22,22.0),
   'shading_normals':(2.0,3.0,0.12,10.0), 'silhouette_prior':(1.0,1.5,0.04,6.0)},
 'deformable_fabric': {
   'stereo':(2.0,5.0,0.15,15.0), 'monodepth':(2.5,6.0,0.15,18.0),
   'shading_normals':(1.5,3.0,0.08,9.0), 'silhouette_prior':(1.2,2.2,0.06,7.0)},
}
PROBE_COST_S=0.4
# residual failure after a contact probe (probe cannot metric-ize deformables)
PROBE_POST = {'matte_rigid':0.60,'specular_metal':0.15,'transparent_glass':0.20,'deformable_fabric':0.85}
M=list(CUES)
def sample(b,s,p,sc):
    return random.gauss(b,sc) if random.random()<p else random.gauss(b,s)
def fail(e): return abs(e)>TAU
N=200000
res={}
for mat,cues in CUES.items():
    mono_f=mono_rm=route_f=0.0; cnt={}
    for _ in range(N):
        es=sample(*cues['stereo']); em=sample(*cues['monodepth'])
        e=0.5*(es+em); mono_f+=fail(e); mono_rm+=e*e
        best=min(cues,key=lambda c:abs(cues[c][0])+cues[c][1]+cues[c][2]*cues[c][3])
        e2=sample(*cues[best]); route_f+=fail(e2); cnt[best]=cnt.get(best,0)+1
    res[mat]={'monolithic_fail':mono_f/N,'monolithic_rmse':math.sqrt(mono_rm/N),
              'routed_passive_fail':route_f/N,
              'routed_cue':{k:round(v/N,3) for k,v in cnt.items()}}
# router trained classifier accuracy (illustrative)
ACC={'matte_rigid':[0.92,0.05,0.01,0.02],'specular_metal':[0.06,0.86,0.04,0.04],
     'transparent_glass':[0.02,0.06,0.88,0.04],'deformable_fabric':[0.03,0.04,0.03,0.90]}
def eval_cue(true_mat,pred_mat):
    cues=CUES[pred_mat]
    best=min(cues,key=lambda c:abs(cues[c][0])+cues[c][1]+cues[c][2]*cues[c][3])
    return CUES[true_mat][best]
conf={}
for t in M:
    f=0; n=N//4
    for _ in range(n):
        r=random.random(); acc=0; p=M[-1]
        for j,pr in enumerate(ACC[t]):
            acc+=pr
            if r<=acc: p=M[j]; break
        f+=fail(sample(*eval_cue(t,p)))
    conf[t]=f/n
TASKS=[('plug_in_ethernet','specular_metal',0.40),('plug_charger','specular_metal',0.40),
 ('unlock','specular_metal',0.40),('disconnect_ethernet','specular_metal',0.50),
 ('open_pill_bottle','transparent_glass',0.50),('syring_water','transparent_glass',0.50),
 ('fold_towel','deformable_fabric',0.20),('zip_up','deformable_fabric',0.50),
 ('pack_bag','deformable_fabric',0.25),('stack_cups','matte_rigid',0.40),
 ('sort_fruit','matte_rigid',0.40),('hang_the_cup','matte_rigid',0.50)]
ms=rs=cs=0.0
for _,mat,w in TASKS:
    ms+=w*(1-res[mat]['monolithic_fail']); rs+=w*(1-res[mat]['routed_passive_fail']); cs+=w*(1-conf[mat])
ms/=len(TASKS); rs/=len(TASKS); cs/=len(TASKS)
def voi(mat,lam,weights):
    pre=res[mat]['routed_passive_fail']; post=pre*PROBE_POST[mat]; dP=pre-post
    return [(w,round(w*dP,4),round(lam*PROBE_COST_S,4),bool(w*dP>lam*PROBE_COST_S)) for w in weights]
out={'tolerance_mm':TAU,'per_material':res,
 'router_confusion_fail':{k:round(v,4) for k,v in conf.items()},
 'portfolio_last_step_score':{'monolithic':round(ms,4),'routed_oracle_material':round(rs,4),'routed_predicted_material':round(cs,4)},
 'probe_voi_lam0.04':{mat:voi(mat,0.04,[0.1,0.2,0.25,0.4,0.5]) for mat in M},
 'probe_deltaP':{mat:round(res[mat]['routed_passive_fail']*(1-PROBE_POST[mat]),4) for mat in M}}
print(json.dumps(out,indent=2,ensure_ascii=False))
open('/home/runner/work/xuen/xuen/workspace/exp/u22_material_routing_results.json','w').write(json.dumps(out,indent=2,ensure_ascii=False))
