
import streamlit as st
import requests
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from urllib.parse import unquote

# ==========================================
# 1. 페이지 설정
# ==========================================
st.set_page_config(
    page_title="전국 날씨 예보",
    page_icon="🌤️",
    layout="wide"
)

# ==========================================
# 2. 디자인 CSS
# ==========================================
st.markdown("""
<style>
.stApp {
    background: linear-gradient(180deg, #e8f6ff 0%, #f7fbff 100%);
}

.main .block-container {
    max-width: 1100px;
    padding-top: 2rem;
}

.weather-main {
    background: linear-gradient(135deg, #62b9f5, #398ce5);
    padding: 35px;
    border-radius: 25px;
    color: white;
    text-align: center;
    box-shadow: 0 8px 25px rgba(50,130,200,0.15);
}

.weather-main h1 {
    font-size: 75px;
    color: white;
    margin: 5px;
}

.weather-main h2 {
    color: white;
    font-size: 27px;
}

.weather-main p {
    color: white;
    font-size: 19px;
}

.info-card {
    background: white;
    padding: 22px;
    border-radius: 18px;
    text-align: center;
    box-shadow: 0 4px 15px rgba(0,0,0,0.05);
    margin-bottom: 12px;
}

.info-card h2 {
    color: #318bd4;
    font-size: 30px;
}

.forecast-card {
    background: white;
    padding: 25px 12px;
    border-radius: 20px;
    text-align: center;
    box-shadow: 0 5px 18px rgba(0,0,0,0.06);
    min-height: 190px;
}

.forecast-card h3 {
    color: #398ce5;
}

.forecast-card h2 {
    color: #263b50;
    font-size: 27px;
}

.forecast-card p {
    color: #718096;
    font-size: 15px;
}

.section-title {
    color: #287fc4;
    font-size: 25px;
    font-weight: bold;
    margin-top: 30px;
}

footer {
    visibility: hidden;
}
</style>
""", unsafe_allow_html=True)


# ==========================================
# 3. 기상청 API 설정
# ==========================================
try:
    API_KEY = unquote(st.secrets["kma_api"])
except Exception:
    st.error(
        "API 키를 찾을 수 없습니다. "
        "Streamlit Cloud의 Secrets에 kma_api를 설정해주세요."
    )
    st.stop()

BASE_URL = (
    "https://apis.data.go.kr/1360000/"
    "VilageFcstInfoService_2.0"
)

SEOUL_TZ = ZoneInfo("Asia/Seoul")


# ==========================================
# 4. 전국 주요 도시 좌표
# ==========================================
CITIES = {
    "서울": (60, 127),
    "부산": (98, 76),
    "대구": (89, 90),
    "인천": (55, 124),
    "광주": (58, 74),
    "대전": (67, 100),
    "울산": (102, 84),
    "세종": (66, 103),
    "수원": (60, 121),
    "춘천": (73, 134),
    "청주": (69, 106),
    "전주": (63, 89),
    "창원": (90, 77),
    "제주": (52, 38),
    "포항": (102, 94),
    "강릉": (92, 131),
    "목포": (50, 67),
    "안동": (91, 106),
    "원주": (76, 122),
    "천안": (63, 110),
    "여수": (73, 66),
    "속초": (87, 141),
    "경주": (100, 91),
    "김해": (95, 77),
    "서귀포": (53, 33)
}


# ==========================================
# 5. API 공통 요청 함수
# ==========================================
def request_weather(endpoint, params):

    url = BASE_URL + "/" + endpoint

    default_params = {
        "serviceKey": API_KEY,
        "pageNo": 1,
        "numOfRows": 1000,
        "dataType": "JSON"
    }

    default_params.update(params)

    try:
        response = requests.get(
            url,
            params=default_params,
            timeout=15
        )

        response.raise_for_status()

        data = response.json()

        response_data = data.get("response", {})
        header = response_data.get("header", {})

        if header.get("resultCode") != "00":
            message = header.get("resultMsg", "알 수 없는 오류")
            raise ValueError(message)

        items = (
            response_data
            .get("body", {})
            .get("items", {})
            .get("item", [])
        )

        return items

    except requests.exceptions.RequestException as e:
        raise RuntimeError(f"API 통신 오류: {e}")

    except (ValueError, KeyError) as e:
        raise RuntimeError(f"API 응답 오류: {e}")


