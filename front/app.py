from __future__ import annotations

import os

import requests
import streamlit as st


API_URL = os.getenv("API_URL", "http://localhost:8000")


st.set_page_config(
    page_title="수면 루틴 최적화",
    page_icon="🌙",
    layout="centered",
)

st.title("수면 루틴 최적화")
st.caption("생활 패턴을 입력하면 FastAPI가 오늘 밤부터 적용할 수 있는 수면 루틴을 추천합니다.")

with st.form("sleep-form"):
    st.subheader("기본 수면 목표")
    col1, col2 = st.columns(2)
    with col1:
        wake_time = st.time_input("평소 기상 시각")
        target_sleep_hours = st.slider("목표 수면 시간", 5.0, 10.0, 7.5, 0.5)
    with col2:
        current_sleep_hours = st.slider("최근 평균 수면 시간", 2.0, 12.0, 6.0, 0.5)
        main_goal = st.selectbox(
            "가장 개선하고 싶은 부분",
            [
                ("fall_asleep_faster", "잠드는 시간 줄이기"),
                ("wake_refreshed", "개운하게 일어나기"),
                ("stable_schedule", "수면 시간표 고정하기"),
                ("reduce_night_waking", "밤중에 깨는 횟수 줄이기"),
            ],
            format_func=lambda item: item[1],
        )

    st.subheader("방해 요인")
    col3, col4 = st.columns(2)
    with col3:
        sleep_latency_minutes = st.slider("잠드는 데 걸리는 시간(분)", 0, 180, 35, 5)
        wake_after_sleep_count = st.slider("밤중에 깨는 횟수", 0, 10, 1)
        screen_minutes_before_bed = st.slider("취침 전 화면 사용 시간(분)", 0, 240, 60, 10)
    with col4:
        caffeine_after_15 = st.checkbox("오후 3시 이후 카페인을 마신다")
        exercise_timing = st.radio(
            "운동 시간대",
            [
                ("none", "거의 안 함"),
                ("morning", "아침"),
                ("afternoon", "오후"),
                ("late_evening", "늦은 저녁"),
            ],
            format_func=lambda item: item[1],
        )
        bedroom_condition = st.selectbox(
            "침실에서 가장 거슬리는 요소",
            [
                ("good", "대체로 좋음"),
                ("bright", "밝음"),
                ("noisy", "소음"),
                ("warm", "덥거나 답답함"),
                ("multiple_issues", "여러 문제가 겹침"),
            ],
            format_func=lambda item: item[1],
        )

    st.subheader("리듬 상태")
    stress_level = st.slider("스트레스 수준", 1, 5, 3)
    schedule_consistency = st.slider("기상/취침 시간의 일관성", 1, 5, 3)

    submitted = st.form_submit_button("추천 받기", use_container_width=True)

if submitted:
    payload = {
        "wake_time": wake_time.strftime("%H:%M"),
        "target_sleep_hours": target_sleep_hours,
        "current_sleep_hours": current_sleep_hours,
        "sleep_latency_minutes": sleep_latency_minutes,
        "wake_after_sleep_count": wake_after_sleep_count,
        "screen_minutes_before_bed": screen_minutes_before_bed,
        "caffeine_after_15": caffeine_after_15,
        "exercise_timing": exercise_timing[0],
        "stress_level": stress_level,
        "bedroom_condition": bedroom_condition[0],
        "schedule_consistency": schedule_consistency,
        "main_goal": main_goal[0],
    }

    try:
        response = requests.post(f"{API_URL}/recommend", json=payload, timeout=10)
        response.raise_for_status()
        result = response.json()
    except requests.RequestException as exc:
        st.error(f"FastAPI 서버 호출에 실패했습니다: {exc}")
    else:
        score = result["readiness_score"]
        st.divider()
        c1, c2, c3 = st.columns(3)
        c1.metric("추천 유형", result["routine_type"])
        c2.metric("루틴 준비 점수", f"{score}/100")
        c3.metric("권장 취침 시각", result["recommended_bedtime"])

        st.subheader("추천 판단 근거")
        for item in result["logic_summary"]:
            st.write(f"- {item}")

        st.subheader("우선 실행 항목")
        for index, item in enumerate(result["priority_actions"], start=1):
            st.write(f"{index}. {item}")

        st.subheader("오늘 밤 실행 순서")
        for item in result["tonight_plan"]:
            st.write(f"- {item}")

        st.info(result["seven_day_goal"])
        st.caption(result["caution"])
