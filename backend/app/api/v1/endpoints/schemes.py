from __future__ import annotations

import math
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.provenance import DataSource, envelope, normalize_lang, pick_i18n, pick_json_i18n
from app.db.models import GovernmentScheme
from app.db.session import get_db

router = APIRouter(prefix="/schemes", tags=["Government Schemes"])


APPLICATION_STEPS_BY_SLUG = {
    "ikhedut-gujarat": {
        "en": [
            "Open ikhedut.gujarat.gov.in and choose 'Yojana' (Schemes) → Agriculture.",
            "Select the subsidy component (e.g., tractor, drip irrigation, seed, godown) and verify window is open.",
            "Enter 7/12 & 8-A survey details, bank account, and mobile number, then submit online.",
            "Save the application printout and submit signed copy with documents to Taluka/Gram Sevak within deadline.",
        ],
        "gu": [
            "ikhedut.gujarat.gov.in ખોલો અને 'યોજનાઓ' → ખેતીવાડી પસંદ કરો.",
            "લાગુ પડતી સહાય (ટ્રેક્ટર, ટપક સિંચાઈ, બિયારણ વગેરે) પસંદ કરો.",
            "૭/૧૨, ૮-અ વિગતો, બેંક ખાતું અને મોબાઈલ નંબર ભરી અરજી સબમિટ કરો.",
            "અરજીની પ્રિન્ટ કાઢી જરૂરી દસ્તાવેજો સાથે ગ્રામસેવક/તાલુકા કચેરીમાં જમા કરાવો.",
        ],
        "hi": [
            "ikhedut.gujarat.gov.in खोलें और 'योजनाएं' → कृषि चुनें।",
            "आवश्यक सब्सिडी विकल्प (ट्रैक्टर, ड्रिप सिंचाई, बीज आदि) चुनें।",
            "7/12, 8-अ, बैंक खाता और मोबाइल विवरण भरकर ऑनलाइन आवेदन करें।",
            "प्रिंटआउट निकालकर दस्तावेजों सहित ग्राम सेवक / तालुका कार्यालय में जमा करें।",
        ],
    },
    "pm-kisan": {
        "en": [
            "Visit pmkisan.gov.in → Farmers Corner → 'New Farmer Registration'.",
            "Complete Aadhaar e-KYC online (OTP) or at your nearest CSC center.",
            "Enter verified land records (7/12 & 8-A) and Aadhaar-seeded bank details.",
            "Track approval status periodically under 'Know Your Status'.",
        ],
        "gu": [
            "pmkisan.gov.in → 'New Farmer Registration' પર જાઓ.",
            "ઓનલાઈન OTP અથવા CSC કેન્દ્ર પરથી આધાર e-KYC પૂર્ણ કરો.",
            "જમીન રેકોર્ડ અને આધાર લિંક બેંક ખાતાની વિગત ઉમેરો.",
            "'Know Your Status' દ્વારા મંજૂરીની સ્થિતિ ચકાસો.",
        ],
        "hi": [
            "pmkisan.gov.in पर 'New Farmer Registration' चुनें।",
            "OTP या CSC केंद्र से आधार e-KYC पूर्ण करें।",
            "भूमि अभिलेख और आधार-लिंक बैंक खाते का विवरण दर्ज करें।",
            "'Know Your Status' पर स्थिति की जांच करते रहें।",
        ],
    },
    "pmfby-insurance": {
        "en": [
            "Confirm whether your crop and district are notified for the current season on pmfby.gov.in.",
            "Apply before the official cut-off date via your crop-loan bank branch, CSC center, or portal.",
            "Pay only the prescribed farmer share of the premium and keep the policy receipt safely.",
            "Report localized calamity damage within 72 hours via Crop Insurance App or helpline 14447.",
        ],
        "gu": [
            "pmfby.gov.in પર ચાલુ ઋતુ માટે તમારો જિલ્લો અને પાક નોટિફાઇડ છે કે નહીં તે ચકાસો.",
            "છેલ્લી તારીખ પહેલા બેંક શાખા, CSC કે પોર્ટલ દ્વારા અરજી કરો.",
            "ફક્ત નક્કી કરેલ પ્રીમિયમ ભરીને રસીદ સાચવી રાખો.",
            "નુકસાન થાય તો ૭૨ કલાકમાં હેલ્પલાઈન ૧૪૪૪૭ પર જાણ કરો.",
        ],
        "hi": [
            "pmfby.gov.in पर जांचें कि आपकी फसल/जिला इस मौसम में अधिसूचित है।",
            "अंतिम तिथि से पहले बैंक, CSC या पोर्टल से आवेदन करें।",
            "केवल निर्धारित किसान प्रीमियम दें और रसीद सुरक्षित रखें।",
            "आपदा नुकसान की सूचना 72 घंटे में हेल्पलाइन 14447 पर दें।",
        ],
    },
    "kisan-credit-card": {
        "en": [
            "Visit your cooperative, regional rural, or nationalized bank branch with KYC and land papers.",
            "Request the simplified Kisan Credit Card (KCC) application form.",
            "Bank assesses credit limit based on cropping pattern, acreage, and scale of finance.",
            "Repay on time to qualify for applicable interest subvention rules.",
        ],
        "gu": [
            "KYC અને જમીનના કાગળો સાથે નજીકની સહકારી કે રાષ્ટ્રીયકૃત બેંક શાખાની મુલાકાત લો.",
            "સરળ KCC અરજી ફોર્મ મેળવી ભરો.",
            "બેંક પાક પદ્ધતિ અને જમીન મુજબ ધિરાણ મર્યાદા નક્કી કરશે.",
            "નિયમો મુજબ વ્યાજ સહાય મેળવવા સમયસર ભરપાઈ કરો.",
        ],
        "hi": [
            "KYC व भूमि दस्तावेजों के साथ नजदीकी सहकारी या राष्ट्रीयकृत बैंक जाएं।",
            "KCC आवेदन पत्र भरकर जमा करें।",
            "बैंक भूमि क्षेत्र व फसल पैटर्न के आधार पर सीमा तय करेगा।",
            "ब्याज सहायता लाभ हेतु समय पर भुगतान करें।",
        ],
    },
    "soil-health-card": {
        "en": [
            "Collect soil samples from 5–6 spots in a zigzag pattern (15 cm depth) and mix evenly.",
            "Dry in shade, place ~500 g in a labeled bag, and submit to your District Soil Testing Lab or KVK.",
            "Download your Soil Health Card on soilhealth.dac.gov.in once lab testing completes.",
            "Use the card's crop-wise N-P-K and micronutrient advice (also enter values in KhedutMitra Crop Planner!).",
        ],
        "gu": [
            "ખેતરમાં ૫-૬ જગ્યાએથી ૧૫ સેમી ઊંડાઈએથી માટી લઈ સારી રીતે ભેગી કરો.",
            "છાંયડામાં સૂકવી આશરે ૫૦૦ ગ્રામ નમૂનો જિલ્લા જમીન ચકાસણી લેબ કે KVK માં આપો.",
            "ચકાસણી પછી soilhealth.dac.gov.in પરથી સોઈલ હેલ્થ કાર્ડ ડાઉનલોડ કરો.",
            "તેના N-P-K આંકડા ખેડૂતમિત્ર પાક આયોજકમાં પણ વાપરી શકો છો.",
        ],
        "hi": [
            "खेत में 5–6 जगह से 15 सेमी गहराई की मिट्टी लेकर मिला लें।",
            "छांव में सुखाकर ~500 ग्राम नमूना मृदा परीक्षण लैब या KVK में जमा करें।",
            "जांच पूरी होने पर soilhealth.dac.gov.in से कार्ड डाउनलोड करें।",
            "कार्ड के N-P-K मानों का उपयोग खेडूतमित्र फसल योजना में करें।",
        ],
    },
}


