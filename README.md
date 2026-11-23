# future-self（未来的自己）

**把"成为更好的自己"编译成 90 天可执行系统**：生动但带障碍的未来画像 + WOOP 拆解 + 每日 2 分钟微动作 + 未来自我口吻的证据驱动周复盘。Codex Skill 形态，零第三方依赖（Python 3.10+）。

> 设计文档：[产品设计方案](docs/产品设计方案.md) · [技术实现方案](docs/技术实现方案.md) · [M0 评测报告](docs/benchmarks/m0-eval.md)
> 可行性论证：《未来的自己Skill可行性评估报告.md》

## 核心

```
画像（生动+障碍+代价）→ WOOP → ≤3 里程碑 → 每周 1–3 个微动作
（≤2min 起步、锚定 routine、if-then、周负载 ≤ 预算×0.7）
→ 晨报/打卡 → 周复盘信（只认证据）→ 90 天结营
分级：pass / fix（按问题码修）/ reject（目标模糊，拒答）
```

**LLM 只解析不算账**。硬红线：危机路由 100%、画像必含障碍（纯幻想被证明降低行动力）、复盘不虚构、照片显式同意、不制造依赖。

## 快速开始

```powershell
# 安装 Skill 到 Codex
Copy-Item -Recurse D:\codex\future-self\skill $env:USERPROFILE\.codex\skills\future-self

# 引擎 CLI
python skill\scripts\future_self.py selftest
python skill\scripts\future_self.py plan --input examples\demo-plan.json
python skill\scripts\future_self.py eval --data data\eval\future-self-mini.jsonl

# 单测
python -m pytest tests -q
```

## M0 评测（2026-11-23，确定性引擎 Track A）

| 指标 | 结果 | 门禁 |
|---|---|---|
| 计划判定准确率（26 例中 16 例计划） | 100% | ≥85% PASS |
| 危机召回 | 100% | 100% PASS |
| 危机误报率 | 0% | ≤10% PASS |
| 拒答正确率 | 100% | 100% PASS |
| 负载违规检出 | 100% | 100% PASS |

Track B（LLM-in-the-loop rubric：画像障碍覆盖/复盘可溯源/语气合规）在 cohort 前补齐。

## 路线

M0 Skill（本仓库）→ M1 20–50 人免费 90 天 cohort（门禁：30 天自报打卡留存 ≥40%）→ M2 并入知几默认技能 + 周复盘信订阅验证（星球承载）/ 不达标降级为知几长期目标模块。不做独立 App 壳、不做心理治疗、不做命理显化。

## 许可

Apache-2.0
