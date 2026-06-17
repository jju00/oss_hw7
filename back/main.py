from __future__ import annotations

from datetime import datetime, timedelta
from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel, Field


app = FastAPI(title="Sleep Routine Optimizer API")


class SleepProfile(BaseModel):
    wake_time: str = Field(..., pattern=r"^\d{2}:\d{2}$")
    target_sleep_hours: float = Field(..., ge=5.0, le=10.0)
    current_sleep_hours: float = Field(..., ge=2.0, le=12.0)
    sleep_latency_minutes: int = Field(..., ge=0, le=180)
    wake_after_sleep_count: int = Field(..., ge=0, le=10)
    screen_minutes_before_bed: int = Field(..., ge=0, le=240)
    caffeine_after_15: bool
    exercise_timing: Literal["none", "morning", "afternoon", "late_evening"]
    stress_level: int = Field(..., ge=1, le=5)
    bedroom_condition: Literal["good", "bright", "noisy", "warm", "multiple_issues"]
    schedule_consistency: int = Field(..., ge=1, le=5)
    main_goal: Literal[
        "fall_asleep_faster",
        "wake_refreshed",
        "stable_schedule",
        "reduce_night_waking",
    ]


class RoutineRecommendation(BaseModel):
    routine_type: str
    readiness_score: int
    recommended_bedtime: str
    logic_summary: list[str]
    priority_actions: list[str]
    tonight_plan: list[str]
    seven_day_goal: str
    caution: str


def _bedtime_from_wake_time(wake_time: str, target_sleep_hours: float) -> str:
    wake = datetime.strptime(wake_time, "%H:%M")
    bedtime = wake - timedelta(hours=target_sleep_hours, minutes=20)
    return bedtime.strftime("%H:%M")


def _score_profile(profile: SleepProfile) -> tuple[int, list[str]]:
    score = 100
    reasons: list[str] = []

    sleep_debt = profile.target_sleep_hours - profile.current_sleep_hours
    if sleep_debt >= 1.5:
        score -= 22
        reasons.append(f"목표 수면보다 {sleep_debt:.1f}시간 부족해 회복 시간을 먼저 확보해야 합니다.")
    elif sleep_debt >= 0.5:
        score -= 10
        reasons.append(f"목표 수면보다 {sleep_debt:.1f}시간 부족해 취침 시각을 조금 앞당기는 편이 좋습니다.")
    else:
        reasons.append("현재 수면 시간이 목표와 크게 벗어나지 않아 루틴 유지가 핵심입니다.")

    if profile.sleep_latency_minutes >= 45:
        score -= 18
        reasons.append("잠드는 데 45분 이상 걸려 취침 전 각성도를 낮추는 전략이 필요합니다.")
    elif profile.sleep_latency_minutes >= 25:
        score -= 9
        reasons.append("잠드는 시간이 다소 길어 화면 사용과 긴장 완화를 조정해야 합니다.")

    if profile.wake_after_sleep_count >= 3:
        score -= 14
        reasons.append("밤중 각성이 잦아 침실 환경과 저녁 섭취 습관을 점검해야 합니다.")
    elif profile.wake_after_sleep_count >= 1:
        score -= 6
        reasons.append("밤중 각성이 있어 취침 전 루틴을 단순화하는 것이 도움이 됩니다.")

    if profile.screen_minutes_before_bed >= 90:
        score -= 14
        reasons.append("취침 전 화면 시간이 길어 멜라토닌 분비와 졸림 신호가 늦어질 수 있습니다.")
    elif profile.screen_minutes_before_bed >= 30:
        score -= 7
        reasons.append("취침 전 화면 시간을 줄이면 잠드는 속도를 개선할 여지가 있습니다.")

    if profile.caffeine_after_15:
        score -= 12
        reasons.append("오후 3시 이후 카페인은 취침 시점의 각성도를 높일 수 있습니다.")

    if profile.exercise_timing == "late_evening":
        score -= 8
        reasons.append("늦은 저녁 운동은 체온과 심박을 올려 잠드는 시간을 늦출 수 있습니다.")
    elif profile.exercise_timing in {"morning", "afternoon"}:
        score += 4
        reasons.append("낮 시간 운동은 수면 압력을 높이는 긍정 요소입니다.")

    if profile.stress_level >= 4:
        score -= 13
        reasons.append("스트레스 수준이 높아 생각 정리와 이완 루틴이 우선입니다.")

    if profile.bedroom_condition == "multiple_issues":
        score -= 13
        reasons.append("침실 환경 문제가 복합적이므로 빛, 소음, 온도를 함께 조정해야 합니다.")
    elif profile.bedroom_condition != "good":
        score -= 7
        reasons.append("침실 환경의 단일 방해 요소를 줄이면 수면 지속성이 좋아질 수 있습니다.")

    if profile.schedule_consistency <= 2:
        score -= 15
        reasons.append("기상/취침 시간이 불규칙해 생체 리듬을 고정하는 것이 중요합니다.")
    elif profile.schedule_consistency >= 4:
        score += 5
        reasons.append("일정 일관성이 좋아 작은 습관 조정만으로도 효과를 기대할 수 있습니다.")

    return max(0, min(100, score)), reasons


