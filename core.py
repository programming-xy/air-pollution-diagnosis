"""Model loading, input validation, and inference for the diagnosis app."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from xgboost import XGBRegressor


APP_ROOT = Path(__file__).resolve().parent
TIME_COLUMN = "时间"
TARGETS = ("O3", "PM2.5")
COMBINATIONS = ("AB", "ABC")


class InputValidationError(ValueError):
    """Uploaded table is incompatible with the selected model."""


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def bundle_dir(target: str, combination: str) -> Path:
    if target not in TARGETS or combination not in COMBINATIONS:
        raise ValueError("未知污染物或模型类型")
    return APP_ROOT / "models" / combination / target.replace(".", "_")


def load_model(target: str, combination: str) -> tuple[XGBRegressor, dict]:
    directory = bundle_dir(target, combination)
    metadata = json.loads((directory / "metadata.json").read_text(encoding="utf-8"))
    model_path = directory / "model.json"
    if metadata["target"] != target or metadata["combination"] != combination:
        raise ValueError("模型身份与元数据不一致")
    features = metadata["feature_order"]
    if len(features) != metadata["k_features"] or len(set(features)) != len(features):
        raise ValueError("模型特征清单无效")
    if sha256(model_path) != metadata["model_sha256"]:
        raise ValueError("模型文件校验失败")
    model = XGBRegressor()
    model.load_model(model_path)
    if model.get_booster().feature_names != features:
        raise ValueError("模型与元数据的特征顺序不一致")
    return model, metadata


def _row_examples(mask: pd.Series | np.ndarray, limit: int = 6) -> str:
    locations = np.flatnonzero(np.asarray(mask))[:limit] + 2
    return "、".join(map(str, locations))


def validate_table(table: pd.DataFrame, metadata: dict) -> tuple[pd.DataFrame, pd.DataFrame, pd.Series | None]:
    """Return cleaned metadata, ordered features, and optional observations.

    Source row numbers are retained so a user can locate a bad Excel row. Extra
    columns are accepted but never sent to the model.
    """
    if table.empty:
        raise InputValidationError("上传表为空，请至少提供一行样本。")
    if len(table) > 100_000:
        raise InputValidationError("表格超过 100,000 行，请分批上传。")
    frame = table.copy()
    frame.columns = [str(column).strip() for column in frame.columns]
    if frame.columns.duplicated().any():
        duplicate = frame.columns[frame.columns.duplicated()].tolist()
        raise InputValidationError(f"存在重复列名：{duplicate}")
    required = [TIME_COLUMN] + metadata["feature_order"]
    missing = [column for column in required if column not in frame.columns]
    if missing:
        raise InputValidationError("缺少必需列：" + "、".join(missing))

    raw_time = frame[TIME_COLUMN]
    if pd.api.types.is_numeric_dtype(raw_time):
        raise InputValidationError("时间列是纯数字；请在 Excel 中将其设为日期时间格式。")
    parsed_time = pd.to_datetime(raw_time, errors="coerce")
    bad_time = parsed_time.isna()
    if bad_time.any():
        raise InputValidationError(f"时间列有无法识别或空白的值，Excel 行号：{_row_examples(bad_time)}")

    features = pd.DataFrame(index=frame.index)
    for name in metadata["feature_order"]:
        numbers = pd.to_numeric(frame[name], errors="coerce")
        bad = numbers.isna() | ~np.isfinite(numbers.to_numpy(dtype=float))
        if bad.any():
            raise InputValidationError(
                f"特征列「{name}」存在空白、非数值或无穷大，Excel 行号：{_row_examples(bad)}")
        features[name] = numbers.astype(float)

    target = metadata["target"]
    observed = None
    if target in frame.columns:
        raw = frame[target]
        observed = pd.to_numeric(raw, errors="coerce")
        invalid_text = raw.notna() & observed.isna()
        if invalid_text.any():
            raise InputValidationError(
                f"实测列「{target}」有非数值内容，Excel 行号：{_row_examples(invalid_text)}")
        nonfinite = observed.notna() & ~np.isfinite(observed.to_numpy(dtype=float))
        if nonfinite.any():
            raise InputValidationError(
                f"实测列「{target}」含无穷大，Excel 行号：{_row_examples(nonfinite)}")
        observed = observed.astype(float)

    identity = pd.DataFrame({TIME_COLUMN: parsed_time, "原表行号": np.arange(len(frame)) + 2})
    return identity, features, observed


def predict_table(model: XGBRegressor, metadata: dict, table: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    identity, features, observed = validate_table(table, metadata)
    prediction = model.predict(features[metadata["feature_order"]])
    result = identity.copy()
    result["预测浓度"] = prediction
    if observed is not None:
        result["实测浓度"] = observed.to_numpy()
        result["预测减实测"] = result["预测浓度"] - result["实测浓度"]
    order = result.sort_values(TIME_COLUMN, kind="stable").index
    return result.loc[order].reset_index(drop=True), features.loc[order].reset_index(drop=True)


def score_uploaded(result: pd.DataFrame) -> dict | None:
    if "实测浓度" not in result.columns:
        return None
    scored = result.loc[result["实测浓度"].notna()]
    if scored.empty:
        return None
    observed = scored["实测浓度"].to_numpy(dtype=float)
    predicted = scored["预测浓度"].to_numpy(dtype=float)
    scores = {
        "n": int(len(scored)),
        "MAE": float(mean_absolute_error(observed, predicted)),
        "RMSE": float(np.sqrt(mean_squared_error(observed, predicted))),
        "MBE": float(np.mean(predicted - observed)),
        "R2": None,
    }
    if len(scored) >= 2 and np.ptp(observed) > 0:
        scores["R2"] = float(r2_score(observed, predicted))
    return scores
