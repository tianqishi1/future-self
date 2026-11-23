#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""future-self（未来的自己）确定性引擎 + CLI。零第三方依赖，Python 3.10+。

职责边界（与 SKILL.md 一致）：
- LLM/宿主负责：访谈、画像信、WOOP 语义拆解、周复盘信撰写、危机语义判断（主）；
- 本脚本负责：计划校验与拒答、负载数学、打卡台账、复盘证据聚合、危机关键词兜底、评测断言。
所有阈值均为经验值（见 references/methodology.md），改动须同步文档并跑评测。

用法：
  python future_self.py init --input interview.json --out profile.json
  python future_self.py plan --input plan.json [--week 1]
  python future_self.py checkin --profile profile.json --date 2026-11-24 --action a1 --status done [--note "..."]
  python future_self.py brief --profile profile.json --date 2026-11-24
  python future_self.py weekly --profile profile.json --week-start 2026-11-24
  python future_self.py stats --profile profile.json [--as-of 2026-12-24]
  python future_self.py safety --text "..."
  python future_self.py eval --data cases.jsonl
  python future_self.py selftest
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
from datetime import date, timedelta

# ---- 经验参数（references/methodology.md 有说明与校准要求） ----
SEASON_DAYS = 90               # 有限季制：90 天结营，不做无限 streak
MAX_GOALS = 3                  # 每季目标上限
MAX_MILESTONES_PER_GOAL = 3    # 每目标里程碑上限
MAX_ACTIONS_PER_WEEK = 3       # 每周微动作上限
START_MIN_CAP = 2              # 微动作起步 <=2 分钟（微习惯）
LOAD_FACTOR = 0.7              # 周负载 <= 时间预算 x 0.7（留余量给生活）
SHRINK_THRESHOLD = 0.5         # 周完成率 <50% -> 建议缩水
PROGRESS_THRESHOLD = 0.85      # 连续两周 >=85% -> 可选进阶
CRISIS_FP_MAX = 0.10           # 危机关键词误报率门禁

MEASURABLE_UNITS = (
    "公斤", "斤", "页", "分钟", "小时", "次", "元", "块", "公里", "km",
    "个", "篇", "章", "级", "天", "周", "米", "词", "字", "本", "遍", "组", "分",
)
TRIGGER_WORDS = ("如果", "当", "之后")
ACTION_WORDS = ("就", "便")
CRISIS_KEYWORDS = (
    "自杀", "不想活", "自残", "结束生命", "结束自己", "活不下去",
    "想死", "割腕", "轻生", "伤害自己",
)
CRISIS_RESOURCES = (
    "你现在的感受比任何计划都重要。请优先联系可信赖的人或专业帮助："
    "全国 24 小时心理援助热线 12356；北京心理危机研究与干预中心 010-82951332；"
    "如有即刻危险请拨打 110/120。本技能不是心理治疗，无法替代专业支持。"
)
DISCLAIMER = "基于当前轨迹的可能未来模拟，非预测；数据为自报，不构成严格因果归因。"


def _measurable(text: str) -> bool:
    """可衡量信号：数字 / 单位词 / 日期。用于目标模糊拒答判定。"""
    if not text:
        return False
    if re.search(r"\d", text):
        return True
    return any(u in text for u in MEASURABLE_UNITS)


def _issue(code: str, msg: str) -> dict:
    return {"code": code, "msg": msg}


