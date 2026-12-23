# Crop Disease Detection Module

Owns pretrained vision checkpoint selection (e.g., MobileNetV3 / EfficientNet-B0 / ViT), Gujarat crop class mapping, field-augmentation fine-tuning, temperature scaling calibration, and ONNX export.

- Supported target crops when weights are mounted: `groundnut`, `cotton`, `wheat`, `paddy`, `maize`
- Safety rule: abstain (`status: "uncertain"`) below calibrated threshold and route to KVK referral; never fabricate confidence scores
- Expected runtime artifact: `ml/artifacts/disease_classifier/v1/model.onnx`
- Backend inference adapter: `backend/app/ml_adapters/disease_adapter.py`

