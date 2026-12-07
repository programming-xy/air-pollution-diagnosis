"""Streamlit interface for the four frozen air-pollution diagnosis models."""

from __future__ import annotations

from io import BytesIO

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import shap
import streamlit as st

from core import InputValidationError, load_model, predict_table, score_uploaded


st.set_page_config(page_title="污染物浓度诊断工具", page_icon="📈", layout="wide")

LABELS = {
    "O3": "O₃",
    "PM2.5": "PM₂.₅",
    "PM10": "PM₁₀",
    "VOC_炔烃": "Alkynes",
    "VOC_卤代烃_mean": "Halocarbons",
    "VOC_芳香烃_mean": "Aromatics",
    "VOC_烯烃_mean": "Alkenes",
    "VOC_烷烃_mean": "Alkanes",
    "VOC_OVOC_mean": "OVOCs",
    "VOC_ALL_mean": "All VOCs",
}


@st.cache_resource(show_spinner=False)
def cached_model(target: str, combination: str):
    return load_model(target, combination)


@st.cache_data(show_spinner=False)
def read_workbook(content: bytes, sheet: str) -> pd.DataFrame:
    return pd.read_excel(BytesIO(content), sheet_name=sheet)


def result_excel(table: pd.DataFrame) -> bytes:
    memory = BytesIO()
    with pd.ExcelWriter(memory, engine="openpyxl") as writer:
        table.to_excel(writer, index=False, sheet_name="逐样本诊断结果")
    return memory.getvalue()


def template_excel(metadata: dict) -> bytes:
    columns = ["时间"] + metadata["feature_order"] + [metadata["target"]]
    return result_excel(pd.DataFrame(columns=columns))


def timeseries(result: pd.DataFrame, target: str) -> go.Figure:
    figure = go.Figure()
    figure.add_trace(go.Scatter(
        x=result["时间"], y=result["预测浓度"], mode="lines+markers",
        name="预测", line=dict(color="#1976a3", width=1.8), marker=dict(size=4),
        customdata=result["原表行号"],
        hovertemplate="时间 %{x}<br>预测 %{y:.3f}<br>原表行号 %{customdata}<extra></extra>",
    ))
    if "实测浓度" in result.columns and result["实测浓度"].notna().any():
        figure.add_trace(go.Scatter(
            x=result["时间"], y=result["实测浓度"], mode="lines+markers",
            name="实测", line=dict(color="#d3683b", width=1.4), marker=dict(size=3),
            connectgaps=False,
        ))
    figure.update_layout(
        title=f"{LABELS[target]} 逐样本浓度诊断", xaxis_title="时间",
        yaxis_title="浓度（与上传数据相同单位）", hovermode="x unified",
        height=430, margin=dict(l=30, r=20, t=60, b=30),
        legend=dict(orientation="h", y=1.12, x=1, xanchor="right"),
    )
    return figure


def shap_figure(model, features: pd.DataFrame, target: str):
    sample = features if len(features) <= 2000 else features.sample(n=2000, random_state=42).sort_index()
    explainer = shap.TreeExplainer(model)
    shap_values = np.asarray(explainer.shap_values(sample))
    if shap_values.shape != sample.shape:
        raise ValueError("SHAP 贡献值形状异常")
    baseline = float(np.asarray(explainer.expected_value).reshape(-1)[0])
    if not np.allclose(baseline + shap_values.sum(axis=1), model.predict(sample), atol=1e-3):
        raise ValueError("SHAP 贡献值未能复现模型预测")
    shown = sample.rename(columns=LABELS)
    shap.summary_plot(
        shap_values, shown, plot_type="dot", show=False,
        max_display=sample.shape[1], plot_size=(9, 5.4),
        rng=np.random.default_rng(42),
    )
    figure = plt.gcf()
    ax = figure.axes[0]
    ax.set_xlabel(f"SHAP value for {LABELS[target]} prediction")
    figure.tight_layout()
    return figure, len(sample)


st.title("污染物浓度诊断工具")
st.caption("上传观测表，选择冻结的 XGBoost 模型，查看逐样本预测及多样本 SHAP 解释。工具只做同期浓度诊断，不训练模型。")