def _serialize_scheme(s: GovernmentScheme, lc: str) -> dict:
    steps_map = APPLICATION_STEPS_BY_SLUG.get(s.slug, {})
    return {
        "id": s.id,
        "slug": s.slug,
        "scope": s.scope,
        "category": s.category,
        "name": pick_i18n(s.name_en, s.name_hi, s.name_gu, lc),
        "description": pick_json_i18n(s.description_i18n, lc, ""),
        "benefit_summary": pick_json_i18n(s.benefit_summary_i18n, lc, ""),
        "eligibility": pick_json_i18n(s.eligibility_i18n, lc, []),
        "documents": pick_json_i18n(s.documents_i18n, lc, []),
        "application_steps": steps_map.get(lc) or steps_map.get("en", []),
        "official_url": s.official_url,
        "is_verified": s.is_verified,
        "source_tag": s.source_tag,
        "last_verified_date": s.last_verified_date,
        "eligibility_disclaimer": (
            "Final eligibility, benefit amounts, and approval strictly depend on official government "
            "rules, current notifications, and verification. KhedutMitra AI does not guarantee approval."
        ),
    }


@router.get("")
def list_schemes(
    category: Optional[str] = Query(None, description="subsidy | income_support | insurance | credit"),
    scope: Optional[str] = Query(None, description="gujarat | central"),
    search: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    lang: str = Query("en"),
    db: Session = Depends(get_db),
):
    lc = normalize_lang(lang)
    q = db.query(GovernmentScheme)
    if category:
        q = q.filter(GovernmentScheme.category == category)
    if scope:
        q = q.filter(GovernmentScheme.scope == scope)

    rows = q.order_by(GovernmentScheme.id.asc()).all()
    term = (search or "").strip().lower()
    if term:
        rows = [
            s
            for s in rows
            if term
            in f"{s.name_en} {s.name_gu} {s.name_hi} {pick_json_i18n(s.description_i18n, lc, '')} {s.category}".lower()
        ]

    total = len(rows)
    total_pages = max(1, math.ceil(total / page_size))
    start = (page - 1) * page_size
    page_rows = rows[start : start + page_size]

    return envelope(
        [_serialize_scheme(s, lc) for s in page_rows],
        data_source=DataSource.VERIFIED_STATIC,
        lang=lc,
        pagination={"page": page, "page_size": page_size, "total": total, "total_pages": total_pages},
    )


@router.get("/{slug}")
def get_scheme(slug: str, lang: str = Query("en"), db: Session = Depends(get_db)):
    lc = normalize_lang(lang)
    s = db.query(GovernmentScheme).filter(GovernmentScheme.slug == slug).first()
    if not s:
        raise HTTPException(status_code=404, detail="Government scheme not found.")
    return envelope(_serialize_scheme(s, lc), data_source=DataSource.VERIFIED_STATIC, lang=lc)