# ==========================================
# 6. 발표 시각 계산
# ==========================================
def get_forecast_base():

    now = datetime.now(SEOUL_TZ)

    # 발표 후 자료 생성 시간을 고려
    check_time = now - timedelta(minutes=10)

    available_hours = [
        23, 20, 17, 14, 11, 8, 5, 2
    ]

    for hour in available_hours:
        if hour <= check_time.hour:
            return (
                check_time.strftime("%Y%m%d"),
                f"{hour:02d}00"
            )

    yesterday = check_time - timedelta(days=1)

    return (
        yesterday.strftime("%Y%m%d"),
        "2300"
    )


def get_previous_base_times():

    now = datetime.now(SEOUL_TZ)
    check_time = now - timedelta(minutes=10)

    result = []

    for day_offset in range(2):
        day = check_time - timedelta(days=day_offset)

        for hour in [23, 20, 17, 14, 11, 8, 5, 2]:

            candidate = day.replace(
                hour=hour,
                minute=0,
                second=0,
                microsecond=0
            )

            if candidate <= check_time:
                result.append((
                    candidate.strftime("%Y%m%d"),
                    f"{hour:02d}00"
                ))

    return result


# ==========================================
# 7. 단기예보 가져오기
# ==========================================
@st.cache_data(ttl=600)
def get_forecast(nx, ny):

    last_error = None

    for base_date, base_time in get_previous_base_times():

        try:
            items = request_weather(
                "getVilageFcst",
                {
                    "base_date": base_date,
                    "base_time": base_time,
                    "nx": nx,
                    "ny": ny
                }
            )

            if items:
                return items

        except Exception as e:
            last_error = e

    raise RuntimeError(
        f"예보 자료를 가져오지 못했습니다: {last_error}"
    )


# ==========================================
# 8. 현재 실황 가져오기
# ==========================================
@st.cache_data(ttl=300)
def get_current_weather(nx, ny):

    now = datetime.now(SEOUL_TZ)
    check_time = now - timedelta(minutes=10)

    for offset in range(3):

        target = check_time - timedelta(hours=offset)

        try:
            items = request_weather(
                "getUltraSrtNcst",
                {
                    "base_date": target.strftime("%Y%m%d"),
                    "base_time": target.strftime("%H00"),
                    "nx": nx,
                    "ny": ny
                }
            )

            if items:
                return {
                    item["category"]: item["obsrValue"]
                    for item in items
                }

        except Exception:
            continue

    return {}


# ==========================================
# 9. 날씨 상태 계산
# ==========================================
def get_weather_status(pty, sky):

    pty = str(pty)
    sky = str(sky)

    # 강수 형태
    pty_status = {
        "1": ("🌧️", "비"),
        "2": ("🌨️", "비 또는 눈"),
        "3": ("❄️", "눈"),
        "4": ("🌦️", "소나기"),
        "5": ("🌦️", "빗방울"),
        "6": ("🌨️", "빗방울과 눈날림"),
        "7": ("❄️", "눈날림")
    }

    if pty in pty_status:
        return pty_status[pty]

    # 하늘 상태
    sky_status = {
        "1": ("☀️", "맑음"),
        "3": ("⛅", "구름 많음"),
        "4": ("☁️", "흐림")
    }

    return sky_status.get(
        sky,
        ("🌤️", "날씨 정보 확인 중")
    )