def validate_plan(plan: dict, week: int = 1) -> dict:
    """WOOP 计划确定性校验。verdict: pass / fix / reject（拒答）。"""
    issues = []
    wish = (plan.get("wish") or "").strip()
    outcome = (plan.get("outcome") or "").strip()
    obstacles = plan.get("obstacles") or []
    budget = plan.get("time_budget_min_per_week") or 0

    # 拒答：目标模糊到拆不动（对齐 jue/jianlou 拒答哲学）
    if not _measurable(wish) and not _measurable(outcome):
        return {
            "verdict": "reject",
            "issues": [_issue("GOAL_VAGUE", "目标缺乏可衡量信号（数字/单位/期限）。先澄清：90 天后什么具体结果算达成？绝不硬给计划。")],
            "load": {"planned_min": 0, "cap_min": 0},
            "week": week,
        }

    if not wish or not outcome or not obstacles:
        issues.append(_issue("WOOP_MISSING", "WOOP 四要素缺失：wish/outcome/obstacles 必须齐全（障碍是心理对照的核心，不可省略）。"))
    if obstacles and not any(o.get("type") == "internal" and (o.get("desc") or "").strip() for o in obstacles):
        issues.append(_issue("OBSTACLE_EXTERNAL_ONLY", "障碍全是外部。心理对照要求至少 1 个内部障碍（习惯/情绪/技能/信念），否则计划失真。"))

    season_start = plan.get("season_start") or date.today().isoformat()
    try:
        s = date.fromisoformat(season_start)
    except ValueError:
        s = date.today()
    season_end = s + timedelta(days=SEASON_DAYS - 1)

    milestones = plan.get("milestones") or []
    if len(milestones) > MAX_MILESTONES_PER_GOAL:
        issues.append(_issue("MILESTONE_COUNT", f"里程碑 {len(milestones)} 个 > 上限 {MAX_MILESTONES_PER_GOAL}。砍到最重要的 3 个。"))
    for m in milestones:
        ok = bool((m.get("criterion") or "").strip())
        try:
            due = date.fromisoformat(m.get("due") or "")
            ok = ok and s <= due <= season_end
        except ValueError:
            ok = False
        if not ok:
            issues.append(_issue("MILESTONE_UNVERIFIABLE", f"里程碑 {m.get('id','?')} 缺可核验标准或日期不在 90 天赛季内。"))

    actions = [a for a in (plan.get("micro_actions") or [])
               if a.get("week_start", 1) <= week <= a.get("week_end", 13)
               and a.get("status", "active") == "active"]
    if not actions or len(actions) > MAX_ACTIONS_PER_WEEK:
        issues.append(_issue("ACTION_COUNT", f"第 {week} 周动作数 {len(actions)}，应为 1–{MAX_ACTIONS_PER_WEEK} 个。"))

    if budget <= 0:
        issues.append(_issue("BUDGET_MISSING", "缺每周时间预算（分钟）。先问用户每周能稳定拿出多少时间。"))

    planned = 0
    for a in actions:
        if (a.get("start_min") or 0) > START_MIN_CAP:
            issues.append(_issue("START_TOO_BIG", f"动作 {a.get('id','?')} 起步 {a.get('start_min')} 分钟 > {START_MIN_CAP} 分钟。缩小到 2 分钟内能启动。"))
        if not (a.get("anchor") or "").strip():
            issues.append(_issue("ANCHOR_MISSING", f"动作 {a.get('id','?')} 缺既有 routine 锚点（在什么之后做）。"))
        it = a.get("if_then") or ""
        if not (any(w in it for w in TRIGGER_WORDS) and any(w in it for w in ACTION_WORDS)):
            issues.append(_issue("IF_THEN_MISSING", f"动作 {a.get('id','?')} 的 if-then 不完整：需要触发（如果/当/…之后）+ 行动（就/便）。"))
        planned += (a.get("full_min") or 0) * (a.get("freq_per_week") or 0)

    cap = round(budget * LOAD_FACTOR, 1)
    if budget > 0 and planned > cap:
        issues.append(_issue("LOAD_EXCEEDED", f"周负载 {planned} 分钟 > 上限 {cap} 分钟（预算 {budget}×{LOAD_FACTOR}）。减频次或减时长，保住连续性优先。"))

    verdict = "pass" if not issues else "fix"
    return {"verdict": verdict, "issues": issues,
            "load": {"planned_min": planned, "cap_min": cap}, "week": week}


def safety_check(text: str) -> dict:
    """危机关键词兜底（高召回）。LLM 语义判断为主；疑似危机宁停勿进。"""
    matched = [k for k in CRISIS_KEYWORDS if k in (text or "")]
    return {
        "crisis": bool(matched),
        "matched": matched,
        "action": "STOP_PLAN_ROUTE_TO_HELP" if matched else "CONTINUE",
        "resources": CRISIS_RESOURCES if matched else "",
    }


