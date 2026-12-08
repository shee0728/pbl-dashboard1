import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="응급의료기관과 심뇌혈관질환 사망률", layout="wide")


@st.cache_data
def load():
    return pd.read_csv("merged.csv")


def filter_data(df, years, sidos, er_status):
    out = df[df["연도"].isin(years) & df["시도"].isin(sidos)]
    if er_status == "있음(1개 이상)":
        out = out[out["응급의료기관수"] >= 1]
    elif er_status == "없음(0개)":
        out = out[out["응급의료기관수"] == 0]
    return out


def kpi(df):
    if len(df) == 0:
        return 0, 0.0, 0.0
    no_er = df[df["응급의료기관수"] == 0]["시군구"].nunique()
    rate = (df["심장_사망자수"].sum() + df["뇌혈관_사망자수"].sum()) / df["인구"].sum() * 100000
    er100k = df["응급의료기관수"].sum() / df["인구"].sum() * 100000
    return no_er, round(rate, 1), round(er100k, 2)


def chart_group(df):
    u = df.groupby(["시도", "시군구"], as_index=False).agg(
        사망률=("심뇌혈관_사망률", "mean"), 기관=("응급의료기관수", "first"))
    u["집단"] = pd.cut(u["기관"], [-1, 0, 1, 999], labels=["0개", "1개", "2개 이상"])
    g = u.groupby("집단", observed=False)["사망률"].mean().reset_index()
    return px.bar(g, x="집단", y="사망률", labels={"집단": "응급의료기관 수", "사망률": "평균 사망률(10만 명당)"})


def chart_scatter(df):
    u = df.groupby(["시도", "시군구"], as_index=False).agg(
        사망률=("심뇌혈관_사망률", "mean"), 응급10만=("응급10만", "first"), 고령=("고령비율", "first"))
    u["고령인구 비율"] = pd.cut(u["고령"], [0, 20, 30, 100], labels=["낮음", "중간", "높음"])
    return px.scatter(u, x="응급10만", y="사망률", color="고령인구 비율", hover_name="시군구",
                      labels={"응급10만": "10만 명당 응급의료기관 수", "사망률": "사망률(10만 명당)"})


def chart_trend(df):
    d = df.assign(유무=df["응급의료기관수"].gt(0).map({True: "있음", False: "없음"}))
    g = d.groupby(["유무", "연도"], as_index=False)["심뇌혈관_사망률"].mean()
    return px.line(g, x="연도", y="심뇌혈관_사망률", color="유무", markers=True,
                   labels={"심뇌혈관_사망률": "평균 사망률(10만 명당)"})


df = load()

st.title("인구 10만 명당 응급의료기관 수가 적은 시군구일수록 심뇌혈관질환 사망률도 높을까?")

st.sidebar.header("필터")
years = st.sidebar.multiselect("연도", sorted(df["연도"].unique()), default=sorted(df["연도"].unique()))
sidos = st.sidebar.multiselect("시도", sorted(df["시도"].unique()), default=sorted(df["시도"].unique()))
er_status = st.sidebar.radio("응급의료기관 유무", ["전체", "있음(1개 이상)", "없음(0개)"])

f = filter_data(df, years, sidos, er_status)
if len(f) == 0:
    st.warning("조건에 맞는 데이터가 없습니다. 필터를 바꿔 보세요.")
    st.stop()

no_er, rate, er100k = kpi(f)
c1, c2, c3 = st.columns(3)
c1.metric("응급의료기관이 없는 시군구 수", f"{no_er}곳")
c2.metric("심뇌혈관질환 사망률(10만 명당)", f"{rate}")
c3.metric("10만 명당 응급의료기관 수", f"{er100k}")

a, b, c = st.columns(3)
with a:
    st.subheader("근거 1. 기관 수 집단별 사망률")
    st.plotly_chart(chart_group(f))
with b:
    st.subheader("근거 2. 기관 수와 사망률의 관계")
    st.plotly_chart(chart_scatter(f))
with c:
    st.subheader("근거 3. 연도별 변화")
    st.plotly_chart(chart_trend(f))

with st.expander("데이터 보기"):
    st.dataframe(f)
    st.caption("출처: KOSIS 사망원인통계(국가데이터처), 행정안전부 주민등록 인구수, 국립중앙의료원 응급의료기관 정보")
