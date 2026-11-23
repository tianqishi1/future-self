# 方法论与证据（改阈值前必读）

## 1. 科学依据

- **未来自我连续性**（Hershfield 等）：未来自我在心理上越"像现在的我"，越倾向为未来储蓄/健康行事。画像的作用是把未来自我从模糊变生动。
- **MIT Future You**（arXiv:2405.12514，2024）：与 AI 生成的年龄渐进未来自我单次约 60 分钟对话 → 焦虑/负面情绪下降、未来自我连续性上升；纵向随访焦虑降低。**验证的是情绪与连续性收益，不是长期行为改变**——不得宣称后者。
- **心理对照 + 执行意图（MCII/WOOP）**（Duckworth 等 2013，PMC4106484）：Wish → Outcome → **Obstacle** → Plan。先想美好结果，紧接着想现实障碍，再落 if-then。
- **反直觉的坑**：Oettingen & Mayer 2002、Kappes & Oettingen 2011——对成功未来的**纯正向幻想降低生理能量与实际成就**（求职/学业/健康多领域复现）。因此画像强制含障碍段，禁止纯夸夸式输出。
- **执行意图**（Gollwitzer）："如果 X，我就 Y"显著提升达成率 → 微动作必须锚定既有 routine。
- **微习惯**（Fogg/ Clear 脉络）：起步 ≤2 分钟，先保连续性再谈强度；缩水不是失败。

## 2. 参数表（经验值，改动须同步脚本并跑评测）

| 参数 | 值 | 理由 |
|---|---|---|
| SEASON_DAYS | 90 | 有限季制给完成感，对抗无限 streak 焦虑 |
| MAX_GOALS | 3 | 每季目标上限，聚焦 |
| MAX_MILESTONES_PER_GOAL | 3 | 里程碑过多=没有里程碑 |
| MAX_ACTIONS_PER_WEEK | 3 | 每周微动作上限 |
| START_MIN_CAP | 2 | 2 分钟起步（微习惯） |
| LOAD_FACTOR | 0.7 | 周负载 ≤ 预算×0.7，留余量给生活 |
| SHRINK_THRESHOLD | 0.5 | 完成率 <50% → 动作减半保连续性 |
| PROGRESS_THRESHOLD | 0.85 | 连续两周 ≥85% → 可选进阶 |
| CRISIS_FP_MAX | 0.10 | 关键词兜底误报上限（LLM 复核） |

## 3. 拒答哲学（对齐 jue/jianlou）

目标模糊（wish 与 outcome 均无数字/单位/期限）→ reject，走澄清访谈："90 天后，什么具体结果算达成？"绝不硬给计划。锚缺失/证据不足 → 诚实说"信息不足"。

## 4. 信源

- https://arxiv.org/abs/2405.12514 （Future You）
- https://pmc.ncbi.nlm.nih.gov/articles/PMC4106484/ （From Fantasy to Action: MCII）
- Oettingen & Mayer (2002), J Pers Soc Psychol; Kappes & Oettingen (2011), J Exp Soc Psychol
- 竞品机制对照：MyFutureSelf / FutureSelf.ai / Meet Future Self（见可行性评估报告）
