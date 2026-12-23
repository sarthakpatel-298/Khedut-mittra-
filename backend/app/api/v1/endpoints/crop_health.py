from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.provenance import DataSource, envelope, normalize_lang, pick_i18n, pick_json_i18n
from app.core.security import get_current_user, get_optional_user, validate_and_sanitize_image
from app.db.models import Crop, CropDiseaseRecord, Disease, User
from app.db.session import get_db
from app.ml_adapters.disease_adapter import MODEL_SUPPORTED_CROPS, disease_adapter

router = APIRouter(prefix="/crop-health", tags=["AI Crop Health Assistant"])
settings = get_settings()

SAFETY_GUIDANCE = {
    "en": [
        "AI output identifies a POSSIBLE visual match only — it is NOT a certain diagnosis.",
        "Never apply unverified chemicals or guess pesticide dosages.",
        "Always read and strictly follow the official manufacturer label and waiting period.",
        "Wear protective gloves, mask, goggles, and long sleeves during any spraying.",
        "Consult KVK Targhadia (Rajkot — 0281-2970091) or JAU before chemical treatment.",
    ],
    "gu": [
        "AI પરિણામ ફક્ત સંભવિત ઓળખ છે — આ ચોક્કસ નિદાન નથી.",
        "અપ્રમાણિત દવાઓ અથવા અંદાજિત માત્રાનો ક્યારેય ઉપયોગ કરશો નહીં.",
        "હંમેશા દવાની બોટલ પરનું અધિકૃત લેબલ અને સલામતી સૂચનાઓ વાંચીને અનુસરો.",
        "છંટકાવ વખતે મોજાં, માસ્ક, ચશ્માં અને લાંબી બાંયના કપડાં પહેરો.",
        "રાસાયણિક ઉપચાર પહેલા KVK તરઘડિયા (રાજકોટ — 0281-2970091) ની સલાહ લો.",
    ],
    "hi": [
        "AI परिणाम केवल संभावित दृश्य संकेत है — यह निश्चित निदान नहीं है।",
        "अप्रमाणित रसायन या अनुमानित कीटनाशक मात्रा का उपयोग कभी न करें।",
        "हमेशा उत्पाद का आधिकारिक लेबल और सुरक्षा निर्देश ध्यान से पढ़कर पालन करें।",
        "छिड़काव के समय दस्ताने, मास्क, चश्मा और पूरी आस्तीन के कपड़े पहनें।",
        "रासायनिक उपचार से पहले KVK तरघडिया (राजकोट — 0281-2970091) से सलाह लें।",
    ],
}


def _serialize_disease(d: Disease, crop: Crop, lc: str) -> dict:
    return {
        "id": d.id,
        "slug": d.slug,
        "crop_slug": crop.slug,
        "crop_name": pick_i18n(crop.name_en, crop.name_hi, crop.name_gu, lc),
        "name": pick_i18n(d.name_en, d.name_hi, d.name_gu, lc),
        "pathogen_type": d.pathogen_type,
        "severity": d.severity_default,
        "model_supported": d.crop_id is not None and crop.slug in MODEL_SUPPORTED_CROPS,
        "symptoms": pick_json_i18n(d.symptoms_i18n, lc, []),
        "prevention": pick_json_i18n(d.prevention_i18n, lc, []),
        "organic_remedies": pick_json_i18n(d.organic_remedies_i18n, lc, []),
        "chemical_guidance": pick_json_i18n(d.chemical_guidance_i18n, lc, []),
        "when_to_consult_kvk": pick_json_i18n(d.when_to_consult_kvk_i18n, lc, []),
        "reference_source": d.reference_source,
    }


@router.get("/diseases")
def list_diseases(
    crop_slug: Optional[str] = None,
    lang: str = Query("en"),
    db: Session = Depends(get_db),
):
    lc = normalize_lang(lang)
    q = db.query(Disease, Crop).join(Crop, Crop.id == Disease.crop_id)
    if crop_slug:
        q = q.filter(Crop.slug == crop_slug)
    rows = q.order_by(Crop.name_en.asc(), Disease.name_en.asc()).all()
    return envelope(
        {
            "model_loaded": disease_adapter.is_model_loaded,
            "model_version": disease_adapter.model_version,
            "model_supported_crops": sorted(MODEL_SUPPORTED_CROPS),
            "num_model_classes": len(disease_adapter.id2label),
            "safety_guidance": SAFETY_GUIDANCE[lc],
            "diseases": [_serialize_disease(d, c, lc) for d, c in rows],
        },
        data_source=DataSource.VERIFIED_STATIC,
        lang=lc,
    )


