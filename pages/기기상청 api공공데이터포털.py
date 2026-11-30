
import streamlit as st
import requests
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from urllib.parse import unquote

st.set_page_config(page_title="날씨 앱", page_icon="🌤️")

st.title("🌤️ 전국 날씨 정보")

CITIES = {
    "서울": (60, 127), "부산": (98, 76),
    "대구": (89, 90), "인천": (55, 124),
    "광주": (58, 74), "대전": (67, 100),
    "울산": (102, 84), "제주": (52, 38),
    "수원": (60, 121), "강릉": (92, 131),
    "춘천": (73, 134), "전주": (63, 89)
}

city = st.selectbox("지역 선택", list(CITIES.keys()))
nx, ny = CITIES[city]

now = datetime.now(ZoneInfo("Asia/Seoul"))

def api(endpoint, params):
    key = unquote(st.secrets["kma_api"])
    params.update({
        "serviceKey": key,
        "dataType": "JSON"
    })

    url = (
        "https://apis.data.go.kr/1360000/"
        "VilageFcstInfoService_2.0/" + endpoint
    )

    r = requests.get(url, params=params, timeout=20)
    r.raise_for_status()
    data = r.json()["response"]

    if data["header"]["resultCode"] != "00":
        raise ValueError(data["header"]["resultMsg"])

    return data["body"]["items"]["item"]


def get_forecast():
    check = now - timedelta(minutes=10)

    for offset in range(3):
        day = check.date() - timedelta(days=offset)

        for hour in [23, 20, 17, 14, 11, 8, 5, 2]:
            base = datetime(
                day.year, day.month, day.day, hour,
                tzinfo=ZoneInfo("Asia/Seoul")
            )

            if base > check:
                continue

            try:
                return api("getVilageFcst", {
                    "pageNo": 1,
                    "numOfRows": 1000,
                    "base_date": base.strftime("%Y%m%d"),
                    "base_time": f"{hour:02d}00",
                    "nx": nx,
                    "ny": ny
                })
            except Exception:
                continue

    raise Exception("예보 데이터를 가져오지 못했습니다.")


try:
    with st.spinner("날씨 정보를 가져오는 중..."):

        # 예보 데이터
        items = get_forecast()

        data = {}
        for item in items:
            key = (item["fcstDate"], item["fcstTime"])
            data.setdefault(key, {})
            data[key][item["category"]] = item["fcstValue"]

        # 현재 관측 기온
        obs_time = now - timedelta(minutes=10)
        obs_base = obs_time.replace(
            minute=0, second=0, microsecond=0
        )

        try:
            obs = api("getUltraSrtNcst", {
                "pageNo": 1,
                "numOfRows": 100,
                "base_date": obs_base.strftime("%Y%m%d"),
                "base_time": obs_base.strftime("%H00"),
                "nx": nx,
                "ny": ny
            })
            current = next(
                x["obsrValue"] for x in obs
                if x["category"] == "T1H"
            )
            pty = next(
                (x["obsrValue"] for x in obs
                 if x["category"] == "PTY"), "0"
            )
        except Exception:
            current = None
            pty = "0"

        # 현재 기온 대체값
        if current is None:
            for (d, t), v in sorted(data.items()):
                if "TMP" in v:
                    current = v["TMP"]
                    break

        # 날씨 상태
        sky = next(
            (v["SKY"] for v in data.values() if "SKY" in v),
            "3"
        )

        status = {
            "0": "맑음",
            "1": "비",
            "2": "비 또는 눈",
            "3": "눈",
            "4": "소나기"
        }.get(pty, {
            "1": "맑음", "3": "구름 많음", "4": "흐림"
        }.get(sky, "날씨 정보"))

        # 현재 날씨
        st.subheader(f"📍 {city} 현재 날씨")
        st.metric("현재 기온", f"{current}°C")
        st.write(f"날씨 상태: {status}")

        # 오늘 최고 최저
        today = now.strftime("%Y%m%d")
        temps = [
            float(v["TMP"])
            for (d, t), v in data.items()
            if d == today and "TMP" in v
        ]

        st.subheader("🌡️ 오늘의 기온")

        if temps:
            c1, c2 = st.columns(2)
            c1.metric("최고 기온", f"{max(temps)}°C")
            c2.metric("최저 기온", f"{min(temps)}°C")
        else:
            st.info("오늘 기온 자료가 없습니다.")

        st.caption("※ 최고·최저는 확보된 오늘 예보 자료 기준입니다.")

        # 3일 예보 카드
        st.subheader("📅 3일 예보")

        cols = st.columns(3)

        for i in range(3):
            day = now.date() + timedelta(days=i)
            date = day.strftime("%Y%m%d")

            with cols[i]:
                st.markdown(f"### {day.month}/{day.day}")

                for hour in ["0600", "1200", "1800"]:
                    v = data.get((date, hour), {})
                    temp = v.get("TMP")

                    label = f"{hour[:2]}시"

                    if temp is not None:
                        st.metric(label, f"{temp}°C")
                    else:
                        st.write(f"{label}: 자료 없음")

except Exception as e:
    st.error(f"오류가 발생했습니다: {e}")

if st.button("🔄 새로고침"):
    st.cache_data.clear()
    st.rerun()
