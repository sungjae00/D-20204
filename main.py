import os
import pandas as pd
import streamlit as st
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import accuracy_score
from xgboost import XGBClassifier

st.set_page_config(page_title="비만 위험도 예측 AI", page_icon="📊", layout="wide")

st.title("📊 생활 습관 기반 비만 위험도 예측 AI")
st.markdown("Kaggle **Multi-Class Prediction of Obesity Risk** 데이터셋과 **XGBoost** 모델을 활용한 분석 및 예측 앱입니다.")

DATA_PATH = "train.csv"


@st.cache_data
def load_data(path: str):
    df = pd.read_csv(path)
    df.columns = df.columns.str.strip()
    return df


@st.cache_resource
def train_model(df: pd.DataFrame):
    data = df.copy()
    if "id" in data.columns:
        data = data.drop(columns=["id"])

    target_col = "NObeyesdad"
    X = data.drop(columns=[target_col])
    y = data[target_col]

    # 범주형 컬럼 인코딩
    encoders = {}
    cat_cols = X.select_dtypes(include=["object"]).columns.tolist()
    for col in cat_cols:
        le = LabelEncoder()
        X[col] = le.fit_transform(X[col].astype(str))
        encoders[col] = le

    # 타겟 인코딩
    target_encoder = LabelEncoder()
    y_encoded = target_encoder.fit_transform(y.astype(str))

    X_train, X_test, y_train, y_test = train_test_split(
        X, y_encoded, test_size=0.2, random_state=42, stratify=y_encoded
    )

    model = XGBClassifier(
        n_estimators=200,
        max_depth=6,
        learning_rate=0.1,
        random_state=42,
        eval_metric="mlogloss",
    )
    model.fit(X_train, y_train)
    acc = accuracy_score(y_test, model.predict(X_test))

    return model, encoders, target_encoder, X.columns.tolist(), cat_cols, acc


# 1. GitHub에 올라간 train.csv 자동 불러오기
if not os.path.exists(DATA_PATH):
    st.error(f"'{DATA_PATH}' 파일을 찾을 수 없습니다. GitHub 저장소에 main.py와 같은 위치에 train.csv가 있는지 확인해 주세요.")
    st.stop()

try:
    df = load_data(DATA_PATH)
except pd.errors.EmptyDataError:
    st.error(f"'{DATA_PATH}' 파일이 비어 있습니다. GitHub에 정상적인 데이터가 담긴 train.csv 파일을 올려 주세요.")
    st.stop()

# 2. 'NObeyesdad' 컬럼 확인
if "NObeyesdad" not in df.columns:
    st.error(
        f"현재 파일에 'NObeyesdad' 컬럼이 없습니다.\n\n"
        f"- **실제 컬럼 목록:** {list(df.columns)}"
    )
    st.stop()

# 3. 모델 학습
with st.spinner("XGBoost 모델 학습 중..."):
    model, encoders, target_encoder, feature_cols, cat_cols, acc = train_model(df)

st.success(f"데이터 로드 및 모델 학습 완료! (데이터 {len(df):,}행 / 검증 정확도: {acc * 100:.2f}%)")

# 4. 데이터 미리보기
with st.expander("데이터 미리보기"):
    st.dataframe(df.head())

# 5. 사용자 입력 폼
st.subheader("생활 습관 정보 입력")
input_data = {}
cols = st.columns(3)

for i, col in enumerate(feature_cols):
    with cols[i % 3]:
        if col in cat_cols:
            options = encoders[col].classes_.tolist()
            input_data[col] = st.selectbox(col, options)
        else:
            min_val = float(df[col].min())
            max_val = float(df[col].max())
            mean_val = float(df[col].mean())
            input_data[col] = st.number_input(col, min_value=min_val, max_value=max_val, value=mean_val)

if st.button("비만 위험도 예측하기"):
    input_df = pd.DataFrame
