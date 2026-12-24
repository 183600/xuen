# Interface alignment evidence (retrieved 2026-12-24)

- Source: https://datasets-server.huggingface.co/first-rows?dataset=unitreerobotics%2FG1_Dex1_HangCup&config=default&split=train (saved as first_rows_hangcup.json)
- Source: https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/resolve/main/meta/tasks.parquet (saved as tasks_hangcup.parquet)
- Parquet features include observation.state.left_arm/right_arm/left_gripper/right_gripper/lower_body/left_ee_pose_gripper_base/right_ee_pose_gripper_base + action.left_arm/right_arm/left_gripper/right_gripper/pivot/left_ee_pose_gripper_base/right_ee_pose_gripper_base.
- Parquet has NO observation.language column; instruction text is in meta/tasks.parquet keyed by task_index. HangCup task string contains 5 paraphrases separated by '@'.
- Video keys in HF lerobot metadata: observation.images.head_stereo_left, head_stereo_right, wrist_left, wrist_right (640x480, 30fps, av1).
- Eval obs keys: observation.images.cam_left_high, cam_right_high, cam_left_wrist, cam_right_wrist. Name mapping unverified -> E1 unit test.
- lerobot API metadata reports hasState: False, but parquet rows contain full observation.state.* fields -> do not trust hasState flag.
