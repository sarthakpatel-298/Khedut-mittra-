# Model Card — AI Crop Health Assistant (`v1-mobilenetv2-plantvillage-onnx`)

**Project:** KhedutMitra AI (LJ Innovation Village 2027)  
**Architecture:** MobileNetV2 (`224×224`, inverted residuals, ONNX Runtime CPU)  
**Source Checkpoint:** `onnx-community/mobilenet_v2_1.0_224-plant-disease-identification-ONNX` (exported from `linkanjarad/mobilenet_v2_1.0_224-plant-disease-identification`)  
**Dataset Taxonomy:** PlantVillage (38 classes, 14 species)

---

## 1. Taxonomy Coverage vs. Gujarat Core Crops

| Gujarat Crop | In Standard PlantVillage 38-Class Model? | KhedutMitra Handling |
| :--- | :---: | :--- |
| **Maize (Corn / મકાઈ)** | **Yes** (Gray Leaf Spot, Common Rust, Northern Leaf Blight, Healthy) | Real ONNX inference + verified guidance |
| Groundnut (`મગફળી`) | No | Honest `unsupported_crop` routing → Symptom guide + KVK referral |
| Cotton (`કપાસ`) | No | Honest `unsupported_crop` routing → Symptom guide + KVK referral |
| Wheat (`ઘઉં`) | No | Honest `unsupported_crop` routing → Symptom guide + KVK referral |
| Cumin (`જીરું`) | No | Honest `unsupported_crop` routing → Symptom guide + KVK referral |
| Castor (`એરંડા`) | No | Honest `unsupported_crop` routing → Symptom guide + KVK referral |
| Bajra (`બાજરી`) | No | Honest `unsupported_crop` routing → Symptom guide + KVK referral |
| Paddy (`ડાંગર`) | No | Honest `unsupported_crop` routing → Symptom guide + KVK referral |

*(An optional **Experimental 38-Class PlantVillage Mode** allows testing real ONNX inference on any PlantVillage crop such as tomato, potato, pepper, grape, apple, etc., clearly warned.)*

---

## 2. Critical Limitations (Lab-to-Field Gap)

1. **Controlled Background Bias:** PlantVillage images mostly show single isolated leaves on plain backgrounds. Real Gujarat field photos contain soil, weeds, shadows, overlapping leaves, and dust.
2. **Lighting & Camera Variation:** Harsh noon sunlight, glare, or motion blur can change leaf color features and lower accuracy.
3. **Closed-Set Assumption:** A 38-class softmax classifier must assign probabilities across those 38 labels even for out-of-distribution inputs (nutrient deficiencies, insect damage, weeds, or non-leaf photos).
4. **Mitigation:** KhedutMitra AI runs real image-quality checks (brightness, sharpness, foliage ratio), checks a strict confidence threshold (`0.55`), abstains (`status: "uncertain"`) when confidence is low, and **always recommends expert verification**.

---

## 3. Pesticide Safety & Responsible Advisory Rules

- Never claim a diagnosis is 100% certain.
- Never invent chemical dosages or recommend unverified pesticides.
- Prioritize cultural/preventive practices (rotation, spacing, certified seed) and approved biological options first.
- Always advise consulting the nearest **KVK (e.g., KVK Targhadia, Rajkot — `0281-2970091`)** or Junagadh Agricultural University (JAU) and strictly following official product label instructions and PPE safety gear.

