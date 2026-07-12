
import pandas as pd
import time
import os
import polars as pl 
from pathlib import Path
import plotly.express as px
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression


# 1. 파일 경로 설정 (한글 인코딩이 깨질 경우 'cp949' 또는 'euc-kr' 사용)


try:


    # 파일 크기가 크지 않으면 
    # 메모장에서 열어서 utf-8로 저장해서 사용해도 된다. 
    # 파일이 좀 크면 여기부터~여기까지 로 작성하면 된다.

    src = Path("data/서울시 상권분석서비스(추정매출-상권).csv")
    dst = Path("data/서울시 상권분석서비스(추정매출-상권)_utf8.csv")

    with open(src, "r", encoding="cp949") as f:
        text = f.read()

    with open(dst, "w", encoding="utf-8", newline="") as f:
        f.write(text)


    start = time.time()
    q = pl.scan_csv("data/서울시 상권분석서비스(추정매출-상권)_utf8.csv")
    
    q2 = q.collect()

    df = q2.to_pandas() 

    print(df.shape) # (106920, 55)

    # 3. 칼럼명 확인
    print("--- df 칼럼명 ---")
    print(df.columns.tolist()) 

    # 4. 상위 10개 데이터 출력
    print("\n--- df1 상위 10개 데이터 ---")
    print(df.head(10))
    print()
    print(df.iloc[0])
    print()

    # 선택할 칼럼 리스트 정의
    selected_columns = [
        '상권_코드_명', '상권_구분_코드_명', '서비스_업종_코드', '서비스_업종_코드_명', 
        '당월_매출_금액', 
        '남성_매출_금액', '여성_매출_금액', '연령대_10_매출_금액', '연령대_20_매출_금액', '연령대_30_매출_금액'
    ]

    # 1. 기존 데이터프레임(df)에서 필요한 칼럼만 추출하여 새 데이터프레임 생성
    df_subset = df[selected_columns].copy()
    
    # 결과 확인
    print(df_subset.head())

    # Ployly 시각화
    sales = (
        df.groupby("서비스_업종_코드_명")["당월_매출_금액"]
            .sum()
            .sort_values(ascending=False)
            .head(10)
            .reset_index()
        )

    print('sales')
    print(sales)
    print()


    # [시각화] 연령대별 매출 합계 (Bar Chart)
    age_cols = ['연령대_10_매출_금액', '연령대_20_매출_금액', '연령대_30_매출_금액']
    age_sums = df[age_cols].sum()
    print('age_sums')
    print(age_sums)
    print(type(age_sums)) # Series 
    print()

    fig_age = px.bar(x=age_sums.index, y=age_sums.values,
                    title="연령대별 총 매출액",
                    labels={'x': '연령대', 'y': '매출 합계'})
    # fig_age.show()
    fig_age.write_html("data/상권_age.html")


    top_sales_by_area = df.groupby('상권_코드_명')['당월_매출_금액'].sum().sort_values(ascending=False).head(10)

    print("\n--- [통계 분석] 매출 상위 10개 상권 ---")
    print(top_sales_by_area)
    print()

    ######### 파이프라인 ###########

    # 0. 전처리할 칼럼 그룹 정의
    numeric_features = [
        '연령대_10_매출_금액', '연령대_20_매출_금액', '연령대_30_매출_금액'
    ]
    categorical_features = ['상권_구분_코드_명']

    # 1. 수치형 파이프라인 (결측치 처리 + 스케일링)
    numeric_transformer = Pipeline(steps=[
        ('imputer', SimpleImputer(strategy='median')),
        ('scaler', StandardScaler())
    ])

    # 2. 범주형 파이프라인 (결측치 처리 + 원핫인코딩)
    categorical_transformer = Pipeline(steps=[
        ('imputer', SimpleImputer(strategy='constant', fill_value='missing')),
        ('onehot', OneHotEncoder(handle_unknown='ignore'))
    ])

    # 3. ColumnTransformer로 결합
    preprocessor = ColumnTransformer(
        transformers=[
            ('num', numeric_transformer, numeric_features),
            ('cat', categorical_transformer, categorical_features)
        ]
    )
# from sklearn.ensemble import RandomForestClassifier

    # 4. 최종 모델 파이프라인 완성
    model_pipeline = Pipeline(steps=[
        ('preprocessor', preprocessor),
        ('regressor', LinearRegression()) 
    ])


    # 5. 모델 학습
    X = df_subset[numeric_features + categorical_features]
    y = df_subset['당월_매출_금액']

    print('X:', X.head())
    print('y:', y.head())
    print()
    
    model_pipeline.fit(X, y)

    # 6. 결과 확인
    score = model_pipeline.score(X, y) 
    print(f"\n--- [머신러닝] 모델 학습 완료 ---")
    print(f"최종 파이프라인 모델 성능(R2): {score:.4f}")
        


except FileNotFoundError:
    print("파일을 찾을 수 없습니다. 경로를 확인해주세요.")
except Exception as e:
    print(f"오류 발생: {e}")