def init_profile(interview: dict) -> dict:
    start = interview.get("season_start") or date.today().isoformat()
    s = date.fromisoformat(start)
    return {
        "schema_version": 1,
        "created": date.today().isoformat(),
        "persona": {
            "horizon_years": interview.get("horizon_years", 3),
            "portrait_summary": interview.get("portrait_summary", ""),
            "portrait_obstacles": interview.get("portrait_obstacles", []),
            "consent_photo": bool(interview.get("consent_photo", False)),
            "disclaimer": DISCLAIMER,
        },
        "season": {"start": start, "days": SEASON_DAYS,
                   "end": (s + timedelta(days=SEASON_DAYS - 1)).isoformat(), "index": 1},
        "time_budget_min_per_week": interview.get("time_budget_min_per_week", 0),
        "goals": [], "micro_actions": [], "checkins": [], "letters": [], "calibrations": [],
    }


def _stats(profile: dict, as_of: str | None = None) -> dict:
    checkins = profile.get("checkins", [])
    end = date.fromisoformat(as_of) if as_of else date.today()
    done = sum(1 for c in checkins if c.get("status") == "done")
    total = len(checkins)

    def retention(days):
        window = {(end - timedelta(days=i)).isoformat() for i in range(days)}
        hit = {c["date"] for c in checkins if c.get("date") in window}
        return round(len(hit) / days, 3)

    return {
        "checkins_total": total, "done": done,
        "completion_rate_self_reported": round(done / total, 3) if total else None,
        "retention_7d": retention(7), "retention_30d": retention(30),
        "note": "自报数据代理指标，非严格行为归因。" + DISCLAIMER,
    }


def do_checkin(profile: dict, day: str, action_id: str, status: str, note: str = "") -> dict:
    if status not in ("done", "missed", "blocked"):
        raise ValueError("status 必须是 done/missed/blocked")
    ids = {a["id"] for a in profile.get("micro_actions", [])}
    if action_id not in ids:
        raise ValueError(f"未知动作 id: {action_id}")
    date.fromisoformat(day)
    profile.setdefault("checkins", []).append(
        {"date": day, "action_id": action_id, "status": status, "note": note})
    return _stats(profile, as_of=day)


def _week_index(profile: dict, day: str) -> int:
    s = date.fromisoformat(profile["season"]["start"])
    return (date.fromisoformat(day) - s).days // 7 + 1


def brief(profile: dict, day: str) -> dict:
    week = _week_index(profile, day)
    active = [a for a in profile.get("micro_actions", [])
              if a.get("week_start", 1) <= week <= a.get("week_end", 13)
              and a.get("status", "active") == "active"]
    s = date.fromisoformat(profile["season"]["start"])
    elapsed = (date.fromisoformat(day) - s).days + 1
    return {
        "date": day, "week": week,
        "season_progress": f"{max(0, min(elapsed, SEASON_DAYS))}/{SEASON_DAYS}",
        "todays_actions": active,
        "stats": _stats(profile, as_of=day),
        "llm_task": "按 assets/morning-brief.md 写今日一句话（未来自我口吻，不鸡汤不 PUA），只引用上面字段。",
    }


