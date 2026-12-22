import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.preprocessing import LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score
from xgboost import XGBClassifier

# 1. 페이지 기본 설정
st.set_page_config(
    page_title="비만 위험도 예측 AI 대시보드",
    page_icon="📊",
    layout="wide"
)

st.title("📊 생활 습관 기반 비만 위험도 예측 AI")
st.markdown("Kaggle **Multi-Class Prediction of Obesity Risk** 데이터셋과 **XGBoost** 모델을 활용한 분석 및 예측 앱입니다.")

# 2. 데이터 로드 (캐싱으로 속도 최적화)
@st.cache_data
def load_data():
    df = pd.read_csv("train.csv")
    return df

# 3. 모델 학습 (캐싱으로 매번 재학습 방지)
@st.cache_resource
def train_model(df):
    X = df.drop(['id', 'NObeyesdad'], axis=1)
    y = df['NObeyesdad']

    # 타겟 변수 라벨 인코딩
    le = LabelEncoder()
    y_encoded = le.fit_transform(y)

    # 파생 변수(BMI) 생성
    X = X.copy()
    X['BMI'] = X['Weight'] / (X['Height'] ** 2)

    # 순서형 변수 매핑
    freq_map = {'no': 0, 'Sometimes': 1, 'Frequently': 2, 'Always': 3}
    X['CAEC'] = X['CAEC'].map(freq_map)
    X['CALC'] = X['CALC'].map(freq_map)

    # 명목형/이진 변수 원-핫 인코딩
    nominal_cols = ['Gender', 'family_history_with_overweight', 'FAVC', 'SMOKE', 'SCC', 'MTRANS']
    X_encoded = pd.get_dummies(X, columns=nominal_cols, drop_first=True)
    feature_columns = X_encoded.columns.tolist()

    # 학습/검증 데이터 분리
    X_train, X_val, y_train, y_val = train_test_split(
        X_encoded, y_encoded, test_size=0.2, random_state=42, stratify=y_encoded
    )

    # XGBoost 모델 학습
    model = XGBClassifier(
        n_estimators=150,
        max_depth=5,
        learning_rate=0.1,
        random_state=42,
        eval_metric='mlogloss'
    )
    model.fit(X_train, y_train)

    # 검증 정확도 계산
    y_pred = model.predict(X_val)
    acc = accuracy_score(y_val, y_pred)

    return model, le, feature_columns, acc

# 데이터 불러오기 및 에러 처리
try:
    df = load_data()
except FileNotFoundError:
    st.error("⚠️ `train.csv` 파일을 찾을 수 없습니다. `main.py`와 같은 폴더에 `train.csv`를 넣어주세요.")
    st.stop()

# 모델 학습 실행
with st.spinner("AI 모델(XGBoost)을 학습하는 중입니다..."):
    model, le, feature_columns, val_acc = train_model(df)

# 비만 등급 한글 변환 딕셔너리
label_kor = {
    'Insufficient_Weight': '저체중 (Insufficient Weight)',
    'Normal_Weight': '정상 체중 (Normal Weight)',
    'Overweight_Level_I': '과체중 1단계 (Overweight Level I)',
    'Overweight_Level_II': '과체중 2단계 (Overweight Level II)',
    'Obesity_Type_I': '비만 1단계 (Obesity Type I)',
    'Obesity_Type_II': '비만 2단계 (Obesity Type II)',
    'Obesity_Type_III': '비만 3단계 (Obesity Type III)'
}

# 탭 구성
tab1, tab2 = st.tabs(["🤖 비만 위험도 예측하기", "📈 데이터 탐색 (EDA)"])

