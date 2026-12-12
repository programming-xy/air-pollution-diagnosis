"""Bilingual Streamlit interface for four frozen air-pollution models."""

from __future__ import annotations

import base64
from io import BytesIO
from threading import Lock

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import shap
import streamlit as st
import streamlit.components.v1 as components

from core import ENGLISH_COLUMNS, InputValidationError, load_model, predict_table, score_uploaded
from i18n import translate


st.set_page_config(page_title="Air Pollution Diagnosis / 污染物浓度诊断", page_icon="📈", layout="wide")

TARGET_LABELS = {"O3": "O₃", "PM2.5": "PM₂.₅"}
PLOT_LABELS = {
    "PM10": "PM₁₀",
    "VOC_炔烃": "Acetylene",
    "VOC_卤代烃_mean": "Halocarbons",
    "VOC_芳香烃_mean": "Aromatics",
    "VOC_烯烃_mean": "Alkenes",
    "VOC_烷烃_mean": "Alkanes",
    "VOC_OVOC_mean": "OVOCs",
    "VOC_ALL_mean": "All VOCs",
}
ENGLISH_RESULT_COLUMNS = {
    "时间": "Time",
    "原表行号": "Source row",
    "预测浓度": "Predicted concentration",
    "实测浓度": "Observed concentration",
    "预测减实测": "Prediction − observation",
}
PLOT_LOCK = Lock()


def tr(key: str, **values) -> str:
    return translate(language, key, **values)


@st.cache_resource(show_spinner=False)
def cached_model(target: str, combination: str):
    return load_model(target, combination)


@st.cache_data(show_spinner=False)
def read_workbook(content: bytes, sheet: str) -> pd.DataFrame:
    return pd.read_excel(BytesIO(content), sheet_name=sheet)


def result_excel(table: pd.DataFrame, language: str) -> bytes:
    memory = BytesIO()
    sheet_name = "Results" if language == "en" else "逐样本诊断结果"
    with pd.ExcelWriter(memory, engine="openpyxl") as writer:
        table.to_excel(writer, index=False, sheet_name=sheet_name)
    return memory.getvalue()


def template_excel(metadata: dict, language: str) -> bytes:
    columns = ["时间"] + metadata["feature_order"] + [metadata["target"]]
    if language == "en":
        columns = [ENGLISH_COLUMNS.get(name, name) for name in columns]
    return result_excel(pd.DataFrame(columns=columns), language)


def timeseries(result: pd.DataFrame, target: str, language: str) -> go.Figure:
    t = lambda key, **values: translate(language, key, **values)
    figure = go.Figure()
    figure.add_trace(go.Scatter(
        x=result["时间"], y=result["预测浓度"], mode="lines+markers",
        name=t("predicted"), line=dict(color="#1976a3", width=1.8), marker=dict(size=4),
        customdata=result["原表行号"],
        hovertemplate=(f"{t('time_axis')} %{{x}}<br>{t('predicted')} %{{y:.3f}}"
                       f"<br>{t('source_row')} %{{customdata}}<extra></extra>"),
    ))
    if "实测浓度" in result.columns and result["实测浓度"].notna().any():
        figure.add_trace(go.Scatter(
            x=result["时间"], y=result["实测浓度"], mode="lines+markers",
            name=t("observed"), line=dict(color="#d3683b", width=1.4),
            marker=dict(size=3), connectgaps=False,
        ))
    figure.update_layout(
        title=t("series_title", target=TARGET_LABELS[target]),
        xaxis_title=t("time_axis"), yaxis_title=t("concentration_axis"),
        hovermode="x unified", height=430,
        margin=dict(l=30, r=20, t=60, b=30),
        legend=dict(orientation="h", y=1.12, x=1, xanchor="right"),
    )
    return figure


def shap_plot_png(model, features: pd.DataFrame, target: str) -> tuple[bytes, int]:
    sample = features if len(features) <= 2000 else features.sample(n=2000, random_state=42).sort_index()
    explainer = shap.TreeExplainer(model)
    shap_values = np.asarray(explainer.shap_values(sample))
    if shap_values.shape != sample.shape:
        raise ValueError("Unexpected SHAP array shape")
    baseline = float(np.asarray(explainer.expected_value).reshape(-1)[0])
    if not np.allclose(baseline + shap_values.sum(axis=1), model.predict(sample), atol=1e-3):
        raise ValueError("SHAP values do not reconstruct model predictions")
    shown = sample.rename(columns=PLOT_LABELS)
    # Matplotlib's pyplot state is shared across Streamlit sessions.
    with PLOT_LOCK:
        shap.summary_plot(
            shap_values, shown, plot_type="dot", show=False,
            max_display=sample.shape[1], plot_size=(9, 5.4),
            rng=np.random.default_rng(42),
        )
        figure = plt.gcf()
        try:
            figure.axes[0].set_xlabel(
                "SHAP value for " + TARGET_LABELS[target] + " prediction"
            )
            figure.tight_layout()
            output = BytesIO()
            figure.savefig(output, format="png", dpi=160, bbox_inches="tight")
            png = output.getvalue()
        finally:
            plt.close(figure)
    if not png.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("SHAP plot was not encoded as a PNG image")
    return png, len(sample)