# ==========================================
# 10. 예보 자료 정리
# ==========================================
def make_forecast_dict(items):

    result = {}

    for item in items:

        key = (
            item["fcstDate"],
            item["fcstTime"]
        )

        if key not in result:
            result[key] = {}

        result[key][item["category"]] = item["fcstValue"]

    return result


def get_temperature_range(forecast_dict, date_string):

    temperatures = []

    for (date, time), values in forecast_dict.items():

        if date == date_string and "TMP" in values:
            temperatures.append(float(values["TMP"]))

    if not temperatures:
        return None, None

    return max(temperatures), min(temperatures)


# ==========================================
# 11. 앱 제목
# ==========================================
st.markdown(
    """
    <h1 style='text-align:center; color:#287fc4;'>
        🌤️ 전국 날씨 예보
    </h1>
    <p style='text-align:center; color:#718096;'>
        기상청 API를 활용한 실시간 날씨 및 3일 예보
    </p>
    """,
    unsafe_allow_html=True
)

st.divider()


# ==========================================
# 12. 지역 선택
# ==========================================
col1, col2 = st.columns([3, 1])

with col1:

    selected_city = st.selectbox(
        "📍 날씨를 확인할 지역을 선택하세요",
        list(CITIES.keys())
    )

with col2:

    st.write("")
    st.write("")

    refresh = st.button(
        "🔄 새로고침",
        use_container_width=True
    )

if refresh:
    st.cache_data.clear()
    st.rerun()


# ==========================================
# 13. 선택 지역 좌표
# ==========================================
nx, ny = CITIES[selected_city]

now = datetime.now(SEOUL_TZ)

today = now.strftime("%Y%m%d")


# ==========================================
# 14. 날씨 데이터 불러오기
# ==========================================
try:

    with st.spinner("기상청에서 날씨 정보를 가져오는 중입니다..."):

        current_data = get_current_weather(nx, ny)

        forecast_items = get_forecast(nx, ny)

        forecast_data = make_forecast_dict(
            forecast_items
        )

except Exception as e:

    st.error(f"날씨 정보를 가져오지 못했습니다.\n\n{e}")

    st.info(
        "API 키, 활용 신청 상태, API 요청 한도 및 "
        "기상청 서버 상태를 확인해주세요."
    )

    st.stop()


# ==========================================
# 15. 오늘 현재 기온
# ==========================================
current_temp = current_data.get("T1H")

if current_temp is None:

    # 실황 자료가 없으면 가장 가까운 예보 기온 사용
    candidates = []

    for (date, time), values in forecast_data.items():

        if "TMP" not in values:
            continue

        dt = datetime.strptime(
            date + time,
            "%Y%m%d%H%M"
        ).replace(tzinfo=SEOUL_TZ)

        candidates.append(
            (abs((dt - now).total_seconds()), values["TMP"])
        )

    if candidates:
        candidates.sort(key=lambda x: x[0])
        current_temp = candidates[0][1]

if current_temp is None:
    st.error("현재 기온 자료가 없습니다.")
    st.stop()


# ==========================================
# 16. 현재 날씨 상태
# ==========================================
current_pty = current_data.get("PTY")

if current_pty is None:
    current_pty = "0"

# 현재 시각과 가장 가까운 예보를 이용해 하늘 상태 확인
closest_weather = None
closest_difference = float("inf")

for (date, time), values in forecast_data.items():

    if "SKY" not in values:
        continue

    forecast_dt = datetime.strptime(
        date + time,
        "%Y%m%d%H%M"
    ).replace(tzinfo=SEOUL_TZ)

    difference = abs(
        (forecast_dt - now).total_seconds()
    )

    if difference < closest_difference:
        closest_difference = difference
        closest_weather = values

sky = (
    closest_weather.get("SKY", "1")
    if closest_weather else "1"
)

pty = current_pty

if pty == "0" and closest_weather:
    pty = closest_weather.get("PTY", "0")