# ==========================================
# 탭 1: 사용자 입력 및 실시간 예측
# ==========================================
with tab1:
    st.subheader("나의 신체 정보 및 생활 습관 입력")
    st.info(f"현재 학습된 XGBoost 모델의 검증 정확도: **{val_acc * 100:.2f}%**")

    col1, col2, col3 = st.columns(3)

    with col1:
        gender = st.selectbox("성별 (Gender)", ["Male", "Female"], format_func=lambda x: "남성" if x == "Male" else "여성")
        age = st.slider("나이 (Age)", 14, 65, 25)
        height = st.number_input("키 (m)", min_value=1.40, max_value=2.10, value=1.70, step=0.01)
        weight = st.number_input("몸무게 (kg)", min_value=35.0, max_value=180.0, value=68.0, step=0.5)
        family_history = st.radio("비만 가족력 여부", ["yes", "no"], format_func=lambda x: "있음" if x == "yes" else "없음", horizontal=True)

    with col2:
        favc = st.radio("고칼로리 음식 자주 섭취 여부 (FAVC)", ["yes", "no"], format_func=lambda x: "예" if x == "yes" else "아니오", horizontal=True)
        fcvc = st.slider("채소 섭취 빈도 (1: 적음 ~ 3: 많음)", 1.0, 3.0, 2.0, 0.5)
        ncp = st.slider("하루 주 식사 횟수 (NCP)", 1.0, 4.0, 3.0, 0.5)
        caec = st.selectbox("식간 간식 섭취 (CAEC)", ["no", "Sometimes", "Frequently", "Always"])
        ch2o = st.slider("일일 수분 섭취량 (1: 1L 미만 ~ 3: 2L 이상)", 1.0, 3.0, 2.0, 0.5)

    with col3:
        smoke = st.radio("흡연 여부 (SMOKE)", ["yes", "no"], format_func=lambda x: "예" if x == "yes" else "아니오", horizontal=True)
        scc = st.radio("칼로리 섭취 모니터링 여부 (SCC)", ["yes", "no"], format_func=lambda x: "예" if x == "yes" else "아니오", horizontal=True)
        faf = st.slider("주간 신체 활동 빈도 (0: 안 함 ~ 3: 매우 자주)", 0.0, 3.0, 1.0, 0.5)
        tue = st.slider("일일 전자기기 사용 시간 (0: 0~2h, 1: 3~5h, 2: 5h+)", 0.0, 2.0, 1.0, 0.5)
        calc = st.selectbox("음주 빈도 (CALC)", ["no", "Sometimes", "Frequently", "Always"])
        mtrans = st.selectbox("주 이동 수단 (MTRANS)", ["Public_Transportation", "Automobile", "Walking", "Bike", "Motorbike"])

    if st.button("예측 결과 확인하기", type="primary", use_container_width=True):
        # 입력 데이터를 DataFrame으로 변환
        input_dict = {
            'Gender': [gender], 'Age': [age], 'Height': [height], 'Weight': [weight],
            'family_history_with_overweight': [family_history], 'FAVC': [favc],
            'FCVC': [fcvc], 'NCP': [ncp], 'CAEC': [caec], 'SMOKE': [smoke],
            'CH2O': [ch2o], 'SCC': [scc], 'FAF': [faf], 'TUE': [tue],
            'CALC': [calc], 'MTRANS': [mtrans]
        }
        input_df = pd.DataFrame(input_dict)

        # 학습 때와 동일한 전처리 적용
        input_df['BMI'] = input_df['Weight'] / (input_df['Height'] ** 2)
        freq_map = {'no': 0, 'Sometimes': 1, 'Frequently': 2, 'Always': 3}
        input_df['CAEC'] = input_df['CAEC'].map(freq_map)
        input_df['CALC'] = input_df['CALC'].map(freq_map)

        nominal_cols = ['Gender', 'family_history_with_overweight', 'FAVC', 'SMOKE', 'SCC', 'MTRANS']
        input_encoded = pd.get_dummies(input_df, columns=nominal_cols, drop_first=True)

        # 학습 컬럼 순서에 맞추고 누락된 원-핫 컬럼은 0으로 채움
        input_final = input_encoded.reindex(columns=feature_columns, fill_value=0)

        # 예측 실행
        pred_idx = model.predict(input_final)[0]
        pred_proba = model.predict_proba(input_final)[0]
        pred_label = le.inverse_transform([pred_idx])[0]

        st.divider()
        res_col1, res_col2 = st.columns([1, 2])
        with res_col1:
            bmi_val = weight / (height ** 2)
            st.metric(label="계산된 BMI 지수", value=f"{bmi_val:.2f}")
            st.success(f"### 예측 결과:\n**{label_kor.get(pred_label, pred_label)}**")
        with res_col2:
            st.write("**등급별 예측 확률**")
            prob_df = pd.DataFrame({
                '비만 등급': [label_kor.get(c, c) for c in le.classes_],
                '확률 (%)': (pred_proba * 100).round(2)
            }).set_index('비만 등급')
            st.bar_chart(prob_df)

# ==========================================
# 탭 2: 데이터 탐색 (EDA)
# ==========================================
with tab2:
    st.subheader("데이터셋 미리보기")
    st.write(f"전체 데이터 크기: **{df.shape[0]}행 × {df.shape[1]}열** (결측치: {df.isnull().sum().sum()}개)")
    st.dataframe(df.head(10), use_container_width=True)

    st.divider()
    st.subheader("범주형 변수 분포 시각화")

    cat_cols = ['Gender', 'family_history_with_overweight', 'FAVC', 'CAEC',
                'SMOKE', 'SCC', 'CALC', 'MTRANS', 'NObeyesdad']
    selected_col = st.selectbox("분포를 확인할 변수를 선택하세요:", cat_cols)

    fig, ax = plt.subplots(figsize=(10, 4))
    sns.countplot(data=df, x=selected_col, order=df[selected_col].value_counts().index, palette="viridis", ax=ax)
    ax.set_title(f"{selected_col} Distribution", fontsize=14)
    ax.set_xlabel(selected_col)
    ax.set_ylabel("Count")
    plt.xticks(rotation=30 if selected_col in ['NObeyesdad', 'MTRANS'] else 0)
    st.pyplot(fig)
