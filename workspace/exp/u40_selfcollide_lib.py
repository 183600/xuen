import os, glob, json, math
import numpy as np
import xml.etree.ElementTree as ET
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation as R

XML=os.environ.get('G1_XML','/tmp/g1_body29.xml')
MESH_DIR=os.environ.get('G1_MESH_DIR','/tmp/g1_meshes')

def stl_points(path, spacing=0.02, rng=None):
    data=open(path,'rb').read()
    count=int(np.frombuffer(data,'<u4',1,80)[0])
    if len(data)==84+50*count:
        dt=np.dtype([('n','<f4',3),('v','<f4',(3,3)),('a','<u2')])
        tri=np.frombuffer(data,dt,count,84)['v'].astype(float)
    else:
        raise ValueError(path)
    a,b,c=tri[:,0],tri[:,1],tri[:,2]
    area=0.5*np.linalg.norm(np.cross(b-a,c-a),axis=1)
    n=np.ceil(area/(0.25*spacing**2)).astype(int)
    n=np.maximum(n,1)
    # cap memory: sample uniformly if huge
    index=np.repeat(np.arange(count),n)
    if rng is None: rng=np.random.default_rng(0)
    u,v=rng.random(len(index)),rng.random(len(index))
    flip=u+v>1.0
    u[flip],v[flip]=1.0-u[flip],1.0-v[flip]
    pts=a[index]+u[:,None]*(b-a)[index]+v[:,None]*(c-a)[index]
    pts=np.vstack([pts,tri.reshape(-1,3)])
    keys=np.unique(np.round(pts/spacing).astype(np.int64),axis=0,return_index=True)[1]
    return pts[keys]

def quat_mat(q):
    # w x y z
    return R.from_quat([q[1],q[2],q[3],q[0]]).as_matrix()

# parse mesh map
root=ET.parse(XML).getroot()
meshes={}
for m in root.find('asset').findall('mesh'):
    name=m.get('name') or m.get('file').split('.')[0]
    meshes[name]=m.get('file')

rng=np.random.default_rng(0)
cloud_cache={}
def mesh_cloud(meshname):
    if meshname in cloud_cache: return cloud_cache[meshname]
    fn=meshes.get(meshname, meshname if meshname.endswith('.STL') else meshname+'.STL')
    pts=stl_points(os.path.join(MESH_DIR,fn),float(os.environ.get('SC_SPACING','0.02')),rng)
    cloud_cache[meshname]=pts
    return pts

# body tree
bodies={}
order=[]
def walk(b, parent=None):
    name=b.get('name')
    pos=np.array([float(x) for x in b.get('pos','0 0 0').split()])
    quat=np.array([float(x) for x in b.get('quat','1 0 0 0').split()])
    joints=[]
    for j in b.findall('joint'):
        jt=j.get('type','hinge')
        if jt=='free': continue
        axis=np.array([float(x) for x in j.get('axis','0 0 1').split()])
        joints.append((j.get('name'),axis))
    geoms=[]
    for g in b.findall('geom'):
        cl=g.get('class')
        # collision if class collision or no class & contype !=0 (hand14 etc). Body29 visual class has contype=0
        if cl=='visual' or g.get('contype')=='0' or g.get('conaffinity')=='0': continue
        if cl not in ('collision',None): continue
        gpos=np.array([float(x) for x in g.get('pos','0 0 0').split()])
        gquat=np.array([float(x) for x in g.get('quat','1 0 0 0').split()])
        gt=g.get('type','mesh')
        if gt=='mesh':
            # skip hand? no, keep
            geoms.append(('mesh',g.get('mesh'),gpos,gquat,None))
        elif gt=='cylinder':
            size=np.array([float(x) for x in g.get('size').split()])
            geoms.append(('cylinder',None,gpos,gquat,size))
        elif gt=='sphere':
            size=np.array([float(x) for x in g.get('size').split()])
            geoms.append(('sphere',None,gpos,gquat,size))
        elif gt=='box':
            size=np.array([float(x) for x in g.get('size').split()])
            geoms.append(('box',None,gpos,gquat,size))
    # add rubber hand visual mesh as collision proxy (in wrist_yaw body)
    if name in ('left_wrist_yaw_link','right_wrist_yaw_link'):
        for g in b.findall('geom'):
            if g.get('class')=='visual' and g.get('mesh','').endswith('rubber_hand'):
                gpos=np.array([float(x) for x in g.get('pos','0 0 0').split()])
                gquat=np.array([float(x) for x in g.get('quat','1 0 0 0').split()])
                geoms.append(('mesh',g.get('mesh'),gpos,gquat,None))
    bodies[name]=dict(name=name,parent=parent,pos=pos,quat=quat,joints=joints,geoms=geoms)
    order.append(name)
    for c in b.findall('body'):
        walk(c,name)

for b in root.find('worldbody').findall('body'):
    walk(b,None)