weather_icon, weather_text = get_weather_status(
    pty,
    sky
)


# ==========================================
# 17. 오늘 최고 / 최저 기온
# ==========================================
today_max, today_min = get_temperature_range(
    forecast_data,
    today
)


# ==========================================
# 18. 오늘 날씨 메인 화면
# ==========================================
st.markdown(
    f"""
    <div class="weather-main">
        <h2>📍 {selected_city} 오늘의 날씨</h2>
        <p>{now.strftime("%Y년 %m월 %d일")}</p>
        <div style="font-size:65px;">{weather_icon}</div>
        <h1>{float(current_temp):.1f}℃</h1>
        <h2>{weather_text}</h2>
        <p>현재 기온</p>
    </div>
    """,
    unsafe_allow_html=True
)

st.write("")

col1, col2 = st.columns(2)

with col1:

    max_text = (
        f"{today_max:.1f}℃"
        if today_max is not None else "자료 없음"
    )

    st.markdown(
        f"""
        <div class="info-card">
            <p>🔺 오늘 최고 기온</p>
            <h2>{max_text}</h2>
        </div>
        """,
        unsafe_allow_html=True
    )

with col2:

    min_text = (
        f"{today_min:.1f}℃"
        if today_min is not None else "자료 없음"
    )

    st.markdown(
        f"""
        <div class="info-card">
            <p>🔻 오늘 최저 기온</p>
            <h2>{min_text}</h2>
        </div>
        """,
        unsafe_allow_html=True
    )


# ==========================================
# 19. 3일 예보
# ==========================================
st.markdown(
    """
    <div class="section-title">
        📅 앞으로 3일간의 기온 예보
    </div>
    """,
    unsafe_allow_html=True
)

st.caption(
    "아침 06시 · 정오 12시 · 저녁 18시"
)

forecast_dates = [
    now.date() + timedelta(days=i)
    for i in range(3)
]

for forecast_date in forecast_dates:

    date_string = forecast_date.strftime("%Y%m%d")

    date_title = forecast_date.strftime(
        "%m월 %d일"
    )

    weekday = [
        "월요일", "화요일", "수요일",
        "목요일", "금요일", "토요일", "일요일"
    ][forecast_date.weekday()]

    st.markdown(
        f"""
        <div class="section-title">
            {date_title} ({weekday})
        </div>
        """,
        unsafe_allow_html=True
    )

    time_slots = [
        ("🌅 아침", "0600"),
        ("☀️ 정오", "1200"),
        ("🌙 저녁", "1800")
    ]

    columns = st.columns(3)

    for col, (time_label, time_code) in zip(
        columns,
        time_slots
    ):

        with col:

            target_datetime = datetime.strptime(
                date_string + time_code,
                "%Y%m%d%H%M"
            ).replace(tzinfo=SEOUL_TZ)

            values = forecast_data.get(
                (date_string, time_code),
                {}
            )

            temperature = values.get("TMP")

            if target_datetime <= now:
                temp_text = "시간 지남"

            elif temperature is not None:
                temp_text = f"{float(temperature):.1f}℃"

            else:
                temp_text = "자료 없음"

            st.markdown(
                f"""
                <div class="forecast-card">
                    <h3>{time_label}</h3>
                    <p>{time_code[:2]}시</p>
                    <h2>{temp_text}</h2>
                </div>
                """,
                unsafe_allow_html=True
            )

    st.write("")


# ==========================================
# 20. 데이터 안내
# ==========================================
st.divider()

st.markdown(
    """
    <div style="text-align:center; color:#718096;">
        <p>🌤️ 기상청 단기예보 API 활용</p>
        <p>기온 정보는 기상청 발표 자료를 기준으로 합니다.</p>
        <p>자료 발표 및 갱신 시간에 따라 일부 정보가 없을 수 있습니다.</p>
    </div>
    """,
    unsafe_allow_html=True
)