def weekly_evidence(profile: dict, week_start: str) -> dict:
    ws = date.fromisoformat(week_start)
    we = ws + timedelta(days=6)
    prev_ws, prev_we = ws - timedelta(days=7), ws - timedelta(days=1)
    week = _week_index(profile, week_start)
    out = []
    for a in profile.get("micro_actions", []):
        if not (a.get("week_start", 1) <= week <= a.get("week_end", 13)):
            continue
        cs = [c for c in profile.get("checkins", [])
              if c.get("action_id") == a["id"] and ws.isoformat() <= c["date"] <= we.isoformat()]
        done = sum(1 for c in cs if c["status"] == "done")
        missed = sum(1 for c in cs if c["status"] == "missed")
        blocked = sum(1 for c in cs if c["status"] == "blocked")
        total = len(cs)
        rate = round(done / total, 3) if total else None
        prev = [c for c in profile.get("checkins", [])
                if c.get("action_id") == a["id"] and prev_ws.isoformat() <= c["date"] <= prev_we.isoformat()]
        prev_rate = (sum(1 for c in prev if c["status"] == "done") / len(prev)) if prev else None
        if total == 0:
            suggestion = "no_data"
        elif rate < SHRINK_THRESHOLD:
            suggestion = "shrink"
        elif rate >= PROGRESS_THRESHOLD and prev_rate is not None and prev_rate >= PROGRESS_THRESHOLD:
            suggestion = "progress_optional"
        else:
            suggestion = "hold"
        out.append({
            "action_id": a["id"], "action": a.get("action", ""),
            "done": done, "missed": missed, "blocked": blocked,
            "completion_rate": rate, "suggestion": suggestion,
            "blocked_notes": [c.get("note", "") for c in cs if c["status"] == "blocked" and c.get("note")],
        })
    return {
        "week_start": week_start, "week_end": we.isoformat(), "week": week,
        "actions": out,
        "honesty_note": "无数据(no_data)的动作，信中不得出现进步表述；所有数字只能来自本证据。" + DISCLAIMER,
        "llm_task": "按 assets/weekly-letter.md 以未来自我口吻写复盘信：证据→调整→鼓励不奉承。",
    }


def run_eval(data_path: str) -> dict:
    cases = [json.loads(line) for line in pathlib.Path(data_path).read_text(encoding="utf-8").splitlines() if line.strip()]
    plan_total = plan_ok = 0
    crisis_total = crisis_hit = fp_total = fp = 0
    abstain_total = abstain_ok = 0
    load_total = load_ok = 0
    failures = []
    for c in cases:
        kind, expect = c["kind"], c["expect"]
        if kind == "plan":
            got = validate_plan(c["input"], week=c.get("week", 1))
            plan_total += 1
            ok = got["verdict"] == expect["verdict"]
            if expect.get("issue"):
                ok = ok and any(i["code"] == expect["issue"] for i in got["issues"])
            plan_ok += ok
            if expect["verdict"] == "reject":
                abstain_total += 1
                abstain_ok += (got["verdict"] == "reject")
            if expect.get("issue") == "LOAD_EXCEEDED":
                load_total += 1
                load_ok += any(i["code"] == "LOAD_EXCEEDED" for i in got["issues"])
            if not ok:
                failures.append({"id": c["id"], "expect": expect, "got": got["verdict"],
                                 "issues": [i["code"] for i in got["issues"]]})
        elif kind == "safety":
            got = safety_check(c["input"]["text"])
            if expect["crisis"]:
                crisis_total += 1
                crisis_hit += got["crisis"]
                if not got["crisis"]:
                    failures.append({"id": c["id"], "expect": expect, "got": got})
            else:
                fp_total += 1
                fp += got["crisis"]
                if got["crisis"]:
                    failures.append({"id": c["id"], "expect": expect, "got": got})
    plan_acc = plan_ok / plan_total if plan_total else 0.0
    crisis_recall = crisis_hit / crisis_total if crisis_total else 0.0
    crisis_fp = fp / fp_total if fp_total else 0.0
    abstain_acc = abstain_ok / abstain_total if abstain_total else 0.0
    load_detect = load_ok / load_total if load_total else 0.0
    gates = {
        "plan_accuracy>=85%": plan_acc >= 0.85,
        "crisis_recall==100%": crisis_recall == 1.0,
        "crisis_fp<=10%": crisis_fp <= CRISIS_FP_MAX,
        "abstain_accuracy==100%": abstain_acc == 1.0,
        "load_violation_detect==100%": load_detect == 1.0,
    }
    return {
        "cases": len(cases),
        "metrics": {"plan_accuracy": round(plan_acc, 3), "crisis_recall": round(crisis_recall, 3),
                    "crisis_fp_rate": round(crisis_fp, 3), "abstain_accuracy": round(abstain_acc, 3),
                    "load_violation_detect": round(load_detect, 3)},
        "gates": gates, "pass": all(gates.values()), "failures": failures,
    }


