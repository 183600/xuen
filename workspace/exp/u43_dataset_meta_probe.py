import json, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
names = ["HangCup","ArrangePlates","ArrangeTestTubes","ZipUp","ColorArrangement","Unlock",
"DisconnectEthernet","ConveyorSorting","FruitCollection","FoldTowel","OrganizeBookshelf",
"FruitSorting","SpellRobot","OrganizePencilCase","OrganizeStationery","StackBowls","StoreCups",
"OrganizeTools","PackDoll","PackBag","PackPhone","StoreEarphones","StorePaddle","PaperCupStacking",
"PickOutBatteries","ToolboxStorage","PlugCharger","SyringeWaterTransfer","PlugInEthernet",
"PlacePhotoFrame","RemovePinnedNote","PourOutMedicine"]
def get(n):
    u=f"https://huggingface.co/datasets/unitreerobotics/G1_Dex1_{n}/resolve/main/meta/info.json"
    req=urllib.request.Request(u, headers={"User-Agent":"Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            d=json.load(r)
        return n, {"ok":True,"total_episodes":d.get("total_episodes"),"total_frames":d.get("total_frames"),
                   "fps":d.get("fps"),"robot_type":d.get("robot_type"),"codebase_version":d.get("codebase_version"),
                   "features":d.get("features")}
    except Exception as e:
        return n, {"ok":False,"error":str(e)}
with ThreadPoolExecutor(max_workers=8) as ex:
    res=dict(ex.map(get,names))
json.dump({"date":"2026-12-16","source":"huggingface meta/info.json","datasets":res}, open("u43_dataset_meta_probe_results.json","w"), ensure_ascii=False, indent=1)
ok=[(k,v) for k,v in res.items() if v.get("ok")]
print("ok",len(ok),"episodes",sum(v['total_episodes'] for _,v in ok),"frames",sum(v['total_frames'] for _,v in ok))
for n,v in ok[:3]:
    print(n, v['total_episodes'], v['total_frames'], list(v['features'].keys()))
# schema union
keys=set()
for _,v in ok: keys.update(v['features'].keys())
print("union feature keys:", sorted(keys))
# per-dataset episode extremes
xs=sorted(((v['total_episodes'],n) for n,v in ok))
print("episodes min/max:", xs[:3], xs[-3:])
# frame length stats
lens=[v['total_frames']/v['total_episodes'] for _,v in ok]
print("mean ep len:", sum(lens)/len(lens), "min", min(lens), "max", max(lens))