# precompute local geom clouds in body frame
def geom_cloud(g):
    gt,mesh,gpos,gquat,size=g
    if gt=='mesh':
        pts=mesh_cloud(mesh)
    elif gt=='cylinder':
        r,h=size[0],size[1]
        # sample surface points
        nang=24; nh=8
        ang=np.linspace(0,2*np.pi,nang,endpoint=False)
        zs=np.linspace(-h,h,nh)
        pts=np.array([[r*np.cos(a),r*np.sin(a),z] for a in ang for z in zs])
        # caps
        for z in (-h,h):
            for rr in (0,r*0.6):
                pts=np.vstack([pts,[[rr*np.cos(a),rr*np.sin(a),z] for a in ang]])
    elif gt=='sphere':
        r=size[0]
        # fibonacci points
        n=100; i=np.arange(n)+0.5; phi=np.arccos(1-2*i/n); th=np.pi*(1+5**0.5)*i
        pts=np.c_[r*np.sin(phi)*np.cos(th),r*np.sin(phi)*np.sin(th),r*np.cos(phi)]
    elif gt=='box':
        sx,sy,sz=size
        # corners/face grid simple
        grid=np.linspace(-1,1,5)
        pts=[]
        for x in grid:
            for y in grid:
                for z in grid:
                    if max(abs(x),abs(y),abs(z))>0.999: pts.append([x*sx,y*sy,z*sz])
        pts=np.array(pts)
    else:
        pts=np.zeros((0,3))
    if len(pts):
        M=quat_mat(gquat)
        pts=pts@M.T+gpos
    return pts

geom_local={}
for bn,b in bodies.items():
    geom_local[bn]=[geom_cloud(g) for g in b['geoms']]

# mapping joint names to values
JOINT_SIDE={
 'left':['left_shoulder_pitch_joint','left_shoulder_roll_joint','left_shoulder_yaw_joint','left_elbow_joint','left_wrist_roll_joint','left_wrist_pitch_joint','left_wrist_yaw_joint'],
 'right':['right_shoulder_pitch_joint','right_shoulder_roll_joint','right_shoulder_yaw_joint','right_elbow_joint','right_wrist_roll_joint','right_wrist_pitch_joint','right_wrist_yaw_joint'],
}
WAIST=['waist_yaw_joint','waist_roll_joint','waist_pitch_joint']

def fk(qmap):
    world={}
    for bn in order:
        b=bodies[bn]
        T=np.eye(4)
        T[:3,3]=b['pos']; T[:3,:3]=quat_mat(b['quat'])
        for jn,axis in b['joints']:
            q=qmap.get(jn,0.0)
            Rj=R.from_rotvec(axis/np.linalg.norm(axis)*q).as_matrix()
            Tj=np.eye(4); Tj[:3,:3]=Rj
            T=T@Tj
        if b['parent'] is not None:
            world[bn]=world[b['parent']]@T
        else:
            world[bn]=T
    return world

def body_cloud(bn, world):
    T=world[bn]; out=[]
    for pts in geom_local[bn]:
        if len(pts):
            out.append(pts@T[:3,:3].T+T[:3,3])
    return np.vstack(out) if out else np.zeros((0,3))

def groups():
    left=[bn for bn in bodies if bn.startswith('left_') and any(k in bn for k in ['shoulder_pitch','shoulder_roll','shoulder_yaw','elbow','wrist_roll','wrist_pitch','wrist_yaw'])]
    right=[bn for bn in bodies if bn.startswith('right_') and any(k in bn for k in ['shoulder_pitch','shoulder_roll','shoulder_yaw','elbow','wrist_roll','wrist_pitch','wrist_yaw'])]
    distal_l=[bn for bn in left if any(k in bn for k in ['elbow','wrist_roll','wrist_pitch','wrist_yaw'])]
    upper_l=[bn for bn in left if 'shoulder' in bn]
    distal_r=[bn for bn in right if any(k in bn for k in ['elbow','wrist_roll','wrist_pitch','wrist_yaw'])]
    upper_r=[bn for bn in right if 'shoulder' in bn]
    torso=[bn for bn in bodies if any(k in bn for k in ['pelvis','waist_','torso','head','logo'])]
    legs=[bn for bn in bodies if any(k in bn for k in ['hip','knee','ankle'])]
    return dict(left=left,right=right,distal_l=distal_l,upper_l=upper_l,distal_r=distal_r,upper_r=upper_r,torso=torso,legs=legs)
G=groups()

def cat_cloud(names, world):
    cs=[body_cloud(bn,world) for bn in names]
    cs=[c for c in cs if len(c)]
    return np.vstack(cs) if cs else np.zeros((0,3))

def clearance(qmap):
    world=fk(qmap)
    clouds={k:cat_cloud(v,world) for k,v in G.items()}
    res={}
    def mind(a,b):
        if len(a)==0 or len(b)==0: return float('nan')
        return float(cKDTree(a).query(b)[0].min())
    res['arm_arm']=mind(clouds['left'],clouds['right'])
    res['left_distal_static']=min(mind(clouds['distal_l'],clouds['torso']),mind(clouds['distal_l'],clouds['legs']))
    res['right_distal_static']=min(mind(clouds['distal_r'],clouds['torso']),mind(clouds['distal_r'],clouds['legs']))
    res['left_hand_self']=mind(clouds['distal_l'],clouds['upper_l'])
    res['right_hand_self']=mind(clouds['distal_r'],clouds['upper_r'])
    res['left_upper_static']=mind(clouds['upper_l'],clouds['torso'])
    res['right_upper_static']=mind(clouds['upper_r'],clouds['torso'])
    return res

if __name__=='__main__':
    # quick test one frame from hangcup
    import json as J
    f='/home/runner/work/xuen/xuen/workspace/exp/duo_rows_cache/HangCup_0.json'
    r=J.load(open(f))['rows'][0]['row']
    qmap={}
    for side in ('left','right'):
        for jn,val in zip(JOINT_SIDE[side], r[f'observation.state.{side}_arm']):
            qmap[jn]=val
    for jn,val in zip(WAIST, r.get('observation.state.waist_state_joint',[0,0,0])):
        qmap[jn]=val
    print('cloud sizes',{k:len(cat_cloud(v,fk(qmap))) for k,v in G.items()})
    print(clearance(qmap))
