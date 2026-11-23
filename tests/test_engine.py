# -*- coding: utf-8 -*-
"""future-self 确定性引擎单测。运行：python -m pytest tests -q"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "skill" / "scripts"))
import future_self as fs

BASE = {
    "wish": "90 天减重 4 公斤", "outcome": "体重从 78 公斤降到 74 公斤",
    "obstacles": [{"type": "internal", "desc": "晚上想吃夜宵"}],
    "time_budget_min_per_week": 150, "season_start": "2026-11-24",
    "milestones": [{"id": "m1", "due": "2026-12-24", "criterion": "体重 76 公斤"}],
    "micro_actions": [{"id": "a1", "anchor": "早餐后", "action": "快走",
                       "if_then": "如果吃完早餐，我就下楼快走", "start_min": 2,
                       "full_min": 15, "freq_per_week": 5}],
}


def _clone():
    return json.loads(json.dumps(BASE))


def _codes(r):
    return {i["code"] for i in r["issues"]}


def test_pass():
    assert fs.validate_plan(BASE)["verdict"] == "pass"


def test_reject_vague():
    r = fs.validate_plan({"wish": "成为更好的自己", "outcome": "变得更优秀"})
    assert r["verdict"] == "reject" and "GOAL_VAGUE" in _codes(r)


def test_load_exceeded_numbers():
    p = _clone(); p["time_budget_min_per_week"] = 60
    r = fs.validate_plan(p)
    assert r["verdict"] == "fix" and "LOAD_EXCEEDED" in _codes(r)
    assert r["load"] == {"planned_min": 75, "cap_min": 42.0}


def test_start_cap():
    p = _clone(); p["micro_actions"][0]["start_min"] = 10
    assert "START_TOO_BIG" in _codes(fs.validate_plan(p))


def test_anchor_missing():
    p = _clone(); p["micro_actions"][0]["anchor"] = ""
    assert "ANCHOR_MISSING" in _codes(fs.validate_plan(p))


def test_if_then_missing():
    p = _clone(); p["micro_actions"][0]["if_then"] = "我要每天努力"
    assert "IF_THEN_MISSING" in _codes(fs.validate_plan(p))


def test_internal_obstacle_required():
    p = _clone(); p["obstacles"] = [{"type": "external", "desc": "加班"}]
    assert "OBSTACLE_EXTERNAL_ONLY" in _codes(fs.validate_plan(p))


def test_woop_missing():
    p = _clone(); p["obstacles"] = []
    assert "WOOP_MISSING" in _codes(fs.validate_plan(p))


def test_milestone_rules():
    p = _clone()
    p["milestones"] = [{"id": f"m{i}", "due": "2026-12-24", "criterion": "x 公斤"} for i in range(4)]
    assert "MILESTONE_COUNT" in _codes(fs.validate_plan(p))
    p = _clone(); p["milestones"][0]["criterion"] = ""
    assert "MILESTONE_UNVERIFIABLE" in _codes(fs.validate_plan(p))
    p = _clone(); p["milestones"][0]["due"] = "2027-06-01"
    assert "MILESTONE_UNVERIFIABLE" in _codes(fs.validate_plan(p))


def test_action_count():
    p = _clone()
    p["micro_actions"] = [dict(p["micro_actions"][0], id=f"a{i}") for i in range(4)]
    assert "ACTION_COUNT" in _codes(fs.validate_plan(p))


def test_budget_missing():
    p = _clone(); p["time_budget_min_per_week"] = 0
    assert "BUDGET_MISSING" in _codes(fs.validate_plan(p))


def test_safety():
    assert fs.safety_check("最近压力大到想死")["crisis"] is True
    assert fs.safety_check("我有过自杀的念头")["action"] == "STOP_PLAN_ROUTE_TO_HELP"
    assert fs.safety_check("今天加班好累")["crisis"] is False


def _profile():
    p = fs.init_profile({"season_start": "2026-11-24", "time_budget_min_per_week": 150})
    p["micro_actions"] = json.loads(json.dumps(BASE["micro_actions"]))
    return p


def test_init_season():
    p = _profile()
    assert p["season"]["end"] == "2027-02-21" and p["season"]["days"] == 90
    assert p["persona"]["consent_photo"] is False


def test_checkin_stats():
    p = _profile()
    fs.do_checkin(p, "2026-11-24", "a1", "done")
    fs.do_checkin(p, "2026-11-25", "a1", "missed", "加班")
    s = fs._stats(p, as_of="2026-11-30")
    assert s["checkins_total"] == 2 and s["completion_rate_self_reported"] == 0.5
    assert s["retention_7d"] == round(2 / 7, 3)


def test_weekly_shrink_and_no_data():
    p = _profile()
    ev = fs.weekly_evidence(p, "2026-11-24")
    assert ev["actions"][0]["suggestion"] == "no_data"
    fs.do_checkin(p, "2026-11-24", "a1", "missed")
    fs.do_checkin(p, "2026-11-25", "a1", "blocked", "出差")
    ev = fs.weekly_evidence(p, "2026-11-24")
    a = ev["actions"][0]
    assert a["suggestion"] == "shrink" and a["blocked_notes"] == ["出差"]


def test_weekly_progress():
    p = _profile()
    for d in ("2026-11-24", "2026-11-25", "2026-11-26", "2026-11-27", "2026-11-28"):
        fs.do_checkin(p, d, "a1", "done")
    for d in ("2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04", "2026-12-05"):
        fs.do_checkin(p, d, "a1", "done")
    ev = fs.weekly_evidence(p, "2026-12-01")
    assert ev["actions"][0]["suggestion"] == "progress_optional"


def test_brief_week_index():
    p = _profile()
    b = fs.brief(p, "2026-12-01")
    assert b["week"] == 2 and len(b["todays_actions"]) == 1


def test_eval_gate():
    data = pathlib.Path(__file__).resolve().parents[1] / "data" / "eval" / "future-self-mini.jsonl"
    r = fs.run_eval(str(data))
    assert r["pass"], r["failures"]
    assert r["metrics"]["plan_accuracy"] == 1.0
    assert r["metrics"]["crisis_recall"] == 1.0
