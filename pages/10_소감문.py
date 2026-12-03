
import streamlit as st
import google.generativeai as genai

st.set_page_config(page_title="AI 소감문 작성기", page_icon="✍️")

st.title("✍️ AI 소감문 작성기")
st.write("교육명과 단어를 선택하면 AI가 소감문을 작성해 줍니다.")

# Gemini API 설정
try:
    genai.configure(api_key=st.secrets["gemini_api"])
except Exception:
    st.error("Streamlit Secrets의 gemini_api 설정을 확인해주세요.")
    st.stop()

# 소감문 단어 30개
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

# 입력
education = st.text_input("교육명", placeholder="예: 인공지능 활용 교육")

length = st.number_input(
    "소감문 글자 수",
    min_value=100,
    max_value=2000,
    value=500,
    step=100
)

st.subheader("📝 소감문에 포함할 단어 선택")
selected = []

for category, items in words.items():
    st.write("**" + category + "**")
    selected += st.multiselect(
        category,
        items,
        key=category
    )

st.caption(f"현재 선택한 단어: {len(selected)}개 (최소 5개, 최대 20개)")

st.subheader("💬 나의 간단한 소감")
feeling = st.text_area(
    "교육을 듣고 느낀 점을 자유롭게 입력하세요.",
    placeholder="예: 새로운 내용을 배울 수 있어서 좋았고 앞으로도 활용하고 싶다."
)

# 생성
if st.button("✨ 소감문 만들기", use_container_width=True):

    if not education.strip():
        st.error("교육명을 입력해주세요.")

    elif not 5 <= len(selected) <= 20:
        st.error("단어를 최소 5개, 최대 20개 선택해주세요.")

    else:
        with st.spinner("AI가 소감문을 작성하고 있습니다..."):

            try:
                model = genai.GenerativeModel("gemini-2.5-flash")

                prompt = f"""
너는 학생들의 교육 소감문 작성을 도와주는 글쓰기 전문가야.

다음 조건에 맞춰 자연스럽고 완성도 높은 소감문을 작성해줘.

[교육명]
{education}

[목표 글자 수]
약 {length}자

[반드시 포함할 단어]
{", ".join(selected)}

[사용자가 작성한 간단한 소감]
{feeling if feeling.strip() else "입력 내용 없음"}

작성 조건:
1. 교육 내용과 관련된 자연스러운 소감문 작성
2. 선택한 단어를 모두 문맥에 맞게 사용
3. 사용자의 간단한 소감이 있다면 적극 반영
4. 사용자가 말하지 않은 구체적인 경험을 사실처럼 지어내지 않기
5. 도입, 교육 내용, 느낀 점, 앞으로의 다짐이 드러나도록 작성
6. 목표 글자 수에 최대한 가깝게 작성
7. 제목이나 불필요한 설명 없이 소감문만 출력
"""

                response = model.generate_content(prompt)

                st.success("소감문 작성 완료!")

                st.subheader("📄 완성된 소감문")
                result = response.text.strip()

                st.text_area(
                    "소감문",
                    value=result,
                    height=350
                )

                st.caption(f"실제 글자 수: {len(result)}자")

                st.download_button(
                    "📥 소감문 다운로드",
                    data=result,
                    file_name="소감문.txt",
                    mime="text/plain",
                    use_container_width=True
                )

            except Exception as e:
                st.error(f"소감문 생성 오류: {e}")