left, right = st.columns([1, 1])
with left:
    target = st.selectbox("第一步：选择污染物", ["O3", "PM2.5"], format_func=lambda x: LABELS[x])
with right:
    combination = st.selectbox("第二步：选择模型", ["AB", "ABC"],
                               format_func=lambda x: f"{x} 模型")

try:
    model, metadata = cached_model(target, combination)
except (OSError, ValueError, KeyError) as exc:
    st.error(f"无法加载封装模型：{exc}")
    st.stop()

with st.expander("所选模型需要的输入列", expanded=True):
    st.write("必须包含时间列 **时间**，以及以下特征列（列名需与 Excel 表头一致）：")
    st.code("、".join(metadata["feature_order"]), language=None)
    st.caption("允许额外列；若有同名实测浓度列，可计算上传数据上的预测性能。缺少实测值时仍可预测。")
    st.caption(f"模型来源批次：{metadata['training_batch']}；原外部验证集 R²：{metadata['validation_R2']:.3f}（不是本次上传数据的得分）。")
    st.download_button(
        "下载该模型的空白 Excel 模板", template_excel(metadata),
        file_name=f"input_template_{target.replace('.', '_')}_{combination}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )

upload = st.file_uploader("上传 Excel 表格", type=["xlsx", "xls"])
if upload is None:
    st.info("请上传含时间和所选模型特征列的 Excel 文件。")
    st.stop()

try:
    workbook = pd.ExcelFile(BytesIO(upload.getvalue()))
    sheet = st.selectbox("选择工作表", workbook.sheet_names)
    raw = read_workbook(upload.getvalue(), sheet)
    result, feature_frame = predict_table(model, metadata, raw)
except (InputValidationError, ValueError, KeyError, ImportError) as exc:
    st.error(f"输入检查未通过：{exc}")
    st.stop()

st.success(f"已完成 {len(result):,} 条样本预测；模型：{LABELS[target]} / {combination}。")
score = score_uploaded(result)
if score is None:
    st.info("上传表未提供有效的实测浓度；已输出预测结果，无法计算本次数据的性能得分。")
else:
    cols = st.columns(4)
    cols[0].metric("有实测值的样本", f"{score['n']:,}")
    cols[1].metric("MAE", f"{score['MAE']:.3f}")
    cols[2].metric("RMSE", f"{score['RMSE']:.3f}")
    cols[3].metric("R²", "不可计算" if score["R2"] is None else f"{score['R2']:.3f}")
    if score["R2"] is None:
        st.caption("R² 至少需要两条实测值不同的样本；单样本仍可查看预测误差。")
    if score["n"] < len(result):
        st.caption(f"性能指标仅基于 {score['n']} 条有实测值的样本，其他行仍参与预测。")

st.subheader("逐样本预测")
if len(result) > 1:
    st.plotly_chart(timeseries(result, target), width="stretch")
else:
    st.metric(f"{LABELS[target]} 预测浓度", f"{result['预测浓度'].iloc[0]:.3f}")
st.dataframe(result, width="stretch", hide_index=True)
st.download_button(
    "下载逐样本结果（Excel）", result_excel(result),
    file_name=f"diagnosis_{target.replace('.', '_')}_{combination}.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
)

if len(result) > 1:
    st.subheader("SHAP 蜂窝图")
    with st.spinner("正在计算所选模型的 SHAP 贡献…"):
        try:
            figure, n_shap = shap_figure(model, feature_frame, target)
        except (ValueError, RuntimeError) as exc:
            st.error(f"SHAP 计算失败：{exc}")
        else:
            st.pyplot(figure, width="content")
            plt.close(figure)
            if n_shap < len(result):
                st.caption(f"上传了 {len(result):,} 条样本；蜂窝图固定抽取 {n_shap:,} 条绘制，以控制计算量。")
            st.caption("SHAP 解释所选封装模型对本次上传样本的预测贡献；不是化学因果效应。")

st.divider()
st.caption("输入必须与训练数据使用相同的特征含义、单位和时间定义。模型输出属于同期诊断，不代表未来时刻预报。")
