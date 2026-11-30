
import streamlit as st
import requests
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from urllib.parse import unquote

st.set_page_config(page_title="날씨 앱", page_icon="🌤️")
st.title("🌤️ 전국 날씨 정보")

CITIES = {
    "서울": (60,127), "부산": (98,76),
    "대구": (89,90), "인천": (55,124),
    "광주": (58,74), "대전": (67,100),
    "울산": (102,84), "제주": (52,38),
    "수원": (60,121), "강릉": (92,131),
    "춘천": (73,134), "전주": (63,89)
}

city = st.selectbox("지역 선택", list(CITIES.keys()))
nx, ny = CITIES[city]
TZ = ZoneInfo("Asia/Seoul")


def api(endpoint, params):
    key = unquote(st.secrets["kma_api"])
    params.update({"serviceKey": key, "dataType": "JSON"})

    url = (
        "https://apis.data.go.kr/1360000/"
        "VilageFcstInfoService_2.0/" + endpoint
    )

    r = requests.get(url, params=params, timeout=20)
    r.raise_for_status()

    result = r.json()["response"]

    if result["header"]["resultCode"] != "00":
        raise ValueError(result["header"]["resultMsg"])

    return result.get("body", {}).get("items", {}).get("item", [])


def get_forecast():
    now = datetime.now(TZ) - timedelta(minutes=10)

    for offset in range(3):
        day = now.date() - timedelta(days=offset)

        for hour in [23,20,17,14,11,8,5,2]:
            base = datetime(
                day.year, day.month, day.day, hour, tzinfo=TZ
            )

            if base > now:
                continue

            try:
                items = api("getVilageFcst", {
                    "pageNo": 1,
                    "numOfRows": 1000,
                    "base_date": base.strftime("%Y%m%d"),
                    "base_time": f"{hour:02d}00",
                    "nx": nx,
                    "ny": ny
                })
                if items:
                    return items
            except Exception:
                continue

    raise Exception("예보 데이터를 가져오지 못했습니다.")


def get_current():
    now = datetime.now(TZ) - timedelta(minutes=10)
    base = now.replace(minute=0, second=0, microsecond=0)

    for i in range(3):
        target = base - timedelta(hours=i)

        try:
            items = api("getUltraSrtNcst", {
                "pageNo": 1,
                "numOfRows": 100,
                "base_date": target.strftime("%Y%m%d"),
                "base_time": target.strftime("%H00"),
                "nx": nx,
                "ny": ny
            })

            values = {
                x["category"]: x["obsrValue"] for x in items
            }

            if "T1H" in values:
                return values
        except Exception:
            continue

    return None


def weather(pty, sky):
    rain = {
        "1": "비 🌧️",
        "2": "비 또는 눈 🌨️",
        "3": "눈 ❄️",
        "4": "소나기 🌦️",
        "5": "빗방울 🌧️",
        "6": "빗방울과 눈날림 🌨️",
        "7": "눈날림 ❄️"
    }

    sky_dict = {
        "1": "맑음 ☀️",
        "3": "구름 많음 ⛅",
        "4": "흐림 ☁️"
    }

    return rain.get(pty) or sky_dict.get(sky, "정보 없음")


try:
    with st.spinner("날씨 정보를 가져오는 중..."):

        now = datetime.now(TZ)
        items = get_forecast()
        current_data = get_current()

        data = {}

        for item in items:
            key = (item["fcstDate"], item["fcstTime"])
            data.setdefault(key, {})
            data[key][item["category"]] = item["fcstValue"]

        # 현재 기온
        current = current_data.get("T1H") if current_data else None

        if current is None:
            future = sorted(
                (d, t, v["TMP"])
                for (d, t), v in data.items()
                if "TMP" in v and
                datetime.strptime(d+t, "%Y%m%d%H%M").replace(tzinfo=TZ) >= now
            )
            if future:
                current = future[0][2]

        if current is None:
            raise Exception("현재 기온 자료가 없습니다.")

        pty = current_data.get("PTY", "0") if current_data else "0"

        sky_values = [
            (abs((datetime.strptime(d+t, "%Y%m%d%H%M").replace(tzinfo=TZ)-now).total_seconds()), v["SKY"])
            for (d,t),v in data.items() if "SKY" in v
        ]

        sky = min(sky_values)[1] if sky_values else "3"

        st.subheader(f"📍 {city} 현재 날씨")
        c1, c2 = st.columns(2)
        c1.metric("현재 기온", f"{current}°C")
        c2.metric("날씨 상태", weather(pty, sky))

        # 오늘 최고 최저
        st.subheader("🌡️ 오늘의 기온")

        today = now.strftime("%Y%m%d")
        temps = [
            float(v["TMP"])
            for (d,t),v in data.items()
            if d == today and "TMP" in v
        ]

        if temps:
            c1, c2 = st.columns(2)
            c1.metric("최고 기온", f"{max(temps):.1f}°C")
            c2.metric("최저 기온", f"{min(temps):.1f}°C")
        else:
            st.info("오늘 기온 자료가 없습니다.")

        st.caption("※ 오늘 예보 자료 기준입니다.")

        # 3일 예보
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

                    if temp is not None:
                        st.metric(f"{hour[:2]}시", f"{temp}°C")
                        st.caption(weather(v.get("PTY", "0"), v.get("SKY", "3")))
                    else:
                        st.write(f"{hour[:2]}시: 자료 없음")

except Exception as e:
    st.error(f"오류: {e}")

if st.button("🔄 새로고침"):
    st.rerun()
