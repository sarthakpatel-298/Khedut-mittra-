"""
Download real pretrained MobileNetV2 PlantVillage ONNX model from Hugging Face.
Source: onnx-community/mobilenet_v2_1.0_224-plant-disease-identification
(exported from linkanjarad/mobilenet_v2_1.0_224-plant-disease-identification)
"""

from __future__ import annotations

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

from huggingface_hub import hf_hub_download, list_repo_files

ROOT = Path(__file__).resolve().parents[2]
ART_DIR = ROOT / "ml" / "artifacts" / "disease_classifier" / "v1"

REPO_ID = "onnx-community/mobilenet_v2_1.0_224-plant-disease-identification-ONNX"
CONFIG_REPO_ID = "linkanjarad/mobilenet_v2_1.0_224-plant-disease-identification"


def main() -> None:
    ART_DIR.mkdir(parents=True, exist_ok=True)
    files = list_repo_files(REPO_ID)
    print("Repo files:", files)

    onnx_candidates = [f for f in files if f.endswith(".onnx") and "quantized" not in f.lower() and "int8" not in f.lower() and "fp16" not in f.lower()]
    if not onnx_candidates:
        onnx_candidates = [f for f in files if f.endswith(".onnx")]
    if not onnx_candidates:
        raise RuntimeError(f"No ONNX file found in {REPO_ID}")

    onnx_file = onnx_candidates[0]
    local_onnx = hf_hub_download(repo_id=REPO_ID, filename=onnx_file)
    shutil.copy2(local_onnx, ART_DIR / "model.onnx")

    # Download config & preprocessor config (prefer source repo if onnx-community omits them)
    cfg_src = REPO_ID if "config.json" in files else CONFIG_REPO_ID
    local_cfg = hf_hub_download(repo_id=cfg_src, filename="config.json")
    cfg = json.loads(Path(local_cfg).read_text(encoding="utf-8"))
    (ART_DIR / "config.json").write_text(json.dumps(cfg, indent=2), encoding="utf-8")

    try:
        pre_src = REPO_ID if "preprocessor_config.json" in files else CONFIG_REPO_ID
        local_pre = hf_hub_download(repo_id=pre_src, filename="preprocessor_config.json")
        pre_cfg = json.loads(Path(local_pre).read_text(encoding="utf-8"))
        (ART_DIR / "preprocessor_config.json").write_text(json.dumps(pre_cfg, indent=2), encoding="utf-8")
    except Exception:
        pre_cfg = {"image_mean": [0.5, 0.5, 0.5], "image_std": [0.5, 0.5, 0.5], "size": {"height": 224, "width": 224}}
        (ART_DIR / "preprocessor_config.json").write_text(json.dumps(pre_cfg, indent=2), encoding="utf-8")

    id2label = cfg.get("id2label", {})
    metadata = {
        "model_name": "crop_disease_classifier",
        "model_version": "v1-mobilenetv2-plantvillage-onnx",
        "source_repo": REPO_ID,
        "base_checkpoint": CONFIG_REPO_ID,
        "downloaded_at": datetime.now(timezone.utc).isoformat(),
        "num_classes": len(id2label),
        "onnx_file": onnx_file,
        "confidence_threshold": 0.55,
        "supported_gujarat_core_crops": ["maize"],
        "unsupported_gujarat_core_crops": ["groundnut", "cotton", "wheat", "cumin", "castor", "bajra", "paddy"],
        "limitations": (
            "Trained on controlled PlantVillage lab photos (38 classes). Does NOT include "
            "groundnut, cotton, wheat, cumin, castor, bajra, or paddy. Accuracy can drop "
            "significantly on cluttered field photos, variable sunlight, nutrient deficiencies, "
            "or mixed infections. Never treat predictions as a certain diagnosis."
        ),
    }
    (ART_DIR / "metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print("SUCCESS:", json.dumps({"num_classes": len(id2label), "onnx_file": onnx_file, "size_mb": round((ART_DIR / "model.onnx").stat().st_size / 1e6, 2)}))


if __name__ == "__main__":
    main()

