from __future__ import annotations

import logging
from typing import Any, Optional

import httpx
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.provenance import pick_i18n, pick_json_i18n
from app.db.models import (
    Crop,
    CropProfile,
    Disease,
    District,
    GovernmentScheme,
    Mandi,
    MarketPrice,
)
from app.integrations.weather_client import get_district_weather
from app.services.economics_calc import calculate_financial_metrics

logger = logging.getLogger(__name__)
settings = get_settings()

# Crop alias recognition across English, Gujarati, and Hindi
CROP_ALIASES: dict[str, list[str]] = {
    "groundnut": ["groundnut", "peanut", "magfali", "મગફળી", "मूंगफली"],
    "cotton": ["cotton", "kapas", "કપાસ", "कपास"],
    "wheat": ["wheat", "ghau", "ઘઉં", "गेहूं"],
    "cumin": ["cumin", "jeera", "jiru", "જીરું", "जीरा"],
    "castor": ["castor", "eranda", "એરંડા", "अरंडी"],
    "bajra": ["bajra", "millet", "bajri", "બાજરી", "बाजरा"],
    "paddy": ["paddy", "rice", "dangar", "ડાંગર", "धान"],
    "maize": ["maize", "corn", "makai", "મકાઈ", "मक्का"],
}

INTENT_KEYWORDS: dict[str, list[str]] = {
    "disease": ["disease", "spot", "rust", "wilt", "leaf", "blight", "pest", "fungus", "virus", "pesticide", "spray", "રોગ", "ટપકા", "સુકારો", "ઈયળ", "દવા", "पत्ती", "रोग", "कीट", "दवा", "धब्बे"],
    "market": ["price", "rate", "mandi", "apmc", "sell", "market", "msp", "ભાવ", "યાર્ડ", "વેચાણ", "બજાર", "મંડી", "मंडी", "भाव", "बिक्री", "बाजार"],
    "economics": ["profit", "expense", "cost", "loss", "revenue", "budget", "roi", "earning", "નફો", "ખર્ચ", "આવક", "કમાણી", "ખોટ", "लाभ", "खर्च", "लागत", "आय", "नुकसान"],
    "schemes": ["scheme", "subsidy", "ikhedut", "pm-kisan", "pmkisan", "pmfby", "insurance", "kcc", "loan", "govt", "યોજના", "સબસિડી", "વીમો", "સરકારી", "योजना", "सब्सिडी", "बीमा", "ऋण"],
    "weather": ["weather", "rain", "forecast", "alert", "temperature", "wind", "હવામાન", "વરસાદ", "તાપમાન", "એલર્ટ", "मौसम", "बारिश", "तापमान"],
    "irrigation": ["water", "irrigat", "drip", "borewell", "પાણી", "પિયત", "ટપક", "सिंचाई", "पानी", "ड्रिप"],
    "fertilizer": ["fertilizer", "urea", "dap", "npk", "gypsum", "nutrient", "soil health", "ખાતર", "પોષક", "યુરિયા", "खाद", "उर्वरक", "यूरिया"],
    "seed": ["seed", "variety", "germination", "sow", "બિયારણ", "જાત", "बीज", "किस्म"],
    "soil": ["soil", "ph", "black", "sandy", "saline", "testing", "જમીન", "માટી", "मिट्टी", "परीक्षण"],
    "sowing": ["when", "season", "sowing", "kharif", "rabi", "zaid", "duration", "days", "વાવેતર", "ઋતુ", "સમય", "ક્યારે", "बुवाई", "मौसम", "कब"],
    "crop_selection": ["recommend", "best crop", "which crop", "grow", "suggest", "કયો પાક", "ભલામણ", "શું વાવવું", "कौन सी फसल", "सुझाव"],
}


def detect_crop(text: str, fallback_slug: Optional[str] = None) -> Optional[str]:
    low = text.lower()
    for slug, aliases in CROP_ALIASES.items():
        if any(a in low for a in aliases):
            return slug
    return fallback_slug


