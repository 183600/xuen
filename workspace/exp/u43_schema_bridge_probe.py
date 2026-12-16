#!/usr/bin/env python3
import json
meta=json.load(open('/home/runner/work/xuen/xuen/workspace/exp/u43_dataset_meta_probe_results.json'))['datasets']
tr=set(meta['HangCup']['features'].keys())
eval_obs={"observation.images.cam_left_high","observation.images.cam_right_high","observation.images.cam_left_wrist","observation.images.cam_right_wrist","observation.state.left_arm","observation.state.right_arm","observation.state.left_ee_pose_gripper_base","observation.state.right_ee_pose_gripper_base","observation.state.left_gripper","observation.state.right_gripper","observation.state.lower_body","observation.language"}
eval_act={"action.left_arm","action.right_arm","action.left_gripper","action.right_gripper","action.pivot","action.left_ee_pose_gripper_base","action.right_ee_pose_gripper_base"}
img_map={"observation.images.head_stereo_left":"observation.images.cam_left_high",
 "observation.images.head_stereo_right":"observation.images.cam_right_high",
 "observation.images.wrist_left":"observation.images.cam_left_wrist",
 "observation.images.wrist_right":"observation.images.cam_right_wrist"}
res={"date":"2026-12-16","n_dataset_features":len(tr),"n_eval_obs":len(eval_obs),"n_eval_actions":len(eval_act),
 "exact_eval_obs_in_dataset":sorted(eval_obs & tr),
 "mapped_image_pairs":img_map,
 "eval_obs_only":sorted(eval_obs-tr),
 "dataset_obs_extra":sorted([k for k in tr if k.startswith('observation.') and k not in eval_obs]),
 "dataset_action_extra":sorted([k for k in tr if k.startswith('action.') and k not in eval_act]),
 "notes":["observation.language absent from parquet (F52)","torso-frame EE, legs, waist_state, torso state are dataset-only"],
 "all_32_tasks_same_feature_set": all(set(v['features'].keys())==tr for v in meta.values() if v.get('features'))}
json.dump(res,open('/home/runner/work/xuen/xuen/workspace/exp/u43_schema_bridge_probe_results.json','w'),indent=1)
print(json.dumps({k:v for k,v in res.items() if k not in ('mapped_image_pairs',)},indent=1)[:1500])
