from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

# Core Gujarat crops strictly covered by the standard 38-class PlantVillage MobileNetV2 taxonomy
MODEL_SUPPORTED_CROPS = {"maize"}
DEFAULT_CONFIDENCE_THRESHOLD = 0.55


def _softmax(logits: np.ndarray) -> np.ndarray:
    shifted = logits - np.max(logits)
    exps = np.exp(shifted)
    return exps / np.sum(exps)


class DiseaseClassifierAdapter:
    """
    Production CPU inference adapter for the pretrained MobileNetV2 PlantVillage ONNX model
    (`onnx-community/mobilenet_v2_1.0_224-plant-disease-identification-ONNX`).

    Safety & Honesty Rules:
    - Never fabricates confidence scores if ONNX weights are absent.
    - Refuses to force unsupported Gujarat crops (groundnut, cotton, wheat, cumin, castor,
      bajra, paddy) into unrelated PlantVillage classes unless user explicitly opts into
      experimental 38-class mode.
    - Abstains (`status: "uncertain"`) when calibrated top-1 probability < threshold.
    """

    def __init__(self) -> None:
        self.art_dir = Path(settings.ml_artifacts_dir) / "disease_classifier" / "v1"
        self.onnx_path = self.art_dir / "model.onnx"
        self.session = None
        self.input_name: str | None = None
        self.id2label: dict[int, str] = {}
        self.image_mean = np.array([0.5, 0.5, 0.5], dtype=np.float32)
        self.image_std = np.array([0.5, 0.5, 0.5], dtype=np.float32)
        self.target_size = (224, 224)
        self.confidence_threshold = DEFAULT_CONFIDENCE_THRESHOLD
        self.model_version = "vision-adapter-unloaded-v1"
        self.metadata: dict[str, Any] = {}
        self._load()

    def _load(self) -> None:
        if not self.onnx_path.exists():
            return
        try:
            import onnxruntime as ort  # type: ignore

            self.session = ort.InferenceSession(
                str(self.onnx_path),
                providers=["CPUExecutionProvider"],
            )
            self.input_name = self.session.get_inputs()[0].name

            cfg_path = self.art_dir / "config.json"
            if cfg_path.exists():
                cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
                raw_map = cfg.get("id2label", {})
                self.id2label = {int(k): str(v) for k, v in raw_map.items()}

            pre_path = self.art_dir / "preprocessor_config.json"
            if pre_path.exists():
                pre = json.loads(pre_path.read_text(encoding="utf-8"))
                if "image_mean" in pre:
                    self.image_mean = np.array(pre["image_mean"], dtype=np.float32)
                if "image_std" in pre:
                    self.image_std = np.array(pre["image_std"], dtype=np.float32)
                sz = pre.get("size") or {}
                crop_sz = pre.get("crop_size") or {}
                if "height" in crop_sz and "width" in crop_sz:
                    self.target_size = (int(crop_sz["width"]), int(crop_sz["height"]))
                elif "height" in sz and "width" in sz:
                    self.target_size = (int(sz["width"]), int(sz["height"]))
                # Always honor ONNX graph's static spatial input dimensions if present
                inp_shape = self.session.get_inputs()[0].shape
                if len(inp_shape) == 4 and isinstance(inp_shape[2], int) and isinstance(inp_shape[3], int):
                    self.target_size = (int(inp_shape[3]), int(inp_shape[2]))

            meta_path = self.art_dir / "metadata.json"
            if meta_path.exists():
                self.metadata = json.loads(meta_path.read_text(encoding="utf-8"))
                self.model_version = self.metadata.get("model_version", "v1-mobilenetv2-plantvillage-onnx")
                self.confidence_threshold = float(
                    self.metadata.get("confidence_threshold", DEFAULT_CONFIDENCE_THRESHOLD)
                )
            else:
                self.model_version = "v1-mobilenetv2-plantvillage-onnx"

            logger.info("Loaded ONNX disease classifier %s (%d classes)", self.model_version, len(self.id2label))
        except Exception as exc:
            logger.warning("Failed to load ONNX disease model: %s", exc)
            self.session = None

    @property
    def is_model_loaded(self) -> bool:
        return self.session is not None and self.input_name is not None

    def preprocess(self, img: Image.Image) -> np.ndarray:
        """Center-crop/resize to ONNX expected (W, H) RGB, scale [0,1], normalize, NCHW float32."""
        from PIL import ImageOps

        fitted = ImageOps.fit(img.convert("RGB"), self.target_size, method=Image.Resampling.BILINEAR)
        arr = np.asarray(fitted, dtype=np.float32) / 255.0
        arr = (arr - self.image_mean) / self.image_std
        arr = np.transpose(arr, (2, 0, 1))
        return np.expand_dims(arr, axis=0).astype(np.float32)

    def analyze_image_quality(self, img: Image.Image) -> dict[str, Any]:
        small = img.resize((160, 160))
        arr = np.asarray(small, dtype=np.float32)
        brightness = float(arr.mean())
        r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
        green_ratio = float(np.mean((g > r * 0.95) & (g > b * 1.05) & (g > 40)))
        gray = 0.299 * r + 0.587 * g + 0.114 * b
        sharpness = float(np.mean(np.abs(np.diff(gray, axis=1))))

        warnings: list[str] = []
        if brightness < 55:
            warnings.append("Photo appears too dark. Retake in natural daylight.")
        elif brightness > 220:
            warnings.append("Photo appears overexposed. Avoid harsh direct glare.")
        if green_ratio < 0.08:
            warnings.append("Very little leaf foliage detected. Frame a single affected leaf closely.")
        if sharpness < 6.0:
            warnings.append("Image looks blurry. Hold camera steady closer to the leaf.")

        return {
            "width": img.width,
            "height": img.height,
            "brightness_mean": round(brightness, 1),
            "foliage_ratio_pct": round(green_ratio * 100.0, 1),
            "sharpness_score": round(sharpness, 1),
            "quality_ok": len(warnings) == 0,
            "warnings": warnings,
        }

    def predict(
        self,
        img: Image.Image,
        crop_slug: str,
        *,
        experimental_all_classes: bool = False,
    ) -> dict[str, Any]:
        quality = self.analyze_image_quality(img)

        if not self.is_model_loaded:
            return {
                "status": "preview_mode",
                "model_version": self.model_version,
                "model_loaded": False,
                "confidence_score": 0.0,
                "top_k_predictions": [],
                "image_quality": quality,
            }

        if crop_slug not in MODEL_SUPPORTED_CROPS and not experimental_all_classes:
            return {
                "status": "unsupported_crop",
                "model_version": self.model_version,
                "model_loaded": True,
                "confidence_score": 0.0,
                "top_k_predictions": [],
                "image_quality": quality,
            }

        tensor = self.preprocess(img)
        assert self.session is not None and self.input_name is not None
        outputs = self.session.run(None, {self.input_name: tensor})
        logits = np.asarray(outputs[0][0], dtype=np.float32)
        probs = _softmax(logits)

        top_indices = np.argsort(probs)[::-1][:3]
        top_k = [
            {
                "class_index": int(idx),
                "label": self.id2label.get(int(idx), f"class_{idx}"),
                "confidence": round(float(probs[idx]), 4),
                "confidence_pct": round(float(probs[idx]) * 100.0, 1),
            }
            for idx in top_indices
        ]
        top_conf = float(top_k[0]["confidence"]) if top_k else 0.0

        # Abstain safely when confidence is below threshold
        if top_conf < self.confidence_threshold:
            status = "uncertain"
        else:
            status = "possible_match"

        return {
            "status": status,
            "model_version": self.model_version,
            "model_loaded": True,
            "confidence_score": top_conf,
            "top_k_predictions": top_k,
            "image_quality": quality,
            "experimental_mode": experimental_all_classes,
            "threshold_used": self.confidence_threshold,
        }


disease_adapter = DiseaseClassifierAdapter()