def detect_intents(text: str) -> list[str]:
    low = text.lower()
    hits = [intent for intent, kws in INTENT_KEYWORDS.items() if any(k in low for k in kws)]
    return hits or ["general"]


def _optional_gemini_rewrite(prompt_facts: str, user_question: str, lang: str) -> Optional[str]:
    """Optional free-tier Gemini call ONLY when GEMINI_API_KEY is configured."""
    key = settings.gemini_api_key.strip()
    if not key:
        return None
    lang_name = {"gu": "simple Gujarati", "hi": "simple Hindi", "en": "simple English"}[lang]
    system_prompt = (
        f"You are KhedutMitra AI, a careful agricultural assistant for Gujarat farmers. "
        f"Reply strictly in {lang_name} using ONLY the verified facts provided below. "
        "Rules: give step-by-step advice, NEVER invent prices, NEVER prescribe chemical/pesticide dosages, "
        "NEVER guarantee yield or profit, and mention when data is a Demo Snapshot or uncertain."
    )
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={key}"
    body = {
        "contents": [
            {
                "parts": [
                    {
                        "text": f"{system_prompt}\n\nVerified Context:\n{prompt_facts}\n\nFarmer Question: {user_question}"
                    }
                ]
            }
        ],
        "generationConfig": {"temperature": 0.25, "maxOutputTokens": 450},
    }
    try:
        with httpx.Client(timeout=12.0) as client:
            resp = client.post(url, json=body)
            resp.raise_for_status()
            data = resp.json()
            return data["candidates"][0]["content"]["parts"][0]["text"].strip()
    except Exception as exc:
        logger.warning("Optional Gemini API unavailable, using grounded fallback: %s", exc)
        return None


