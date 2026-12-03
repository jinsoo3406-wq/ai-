
import streamlit as st
from google import genai

st.set_page_config(page_title="AI 소감문 작성기", page_icon="✍️")

st.title("✍️ AI 소감문 작성기")
st.write("교육 내용을 입력하면 AI가 소감문을 작성합니다.")

# API 연결
try:
    client = genai.Client(
        api_key=st.secrets["gemini_api"]
    )
except Exception as e:
    st.error(f"API 설정 오류: {e}")
    st.stop()

# 소감문 단어
words = {
    "감정 및 느낌": [
        "뜻깊은", "보람찬", "벅차오르다", "경이롭다",
        "뿌듯하다", "감명받다", "설레다", "감사하다"
    ],
    "깨달음 및 시야 확장": [
        "통찰", "관점", "성찰", "깨우치다",
        "되새기다", "시야", "재발견", "영감"
    ],
    "과정 및 노력 강조": [
        "시행착오", "도전", "열정", "협력",
        "소통", "극복", "몰입"
    ],
    "성장 및 미래 다짐": [
        "발돋움", "자양분", "원동력", "밑거름",
        "성장", "정진", "기대감"
    ]
}

# 교육명 및 글자 수
education = st.text_input("교육명")

length = st.number_input(
    "소감문 글자 수",
    min_value=100,
    max_value=2000,
    value=500,
    step=100
)

# 단어 선택
st.subheader("📝 소감문에 포함할 단어")

selected = []

for category, items in words.items():
    selected += st.multiselect(
        category,
        items,
        key=category
    )

st.write(f"선택한 단어: {len(selected)}개 / 30개")

# 개인 소감
feeling = st.text_area(
    "나의 간단한 소감",
    placeholder="교육을 듣고 느낀 점을 입력하세요."
)

# 소감문 생성
if st.button("✨ 소감문 만들기", use_container_width=True):

    if not education.strip():
        st.error("교육명을 입력해주세요.")

    elif not 5 <= len(selected) <= 20:
        st.error("단어를 최소 5개, 최대 20개 선택해주세요.")

    else:
        prompt = f"""
다음 정보를 활용하여 학생의 교육 소감문을 작성해줘.

교육명: {education}
목표 글자 수: 약 {length}자

반드시 포함할 단어:
{", ".join(selected)}

학생의 간단한 소감:
{feeling if feeling.strip() else "별도 입력 없음"}

작성 조건:
1. 선택한 단어를 모두 자연스럽게 사용하기
2. 교육 내용, 느낀 점, 깨달음, 앞으로의 다짐 포함하기
3. 학생다운 자연스러운 문체 사용하기
4. 입력하지 않은 경험을 지어내지 않기
5. 목표 글자 수에 최대한 맞추기
6. 소감문만 출력하기
"""

        try:
            with st.spinner("AI가 소감문을 작성하고 있습니다..."):

                response = client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=prompt
                )

                result = response.text.strip()

            st.success("소감문 작성 완료!")

            st.subheader("📄 완성된 소감문")

            st.text_area(
                "소감문 결과",
                value=result,
                height=350
            )

            st.caption(f"글자 수: {len(result)}자")

            st.download_button(
                "📥 소감문 다운로드",
                data=result,
                file_name="소감문.txt",
                mime="text/plain"
            )

        except Exception as e:
            st.error(f"소감문 생성 오류: {e}")