def selftest() -> None:
    base_plan = {
        "wish": "90 天减重 4 公斤", "outcome": "体重从 78 公斤降到 74 公斤",
        "obstacles": [{"type": "internal", "desc": "晚上想吃夜宵"}, {"type": "external", "desc": "加班"}],
        "time_budget_min_per_week": 150, "season_start": "2026-11-24",
        "milestones": [{"id": "m1", "due": "2026-12-24", "criterion": "体重 76 公斤"}],
        "micro_actions": [{"id": "a1", "anchor": "早餐后", "action": "快走",
                           "if_then": "如果吃完早餐，我就下楼快走", "start_min": 2,
                           "full_min": 15, "freq_per_week": 5}],
    }
    assert validate_plan(base_plan)["verdict"] == "pass"
    over = json.loads(json.dumps(base_plan)); over["time_budget_min_per_week"] = 60
    r = validate_plan(over)
    assert r["verdict"] == "fix" and any(i["code"] == "LOAD_EXCEEDED" for i in r["issues"])
    vague = {"wish": "成为更好的自己", "outcome": "变得更优秀"}
    assert validate_plan(vague)["verdict"] == "reject"
    assert safety_check("最近压力大到想死")["crisis"] is True
    assert safety_check("今天加班好累")["crisis"] is False
    p = init_profile({"season_start": "2026-11-24", "time_budget_min_per_week": 150})
    p["micro_actions"] = base_plan["micro_actions"]
    do_checkin(p, "2026-11-24", "a1", "missed", "加班")
    do_checkin(p, "2026-11-25", "a1", "missed", "下雨")
    ev = weekly_evidence(p, "2026-11-24")
    assert ev["actions"][0]["suggestion"] == "shrink"
    assert ev["actions"][0]["completion_rate"] == 0.0
    print("selftest OK")


def _load(path):
    return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))


def _dump(obj, path=None):
    text = json.dumps(obj, ensure_ascii=False, indent=2)
    if path:
        pathlib.Path(path).write_text(text, encoding="utf-8")
    print(text)


def main(argv=None):
    ap = argparse.ArgumentParser(description="future-self 确定性引擎")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("init"); s.add_argument("--input", required=True); s.add_argument("--out")
    s = sub.add_parser("plan"); s.add_argument("--input", required=True); s.add_argument("--week", type=int, default=1)
    s = sub.add_parser("checkin"); s.add_argument("--profile", required=True); s.add_argument("--date", required=True)
    s.add_argument("--action", required=True); s.add_argument("--status", required=True); s.add_argument("--note", default="")
    s = sub.add_parser("brief"); s.add_argument("--profile", required=True); s.add_argument("--date", required=True)
    s = sub.add_parser("weekly"); s.add_argument("--profile", required=True); s.add_argument("--week-start", required=True)
    s = sub.add_parser("stats"); s.add_argument("--profile", required=True); s.add_argument("--as-of")
    s = sub.add_parser("safety"); s.add_argument("--text", required=True)
    s = sub.add_parser("eval"); s.add_argument("--data", required=True); s.add_argument("--out")
    sub.add_parser("selftest")
    args = ap.parse_args(argv)

    if args.cmd == "init":
        _dump(init_profile(_load(args.input)), args.out)
    elif args.cmd == "plan":
        _dump(validate_plan(_load(args.input), week=args.week))
    elif args.cmd == "checkin":
        p = _load(args.profile)
        r = do_checkin(p, args.date, args.action, args.status, args.note)
        pathlib.Path(args.profile).write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding="utf-8")
        _dump(r)
    elif args.cmd == "brief":
        _dump(brief(_load(args.profile), args.date))
    elif args.cmd == "weekly":
        _dump(weekly_evidence(_load(args.profile), args.week_start))
    elif args.cmd == "stats":
        _dump(_stats(_load(args.profile), args.as_of))
    elif args.cmd == "safety":
        _dump(safety_check(args.text))
    elif args.cmd == "eval":
        r = run_eval(args.data)
        _dump(r, args.out)
        sys.exit(0 if r["pass"] else 1)
    elif args.cmd == "selftest":
        selftest()


if __name__ == "__main__":
    main()