def answer_farmer_question(
    db: Session,
    *,
    message: str,
    lang: str,
    district_id: Optional[int],
    last_crop_slug: Optional[str] = None,
) -> dict[str, Any]:
    crop_slug = detect_crop(message, fallback_slug=last_crop_slug)
    intents = detect_intents(message)

    district = (
        db.query(District).filter(District.id == district_id).first()
        if district_id
        else db.query(District).filter(District.slug == "rajkot").first()
    )
    crop = db.query(Crop).filter(Crop.slug == crop_slug).first() if crop_slug else None
    profile: Optional[CropProfile] = crop.profile if crop else None

    steps: list[str] = []
    sources: list[str] = []
    links: list[dict[str, str]] = []
    follow_ups: list[str] = []
    uncertainty_note: Optional[str] = None
    data_context_lines: list[str] = []

    c_name = pick_i18n(crop.name_en, crop.name_hi, crop.name_gu, lang) if crop else None
    d_name = pick_i18n(district.name_en, district.name_hi, district.name_gu, lang) if district else "Rajkot"

    # Ground answers strictly in real DB modules
    if "market" in intents and crop:
        mp = (
            db.query(MarketPrice, Mandi)
            .join(Mandi, Mandi.id == MarketPrice.mandi_id)
            .filter(MarketPrice.crop_id == crop.id)
            .order_by(desc(MarketPrice.price_date))
            .first()
        )
        if mp:
            p_row, mandi = mp
            m_name = pick_i18n(mandi.name_en, mandi.name_hi, mandi.name_gu, lang)
            man_price = round(p_row.modal_price_inr / 5.0, 1)
            msg_line = {
                "en": f"Latest recorded {c_name} modal price at {m_name} ({p_row.price_date}): ₹{p_row.modal_price_inr:.0f}/quintal (₹{man_price}/20 kg man). Source: {p_row.data_source}.",
                "gu": f"{m_name} ({p_row.price_date}) ખાતે {c_name} નો છેલ્લો મોડલ ભાવ: ₹{p_row.modal_price_inr:.0f}/ક્વિન્ટલ (₹{man_price}/મણ). સ્ત્રોત: {p_row.data_source}.",
                "hi": f"{m_name} ({p_row.price_date}) में {c_name} का नवीनतम मॉडल भाव: ₹{p_row.modal_price_inr:.0f}/क्विंटल (₹{man_price}/मन)। स्रोत: {p_row.data_source}।",
            }[lang]
            steps.append(msg_line)
            data_context_lines.append(msg_line)
            if crop.msp_inr_quintal:
                msp_line = {
                    "en": f"Official MSP benchmark ({crop.msp_year}): ₹{crop.msp_inr_quintal:.0f}/quintal.",
                    "gu": f"સરકારી ટેકાનો ભાવ (MSP {crop.msp_year}): ₹{crop.msp_inr_quintal:.0f}/ક્વિન્ટલ.",
                    "hi": f"सरकारी MSP ({crop.msp_year}): ₹{crop.msp_inr_quintal:.0f}/क्विंटल।",
                }[lang]
                steps.append(msp_line)
            if p_row.data_source == "DEMO_SNAPSHOT":
                uncertainty_note = {
                    "en": "Market prices shown are from DEMO_SNAPSHOT (not live Agmarknet data yet). Confirm rates at your APMC before selling.",
                    "gu": "અહીં બતાવેલ ભાવ DEMO_SNAPSHOT ડેટા છે (લાઇવ Agmarknet નથી). વેચાણ પહેલા APMC ખાતે ભાવ ચકાસો.",
                    "hi": "दिखाए गए भाव DEMO_SNAPSHOT हैं (लाइव Agmarknet नहीं)। बिक्री से पहले मंडी में भाव पुष्टि करें।",
                }[lang]
            sources.append(f"KhedutMitra market_prices ({p_row.data_source})")
            links.append({"label": "Market Prices & Forecasts", "to": "/market-prices"})
            links.append({"label": "Smart Selling Comparison", "to": "/smart-selling"})

    if "economics" in intents and crop and profile:
        latest_p = (
            db.query(MarketPrice)
            .filter(MarketPrice.crop_id == crop.id)
            .order_by(desc(MarketPrice.price_date))
            .first()
        )
        ref_price = latest_p.modal_price_inr if latest_p else (crop.msp_inr_quintal or 3000.0)
        avg_cost = 0.5 * (profile.est_cost_per_ha_low + profile.est_cost_per_ha_high)
        avg_yield = 0.5 * (profile.est_yield_qtl_per_ha_low + profile.est_yield_qtl_per_ha_high)
        econ = calculate_financial_metrics(
            area_hectares=1.0,
            expenses=[("estimated_cultivation", avg_cost)],
            estimated_yield_qtl_per_ha=avg_yield,
            expected_price_inr_per_qtl=ref_price,
        )
        econ_line = {
            "en": (
                f"Estimated 1-hectare {c_name} economics (NOT guaranteed): Cost ≈ ₹{econ['total_expense_inr']:.0f} "
                f"(₹{econ['cost_per_acre_inr']:.0f}/acre), Est. Yield ≈ {avg_yield:.1f} qtl/ha, "
                f"Est. Revenue ≈ ₹{econ['estimated_revenue_inr']:.0f}, Est. Net ≈ ₹{econ['net_profit_inr']:.0f} "
                f"(Break-even ₹{econ['breakeven_price_qtl_inr']:.0f}/qtl, ROI {econ['roi_pct']:.0f}%)."
            ),
            "gu": (
                f"૧ હેક્ટર {c_name} નો અંદાજ (ખાતરી નથી): ખર્ચ ≈ ₹{econ['total_expense_inr']:.0f} "
                f"(₹{econ['cost_per_acre_inr']:.0f}/એકર), ઉત્પાદન ≈ {avg_yield:.1f} ક્વિન્ટલ/હેક્ટર, "
                f"અંદાજિત આવક ≈ ₹{econ['estimated_revenue_inr']:.0f}, અંદાજિત નફો ≈ ₹{econ['net_profit_inr']:.0f} "
                f"(બ્રેક-ઈવન ₹{econ['breakeven_price_qtl_inr']:.0f}/ક્વિન્ટલ)."
            ),
            "hi": (
                f"1 हेक्टेयर {c_name} का अनुमान (गारंटी नहीं): लागत ≈ ₹{econ['total_expense_inr']:.0f} "
                f"(₹{econ['cost_per_acre_inr']:.0f}/एकड़), उपज ≈ {avg_yield:.1f} क्विंटल/हेक्टेयर, "
                f"अनुमानित आय ≈ ₹{econ['estimated_revenue_inr']:.0f}, अनुमानित लाभ ≈ ₹{econ['net_profit_inr']:.0f} "
                f"(ब्रेक-ईवन ₹{econ['breakeven_price_qtl_inr']:.0f}/क्विंटल)।"
            ),
        }[lang]
        steps.append(econ_line)
        data_context_lines.append(econ_line)
        uncertainty_note = uncertainty_note or {
            "en": "Profit and yield depend heavily on rainfall, pests, input costs, and actual APMC price — never guaranteed.",
            "gu": "નફો અને ઉત્પાદન વરસાદ, રોગ-જીવાત, ખર્ચ અને બજાર ભાવ પર આધાર રાખે છે — તેની ખાતરી આપવામાં આવતી નથી.",
            "hi": "लाभ और उपज बारिश, कीट, लागत और वास्तविक मंडी भाव पर निर्भर करती है — इसकी गारंटी नहीं है।",
        }[lang]
        sources.append("KhedutMitra Economics Engine (economics_calc.py)")
        links.append({"label": "Farm Economics Manager", "to": "/economics"})

    if any(k in intents for k in ("sowing", "soil", "irrigation", "seed", "fertilizer", "crop_selection")) and crop and profile:
        sw = pick_i18n(profile.sowing_window_en, profile.sowing_window_hi, profile.sowing_window_gu, lang)
        adv = pick_json_i18n(profile.advisory_i18n, lang, "")
        soils_txt = ", ".join(s.replace("_", " ") for s in profile.suitable_soils)
        info_line = {
            "en": f"{c_name} ({'/'.join(crop.primary_seasons)}): Sowing window is {sw}. Duration: {crop.duration_days_min}–{crop.duration_days_max} days. Suitable soils: {soils_txt}. Water need: {profile.water_tier} ({profile.water_need_mm_min}–{profile.water_need_mm_max} mm).",
            "gu": f"{c_name} ({'/'.join(crop.primary_seasons)}): વાવેતર સમય {sw}. સમયગાળો: {crop.duration_days_min}–{crop.duration_days_max} દિવસ. યોગ્ય જમીન: {soils_txt}. પાણી: {profile.water_tier} ({profile.water_need_mm_min}–{profile.water_need_mm_max} મિમી).",
            "hi": f"{c_name} ({'/'.join(crop.primary_seasons)}): बुवाई समय {sw}। अवधि: {crop.duration_days_min}–{crop.duration_days_max} दिन। उपयुक्त मिट्टी: {soils_txt}। पानी: {profile.water_tier} ({profile.water_need_mm_min}–{profile.water_need_mm_max} मिमी)।",
        }[lang]
        steps.append(info_line)
        if adv:
            steps.append(adv)
        data_context_lines.append(info_line + " " + adv)
        if "fertilizer" in intents or "soil" in intents:
            steps.append(
                {
                    "en": "Always base exact N-P-K fertilizer doses on a Soil Health Card test from your district soil lab or KVK.",
                    "gu": "ચોક્કસ ખાતર માત્રા માટે હંમેશા સોઈલ હેલ્થ કાર્ડ / જમીન ચકાસણી કરાવો.",
                    "hi": "सटीक खाद मात्रा के लिए हमेशा मृदा स्वास्थ्य कार्ड जांच कराएं।",
                }[lang]
            )
        sources.append("ICAR / Junagadh Agricultural University (JAU) crop profiles")
        links.append({"label": "Smart Crop Planner", "to": "/crop-planner"})

    if "disease" in intents:
        dq = db.query(Disease)
        if crop:
            dq = dq.filter(Disease.crop_id == crop.id)
        d_rows = dq.limit(2).all()
        for d in d_rows:
            dname = pick_i18n(d.name_en, d.name_hi, d.name_gu, lang)
            sym = "; ".join(pick_json_i18n(d.symptoms_i18n, lang, []))
            prev = "; ".join(pick_json_i18n(d.prevention_i18n, lang, []))
            steps.append(f"{dname} — {sym} | Prevention: {prev}")
        steps.append(
            {
                "en": "Safety rule: We do NOT prescribe chemical pesticide dosages. Follow official product labels, wear PPE, and confirm with KVK Targhadia (0281-2970091).",
                "gu": "સલામતી નિયમ: અમે રાસાયણિક દવાની માત્રા સૂચવતા નથી. અધિકૃત લેબલ વાંચો અને KVK તરઘડિયા (0281-2970091) ની સલાહ લો.",
                "hi": "सुरक्षा नियम: हम कीटनाशक की मात्रा नहीं बताते। आधिकारिक लेबल पढ़ें और KVK तरघडिया (0281-2970091) से सलाह लें।",
            }[lang]
        )
        sources.append("ICAR / JAU verified disease library")
        links.append({"label": "AI Crop Health Assistant", "to": "/crop-health"})

    if "schemes" in intents:
        s_rows = db.query(GovernmentScheme).order_by(GovernmentScheme.id.asc()).limit(4).all()
        for s in s_rows:
            sname = pick_i18n(s.name_en, s.name_hi, s.name_gu, lang)
            sben = pick_json_i18n(s.benefit_summary_i18n, lang, "")
            steps.append(f"{sname}: {sben} ({s.official_url})")
        uncertainty_note = uncertainty_note or {
            "en": "Final eligibility and subsidy amounts depend strictly on official government rules and active application windows.",
            "gu": "અંતિમ પાત્રતા અને સબસિડી સરકારી નિયમો અને ચાલુ અરજી સમય પર આધાર રાખે છે.",
            "hi": "अंतिम पात्रता और सब्सिडी आधिकारिक सरकारी नियमों पर निर्भर करती है।",
        }[lang]
        sources.append("Official .gov.in portals (Verified 2026-12-01)")
        links.append({"label": "Government Schemes Directory", "to": "/schemes"})

    if "weather" in intents and district:
        obs, src, _ = get_district_weather(db, district)
        if obs:
            o0 = obs[0]
            w_line = {
                "en": f"{d_name} today: Max {o0.temp_max_c}°C / Min {o0.temp_min_c}°C, Humidity {o0.humidity_pct}%, Rain {o0.rainfall_mm} mm ({o0.rain_probability_pct}% chance). Source: {src.value}.",
                "gu": f"{d_name} આજે: મહત્તમ {o0.temp_max_c}°C / લઘુત્તમ {o0.temp_min_c}°C, ભેજ {o0.humidity_pct}%, વરસાદ {o0.rainfall_mm} મિમી. સ્ત્રોત: {src.value}.",
                "hi": f"{d_name} आज: अधिकतम {o0.temp_max_c}°C / न्यूनतम {o0.temp_min_c}°C, नमी {o0.humidity_pct}%, बारिश {o0.rainfall_mm} मिमी। स्रोत: {src.value}।",
            }[lang]
            steps.append(w_line)
            sources.append(f"Open-Meteo API ({src.value})")
            links.append({"label": "Weather & Risk Alerts", "to": "/risk-alerts"})

    if not steps:
        steps = {
            "en": [
                "Ask me about any major Gujarat crop: Groundnut, Cotton, Wheat, Cumin, Castor, Bajra, Paddy, or Maize.",
                "I can connect you to live/cached Weather, APMC Market Prices, Crop Profit Estimates, Disease Guides, and Government Schemes.",
                "For best results, mention a crop name and topic (e.g., 'Groundnut sowing window', 'Cotton profit estimate', 'iKhedut subsidy').",
            ],
            "gu": [
                "તમે ગુજરાતના મુખ્ય પાક (મગફળી, કપાસ, ઘઉં, જીરું, એરંડા, બાજરી, ડાંગર, મકાઈ) વિશે પૂછી શકો છો.",
                "હું હવામાન, APMC બજાર ભાવ, ખર્ચ-નફો અંદાજ, રોગ માર્ગદર્શન અને સરકારી યોજનાઓની માહિતી આપી શકું છું.",
                "ઉદાહરણ: 'મગફળીનો વાવેતર સમય', 'કપાસમાં નફાનો અંદાજ', 'આઈ-ખેડૂત યોજના'.",
            ],
            "hi": [
                "आप गुजरात की प्रमुख फसलों (मूंगफली, कपास, गेहूं, जीरा, अरंडी, बाजरा, धान, मक्का) के बारे में पूछ सकते हैं।",
                "मैं मौसम, मंडी भाव, खर्च-लाभ अनुमान, रोग रोकथाम और सरकारी योजनाओं की जानकारी दे सकता हूं।",
                "उदाहरण: 'मूंगफली बुवाई समय', 'कपास में लाभ अनुमान', 'आई-खेडूत योजना'।",
            ],
        }[lang]
        links = [
            {"label": "Crop Planner", "to": "/crop-planner"},
            {"label": "Market Prices", "to": "/market-prices"},
            {"label": "Govt. Schemes", "to": "/schemes"},
        ]

    if crop:
        follow_ups = {
            "en": [
                f"What is the latest {c_name} market price?",
                f"Estimate {c_name} cost and profit",
                f"Common diseases in {c_name}?",
            ],
            "gu": [
                f"{c_name} નો છેલ્લો બજાર ભાવ શું છે?",
                f"{c_name} નો ખર્ચ અને નફાનો અંદાજ",
                f"{c_name} માં કયા રોગ આવે છે?",
            ],
            "hi": [
                f"{c_name} का ताजा मंडी भाव क्या है?",
                f"{c_name} में खर्च और लाभ अनुमान",
                f"{c_name} के सामान्य रोग कौन से हैं?",
            ],
        }[lang]
    else:
        follow_ups = {
            "en": ["Groundnut sowing & soil needs", "Cotton profit estimate", "Gujarat government schemes"],
            "gu": ["મગફળીનો વાવેતર સમય અને જમીન", "કપાસનો ખર્ચ-નફો અંદાજ", "સરકારી યોજનાઓ જણાવો"],
            "hi": ["मूंगफली बुवाई और मिट्टी", "कपास खर्च-लाभ अनुमान", "सरकारी योजनाएं बताएं"],
        }[lang]

    # Deduplicate links preserving order
    seen = set()
    uniq_links = []
    for lk in links:
        if lk["to"] not in seen:
            seen.add(lk["to"])
            uniq_links.append(lk)

    # Optional Gemini phrasing when GEMINI_API_KEY is configured
    facts_str = "\n".join(steps)
    llm_reply = _optional_gemini_rewrite(facts_str, message, lang)
    mode = "gemini_grounded" if llm_reply else "grounded_rule_based"
    reply_text = llm_reply or "\n\n".join(f"{i + 1}. {s}" for i, s in enumerate(steps))

    return {
        "reply": reply_text,
        "steps": steps,
        "mode": mode,
        "detected_crop_slug": crop_slug,
        "detected_intents": intents,
        "sources": sources,
        "module_links": uniq_links,
        "follow_up_suggestions": follow_ups,
        "uncertainty_note": uncertainty_note,
    }

