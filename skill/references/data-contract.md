# 数据契约

## future-self.json（唯一事实源，本地存储）

```json
{
  "schema_version": 1,
  "created": "2026-11-23",
  "persona": {
    "horizon_years": 3,
    "portrait_summary": "…（含障碍与代价）",
    "portrait_obstacles": ["…"],
    "consent_photo": false,
    "disclaimer": "基于当前轨迹的可能未来模拟，非预测；数据为自报，不构成严格因果归因。"
  },
  "season": {"start": "2026-11-24", "days": 90, "end": "2027-02-21", "index": 1},
  "time_budget_min_per_week": 150,
  "goals": [{"id": "g1", "wish": "…", "outcome": "…可衡量",
             "obstacles": [{"type": "internal|external", "desc": "…"}],
             "milestones": [{"id": "m1", "due": "2026-12-24", "criterion": "…可核验"}]}],
  "micro_actions": [{"id": "a1", "goal_id": "g1", "anchor": "早餐后",
                     "action": "…", "if_then": "如果…，我就…",
                     "start_min": 2, "full_min": 15, "freq_per_week": 5,
                     "week_start": 1, "week_end": 13, "status": "active"}],
  "checkins": [{"date": "2026-11-24", "action_id": "a1", "status": "done|missed|blocked", "note": "…"}],
  "letters": [{"kind": "portrait|weekly|graduation", "date": "…", "path": "letters/…", "version": 1}],
  "calibrations": [{"date": "…", "reason": "…", "changes": "…"}]
}
```

## plan.json（模式 B 输入，引擎校验）

```json
{
  "wish": "90 天减重 4 公斤",
  "outcome": "体重从 78 公斤降到 74 公斤",
  "obstacles": [{"type": "internal", "desc": "晚上想吃夜宵"}],
  "time_budget_min_per_week": 150,
  "season_start": "2026-11-24",
  "milestones": [{"id": "m1", "due": "2026-12-24", "criterion": "体重 76 公斤"}],
  "micro_actions": [{"id": "a1", "anchor": "早餐后", "action": "快走",
                     "if_then": "如果吃完早餐，我就下楼快走",
                     "start_min": 2, "full_min": 15, "freq_per_week": 5}]
}
```

## interview.json（模式 A 输入）

```json
{"horizon_years": 3, "portrait_summary": "…", "portrait_obstacles": ["…"],
 "consent_photo": false, "season_start": "2026-11-24", "time_budget_min_per_week": 150}
```

规则：写操作走脚本（init/checkin）或 LLM 按契约编辑后重跑 plan 校验；checkin 的 status 只有 done/missed/blocked；无 streak 清零机制。
