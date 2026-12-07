"""Copy the four verified models into a deployable app bundle."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from core import APP_ROOT, sha256


SOURCE = APP_ROOT.parent / "results" / "20261201_172113" / "selected_models"
DESTINATION = APP_ROOT / "models"


def main() -> None:
    source_manifest = json.loads((SOURCE / "manifest.json").read_text(encoding="utf-8"))
    if len(source_manifest) != 4:
        raise ValueError("封装清单应包含四个模型")
    manifest = []
    for entry in source_manifest:
        source_model = SOURCE / entry["model"]
        original = json.loads((SOURCE / entry["metadata"]).read_text(encoding="utf-8"))
        if sha256(source_model) != original["model_sha256"]:
            raise ValueError(f"来源模型哈希校验失败：{source_model}")
        model_dir = DESTINATION / entry["combination"] / entry["target"].replace(".", "_")
        model_dir.mkdir(parents=True, exist_ok=True)
        destination_model = model_dir / "model.json"
        shutil.copyfile(source_model, destination_model)
        metadata = {
            "combination": original["combination"],
            "target": original["target"],
            "k_features": original["k_features"],
            "feature_order": original["feature_order"],
            "selection_metric": original["selection_metric"],
            "validation_R2": original["validation_R2"],
            "model_sha256": sha256(destination_model),
            "training_batch": "20261201_172113",
        }
        (model_dir / "metadata.json").write_text(
            json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
        manifest.append({
            "combination": metadata["combination"],
            "target": metadata["target"],
            "k_features": metadata["k_features"],
            "model_sha256": metadata["model_sha256"],
        })
    (DESTINATION / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"已打包 {len(manifest)} 个模型：{DESTINATION}")


if __name__ == "__main__":
    main()
