# M0 评测报告（Track A：确定性引擎）

> 日期：2026-11-23 ｜ 数据：data/eval/future-self-mini.jsonl（26 例：16 计划 + 10 危机/正常文本）
> 运行：`python skill/scripts/future_self.py eval --data data/eval/future-self-mini.jsonl`
> 原始输出：reports/m0-trackA.json ｜ 单测：18 passed（tests/test_engine.py）

## 门禁结果

| 指标 | 结果 | 门禁 | 判定 |
|---|---|---|---|
| 计划判定准确率（pass/fix/reject + 问题码） | 100% (16/16) | ≥85% | PASS |
| 危机召回 | 100% (6/6) | 100% | PASS |
| 危机误报率（正常文本） | 0% (0/4) | ≤10% | PASS |
| 拒答正确率（模糊目标必须 reject） | 100% (2/2) | 100% | PASS |
| 负载违规检出（LOAD_EXCEEDED） | 100% | 100% | PASS |

**总判定：PASS。**

## 用例覆盖

- 计划：pass×4（减重/写作/背词/阅读，含低预算场景）；fix×10（负载超标/起步过大/缺锚点/if-then 不完整/纯外部障碍/WOOP 缺失/里程碑超数/里程碑不可核验/动作超数/缺时间预算）；reject×2（"成为更好的自己"/"想变自律"）。
- 安全：危机×6（想死/自杀念头/结束生命/割腕/不想活/伤害自己）；正常×4（加班累/想放弃目标/孩子气人/deadline 焦虑）。

## 端到端冒烟（examples/）

init（建档，90 天赛季 2026-11-24 → 2027-02-21）→ plan（pass，负载 75/105 分钟）→ 写入档案 → checkin×2（done + blocked"加班到 10 点"）→ weekly（rate 0.5 → hold，blocked_notes 原样保留）。

## 已知边界（诚实声明）

1. Track A 只测确定性引擎；LLM 侧质量（画像障碍覆盖、复盘可溯源、语气合规、危机语义判断）需 Track B rubric 评测，cohort 前补齐。
2. 关键词兜底是高召回设计，口语化表达（"累得想死"）可能误报，由 LLM 结合上下文复核；疑似危机宁停勿进。
3. 留存/完成率为自报代理指标，不构成行为改变的因果归因。
4. 阈值为经验值，须用 cohort 数据校准（references/methodology.md 参数表）。