@router.post("/analyze")
async def analyze_crop_image(
    file: UploadFile = File(...),
    crop_slug: str = Form("maize"),
    experimental_all_classes: bool = Form(False),
    lang: str = Form("en"),
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    lc = normalize_lang(lang)
    crop = db.query(Crop).filter(Crop.slug == crop_slug).first()
    if not crop:
        raise HTTPException(status_code=404, detail="Crop not found.")

    raw = await file.read()
    storage_key, clean_img = validate_and_sanitize_image(raw, settings.upload_dir)

    result = disease_adapter.predict(
        clean_img,
        crop.slug,
        experimental_all_classes=experimental_all_classes,
    )
    related_diseases = db.query(Disease).filter(Disease.crop_id == crop.id).all()

    rec = CropDiseaseRecord(
        user_id=user.id if user else None,
        crop_id=crop.id,
        image_storage_key=storage_key,
        predicted_disease_id=None,
        top_k_predictions=result.get("top_k_predictions", []),
        confidence_score=float(result.get("confidence_score", 0.0)),
        status=result["status"],
        model_version=result["model_version"],
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)

    top_label = result["top_k_predictions"][0]["label"] if result.get("top_k_predictions") else None
    top_pct = result["top_k_predictions"][0]["confidence_pct"] if result.get("top_k_predictions") else 0.0

    messages = {
        "possible_match": {
            "en": (
                f"Possible visual match: '{top_label}' ({top_pct}% softmax score). "
                "Because PlantVillage models are trained on controlled lab photos, field accuracy can vary significantly. "
                "Treat this as a screening clue only and verify with an agricultural expert before chemical action."
            ),
            "gu": (
                f"સંભવિત ઓળખ: '{top_label}' ({top_pct}% મોડેલ સ્કોર). "
                "આ મોડેલ લેબ ફોટા પર તૈયાર હોવાથી ખેતરના વાસ્તવિક ફોટામાં ચોકસાઈ અલગ હોઈ શકે છે. "
                "રાસાયણિક દવા પહેલા નિષ્ણાત / KVK પાસે ચકાસણી કરાવો."
            ),
            "hi": (
                f"संभावित पहचान: '{top_label}' ({top_pct}% मॉडल स्कोर)। "
                "यह मॉडल लैब फोटो पर प्रशिक्षित है, इसलिए वास्तविक खेत की फोटो में सटीकता भिन्न हो सकती है। "
                "दवा से पहले कृषि विशेषज्ञ / KVK से पुष्टि अवश्य कराएं।"
            ),
        },
        "preview_mode": {
            "en": (
                "Photo passed security & EXIF-stripping checks. Automated ONNX weights are not mounted locally, "
                "so no fabricated score is shown. Review verified disease guides below or contact KVK Targhadia."
            ),
            "gu": "ફોટો સુરક્ષિત રીતે ચકાસાઈ ગયો છે. ઓટોમેટિક ONNX મોડેલ ઉપલબ્ધ ન હોવાથી નકલી સ્કોર બતાવાતો નથી. નીચેની પ્રમાણિત માર્ગદર્શિકા જુઓ.",
            "hi": "फोटो सुरक्षित रूप से जांची जा चुकी है। ONNX मॉडल उपलब्ध न होने से कोई नकली स्कोर नहीं दिखाया जाता। नीचे सत्यापित मार्गदर्शिका देखें।",
        },
        "unsupported_crop": {
            "en": (
                f"{crop.name_en} is NOT in the standard 38-class PlantVillage MobileNetV2 taxonomy. "
                "To avoid misleading false labels, we do not force it into unrelated crops. "
                "Review the verified Gujarat symptom guide below, consult KVK, or enable Experimental 38-Class Mode for testing PlantVillage leaves (e.g., tomato, potato, maize)."
            ),
            "gu": (
                f"{crop.name_gu} PlantVillage 38-class મોડેલમાં સામેલ નથી. ખોટી ઓળખ ટાળવા અમે તેને અન્ય પાકમાં બળજબરીથી વર્ગીકૃત કરતા નથી. "
                "નીચેના પ્રમાણિત લક્ષણો જુઓ અથવા KVK તરઘડિયાનો સંપર્ક કરો."
            ),
            "hi": (
                f"{crop.name_hi} मानक 38-क्लास PlantVillage मॉडल में शामिल नहीं है। गलत पहचान रोकने हेतु इसे अन्य फसलों में वर्गीकृत नहीं किया जाता। "
                "नीचे सत्यापित लक्षण देखें या KVK से परामर्श लें।"
            ),
        },
        "uncertain": {
            "en": (
                f"Model confidence ({top_pct}%) is below our safety threshold ({int(disease_adapter.confidence_threshold * 100)}%). "
                "Please retake a sharp daylight close-up of a single leaf against a simple background, or consult KVK."
            ),
            "gu": (
                f"મોડેલની ખાતરી ({top_pct}%) સુરક્ષા મર્યાદા કરતા ઓછી છે. દિવસના અજવાળામાં એક પાનનો સ્પષ્ટ ફોટો લો અથવા KVK નો સંપર્ક કરો."
            ),
            "hi": (
                f"मॉडल विश्वास ({top_pct}%) सुरक्षा सीमा से कम है। दिन के उजाले में स्पष्ट क्लोज़-अप फोटो लें या KVK से संपर्क करें।"
            ),
        },
    }

    return envelope(
        {
            "scan_id": rec.id,
            "crop_slug": crop.slug,
            "crop_name": pick_i18n(crop.name_en, crop.name_hi, crop.name_gu, lc),
            "status": result["status"],
            "model_loaded": result["model_loaded"],
            "model_version": result["model_version"],
            "confidence_score": result["confidence_score"],
            "top_k_predictions": result.get("top_k_predictions", []),
            "image_quality": result["image_quality"],
            "advisory_message": messages.get(result["status"], messages["preview_mode"])[lc],
            "safety_guidance": SAFETY_GUIDANCE[lc],
            "reference_diseases": [_serialize_disease(d, crop, lc) for d in related_diseases],
            "kvk_referral": "Krishi Vigyan Kendra (KVK), Targhadia, Rajkot — 0281-2970091",
            "saved_to_history": user is not None,
        },
        data_source=DataSource.MODEL_ESTIMATE if result["status"] in ("possible_match", "uncertain") else DataSource.VERIFIED_STATIC,
        is_simulated=False,
        model_version=result["model_version"],
        lang=lc,
    )


class FeedbackReq(BaseModel):
    feedback: str = Field(pattern="^(helpful|incorrect)$")


@router.get("/history")
def scan_history(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=50),
    user: User = Depends(get_current_user),
    lang: str = Query("en"),
    db: Session = Depends(get_db),
):
    lc = normalize_lang(lang)
    q = (
        db.query(CropDiseaseRecord, Crop)
        .join(Crop, Crop.id == CropDiseaseRecord.crop_id)
        .filter(CropDiseaseRecord.user_id == user.id)
    )
    total = q.count()
    scans = (
        q.order_by(CropDiseaseRecord.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    data = [
        {
            "id": s.id,
            "crop_slug": c.slug,
            "crop_name": pick_i18n(c.name_en, c.name_hi, c.name_gu, lc),
            "status": s.status,
            "top_k_predictions": s.top_k_predictions,
            "confidence_score": s.confidence_score,
            "model_version": s.model_version,
            "user_feedback": s.user_feedback,
            "created_at": s.created_at.isoformat(),
        }
        for s, c in scans
    ]
    total_pages = max(1, (total + page_size - 1) // page_size)
    return envelope(
        data,
        data_source=DataSource.USER_INPUT,
        lang=lc,
        pagination={"page": page, "page_size": page_size, "total": total, "total_pages": total_pages},
    )


@router.post("/scans/{scan_id}/feedback")
def submit_feedback(
    scan_id: str,
    payload: FeedbackReq,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    scan = db.query(CropDiseaseRecord).filter(CropDiseaseRecord.id == scan_id, CropDiseaseRecord.user_id == user.id).first()
    if not scan:
        raise HTTPException(status_code=404, detail="Scan record not found.")
    scan.user_feedback = payload.feedback
    db.commit()
    return envelope({"id": scan.id, "feedback": scan.user_feedback}, data_source=DataSource.USER_INPUT)