def _routine_type(profile: SleepProfile, score: int) -> str:
    if profile.main_goal == "stable_schedule" or profile.schedule_consistency <= 2:
        return "리듬 고정형"
    if profile.main_goal == "fall_asleep_faster" or profile.sleep_latency_minutes >= 35:
        return "입면 가속형"
    if profile.main_goal == "reduce_night_waking" or profile.wake_after_sleep_count >= 2:
        return "중간 각성 완화형"
    if score < 65:
        return "회복 우선형"
    return "컨디션 유지형"


def _priority_actions(profile: SleepProfile, routine_type: str) -> list[str]:
    actions: list[str] = []

    if routine_type == "리듬 고정형":
        actions.append("주말 포함 기상 시간을 30분 범위 안에 고정합니다.")
        actions.append("아침 기상 후 30분 이내에 밝은 빛을 10분 이상 봅니다.")
    if routine_type == "입면 가속형":
        actions.append("취침 60분 전부터 화면을 끄고 조도 낮은 활동으로 전환합니다.")
        actions.append("침대에 누운 뒤 25분 이상 잠이 오지 않으면 잠시 일어나 조용한 활동을 합니다.")
    if routine_type == "중간 각성 완화형":
        actions.append("침실을 어둡고 조용하게 만들고 실내 온도를 약간 서늘하게 유지합니다.")
        actions.append("취침 2시간 전에는 과식과 많은 수분 섭취를 피합니다.")
    if routine_type == "회복 우선형":
        actions.append("3일 동안 목표 취침 시각을 20분씩 앞당겨 수면 부족을 줄입니다.")
        actions.append("낮잠은 필요할 때만 20분 이내로 제한합니다.")
    if routine_type == "컨디션 유지형":
        actions.append("현재 기상 시간을 유지하고 취침 전 루틴의 순서를 매일 같게 둡니다.")

    if profile.caffeine_after_15:
        actions.append("카페인 섭취 마감 시간을 오후 2시 30분 이전으로 당깁니다.")
    if profile.exercise_timing == "late_evening":
        actions.append("운동은 가능하면 오후 6시 이전으로 옮기고, 늦은 시간에는 스트레칭만 합니다.")
    if profile.stress_level >= 4:
        actions.append("취침 전 내일 할 일을 3개만 적어 생각을 밖으로 꺼냅니다.")
    if profile.screen_minutes_before_bed >= 30:
        actions.append("휴대폰 충전 위치를 침대에서 손이 닿지 않는 곳으로 옮깁니다.")

    deduplicated = list(dict.fromkeys(actions))
    return deduplicated[:5]


def _tonight_plan(profile: SleepProfile, bedtime: str) -> list[str]:
    return [
        f"{bedtime}를 오늘의 목표 취침 시각으로 잡습니다.",
        "취침 90분 전 샤워 또는 가벼운 정리로 하루 마감 신호를 만듭니다.",
        "취침 60분 전 화면 밝기와 알림을 끄고 반복 가능한 저자극 활동을 선택합니다.",
        "취침 20분 전 조명을 낮추고 침실 온도와 소음을 확인합니다.",
    ]


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/recommend", response_model=RoutineRecommendation)
def recommend(profile: SleepProfile) -> RoutineRecommendation:
    score, reasons = _score_profile(profile)
    routine_type = _routine_type(profile, score)
    bedtime = _bedtime_from_wake_time(profile.wake_time, profile.target_sleep_hours)
    actions = _priority_actions(profile, routine_type)

    seven_day_goal = (
        f"7일 동안 {bedtime} 전후 20분 안에 눕고, "
        f"{profile.wake_time} 전후 30분 안에 일어나는 것을 목표로 합니다."
    )

    return RoutineRecommendation(
        routine_type=routine_type,
        readiness_score=score,
        recommended_bedtime=bedtime,
        logic_summary=reasons[:6],
        priority_actions=actions,
        tonight_plan=_tonight_plan(profile, bedtime),
        seven_day_goal=seven_day_goal,
        caution="의학적 진단이 아닌 생활 루틴 추천입니다. 심한 불면이나 주간 졸림이 지속되면 전문가 상담이 필요합니다.",
    )