def show_png_inline(png: bytes) -> None:
    """Embed plot bytes in the page without a separate media-file request."""
    encoded = base64.b64encode(png).decode("ascii")
    components.html(
        '<html><body style="margin:0;overflow:hidden">'
        '<img alt="SHAP summary plot" '
        'style="display:block;width:100%;max-width:1360px;height:auto" '
        f'src="data:image/png;base64,{encoded}">'
        '</body></html>',
        height=900,
        scrolling=False,
    )


requested_language = "en" if st.query_params.get("lang", "zh") == "en" else "zh"
language = st.radio(
    "Language",
    ("zh", "en"),
    index=1 if requested_language == "en" else 0,
    format_func=lambda option: (
        "CHINESE" if requested_language == "en" else "中文"
    ) if option == "zh" else "English",
    horizontal=True,
    label_visibility="collapsed",
)
if language != requested_language:
    st.query_params["lang"] = language
    st.rerun()

st.title(tr("title"))
st.caption(tr("intro"))

left, right = st.columns([1, 1])
with left:
    target = st.selectbox(tr("target"), ["O3", "PM2.5"], format_func=lambda x: TARGET_LABELS[x])
with right:
    combination = st.selectbox(tr("model"), ["AB", "ABC"],
                               format_func=lambda x: f"{x} {tr('model_suffix')}")

try:
    model, metadata = cached_model(target, combination)
except (OSError, ValueError, KeyError) as exc:
    st.error(f"{tr('model_error')}: {exc}")
    st.stop()

with st.expander(tr("required_title"), expanded=True):
    st.write(tr("required_intro"))
    display_columns = [ENGLISH_COLUMNS.get(name, name) if language == "en" else name
                       for name in metadata["feature_order"]]
    st.code((", " if language == "en" else "、").join(display_columns), language=None)
    st.caption(tr("required_note"))
    st.caption(tr("validation_note", batch=metadata["training_batch"],
                  r2=metadata["validation_R2"]))
    st.download_button(
        tr("template"), template_excel(metadata, language),
        file_name=f"input_template_{target.replace('.', '_')}_{combination}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )

upload = st.file_uploader(tr("upload"), type=["xlsx", "xls"])
if upload is None:
    st.info(tr("upload_hint"))
    st.stop()

try:
    workbook = pd.ExcelFile(BytesIO(upload.getvalue()))
    sheet = st.selectbox(tr("sheet"), workbook.sheet_names)
    raw = read_workbook(upload.getvalue(), sheet)
    result, feature_frame = predict_table(model, metadata, raw, language=language)
except (InputValidationError, ValueError, KeyError, ImportError) as exc:
    st.error(f"{tr('input_error')}: {exc}")
    st.stop()

st.success(tr("done", n=len(result), target=TARGET_LABELS[target], model=combination))
score = score_uploaded(result)
if score is None:
    st.info(tr("no_score"))
else:
    cols = st.columns(4)
    cols[0].metric(tr("scored_n"), f"{score['n']:,}")
    cols[1].metric("MAE", f"{score['MAE']:.3f}")
    cols[2].metric("RMSE", f"{score['RMSE']:.3f}")
    cols[3].metric("R²", tr("r2_na") if score["R2"] is None else f"{score['R2']:.3f}")
    if score["R2"] is None:
        st.caption(tr("r2_note"))
    if score["n"] < len(result):
        st.caption(tr("partial_score", n=score["n"]))

st.subheader(tr("prediction_title"))
if len(result) > 1:
    st.plotly_chart(timeseries(result, target, language), width="stretch")
else:
    st.metric(tr("prediction_value", target=TARGET_LABELS[target]),
              f"{result['预测浓度'].iloc[0]:.3f}")
display_result = result.rename(columns=ENGLISH_RESULT_COLUMNS) if language == "en" else result
st.dataframe(display_result, width="stretch", hide_index=True)
st.download_button(
    tr("download"), result_excel(display_result, language),
    file_name=f"diagnosis_{target.replace('.', '_')}_{combination}.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
)

if len(result) > 1:
    st.subheader(tr("shap_title"))
    with st.spinner(tr("shap_spinner")):
        try:
            png, n_shap = shap_plot_png(model, feature_frame, target)
        except (ValueError, RuntimeError) as exc:
            st.error(f"{tr('shap_error')}: {exc}")
        else:
            show_png_inline(png)
            st.download_button(
                tr("shap_download"), png,
                file_name=f"shap_{target.replace('.', '_')}_{combination}.png",
                mime="image/png",
            )
            if n_shap < len(result):
                st.caption(tr("shap_sample_note", n=len(result), shown=n_shap))
            st.caption(tr("shap_note"))

st.divider()
st.caption(tr("footer"))
