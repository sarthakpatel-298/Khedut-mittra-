from __future__ import annotations

import math
import random
from datetime import date, timedelta

from sqlalchemy.orm import Session

from app.core.provenance import DataSource
from app.core.security import hash_password
from app.db.models import (
    Buyer,
    Crop,
    CropProfile,
    Disease,
    District,
    ExpenseEntry,
    Farm,
    FarmerProfile,
    FarmPlan,
    GovernmentScheme,
    Mandi,
    MandiPrice,
    Reminder,
    Resource,
    StorageFacility,
    User,
)

DISTRICTS = [
    {
        "slug": "rajkot",
        "region": "Saurashtra",
        "name_en": "Rajkot",
        "name_gu": "રાજકોટ",
        "name_hi": "राजकोट",
        "center_lat": 22.3039,
        "center_lng": 70.8022,
        "agro_climatic_zone": "North Saurashtra (Semi-Arid)",
        "avg_rainfall_mm": 640.0,
    },
    {
        "slug": "morbi",
        "region": "Saurashtra",
        "name_en": "Morbi",
        "name_gu": "મોરબી",
        "name_hi": "मोरबी",
        "center_lat": 22.8173,
        "center_lng": 70.8377,
        "agro_climatic_zone": "North Saurashtra (Arid/Semi-Arid)",
        "avg_rainfall_mm": 540.0,
    },
    {
        "slug": "jamnagar",
        "region": "Saurashtra",
        "name_en": "Jamnagar",
        "name_gu": "જામનગર",
        "name_hi": "जामनगर",
        "center_lat": 22.4707,
        "center_lng": 70.0577,
        "agro_climatic_zone": "North Saurashtra (Coastal Semi-Arid)",
        "avg_rainfall_mm": 580.0,
    },
    {
        "slug": "junagadh",
        "region": "Saurashtra",
        "name_en": "Junagadh",
        "name_gu": "જૂનાગઢ",
        "name_hi": "जूनागढ़",
        "center_lat": 21.5222,
        "center_lng": 70.4579,
        "agro_climatic_zone": "South Saurashtra",
        "avg_rainfall_mm": 890.0,
    },
    {
        "slug": "amreli",
        "region": "Saurashtra",
        "name_en": "Amreli",
        "name_gu": "અમરેલી",
        "name_hi": "अमरेली",
        "center_lat": 21.6032,
        "center_lng": 71.2221,
        "agro_climatic_zone": "South Saurashtra",
        "avg_rainfall_mm": 660.0,
    },
    {
        "slug": "bhavnagar",
        "region": "Saurashtra",
        "name_en": "Bhavnagar",
        "name_gu": "ભાવનગર",
        "name_hi": "भावनगर",
        "center_lat": 21.7645,
        "center_lng": 72.1519,
        "agro_climatic_zone": "East Saurashtra (Coastal)",
        "avg_rainfall_mm": 620.0,
    },
    {
        "slug": "surendranagar",
        "region": "Saurashtra",
        "name_en": "Surendranagar",
        "name_gu": "સુરેન્દ્રનગર",
        "name_hi": "सुरेंद्रनगर",
        "center_lat": 22.7271,
        "center_lng": 71.6370,
        "agro_climatic_zone": "North Saurashtra (Dry)",
        "avg_rainfall_mm": 510.0,
    },
]

CROPS = [
    {
        "slug": "groundnut",
        "name_en": "Groundnut",
        "name_gu": "મગફળી",
        "name_hi": "मूंगफली",
        "category": "oilseed",
        "duration_days_min": 100,
        "duration_days_max": 125,
        "primary_seasons": ["kharif", "zaid"],
        "msp_inr_quintal": 6783.0,
        "msp_year": "2024-25",
        "profile": {
            "suitable_soils": ["medium_black", "sandy_loam", "red"],
            "water_need_mm_min": 450,
            "water_need_mm_max": 650,
            "water_tier": "medium",
            "temp_min_c": 22,
            "temp_max_c": 34,
            "est_cost_per_ha_low": 34000,
            "est_cost_per_ha_high": 48000,
            "est_yield_qtl_per_ha_low": 16,
            "est_yield_qtl_per_ha_high": 25,
            "sowing_window_en": "Mid-June to mid-July (Kharif) / Feb (Summer)",
            "sowing_window_gu": "મધ્ય જૂન થી મધ્ય જુલાઈ (ખરીફ) / ફેબ્રુઆરી (ઉનાળુ)",
            "sowing_window_hi": "मध्य जून से मध्य जुलाई (खरीफ) / फरवरी (गर्मी)",
            "advisory_i18n": {
                "en": "Major Saurashtra crop. Prefer well-drained medium black or sandy loam soil. Apply gypsum at pegging stage and watch for Tikka leaf spot during humid spells.",
                "gu": "સૌરાષ્ટ્રનો મુખ્ય પાક. સારા નિતારવાળી મધ્યમ કાળી અથવા ગોરાડુ જમીન પસંદ કરો. સૂયા બેસવાના સમયે જીપ્સમ આપો અને ભેજવાળા હવામાનમાં ટીક્કા રોગનું ધ્યાન રાખો.",
                "hi": "सौराष्ट्र की प्रमुख फसल। अच्छे जल निकास वाली मध्यम काली या बलुई दोमट मिट्टी चुनें। कीलें बनने पर जिप्सम दें और नमी में टिक्का रोग की निगरानी करें।",
            },
        },
        "base_price_qtl": 6250.0,
        "season_peak_month": 10,
        "volatility": 0.055,
    },
    {
        "slug": "cotton",
        "name_en": "Cotton",
        "name_gu": "કપાસ",
        "name_hi": "कपास",
        "category": "cash",
        "duration_days_min": 150,
        "duration_days_max": 180,
        "primary_seasons": ["kharif"],
        "msp_inr_quintal": 7121.0,
        "msp_year": "2024-25",
        "profile": {
            "suitable_soils": ["deep_black", "medium_black", "clay_loam"],
            "water_need_mm_min": 550,
            "water_need_mm_max": 850,
            "water_tier": "medium",
            "temp_min_c": 21,
            "temp_max_c": 36,
            "est_cost_per_ha_low": 38000,
            "est_cost_per_ha_high": 56000,
            "est_yield_qtl_per_ha_low": 14,
            "est_yield_qtl_per_ha_high": 24,
            "sowing_window_en": "Late May to July (irrigated/monsoon onset)",
            "sowing_window_gu": "મે અંત થી જુલાઈ (પિયત/ચોમાસાની શરૂઆત)",
            "sowing_window_hi": "मई अंत से जुलाई (सिंचित/मानसून की शुरुआत)",
            "advisory_i18n": {
                "en": "Thrives in Saurashtra black soil. Use pheromone traps to monitor pink bollworm early and avoid excessive nitrogen.",
                "gu": "સૌરાષ્ટ્રની કાળી જમીનમાં ઉત્તમ પાક. ગુલાબી ઈયળની વહેલી ઓળખ માટે ફેરોમોન ટ્રેપ મૂકો અને વધુ પડતું નાઈટ્રોજન ટાળો.",
                "hi": "सौराष्ट्र की काली मिट्टी में उपयुक्त। गुलाबी सुंडी की शुरुआती निगरानी के लिए फेरोमोन ट्रैप लगाएं और अधिक नाइट्रोजन से बचें।",
            },
        },
        "base_price_qtl": 7350.0,
        "season_peak_month": 11,
        "volatility": 0.06,
    },
    {
        "slug": "wheat",
        "name_en": "Wheat",
        "name_gu": "ઘઉં",
        "name_hi": "गेहूं",
        "category": "cereal",
        "duration_days_min": 110,
        "duration_days_max": 130,
        "primary_seasons": ["rabi"],
        "msp_inr_quintal": 2425.0,
        "msp_year": "2025-26",
        "profile": {
            "suitable_soils": ["medium_black", "deep_black", "alluvial", "clay_loam"],
            "water_need_mm_min": 400,
            "water_need_mm_max": 550,
            "water_tier": "medium",
            "temp_min_c": 12,
            "temp_max_c": 26,
            "est_cost_per_ha_low": 26000,
            "est_cost_per_ha_high": 36000,
            "est_yield_qtl_per_ha_low": 30,
            "est_yield_qtl_per_ha_high": 45,
            "sowing_window_en": "Mid-November to early December",
            "sowing_window_gu": "મધ્ય નવેમ્બર થી ડિસેમ્બરની શરૂઆત",
            "sowing_window_hi": "मध्य नवंबर से दिसंबर की शुरुआत",
            "advisory_i18n": {
                "en": "Critical irrigation stages: crown root initiation (21 days), tillering, flowering, and milk stage. Timely sowing reduces terminal heat risk.",
                "gu": "મહત્વના પિયત તબક્કા: મૂળ ફૂટવાની અવસ્થા (૨૧ દિવસ), ફૂટ, ફૂલ અને દૂધિયા દાણા અવસ્થા. સમયસર વાવેતરથી ગરમીનું જોખમ ઘટે છે.",
                "hi": "महत्वपूर्ण सिंचाई चरण: 21 दिन पर कल्ले, फूल और दूधिया अवस्था। समय पर बुवाई से गर्मी का जोखिम कम होता है।",
            },
        },
        "base_price_qtl": 2680.0,
        "season_peak_month": 3,
        "volatility": 0.04,
    },
    {
        "slug": "cumin",
        "name_en": "Cumin",
        "name_gu": "જીરું",
        "name_hi": "जीरा",
        "category": "spice",
        "duration_days_min": 100,
        "duration_days_max": 115,
        "primary_seasons": ["rabi"],
        "msp_inr_quintal": None,
        "msp_year": None,
        "profile": {
            "suitable_soils": ["sandy_loam", "medium_black", "alluvial"],
            "water_need_mm_min": 220,
            "water_need_mm_max": 320,
            "water_tier": "low",
            "temp_min_c": 12,
            "temp_max_c": 26,
            "est_cost_per_ha_low": 24000,
            "est_cost_per_ha_high": 38000,
            "est_yield_qtl_per_ha_low": 6,
            "est_yield_qtl_per_ha_high": 11,
            "sowing_window_en": "First week of November to early December",
            "sowing_window_gu": "નવેમ્બરનું પ્રથમ અઠવાડિયું થી ડિસેમ્બરની શરૂઆત",
            "sowing_window_hi": "नवंबर का पहला सप्ताह से दिसंबर की शुरुआत",
            "advisory_i18n": {
                "en": "High-value low-water spice crop ideal for cool dry Saurashtra winters. Sensitive to fog, frost, and excess humidity (blight/wilt risk).",
                "gu": "ઓછા પાણીમાં વધુ વળતર આપતો મસાલા પાક. ધુમ્મસ, ઠંડી અને વધુ ભેજ સામે સંવેદનશીલ (કાળીયો/સુકારો જોખમ).",
                "hi": "कम पानी में अधिक लाभ देने वाली मसाला फसल। कोहरे, पाले और अधिक नमी के प्रति संवेदनशील (झुलसा/उकठा जोखिम)।",
            },
        },
        "base_price_qtl": 24500.0,
        "season_peak_month": 3,
        "volatility": 0.085,
    },
    {
        "slug": "castor",
        "name_en": "Castor",
        "name_gu": "એરંડા",
        "name_hi": "अरंडी",
        "category": "oilseed",
        "duration_days_min": 140,
        "duration_days_max": 180,
        "primary_seasons": ["kharif", "rabi"],
        "msp_inr_quintal": None,
        "msp_year": None,
        "profile": {
            "suitable_soils": ["sandy_loam", "medium_black", "alluvial", "red"],
            "water_need_mm_min": 300,
            "water_need_mm_max": 500,
            "water_tier": "low",
            "temp_min_c": 20,
            "temp_max_c": 36,
            "est_cost_per_ha_low": 22000,
            "est_cost_per_ha_high": 32000,
            "est_yield_qtl_per_ha_low": 18,
            "est_yield_qtl_per_ha_high": 30,
            "sowing_window_en": "July to August (semi-rabi till early Sept)",
            "sowing_window_gu": "જુલાઈ થી ઓગસ્ટ (સપ્ટેમ્બરની શરૂઆત સુધી)",
            "sowing_window_hi": "जुलाई से अगस्त (सितंबर की शुरुआत तक)",
            "advisory_i18n": {
                "en": "Drought-tolerant Gujarat specialty oilseed. Good option for lower rainfall tracts and saline-tolerant fields.",
                "gu": "દુષ્કાળ સહન કરતો ગુજરાતનો વિશિષ્ટ તેલીબિયાં પાક. ઓછા વરસાદવાળા વિસ્તારો માટે ઉત્તમ વિકલ્પ.",
                "hi": "सूखा सहनशील गुजरात की प्रमुख तिलहन फसल। कम वर्षा वाले क्षेत्रों के लिए अच्छा विकल्प।",
            },
        },
        "base_price_qtl": 6150.0,
        "season_peak_month": 2,
        "volatility": 0.045,
    },
    {
        "slug": "bajra",
        "name_en": "Pearl Millet (Bajra)",
        "name_gu": "બાજરી",
        "name_hi": "बाजरा",
        "category": "cereal",
        "duration_days_min": 75,
        "duration_days_max": 90,
        "primary_seasons": ["kharif", "zaid"],
        "msp_inr_quintal": 2625.0,
        "msp_year": "2024-25",
        "profile": {
            "suitable_soils": ["sandy_loam", "medium_black", "red", "saline"],
            "water_need_mm_min": 250,
            "water_need_mm_max": 400,
            "water_tier": "low",
            "temp_min_c": 24,
            "temp_max_c": 38,
            "est_cost_per_ha_low": 15000,
            "est_cost_per_ha_high": 22000,
            "est_yield_qtl_per_ha_low": 18,
            "est_yield_qtl_per_ha_high": 28,
            "sowing_window_en": "June–July (Kharif) / Feb–March (Summer)",
            "sowing_window_gu": "જૂન–જુલાઈ (ખરીફ) / ફેબ્રુઆરી–માર્ચ (ઉનાળુ)",
            "sowing_window_hi": "जून–जुलाई (खरीफ) / फरवरी–मार्च (गर्मी)",
            "advisory_i18n": {
                "en": "Short-duration, low-budget, drought-resilient crop providing both grain and quality cattle fodder.",
                "gu": "ટૂંકા ગાળાનો, ઓછા ખર્ચનો અને દુષ્કાળ સહન કરતો પાક; અનાજ અને પશુઓ માટે સારો ચારો આપે છે.",
                "hi": "कम अवधि और कम लागत वाली सूखा सहनशील फसल; अनाज के साथ पशु चारा भी मिलता है।",
            },
        },
        "base_price_qtl": 2540.0,
        "season_peak_month": 9,
        "volatility": 0.04,
    },
    {
        "slug": "paddy",
        "name_en": "Paddy",
        "name_gu": "ડાંગર",
        "name_hi": "धान",
        "category": "cereal",
        "duration_days_min": 115,
        "duration_days_max": 140,
        "primary_seasons": ["kharif"],
        "msp_inr_quintal": 2300.0,
        "msp_year": "2024-25",
        "profile": {
            "suitable_soils": ["clay_loam", "alluvial", "deep_black"],
            "water_need_mm_min": 1000,
            "water_need_mm_max": 1400,
            "water_tier": "high",
            "temp_min_c": 22,
            "temp_max_c": 35,
            "est_cost_per_ha_low": 35000,
            "est_cost_per_ha_high": 52000,
            "est_yield_qtl_per_ha_low": 35,
            "est_yield_qtl_per_ha_high": 50,
            "sowing_window_en": "June–July (assured irrigation / high rainfall only)",
            "sowing_window_gu": "જૂન–જુલાઈ (ફક્ત પૂરતા પિયત અથવા વધુ વરસાદમાં)",
            "sowing_window_hi": "जून–जुलाई (केवल पर्याप्त सिंचाई या अधिक वर्षा में)",
            "advisory_i18n": {
                "en": "Requires abundant water; generally only recommended in Saurashtra where canal/assured borewell irrigation exists.",
                "gu": "ખૂબ પાણીની જરૂર પડે છે; સૌરાષ્ટ્રમાં ફક્ત નહેર કે પૂરતા બોરવેલ પિયત હોય તો જ ભલામણ.",
                "hi": "अधिक पानी की आवश्यकता होती है; सौराष्ट्र में केवल नहर या पर्याप्त सिंचाई वाले खेतों के लिए उपयुक्त।",
            },
        },
        "base_price_qtl": 2450.0,
        "season_peak_month": 11,
        "volatility": 0.035,
    },
    {
        "slug": "maize",
        "name_en": "Maize",
        "name_gu": "મકાઈ",
        "name_hi": "मक्का",
        "category": "cereal",
        "duration_days_min": 90,
        "duration_days_max": 110,
        "primary_seasons": ["kharif", "rabi"],
        "msp_inr_quintal": 2225.0,
        "msp_year": "2024-25",
        "profile": {
            "suitable_soils": ["sandy_loam", "medium_black", "alluvial", "red"],
            "water_need_mm_min": 450,
            "water_need_mm_max": 600,
            "water_tier": "medium",
            "temp_min_c": 18,
            "temp_max_c": 34,
            "est_cost_per_ha_low": 22000,
            "est_cost_per_ha_high": 32000,
            "est_yield_qtl_per_ha_low": 28,
            "est_yield_qtl_per_ha_high": 42,
            "sowing_window_en": "June–July (Kharif) / Oct–Nov (Rabi)",
            "sowing_window_gu": "જૂન–જુલાઈ (ખરીફ) / ઓક્ટો–નવે (રવિ)",
            "sowing_window_hi": "जून–जुलाई (खरीफ) / अक्टू–नव (रबी)",
            "advisory_i18n": {
                "en": "Avoid waterlogging during seedling stage. Scout whorls early for fall armyworm damage.",
                "gu": "શરૂઆતના તબક્કે પાણી ભરાતું અટકાવો. લશ્કરી ઈયળ માટે પાનના ભૂંગળાની નિયમિત તપાસ કરો.",
                "hi": "शुरुआती चरण में जलभराव से बचें। फॉल आर्मीवर्म के लिए नियमित निगरानी करें।",
            },
        },
        "base_price_qtl": 2360.0,
        "season_peak_month": 10,
        "volatility": 0.045,
    },
]

MANDIS = [
    ("GJ-RJK-01", "rajkot", "Rajkot APMC", "રાજકોટ એપીએમસી", "राजकोट एपीएमसी", "Rajkot", 22.2916, 70.8224, 1.0, 1.5, 35.0, "0281-2462211"),
    ("GJ-RJK-02", "rajkot", "Gondal APMC", "ગોંડલ એપીએમસી", "गोंडल एपीएमसी", "Gondal", 21.9619, 70.7932, 1.0, 1.25, 30.0, "02825-220415"),
    ("GJ-RJK-03", "rajkot", "Jasdan APMC", "જસદણ એપીએમસી", "जसदण एपीएमसी", "Jasdan", 22.0378, 71.2099, 1.0, 1.5, 32.0, "02821-222234"),
    ("GJ-RJK-04", "rajkot", "Dhoraji APMC", "ધોરાજી એપીએમસી", "धोराजी एपीएमसी", "Dhoraji", 21.7376, 70.4494, 1.0, 1.5, 32.0, "02824-220312"),
    ("GJ-RJK-05", "rajkot", "Jetpur APMC", "જેતપુર એપીએમસી", "जेतपुर एपीएमसी", "Jetpur", 21.7510, 70.6197, 1.0, 1.4, 30.0, "02823-221405"),
    ("GJ-MRB-01", "morbi", "Morbi APMC", "મોરબી એપીએમસી", "मोरबी एपीएमसी", "Morbi", 22.8120, 70.8400, 1.0, 1.5, 35.0, "02822-220118"),
    ("GJ-JMN-01", "jamnagar", "Jamnagar (Hapa) APMC", "જામનગર (હાપા) એપીએમસી", "जामनगर (हापा) एपीएमसी", "Jamnagar", 22.4442, 70.0970, 1.0, 1.5, 34.0, "0288-2571145"),
    ("GJ-JNG-01", "junagadh", "Junagadh APMC", "જૂનાગઢ એપીએમસી", "जूनागढ़ एपीएमसी", "Junagadh", 21.5150, 70.4640, 1.0, 1.25, 28.0, "0285-2620411"),
    ("GJ-AMR-01", "amreli", "Amreli APMC", "અમરેલી એપીએમસી", "अमरेली एपीएमसी", "Amreli", 21.6080, 71.2160, 1.0, 1.4, 30.0, "02792-222248"),
    ("GJ-BHV-01", "bhavnagar", "Bhavnagar APMC", "ભાવનગર એપીએમસી", "भावनगर एपीएमसी", "Bhavnagar", 21.7560, 72.1380, 1.0, 1.5, 35.0, "0278-2425610"),
    ("GJ-SRN-01", "surendranagar", "Surendranagar APMC", "સુરેન્દ્રનગર એપીએમસી", "सुरेंद्रनगर एपीएमसी", "Wadhwan", 22.7120, 71.6480, 1.0, 1.5, 34.0, "02752-220780"),
]

DISEASES = [
    {
        "slug": "groundnut-tikka-leaf-spot",
        "crop": "groundnut",
        "model_class_label": "groundnut_leaf_spot",
        "name_en": "Tikka Leaf Spot (Early & Late)",
        "name_gu": "ટીક્કા પાનના ટપકાનો રોગ",
        "name_hi": "टिक्का पत्तियों का धब्बा रोग",
        "pathogen_type": "fungal",
        "severity_default": "high",
        "symptoms_i18n": {
            "en": ["Circular dark brown to black spots surrounded by yellow halo on lower leaves.", "Premature leaf yellowing and shedding reducing pod filling."],
            "gu": ["નીચલા પાન પર પીળી ધારવાળા ગોળ ઘેરા બદામી થી કાળા ટપકા.", "સમય પહેલા પાન પીળા પડીને ખરી પડવા."],
            "hi": ["निचली पत्तियों पर पीले घेरे वाले गहरे भूरे या काले गोल धब्बे।", "समय से पहले पत्तियों का पीला पड़कर झड़ना।"],
        },
        "prevention_i18n": {
            "en": ["Follow 2-year crop rotation with cereals like bajra or maize.", "Remove infected crop debris after harvest.", "Ensure proper plant spacing for airflow."],
            "gu": ["બાજરી અથવા મકાઈ સાથે ૨ વર્ષ પાકની ફેરબદલી કરો.", "કાપણી પછી રોગગ્રસ્ત અવશેષો દૂર કરો.", "હવા ઉજાસ માટે યોગ્ય અંતરે વાવેતર કરો."],
            "hi": ["बाजरा या मक्का के साथ 2 साल का फसल चक्र अपनाएं।", "कटाई के बाद रोगग्रस्त अवशेष हटाएं।", "हवा के प्रवाह हेतु उचित दूरी रखें।"],
        },
        "organic_remedies_i18n": {
            "en": ["Seed treatment with Trichoderma viride before sowing.", "Neem oil (3 ml/L) preventive spray during early humid periods."],
            "gu": ["વાવેતર પહેલા ટ્રાયકોડર્મા વિરિડીથી બીજ માવજત.", "શરૂઆતના ભેજવાળા સમયમાં લીમડાનું તેલ (3 મિલી/લિટર) છંટકાવ."],
            "hi": ["बुवाई से पहले ट्राइकोडर्मा विरिडी से बीज उपचार।", "नमी वाले समय में नीम तेल (3 मिली/लीटर) का निवारक छिड़काव।"],
        },
        "chemical_guidance_i18n": {
            "en": ["Consult your nearest KVK or authorized agri-expert before applying label-approved fungicides. Always wear protective gloves and mask."],
            "gu": ["કોઈપણ ફૂગનાશક છાંટતા પહેલા નજીકના કૃષિ વિજ્ઞાન કેન્દ્ર (KVK) અથવા નિષ્ણાતની સલાહ લો. હંમેશા મોજાં અને માસ્ક પહેરો."],
            "hi": ["किसी भी फफूंदनाशक से पहले नजदीकी KVK या कृषि विशेषज्ञ से परामर्श लें। सुरक्षा दस्ताने और मास्क अवश्य पहनें।"],
        },
        "when_to_consult_kvk_i18n": {
            "en": ["Consult KVK Targhadia (Rajkot) if more than 15–20% of lower canopy shows active spots."],
            "gu": ["જો નીચલા ૧૫-૨૦% થી વધુ પાન પર ટપકા દેખાય તો તરઘડિયા KVK નો સંપર્ક કરો."],
            "hi": ["यदि 15–20% से अधिक निचली पत्तियों पर धब्बे दिखें तो KVK से संपर्क करें।"],
        },
    },
    {
        "slug": "cotton-bacterial-blight",
        "crop": "cotton",
        "model_class_label": "cotton_bacterial_blight",
        "name_en": "Bacterial Blight (Angular Leaf Spot)",
        "name_gu": "કપાસનો જીવાણુજન્ય સુકારો / ટપકા",
        "name_hi": "कपास का जीवाणु झुलसा रोग",
        "pathogen_type": "bacterial",
        "severity_default": "medium",
        "symptoms_i18n": {
            "en": ["Water-soaked angular spots limited by leaf veins.", "Spots turn dark brown/black; black streaks may appear on stems."],
            "gu": ["પાનની નસો વચ્ચે પાણીપોચા ખૂણાવાળા ટપકા.", "ટપકા ઘેરા કાળા પડે છે અને ડાળી પર કાળી રેખાઓ દેખાય છે."],
            "hi": ["पत्तियों की शिराओं के बीच पानी से भीगे कोणीय धब्बे।", "धब्बे गहरे भूरे/काले होकर तने पर काली धारियां बना सकते हैं।"],
        },
        "prevention_i18n": {
            "en": ["Use certified acid-delinted disease-free seed.", "Avoid overhead irrigation during humid evenings.", "Rotate with non-host crops."],
            "gu": ["પ્રમાણિત અને રોગમુક્ત બીજનો ઉપયોગ કરો.", "વધુ ભેજમાં સાંજે ફુવારા પિયત ટાળો.", "પાકની ફેરબદલી કરો."],
            "hi": ["प्रमाणित रोगमुक्त बीज उपयोग करें।", "अधिक नमी में शाम की फव्वारा सिंचाई से बचें।", "फसल चक्र अपनाएं।"],
        },
        "organic_remedies_i18n": {
            "en": ["Use Pseudomonas fluorescens bio-agent as recommended by JAU.", "Destroy heavily infected plants early."],
            "gu": ["JAU ભલામણ મુજબ સ્યુડોમોનાસ ફ્લોરોસન્સ જૈવિક માવજત.", "વધુ રોગગ્રસ્ત છોડને દૂર કરો."],
            "hi": ["स्यूडोमोनास फ्लोरोसेंस जैविक एजेंट का उपयोग करें।", "अधिक संक्रमित पौधों को हटा दें।"],
        },
        "chemical_guidance_i18n": {
            "en": ["Verify approved copper-based or bactericide guidance with your district KVK before spraying. Follow label dosage strictly."],
            "gu": ["છંટકાવ પહેલા જિલ્લા KVK પાસેથી માન્ય કોપર આધારિત દવાની સલાહ લો."],
            "hi": ["छिड़काव से पहले जिला KVK से अनुमोदित दवा और मात्रा की पुष्टि करें।"],
        },
        "when_to_consult_kvk_i18n": {
            "en": ["When dark lesions spread from leaves to bolls or main stem."],
            "gu": ["જ્યારે કાળા ટપકા પાનથી જીંડવા કે મુખ્ય થડ પર ફેલાય ત્યારે."],
            "hi": ["जब काले धब्बे पत्तियों से टिंडों या मुख्य तने तक फैल जाएं।"],
        },
    },
    {
        "slug": "cotton-leaf-curl",
        "crop": "cotton",
        "model_class_label": "cotton_leaf_curl",
        "name_en": "Cotton Leaf Curl Virus (CLCuV)",
        "name_gu": "કપાસનો પાન વળવાનો વાયરસ",
        "name_hi": "कपास पत्ती मरोड़ वायरस",
        "pathogen_type": "viral",
        "severity_default": "high",
        "symptoms_i18n": {
            "en": ["Upward or downward curling of young leaves.", "Thickened veins and stunted plant growth; spread by whiteflies."],
            "gu": ["નવા પાન ઉપર કે નીચેની તરફ વળી જાય છે.", "નસો જાડી થાય છે અને છોડની વૃદ્ધિ અટકે છે (સફેદ માખીથી ફેલાય)."],
            "hi": ["नई पत्तियों का ऊपर या नीचे मुड़ना।", "शिराओं का मोटा होना और पौधे की बढ़वार रुकना (सफेद मक्खी से फैलाव)।"],
        },
        "prevention_i18n": {
            "en": ["Install yellow sticky traps to monitor whiteflies.", "Keep field bunds weed-free.", "Select tolerant recommended hybrids."],
            "gu": ["સફેદ માખી માટે પીળા ચીકણા પિંજરા (સ્ટિકી ટ્રેપ) લગાવો.", "શેઢા-પાળા નીંદણમુક્ત રાખો."],
            "hi": ["सफेद मक्खी निगरानी के लिए पीले चिपचिपे ट्रैप लगाएं।", "मेड़ों को खरपतवार मुक्त रखें।"],
        },
        "organic_remedies_i18n": {
            "en": ["Neem-based bio-insecticide spray targeting whitefly vectors early.", "Remove and bury isolated virus-infected plants."],
            "gu": ["સફેદ માખીના નિયંત્રણ માટે લીમડા આધારિત જૈવિક દવા છાંટો.", "રોગગ્રસ્ત છોડ ઉપાડીને દાટી દો."],
            "hi": ["सफेद मक्खी के लिए नीम आधारित जैविक स्प्रे करें।", "संक्रमित पौधों को उखाड़कर नष्ट करें।"],
        },
        "chemical_guidance_i18n": {
            "en": ["Viruses have no direct chemical cure; manage whitefly vectors only per local KVK advisory."],
            "gu": ["વાયરસનો સીધો રાસાયણિક ઈલાજ નથી; સ્થાનિક KVK સલાહ મુજબ સફેદ માખીનું નિયંત્રણ કરો."],
            "hi": ["वायरस का सीधा रासायनिक इलाज नहीं है; KVK सलाह अनुसार सफेद मक्खी रोकें।"],
        },
        "when_to_consult_kvk_i18n": {
            "en": ["Immediately if >10% plants show vein thickening within 45 days of sowing."],
            "gu": ["જો વાવેતરના ૪૫ દિવસમાં ૧૦% થી વધુ છોડમાં આ લક્ષણો દેખાય."],
            "hi": ["यदि बुवाई के 45 दिनों में 10% से अधिक पौधों में लक्षण दिखें।"],
        },
    },
    {
        "slug": "wheat-yellow-rust",
        "crop": "wheat",
        "model_class_label": "wheat_rust",
        "name_en": "Wheat Yellow / Brown Rust",
        "name_gu": "ઘઉંનો પીળો / ભૂરો ગેરુ",
        "name_hi": "गेहूं का पीला / भूरा रतुआ",
        "pathogen_type": "fungal",
        "severity_default": "high",
        "symptoms_i18n": {
            "en": ["Yellow-orange powdery stripes along leaf veins.", "Rubs off as yellow dust on fingers when touched."],
            "gu": ["પાન પર પીળા-નારંગી પાવડર જેવી રેખાઓ.", "આંગળી અડાડતા પીળો પાવડર લાગે છે."],
            "hi": ["पत्तियों पर पीली-नारंगी चूर्ण जैसी धारियां।", "छूने पर उंगलियों पर पीला पाउडर लग जाता है।"],
        },
        "prevention_i18n": {
            "en": ["Grow rust-tolerant Gujarat recommended wheat varieties (e.g., GW series).", "Avoid excessive late nitrogen top-dressing."],
            "gu": ["ગેરુ પ્રતિકારક ભલામણ કરેલ જાતો (દા.ત. GW શ્રેણી) વાવો.", "મોડો વધારે પડતો યુરિયા આપવાનું ટાળો."],
            "hi": ["रतुआ सहनशील अनुशंसित किस्में उगाएं।", "देर से अधिक नाइट्रोजन देने से बचें।"],
        },
        "organic_remedies_i18n": {
            "en": ["Regular scouting during cool foggy mornings; maintain balanced nutrition."],
            "gu": ["ઠંડી અને ધુમ્મસવાળી સવારે નિયમિત નિરીક્ષણ કરો અને સંતુલિત પોષણ આપો."],
            "hi": ["ठंडी व कोहरे वाली सुबह में नियमित जांच करें।"],
        },
        "chemical_guidance_i18n": {
            "en": ["Contact KVK immediately upon first stripe appearance to confirm whether fungicide intervention is warranted."],
            "gu": ["પ્રથમ લક્ષણ દેખાય કે તરત જ KVK નો સંપર્ક કરી માન્ય દવાની સલાહ લો."],
            "hi": ["पहला लक्षण दिखते ही KVK से संपर्क करके उचित उपचार की पुष्टि करें।"],
        },
        "when_to_consult_kvk_i18n": {
            "en": ["As soon as yellow powder stripes are observed on top/flag leaves."],
            "gu": ["જ્યારે ઉપલા પાન પર પીળી રેખાઓ દેખાય."],
            "hi": ["जैसे ही ऊपरी पत्तियों पर पीली धारियां दिखें।"],
        },
    },
    {
        "slug": "cumin-fusarium-wilt",
        "crop": "cumin",
        "model_class_label": None,
        "name_en": "Fusarium Wilt (Sukaro)",
        "name_gu": "જીરાનો સુકારો (ફ્યુઝેરિયમ વિલ્ટ)",
        "name_hi": "जीरे का उकठा रोग",
        "pathogen_type": "fungal",
        "severity_default": "high",
        "symptoms_i18n": {
            "en": ["Sudden drooping and drying of plants in patches.", "Brownish discoloration near root collar; typically soil-borne."],
            "gu": ["ખેતરમાં કૂંડાળામાં છોડ એકાએક કરમાઈને સુકાઈ જવા.", "મૂળના ભાગે બદામી રંગ દેખાવો."],
            "hi": ["खेत में गोल चकत्तों में पौधों का अचानक मुरझाकर सूखना।", "जड़ के पास भूरे रंग का धब्बा।"],
        },
        "prevention_i18n": {
            "en": ["Do not repeat cumin in the same plot for 3–4 years.", "Summer deep ploughing and soil solarization reduce soil inoculum."],
            "gu": ["એક જ ખેતરમાં ૩-૪ વર્ષ સુધી ફરી જીરું ન વાવો.", "ઉનાળામાં ઊંડી ખેડ કરો."],
            "hi": ["3–4 साल तक उसी खेत में जीरा न दोहराएं।", "गर्मियों में गहरी जुताई करें।"],
        },
        "organic_remedies_i18n": {
            "en": ["Apply Trichoderma-enriched FYM/compost before sowing.", "Avoid over-irrigation."],
            "gu": ["વાવેતર પહેલા ટ્રાયકોડર્મા યુક્ત છાણિયું ખાતર આપો.", "વધારે પડતું પિયત ટાળો."],
            "hi": ["बुवाई से पहले ट्राइकोडर्मा युक्त गोबर खाद डालें।", "अधिक सिंचाई से बचें।"],
        },
        "chemical_guidance_i18n": {
            "en": ["No curative spray once plants wilt. Seek preventive seed-treatment guidance from JAU/KVK next season."],
            "gu": ["છોડ સુકાયા પછી છંટકાવ અસરકારક નથી; આગામી સીઝનમાં KVK/JAU પાસેથી બીજ માવજતની સલાહ લો."],
            "hi": ["पौधे सूखने के बाद स्प्रे कारगर नहीं होता; अगले मौसम हेतु KVK से बीज उपचार सलाह लें।"],
        },
        "when_to_consult_kvk_i18n": {
            "en": ["Bring wilted root samples in a sealed bag to your nearest KVK or soil lab."],
            "gu": ["સુકારાગ્રસ્ત છોડના મૂળના નમૂના નજીકના KVK ખાતે તપાસ માટે લઈ જાઓ."],
            "hi": ["उकठा प्रभावित जड़ों के नमूने जांच के लिए नजदीकी KVK ले जाएं।"],
        },
    },
    {
        "slug": "paddy-leaf-blast",
        "crop": "paddy",
        "model_class_label": "paddy_leaf_blast",
        "name_en": "Paddy Leaf Blast",
        "name_gu": "ડાંગરનો કરમોડી / બ્લાસ્ટ રોગ",
        "name_hi": "धान का ब्लास्ट (झोंका) रोग",
        "pathogen_type": "fungal",
        "severity_default": "high",
        "symptoms_i18n": {
            "en": ["Diamond- or spindle-shaped gray spots with dark brown margins.", "Spots merge causing dried leaf blades."],
            "gu": ["પાન પર આંખ/હીરા આકારના રાખોડી રંગના ટપકા જેની ધાર ઘેરી બદામી હોય છે."],
            "hi": ["पत्तियों पर आंख के आकार के भूरे किनारे वाले धूसर धब्बे।"],
        },
        "prevention_i18n": {
            "en": ["Avoid excess nitrogen and maintain proper spacing.", "Keep bunds clean and avoid cold prolonged leaf wetness."],
            "gu": ["વધુ પડતું નાઈટ્રોજન ટાળો અને યોગ્ય અંતરે રોપણી કરો."],
            "hi": ["अधिक नाइट्रोजन से बचें और उचित दूरी रखें।"],
        },
        "organic_remedies_i18n": {
            "en": ["Use Pseudomonas-based seed treatment before nursery sowing."],
            "gu": ["ધરૂવાડિયા પહેલા સ્યુડોમોનાસ બીજ માવજત કરો."],
            "hi": ["नर्सरी से पहले स्यूडोमोनास बीज उपचार करें।"],
        },
        "chemical_guidance_i18n": {
            "en": ["Consult KVK before applying registered blast fungicides during tillering or neck-emergence stages."],
            "gu": ["છંટકાવ પહેલા KVK પાસેથી માન્ય દવાની સલાહ લો."],
            "hi": ["छिड़काव से पहले KVK से अनुमोदित उपचार की सलाह लें।"],
        },
        "when_to_consult_kvk_i18n": {
            "en": ["Immediately if spots appear near panicle neck."],
            "gu": ["જો કંટીના ગળા પાસે ડાઘ દેખાય તો તરત."],
            "hi": ["यदि बाली की गर्दन पर धब्बे दिखाई दें तो तुरंत।"],
        },
    },
    {
        "slug": "maize-northern-leaf-blight",
        "crop": "maize",
        "model_class_label": "maize_leaf_blight",
        "name_en": "Northern Leaf Blight",
        "name_gu": "મકાઈનો પાનનો સુકારો",
        "name_hi": "मक्का का उत्तरी पत्ती झुलसा",
        "pathogen_type": "fungal",
        "severity_default": "medium",
        "symptoms_i18n": {
            "en": ["Long cigar-shaped grayish-green to tan lesions along leaves."],
            "gu": ["પાન પર લાંબા સિગાર આકારના રાખોડી-બદામી ડાઘા."],
            "hi": ["पत्तियों पर लंबे सिगार के आकार के भूरे-धूसर धब्बे।"],
        },
        "prevention_i18n": {
            "en": ["Use resistant maize hybrids and rotate with oilseeds/pulses."],
            "gu": ["રોગ પ્રતિકારક હાઈબ્રિડ જાત પસંદ કરો અને ફેરબદલી કરો."],
            "hi": ["प्रतिरोधी संकर किस्में चुनें और फसल चक्र अपनाएं।"],
        },
        "organic_remedies_i18n": {
            "en": ["Plough under infected residues post-harvest."],
            "gu": ["કાપણી પછી રોગગ્રસ્ત અવશેષો જમીનમાં દાટી દો."],
            "hi": ["कटाई के बाद संक्रमित अवशेष मिट्टी में दबा दें।"],
        },
        "chemical_guidance_i18n": {
            "en": ["Confirm severity threshold with KVK before any fungicide spray."],
            "gu": ["કોઈપણ દવા છાંટતા પહેલા KVK ની સલાહ લો."],
            "hi": ["किसी भी स्प्रे से पहले KVK से पुष्टि करें।"],
        },
        "when_to_consult_kvk_i18n": {
            "en": ["When lesions spread onto the ear leaf before silking."],
            "gu": ["જ્યારે ડોડાવાળા પાન સુધી ડાઘ ફેલાય ત્યારે."],
            "hi": ["जब भुट्टे की पत्ती तक धब्बे फैलने लगें।"],
        },
    },
    {
        "slug": "bajra-downy-mildew",
        "crop": "bajra",
        "model_class_label": None,
        "name_en": "Downy Mildew (Green Ear)",
        "name_gu": "બાજરીનો કૂવારો / ગ્રીન ઈયર",
        "name_hi": "बाजरे का डाउनी मिल्ड्यू (हरित बाली)",
        "pathogen_type": "fungal",
        "severity_default": "medium",
        "symptoms_i18n": {
            "en": ["Pale yellow streaking on leaves; white powdery underside; earhead turns leafy."],
            "gu": ["પાન પર આછી પીળી રેખાઓ અને ડૂંડા પાન જેવા થઈ જાય છે."],
            "hi": ["पत्तियों पर हल्की पीली धारियां और बालियां पत्ते जैसी बन जाती हैं।"],
        },
        "prevention_i18n": {
            "en": ["Use certified downy-mildew resistant hybrid seeds and uproot affected plants early."],
            "gu": ["પ્રમાણિત રોગપ્રતિકારક બીજ વાવો અને રોગગ્રસ્ત છોડ દૂર કરો."],
            "hi": ["प्रमाणित प्रतिरोधी बीज उपयोग करें और रोगी पौधे हटाएं।"],
        },
        "organic_remedies_i18n": {
            "en": ["Rogue out and burn/bury infected plants before spores spread."],
            "gu": ["રોગગ્રસ્ત છોડ બીજાણું ફેલાય તે પહેલા દૂર કરો."],
            "hi": ["बीजाणु फैलने से पहले संक्रमित पौधों को हटाएं।"],
        },
        "chemical_guidance_i18n": {
            "en": ["Preventive seed treatment is far more effective than late sprays; consult local KVK."],
            "gu": ["બીજ માવજત વધુ અસરકારક છે; સ્થાનિક KVK ની સલાહ લો."],
            "hi": ["बीज उपचार अधिक प्रभावी है; स्थानीय KVK से सलाह लें।"],
        },
        "when_to_consult_kvk_i18n": {
            "en": ["If green-ear malformation appears in >5% of the field."],
            "gu": ["જો ૫% થી વધુ ડૂંડામાં આ લક્ષણ દેખાય."],
            "hi": ["यदि 5% से अधिक बालियों में यह विकृति दिखे।"],
        },
    },
    {
        "slug": "castor-gray-mold",
        "crop": "castor",
        "model_class_label": None,
        "name_en": "Gray Mold (Botrytis)",
        "name_gu": "એરંડાની રાખોડી ફૂગ",
        "name_hi": "अरंडी का ग्रे मोल्ड (फफूंद)",
        "pathogen_type": "fungal",
        "severity_default": "medium",
        "symptoms_i18n": {
            "en": ["Grayish fuzzy fungal growth on capsules/spikes during continuous rain and high humidity."],
            "gu": ["સતત વરસાદ અને ભેજમાં માળા પર રાખોડી રૂંવાટી જેવી ફૂગ જામે છે."],
            "hi": ["लगातार वर्षा व नमी में फलियों पर धूसर फफूंद जम जाती है।"],
        },
        "prevention_i18n": {
            "en": ["Maintain wider row spacing and ensure proper field drainage."],
            "gu": ["ચાસ વચ્ચે પૂરતું અંતર રાખો અને પાણીનો નિતાર જાળવો."],
            "hi": ["कतारों के बीच उचित दूरी और जल निकासी रखें।"],
        },
        "organic_remedies_i18n": {
            "en": ["Remove severely molded spikes early to limit spread."],
            "gu": ["વધુ અસરગ્રસ્ત માળા વહેલા દૂર કરો."],
            "hi": ["अधिक प्रभावित गुच्छों को हटा दें।"],
        },
        "chemical_guidance_i18n": {
            "en": ["Seek KVK confirmation before spraying during prolonged wet spells."],
            "gu": ["લાંબા ભેજવાળા હવામાનમાં દવા છાંટતા પહેલા KVK ની સલાહ લો."],
            "hi": ["लंबे नम मौसम में स्प्रे से पहले KVK की सलाह लें।"],
        },
        "when_to_consult_kvk_i18n": {
            "en": ["When humidity stays >85% with visible spike rot."],
            "gu": ["જ્યારે ભેજ ૮૫% થી વધુ રહે અને માળા સડવા લાગે."],
            "hi": ["जब नमी 85% से अधिक हो और गुच्छे सड़ने लगें।"],
        },
    },
]

RESOURCES = [
    {
        "district_slug": None,
        "resource_type": "govt_scheme",
        "name_en": "iKhedut Portal (Gujarat Agriculture Dept.)",
        "name_gu": "આઈ-ખેડૂત પોર્ટલ (ગુજરાત સરકાર)",
        "name_hi": "आई-खेडूत पोर्टल (गुजरात सरकार)",
        "description_i18n": {
            "en": "Official Gujarat portal for subsidies on farm machinery, drip/micro-irrigation, seeds, storage, and horticulture.",
            "gu": "ખેત ઓજારો, ટપક સિંચાઈ, બિયારણ, ગોડાઉન અને બાગાયતી સહાય માટે ગુજરાત સરકારનું અધિકૃત પોર્ટલ.",
            "hi": "कृषि यंत्र, ड्रिप सिंचाई, बीज, गोदाम और बागवानी सब्सिडी हेतु गुजरात सरकार का आधिकारिक पोर्टल।",
        },
        "eligibility_i18n": {
            "en": ["Gujarat resident farmers with valid land record (7/12, 8-A)."],
            "gu": ["માન્ય જમીન રેકોર્ડ (૭/૧૨, ૮-અ) ધરાવતા ગુજરાતના ખેડૂતો."],
            "hi": ["वैध भूमि अभिलेख (7/12, 8-अ) वाले गुजरात के किसान।"],
        },
        "documents_i18n": {
            "en": ["7/12 & 8-A land extract", "Aadhaar Card", "Bank passbook copy", "Mobile number"],
            "gu": ["૭/૧૨ અને ૮-અ ઉતારો", "આધાર કાર્ડ", "બેંક પાસબુક નકલ", "મોબાઈલ નંબર"],
            "hi": ["7/12 एवं 8-अ नकल", "आधार कार्ड", "बैंक पासबुक", "मोबाइल नंबर"],
        },
        "official_url": "https://ikhedut.gujarat.gov.in/",
        "source_tag": "VERIFIED_STATIC",
    },
    {
        "district_slug": None,
        "resource_type": "govt_scheme",
        "name_en": "PM-KISAN Samman Nidhi",
        "name_gu": "પીએમ-કિસાન સન્માન નિધિ",
        "name_hi": "पीएम-किसान सम्मान निधि",
        "description_i18n": {
            "en": "Direct income support of ₹6,000 per year in three installments to eligible landholding farmer families.",
            "gu": "પાત્ર ખેડૂત પરિવારોને વર્ષે ₹૬,૦૦૦ (૩ હપ્તામાં) સીધી આર્થિક સહાય.",
            "hi": "पात्र किसान परिवारों को तीन किस्तों में ₹6,000 प्रति वर्ष की प्रत्यक्ष सहायता।",
        },
        "eligibility_i18n": {
            "en": ["Small and eligible landholding farmer families with e-KYC completed."],
            "gu": ["ઈ-કેવાયસી પૂર્ણ કરેલ પાત્ર જમીનધારક ખેડૂત પરિવારો."],
            "hi": ["ई-केवाईसी पूर्ण पात्र भूमिधारक किसान परिवार।"],
        },
        "documents_i18n": {
            "en": ["Aadhaar Card", "Land ownership record", "Aadhaar-linked bank account"],
            "gu": ["આધાર કાર્ડ", "જમીન માલિકી રેકોર્ડ", "આધાર લિંક બેંક ખાતું"],
            "hi": ["आधार कार्ड", "भूमि अभिलेख", "आधार लिंक बैंक खाता"],
        },
        "official_url": "https://pmkisan.gov.in/",
        "source_tag": "VERIFIED_STATIC",
    },
    {
        "district_slug": None,
        "resource_type": "crop_insurance",
        "name_en": "PMFBY (Pradhan Mantri Fasal Bima Yojana)",
        "name_gu": "પ્રધાનમંત્રી ફસલ બીમા યોજના",
        "name_hi": "प्रधानमंत्री फसल बीमा योजना",
        "description_i18n": {
            "en": "Crop insurance coverage against natural calamities, pests, and post-harvest losses (check current Gujarat notification status).",
            "gu": "કુદરતી આપત્તિઓ અને પાક નુકસાન સામે વીમા રક્ષણ (ગુજરાતની વર્તમાન જાહેરાત સ્થિતિ ચકાસો).",
            "hi": "प्राकृतिक आपदाओं व फसल नुकसान के खिलाफ बीमा कवच (वर्तमान राज्य अधिसूचना देखें)।",
        },
        "eligibility_i18n": {
            "en": ["Farmers growing notified crops in notified areas during the season."],
            "gu": ["જાહેર કરાયેલ વિસ્તારમાં નોટિફાઇડ પાક વાવતા ખેડૂતો."],
            "hi": ["अधिसूचित क्षेत्रों में अधिसूचित फसल उगाने वाले किसान।"],
        },
        "documents_i18n": {
            "en": ["Land record", "Sowing certificate", "Bank passbook", "Aadhaar"],
            "gu": ["જમીન રેકોર્ડ", "વાવેતર દાખલો", "બેંક પાસબુક", "આધાર"],
            "hi": ["भूमि अभिलेख", "बुवाई प्रमाणपत्र", "बैंक पासबुक", "आधार"],
        },
        "official_url": "https://pmfby.gov.in/",
        "source_tag": "VERIFIED_STATIC",
    },
    {
        "district_slug": None,
        "resource_type": "soil_testing_lab",
        "name_en": "Soil Health Card Portal (Govt. of India)",
        "name_gu": "સોઈલ હેલ્થ કાર્ડ પોર્ટલ (ભારત સરકાર)",
        "name_hi": "मृदा स्वास्थ्य कार्ड पोर्टल (भारत सरकार)",
        "description_i18n": {
            "en": "Check soil nutrient status (N, P, K, pH, micronutrients) and locate nearby soil testing laboratories.",
            "gu": "જમીનના પોષક તત્વો (N, P, K, pH) અને નજીકની જમીન ચકાસણી પ્રયોગશાળા શોધો.",
            "hi": "मिट्टी के पोषक तत्वों (N, P, K, pH) की जांच और नजदीकी लैब खोजें।",
        },
        "eligibility_i18n": {"en": ["Open to all farmers."], "gu": ["બધા ખેડૂતો માટે ઉપલબ્ધ."], "hi": ["सभी किसानों के लिए उपलब्ध।"]},
        "documents_i18n": {"en": ["Soil sample from 5–6 spots in field"], "gu": ["ખેતરમાં ૫-૬ જગ્યાએથી લીધેલ માટીનો નમૂનો"], "hi": ["खेत में 5-6 स्थानों से मिट्टी का नमूना"]},
        "official_url": "https://soilhealth.dac.gov.in/",
        "source_tag": "VERIFIED_STATIC",
    },
    {
        "district_slug": "rajkot",
        "resource_type": "kvk_expert",
        "name_en": "Krishi Vigyan Kendra (KVK), Targhadia — Rajkot",
        "name_gu": "કૃષિ વિજ્ઞાન કેન્દ્ર (KVK), તરઘડિયા — રાજકોટ",
        "name_hi": "कृषि विज्ञान केंद्र (KVK), तरघडिया — राजकोट",
        "description_i18n": {
            "en": "Agricultural extension, disease diagnosis, seed advisories, and farmer training under Junagadh Agricultural University.",
            "gu": "જૂનાગઢ કૃષિ યુનિવર્સિટી હેઠળ ખેતી સલાહ, રોગ નિદાન, બિયારણ માર્ગદર્શન અને તાલીમ.",
            "hi": "जूनागढ़ कृषि विश्वविद्यालय के अंतर्गत कृषि सलाह, रोग निदान और प्रशिक्षण।",
        },
        "address": "Targhadia, Rajkot–Jamnagar Highway, Rajkot, Gujarat",
        "latitude": 22.3490,
        "longitude": 70.7280,
        "phone": "0281-2970091",
        "official_url": "https://www.jau.in/",
        "source_tag": "VERIFIED_STATIC",
    },
    {
        "district_slug": "junagadh",
        "resource_type": "kvk_expert",
        "name_en": "Junagadh Agricultural University (JAU) Main Campus",
        "name_gu": "જૂનાગઢ કૃષિ યુનિવર્સિટી (JAU)",
        "name_hi": "जूनागढ़ कृषि विश्वविद्यालय (JAU)",
        "description_i18n": {
            "en": "Premier Saurashtra research university for groundnut, cotton, wheat, cumin, soil testing, and certified seeds.",
            "gu": "મગફળી, કપાસ, ઘઉં, જીરું સંશોધન, જમીન ચકાસણી અને પ્રમાણિત બિયારણ માટે અગ્રણી યુનિવર્સિટી.",
            "hi": "मूंगफली, कपास, गेहूं, जीरा अनुसंधान और प्रमाणित बीजों हेतु प्रमुख विश्वविद्यालय।",
        },
        "address": "University Road, Junagadh, Gujarat",
        "latitude": 21.5030,
        "longitude": 70.4495,
        "phone": "0285-2672080",
        "official_url": "https://www.jau.in/",
        "source_tag": "VERIFIED_STATIC",
    },
    {
        "district_slug": "rajkot",
        "resource_type": "soil_testing_lab",
        "name_en": "District Soil Testing Laboratory, Rajkot (Reference Listing)",
        "name_gu": "જિલ્લા જમીન ચકાસણી પ્રયોગશાળા, રાજકોટ",
        "name_hi": "जिला मृदा परीक्षण प्रयोगशाला, राजकोट",
        "description_i18n": {
            "en": "Testing for pH, EC, organic carbon, N, P, K, and key micronutrients before Kharif/Rabi sowing.",
            "gu": "ખરીફ/રવિ વાવેતર પહેલા pH, EC, કાર્બન, N, P, K અને સૂક્ષ્મ તત્વોની ચકાસણી.",
            "hi": "बुवाई से पहले pH, EC, जैविक कार्बन व प्रमुख पोषक तत्वों की जांच।",
        },
        "address": "Krishi Bhavan area, Rajkot, Gujarat",
        "latitude": 22.2975,
        "longitude": 70.7930,
        "source_tag": "VERIFIED_STATIC",
    },
    {
        "district_slug": "rajkot",
        "resource_type": "seed_dealer",
        "name_en": "Gondal Road Certified Seed Center (Demo Listing)",
        "name_gu": "ગોંડલ રોડ પ્રમાણિત બિયારણ કેન્દ્ર (ડેમો યાદી)",
        "name_hi": "गोंडल रोड प्रमाणित बीज केंद्र (डेमो सूची)",
        "description_i18n": {
            "en": "Sample directory entry — certified groundnut (G-20/GG-20), cotton, and wheat seed varieties.",
            "gu": "નમૂનારૂપ યાદી — પ્રમાણિત મગફળી, કપાસ અને ઘઉંના બિયારણ.",
            "hi": "नमूना सूची — प्रमाणित मूंगफली, कपास और गेहूं के बीज।",
        },
        "address": "Gondal Road, Rajkot, Gujarat",
        "latitude": 22.2630,
        "longitude": 70.7950,
        "source_tag": "DEMO_SNAPSHOT",
    },
    {
        "district_slug": "rajkot",
        "resource_type": "fertilizer_dealer",
        "name_en": "Saurashtra Cooperative Fertilizer Depot (Demo Listing)",
        "name_gu": "સૌરાષ્ટ્ર સહકારી ખાતર ડેપો (ડેમો યાદી)",
        "name_hi": "सौराष्ट्र सहकारी खाद डिपो (डेमो सूची)",
        "description_i18n": {
            "en": "Sample cooperative listing — DAP, Urea, NPK, gypsum, and zinc sulphate.",
            "gu": "નમૂનારૂપ સહકારી યાદી — DAP, યુરિયા, NPK અને જીપ્સમ.",
            "hi": "नमूना सहकारी सूची — डीएपी, यूरिया, एनपीके और जिप्सम।",
        },
        "address": "Near Gondal APMC, Rajkot District",
        "latitude": 21.9690,
        "longitude": 70.7990,
        "source_tag": "DEMO_SNAPSHOT",
    },
    {
        "district_slug": "rajkot",
        "resource_type": "equipment_rental",
        "name_en": "Custom Hiring Center — Tractors & Seed Drills (Demo Listing)",
        "name_gu": "કસ્ટમ હાયરિંગ સેન્ટર — ટ્રેક્ટર અને ઓરણી ભાડે (ડેમો)",
        "name_hi": "कस्टम हायरिंग सेंटर — ट्रैक्टर व सीड ड्रिल किराए पर (डेमो)",
        "description_i18n": {
            "en": "Sample rental center listing — tractors, rotavator, seed drill, thresher, and boom sprayer on hourly/bigha rates.",
            "gu": "નમૂનારૂપ ભાડા કેન્દ્ર — ટ્રેક્ટર, રોટાવેટર, ઓરણી, થ્રેસર અને સ્પ્રેયર કલાક/વીઘા દીઠ.",
            "hi": "नमूना किराया केंद्र — ट्रैक्टर, रोटावेटर, सीड ड्रिल और थ्रेशर।",
        },
        "address": "Jasdan–Rajkot Highway, Rajkot District",
        "latitude": 22.0650,
        "longitude": 71.1500,
        "source_tag": "DEMO_SNAPSHOT",
    },
    {
        "district_slug": "amreli",
        "resource_type": "kvk_expert",
        "name_en": "Krishi Vigyan Kendra (KVK), Amreli",
        "name_gu": "કૃષિ વિજ્ઞાન કેન્દ્ર (KVK), અમરેલી",
        "name_hi": "कृषि विज्ञान केंद्र (KVK), अमरेली",
        "description_i18n": {
            "en": "District agricultural extension, pest advisories, and farmer demonstrations for Amreli.",
            "gu": "અમરેલી જિલ્લા માટે ખેતી માર્ગદર્શન, જીવાત સલાહ અને નિદર્શન.",
            "hi": "अमरेली जिले के लिए कृषि विस्तार व कीट सलाह।",
        },
        "address": "Amreli, Gujarat",
        "latitude": 21.6120,
        "longitude": 71.2290,
        "official_url": "https://www.jau.in/",
        "source_tag": "VERIFIED_STATIC",
    },
    {
        "district_slug": None,
        "resource_type": "govt_office",
        "name_en": "Directorate of Agriculture, Government of Gujarat (Krishi Bhavan)",
        "name_gu": "ખેતી નિયામકની કચેરી, ગુજરાત સરકાર (કૃષિ ભવન)",
        "name_hi": "कृषि निदेशालय, गुजरात सरकार (कृषि भवन)",
        "description_i18n": {
            "en": "Official Gujarat state agricultural department portal for advisories, district offices, and farmer schemes.",
            "gu": "ખેતી સલાહ, જિલ્લા કચેરીઓ અને યોજનાઓ માટે ગુજરાત સરકારની અધિકૃત કૃષિ કચેરી.",
            "hi": "कृषि सलाह, जिला कार्यालयों और योजनाओं हेतु गुजरात सरकार का आधिकारिक कृषि विभाग।",
        },
        "address": "Krishi Bhavan, Sector 10-A, Gandhinagar, Gujarat",
        "latitude": 23.2230,
        "longitude": 72.6520,
        "official_url": "https://dag.gujarat.gov.in/",
        "source_tag": "VERIFIED_STATIC",
    },
    {
        "district_slug": "rajkot",
        "resource_type": "govt_office",
        "name_en": "District Agriculture Office, Rajkot (Reference Listing)",
        "name_gu": "જિલ્લા ખેતીવાડી અધિકારી કચેરી, રાજકોટ",
        "name_hi": "जिला कृषि अधिकारी कार्यालय, राजकोट",
        "description_i18n": {
            "en": "District-level office supporting Gujarat agricultural schemes, subsidy verification, and crop advisories.",
            "gu": "જિલ્લા સ્તરે યોજનાઓ, સબસિડી ચકાસણી અને ખેતી માર્ગદર્શન માટે કચેરી.",
            "hi": "जिला स्तर पर सरकारी योजनाओं व सब्सिडी सत्यापन हेतु कृषि कार्यालय।",
        },
        "address": "Rajkot District, Gujarat (verify room/timings via dag.gujarat.gov.in)",
        "latitude": 22.3010,
        "longitude": 70.7995,
        "official_url": "https://dag.gujarat.gov.in/",
        "source_tag": "VERIFIED_STATIC",
    },
    {
        "district_slug": "rajkot",
        "resource_type": "warehouse_cold_storage",
        "name_en": "Rajkot Agri-Warehouse Hub (Demo Listing)",
        "name_gu": "રાજકોટ એગ્રી-વેરહાઉસ હબ (ડેમો યાદી)",
        "name_hi": "राजकोट एग्री-वेयरहाउस हब (डेमो सूची)",
        "description_i18n": {
            "en": "Sample dry warehouse listing for groundnut, cotton, wheat, cumin, and castor. Confirm availability directly.",
            "gu": "મગફળી, કપાસ, ઘઉં, જીરું અને એરંડા માટે નમૂનારૂપ ગોડાઉન યાદી.",
            "hi": "मूंगफली, कपास, गेहूं, जीरा व अरंडी हेतु नमूना गोदाम सूची।",
        },
        "address": "Rajkot Highway Zone, Gujarat (Demo)",
        "latitude": 22.3180,
        "longitude": 70.8580,
        "source_tag": "DEMO_SNAPSHOT",
    },
]

STORAGE_FACILITIES = [
    ("rajkot", "Rajkot Agri-Warehouse Hub (Demo)", "રાજકોટ એગ્રી-વેરહાઉસ હબ (ડેમો)", "राजकोट एग्री-वेयरहाउस हब (डेमो)", "warehouse", 22.3180, 70.8580, 8000, 14.0, ["groundnut", "cotton", "wheat", "cumin", "castor"]),
    ("rajkot", "Gondal Spice & Oilseed Cold Storage (Demo)", "ગોંડલ મસાલા અને તેલીબિયાં કોલ્ડ સ્ટોરેજ (ડેમો)", "गोंडल मसाला व तिलहन कोल्ड स्टोरेज (डेमो)", "cold_storage", 21.9550, 70.8050, 5000, 48.0, ["cumin", "groundnut"]),
    ("junagadh", "Junagadh WDRA Godown (Demo)", "જૂનાગઢ WDRA ગોડાઉન (ડેમો)", "जूनागढ़ WDRA गोदाम (डेमो)", "wdra_godown", 21.5310, 70.4800, 6500, 12.5, ["groundnut", "wheat", "cotton"]),
    ("jamnagar", "Hapa Cooperative Godown (Demo)", "હાપા સહકારી ગોડાઉન (ડેમો)", "हापा सहकारी गोदाम (डेमो)", "coop_godown", 22.4320, 70.1120, 4500, 11.0, ["groundnut", "cotton", "castor", "bajra"]),
]

BUYERS = [
    ("rajkot", "Saurashtra Farmers Producer Co. (Demo)", "સૌરાષ્ટ્ર ખેડૂત ઉત્પાદક કંપની (ડેમો)", "सौराष्ट्र किसान उत्पादक कंपनी (डेमो)", "fpo", ["groundnut", "cotton", "cumin"], 22.2850, 70.8100),
    ("rajkot", "Gondal Oil Mill Collective (Demo)", "ગોંડલ ઓઈલ મિલ કલેક્ટિવ (ડેમો)", "गोंडल ऑयल मिल कलेक्टिव (डेमो)", "processor", ["groundnut", "castor"], 21.9680, 70.7850),
    ("junagadh", "Sorath Cooperative Marketing Union (Demo)", "સોરઠ સહકારી માર્કેટિંગ સંઘ (ડેમો)", "सोरठ सहकारी विपणन संघ (डेमो)", "cooperative", ["groundnut", "wheat", "cotton"], 21.5200, 70.4610),
    ("morbi", "Morbi Agro Traders Collective (Demo)", "મોરબી એગ્રો ટ્રેડર્સ કલેક્ટિવ (ડેમો)", "मोरबी एग्रो ट्रेडर्स कलेक्टिव (डेमो)", "trader", ["cotton", "cumin", "castor"], 22.8090, 70.8480),
]


def seed_database(db: Session) -> None:
    """Idempotently seed Gujarat/Saurashtra reference tables and clearly labeled demo prices."""
    if db.query(District).count() > 0:
        return

    # 1. Districts
    dist_map: dict[str, District] = {}
    for d in DISTRICTS:
        obj = District(**d)
        db.add(obj)
        db.flush()
        dist_map[d["slug"]] = obj

    # 2. Crops & Profiles
    crop_map: dict[str, Crop] = {}
    for c in CROPS:
        prof = c["profile"]
        crop_obj = Crop(
            slug=c["slug"],
            name_en=c["name_en"],
            name_gu=c["name_gu"],
            name_hi=c["name_hi"],
            category=c["category"],
            duration_days_min=c["duration_days_min"],
            duration_days_max=c["duration_days_max"],
            primary_seasons=c["primary_seasons"],
            msp_inr_quintal=c["msp_inr_quintal"],
            msp_year=c["msp_year"],
            source_tag=DataSource.VERIFIED_STATIC.value,
        )
        db.add(crop_obj)
        db.flush()
        db.add(CropProfile(crop_id=crop_obj.id, region="Saurashtra", data_source=DataSource.VERIFIED_STATIC.value, **prof))
        crop_map[c["slug"]] = crop_obj

    # 3. Mandis
    mandi_objs: list[Mandi] = []
    for code, dslug, en, gu, hi, tal, lat, lng, mfee, comm, handling, phone in MANDIS:
        m = Mandi(
            external_code=code,
            district_id=dist_map[dslug].id,
            name_en=en,
            name_gu=gu,
            name_hi=hi,
            taluka=tal,
            latitude=lat,
            longitude=lng,
            market_fee_pct=mfee,
            commission_pct=comm,
            handling_inr_per_qtl=handling,
            operating_days=["Mon", "Tue", "Wed", "Thu", "Fri", "Sat"],
            is_enam_enabled=True,
            contact_phone=phone,
        )
        db.add(m)
        mandi_objs.append(m)
    db.flush()

    # 4. Clearly labeled DEMO_SNAPSHOT 400-day seasonal mandi price series
    rng = random.Random(2027)
    today = date.today()
    days_back = 400
    price_rows: list[MandiPrice] = []
    # Seed all mandis for groundnut/cotton/wheat/cumin; major mandis for remaining crops
    for m_idx, mandi in enumerate(mandi_objs):
        mandi_premium = 1.0 + ((m_idx % 5) - 2) * 0.018  # slight realistic spread across APMCs
        for c_cfg in CROPS:
            slug = c_cfg["slug"]
            if slug in ("bajra", "paddy", "maize", "castor") and m_idx >= 6:
                continue
            crop_obj = crop_map[slug]
            base = c_cfg["base_price_qtl"] * mandi_premium
            peak_m = c_cfg["season_peak_month"]
            vol = c_cfg["volatility"]
            level = base
            for offset in range(days_back, -1, -1):
                d = today - timedelta(days=offset)
                if d.weekday() == 6:  # Sundays closed in most APMCs
                    continue
                # Gentle seasonality + mean-reverting random walk
                seasonal = 1.0 - 0.07 * math.cos(2 * math.pi * ((d.month - peak_m) / 12.0))
                target = base * seasonal
                drift = 0.06 * (target - level)
                shock = rng.gauss(0, base * vol * 0.14)
                level = max(base * 0.72, min(base * 1.38, level + drift + shock))
                modal = round(level / 5.0) * 5.0
                spread = max(50.0, round(modal * rng.uniform(0.04, 0.09) / 5.0) * 5.0)
                min_p = max(500.0, modal - spread)
                max_p = modal + spread
                arrivals = round(max(12.0, rng.uniform(35.0, 260.0) * (1.4 if abs(d.month - peak_m) <= 1 else 0.75)), 1)
                price_rows.append(
                    MandiPrice(
                        mandi_id=mandi.id,
                        crop_id=crop_obj.id,
                        variety="FAQ / Standard",
                        price_date=d,
                        min_price_inr=min_p,
                        max_price_inr=max_p,
                        modal_price_inr=modal,
                        arrivals_tonnes=arrivals,
                        data_source=DataSource.DEMO_SNAPSHOT.value,
                    )
                )
    db.bulk_save_objects(price_rows)

    # 5. Diseases library
    for d in DISEASES:
        crop_obj = crop_map[d["crop"]]
        db.add(
            Disease(
                slug=d["slug"],
                crop_id=crop_obj.id,
                model_class_label=d["model_class_label"],
                name_en=d["name_en"],
                name_gu=d["name_gu"],
                name_hi=d["name_hi"],
                pathogen_type=d["pathogen_type"],
                severity_default=d["severity_default"],
                symptoms_i18n=d["symptoms_i18n"],
                prevention_i18n=d["prevention_i18n"],
                organic_remedies_i18n=d["organic_remedies_i18n"],
                chemical_guidance_i18n=d["chemical_guidance_i18n"],
                when_to_consult_kvk_i18n=d["when_to_consult_kvk_i18n"],
            )
        )

    # 6. Resources Directory
    for r in RESOURCES:
        d_slug = r.get("district_slug")
        db.add(
            Resource(
                district_id=dist_map[d_slug].id if d_slug else None,
                resource_type=r["resource_type"],
                name_en=r["name_en"],
                name_gu=r["name_gu"],
                name_hi=r["name_hi"],
                description_i18n=r.get("description_i18n", {}),
                eligibility_i18n=r.get("eligibility_i18n", {}),
                documents_i18n=r.get("documents_i18n", {}),
                address=r.get("address"),
                latitude=r.get("latitude"),
                longitude=r.get("longitude"),
                phone=r.get("phone"),
                official_url=r.get("official_url"),
                is_verified=(r["source_tag"] == "VERIFIED_STATIC"),
                source_tag=r["source_tag"],
                last_verified_date="2026-12-01",
            )
        )

    # 7. Storage Facilities & Buyers
    for dslug, en, gu, hi, ftype, lat, lng, cap, cost, scrops in STORAGE_FACILITIES:
        db.add(
            StorageFacility(
                district_id=dist_map[dslug].id,
                name_en=en,
                name_gu=gu,
                name_hi=hi,
                facility_type=ftype,
                latitude=lat,
                longitude=lng,
                capacity_mt=cap,
                cost_inr_per_qtl_month=cost,
                suitable_crops=scrops,
                verified_source="DEMO_SNAPSHOT",
            )
        )
    for dslug, en, gu, hi, btype, bcrops, lat, lng in BUYERS:
        db.add(
            Buyer(
                district_id=dist_map[dslug].id,
                name_en=en,
                name_gu=gu,
                name_hi=hi,
                buyer_type=btype,
                crops_bought=bcrops,
                latitude=lat,
                longitude=lng,
                verified_status="demo",
                notes_i18n={
                    "en": "Demo buyer directory entry. Verify rates & licenses directly before sale.",
                    "gu": "ડેમો ખરીદદાર યાદી. વેચાણ પહેલા ભાવ અને પરવાનો સીધો ચકાસો.",
                    "hi": "डेमो खरीदार सूची। बिक्री से पहले भाव व लाइसेंस सीधे जांचें।",
                },
            )
        )

    # 8. Optional demo farmer account (for easy judge walkthrough)
    demo_user = User(
        full_name="Rameshbhai Patel (Demo Farmer)",
        email="demo@khedutmitra.in",
        phone="9876543210",
        password_hash=hash_password("Demo@2027"),
        preferred_lang="gu",
        preferred_area_unit="bigha_saurashtra",
        preferred_price_unit="man_20kg",
        district_id=dist_map["rajkot"].id,
        role="farmer",
    )
    db.add(demo_user)
    db.flush()

    db.add(
        FarmerProfile(
            user_id=demo_user.id,
            district_id=dist_map["rajkot"].id,
            taluka="Gondal",
            village="Veraval (Shapar)",
            farming_experience_years=14,
            primary_crops=["groundnut", "cotton", "wheat"],
            preferred_lang="gu",
            preferred_area_unit="bigha_saurashtra",
            preferred_price_unit="man_20kg",
        )
    )

    # 9. Dedicated verified Government Schemes table
    schemes_seed = [
        {
            "slug": "ikhedut-gujarat",
            "scope": "gujarat",
            "category": "subsidy",
            "name_en": "iKhedut Portal (Gujarat Agriculture Subsidies)",
            "name_gu": "આઈ-ખેડૂત પોર્ટલ (ગુજરાત સરકાર સહાય)",
            "name_hi": "आई-खेडूत पोर्टल (गुजरात सरकारी सब्सिडी)",
            "description_i18n": {
                "en": "Unified Gujarat portal for subsidies on farm machinery, drip/micro-irrigation, certified seeds, storage godowns, and horticulture.",
                "gu": "ખેત ઓજારો, ટપક સિંચાઈ, પ્રમાણિત બિયારણ, ગોડાઉન અને બાગાયતી સહાય માટે ગુજરાત સરકારનું અધિકૃત પોર્ટલ.",
                "hi": "कृषि यंत्र, ड्रिप सिंचाई, प्रमाणित बीज, गोदाम और बागवानी सब्सिडी हेतु गुजरात का आधिकारिक पोर्टल।",
            },
            "benefit_summary_i18n": {
                "en": "Category-wise subsidy directly transferred via DBT after verification.",
                "gu": "ચકાસણી પછી DBT દ્વારા સીધી બેંક ખાતામાં સબસિડી.",
                "hi": "सत्यापन के बाद DBT से सीधे खाते में सब्सिडी।",
            },
            "eligibility_i18n": {
                "en": ["Gujarat resident farmer with valid 7/12 and 8-A land record."],
                "gu": ["માન્ય ૭/૧૨ અને ૮-અ રેકોર્ડ ધરાવતા ગુજરાતના ખેડૂત."],
                "hi": ["वैध 7/12 और 8-अ भूमि अभिलेख वाले गुजरात के किसान।"],
            },
            "documents_i18n": {
                "en": ["7/12 & 8-A extract", "Aadhaar Card", "Bank passbook", "Mobile number"],
                "gu": ["૭/૧૨ અને ૮-અ ઉતારો", "આધાર કાર્ડ", "બેંક પાસબુક", "મોબાઈલ નંબર"],
                "hi": ["7/12 एवं 8-अ नकल", "आधार कार्ड", "बैंक पासबुक", "मोबाइल नंबर"],
            },
            "official_url": "https://ikhedut.gujarat.gov.in/",
        },
        {
            "slug": "pm-kisan",
            "scope": "central",
            "category": "income_support",
            "name_en": "PM-KISAN Samman Nidhi",
            "name_gu": "પીએમ-કિસાન સન્માન નિધિ",
            "name_hi": "पीएम-किसान सम्मान निधि",
            "description_i18n": {
                "en": "Direct annual income support for eligible landholding farmer families across India.",
                "gu": "પાત્ર ખેડૂત પરિવારોને વર્ષે ₹૬,૦૦૦ (૩ હપ્તામાં) સીધી આર્થિક સહાય.",
                "hi": "पात्र किसान परिवारों को प्रति वर्ष ₹6,000 (3 किस्तों में) प्रत्यक्ष सहायता।",
            },
            "benefit_summary_i18n": {
                "en": "₹6,000 per year in three ₹2,000 installments.",
                "gu": "₹૨,૦૦૦ ના ૩ હપ્તામાં વર્ષે ₹૬,૦૦૦.",
                "hi": "₹2,000 की 3 किस्तों में प्रति वर्ष ₹6,000।",
            },
            "eligibility_i18n": {
                "en": ["Eligible landholding farmer families with completed e-KYC."],
                "gu": ["ઈ-કેવાયસી પૂર્ણ કરેલ પાત્ર જમીનધારક ખેડૂત પરિવારો."],
                "hi": ["ई-केवाईसी पूर्ण पात्र भूमिधारक किसान परिवार।"],
            },
            "documents_i18n": {
                "en": ["Aadhaar Card", "Land record", "Aadhaar-linked bank account"],
                "gu": ["આધાર કાર્ડ", "જમીન રેકોર્ડ", "આધાર લિંક બેંક ખાતું"],
                "hi": ["आधार कार्ड", "भूमि अभिलेख", "आधार लिंक बैंक खाता"],
            },
            "official_url": "https://pmkisan.gov.in/",
        },
        {
            "slug": "pmfby-insurance",
            "scope": "central",
            "category": "insurance",
            "name_en": "PMFBY (Pradhan Mantri Fasal Bima Yojana)",
            "name_gu": "પ્રધાનમંત્રી ફસલ બીમા યોજના",
            "name_hi": "प्रधानमंत्री फसल बीमा योजना",
            "description_i18n": {
                "en": "Crop insurance coverage against natural calamities, drought, flood, pests, and post-harvest losses.",
                "gu": "કુદરતી આપત્તિઓ, દુષ્કાળ, અતિવૃષ્ટિ અને જીવાતથી થતા નુકસાન સામે વીમા રક્ષણ.",
                "hi": "प्राकृतिक आपदा, सूखा, बाढ़ व कीट नुकसान के खिलाफ फसल बीमा सुरक्षा।",
            },
            "benefit_summary_i18n": {
                "en": "Low farmer premium: typically 2% Kharif, 1.5% Rabi, 5% commercial/horticulture (subject to active state notification).",
                "gu": "ઓછું પ્રીમિયમ: ખરીફ ૨%, રવિ ૧.૫%, વાણિજ્યિક પાક ૫% (રાજ્ય જાહેરાતને આધીન).",
                "hi": "कम प्रीमियम: खरीफ 2%, रबी 1.5%, वाणिज्यिक फसल 5% (राज्य अधिसूचना अनुसार)।",
            },
            "eligibility_i18n": {
                "en": ["Farmers cultivating notified crops in notified districts/blocks."],
                "gu": ["નોટિફાઇડ વિસ્તારમાં જાહેર પાક વાવતા ખેડૂતો."],
                "hi": ["अधिसूचित क्षेत्रों में अधिसूचित फसल उगाने वाले किसान।"],
            },
            "documents_i18n": {
                "en": ["Land extract", "Sowing certificate", "Aadhaar", "Bank passbook"],
                "gu": ["જમીન ઉતારો", "વાવેતર દાખલો", "આધાર", "બેંક પાસબુક"],
                "hi": ["भूमि अभिलेख", "बुवाई प्रमाणपत्र", "आधार", "बैंक पासबुक"],
            },
            "official_url": "https://pmfby.gov.in/",
        },
        {
            "slug": "kisan-credit-card",
            "scope": "central",
            "category": "credit",
            "name_en": "Kisan Credit Card (KCC)",
            "name_gu": "કિસાન ક્રેડિટ કાર્ડ (KCC)",
            "name_hi": "किसान क्रेडिट कार्ड (KCC)",
            "description_i18n": {
                "en": "Short-term affordable working capital loan for seeds, fertilizers, pesticides, labor, and post-harvest needs.",
                "gu": "બિયારણ, ખાતર, દવા અને ખેતી ખર્ચ માટે ઓછા વ્યાજદરનું ટૂંકા ગાળાનું ધિરાણ.",
                "hi": "बीज, खाद, दवा और खेती खर्च हेतु कम ब्याज पर अल्पकालिक कृषि ऋण।",
            },
            "benefit_summary_i18n": {
                "en": "Subsidized agricultural interest rate with timely-repayment incentive.",
                "gu": "સમયસર ચુકવણી પર વ્યાજ સહાયનો લાભ.",
                "hi": "समय पर भुगतान करने पर ब्याज सहायता का लाभ।",
            },
            "eligibility_i18n": {
                "en": ["Owner cultivators, tenant farmers, or SHG/JLG farmers via participating banks."],
                "gu": ["ખેડૂત ખાતેદારો અથવા બેંક નિયમો મુજબ પાત્ર ખેડૂતો."],
                "hi": ["भूमिधारक एवं बैंक नियमों अनुसार पात्र किसान।"],
            },
            "documents_i18n": {
                "en": ["KYC (Aadhaar/PAN)", "Land ownership / lease proof", "Passport photo"],
                "gu": ["આધાર/પાન", "જમીન પુરાવો", "પાસપોર્ટ ફોટો"],
                "hi": ["आधार/पैन", "भूमि प्रमाण", "पासपोर्ट फोटो"],
            },
            "official_url": "https://www.myscheme.gov.in/schemes/kcc",
        },
        {
            "slug": "soil-health-card",
            "scope": "central",
            "category": "subsidy",
            "name_en": "Soil Health Card Scheme",
            "name_gu": "સોઈલ હેલ્થ કાર્ડ યોજના",
            "name_hi": "मृदा स्वास्थ्य कार्ड योजना",
            "description_i18n": {
                "en": "Periodic soil testing across N, P, K, pH, EC, organic carbon, and micronutrients with crop-wise fertilizer advice.",
                "gu": "જમીનના પોષક તત્વોની તપાસ અને પાક મુજબ સંતુલિત ખાતર ભલામણ.",
                "hi": "मिट्टी के पोषक तत्वों की जांच और फसल-अनुसार संतुलित उर्वरक सलाह।",
            },
            "benefit_summary_i18n": {
                "en": "Reduces unnecessary fertilizer expense and improves soil fertility.",
                "gu": "બિનજરૂરી ખાતર ખર્ચ ઘટે છે અને જમીનની ફળદ્રુપતા વધે છે.",
                "hi": "अनावश्यक खाद खर्च कम होता है और उर्वरता बढ़ती है।",
            },
            "eligibility_i18n": {
                "en": ["Open to all farmers across India."],
                "gu": ["બધા ખેડૂતો માટે ઉપલબ્ધ."],
                "hi": ["सभी किसानों के लिए उपलब्ध।"],
            },
            "documents_i18n": {
                "en": ["Field soil sample", "Survey / plot detail"],
                "gu": ["ખેતરની માટીનો નમૂનો", "સર્વે નંબર"],
                "hi": ["खेत की मिट्टी का नमूना", "सर्वे नंबर"],
            },
            "official_url": "https://soilhealth.dac.gov.in/",
        },
    ]
    for s in schemes_seed:
        db.add(
            GovernmentScheme(
                **s,
                is_verified=True,
                source_tag=DataSource.VERIFIED_STATIC.value,
                last_verified_date="2026-12-01",
            )
        )

    farm = Farm(
        owner_id=demo_user.id,
        name="Gondal Road Farm",
        district_id=dist_map["rajkot"].id,
        taluka="Gondal",
        village="Veraval (Shapar)",
        latitude=22.14,
        longitude=70.79,
        area_hectares=2.428,  # ~15 Saurashtra bigha / 6 acres
        soil_type="medium_black",
        water_source="borewell",
        water_availability="medium",
    )
    db.add(farm)
    db.flush()

    plan = FarmPlan(
        owner_id=demo_user.id,
        farm_id=farm.id,
        crop_id=crop_map["groundnut"].id,
        title="Kharif Groundnut — Demo Plan",
        season="kharif",
        year=date.today().year,
        area_hectares=1.619,  # 10 Saurashtra bigha / 4 acres
        expected_yield_qtl_per_ha=20.0,
        expected_price_inr_per_qtl=6400.0,
        status="active",
        is_scenario=True,
        notes="Sample farm plan illustrating expense tracking & break-even analytics.",
    )
    db.add(plan)
    db.flush()

    sample_expenses = [
        ("seed", 14500.0, "Certified G-20 seed"),
        ("fertilizer", 9200.0, "DAP + Gypsum"),
        ("pesticide", 4800.0, "Preventive bio & pest spray"),
        ("labor", 16000.0, "Weeding & harvesting labor"),
        ("machinery_rent", 8500.0, "Tractor ploughing & seed drill"),
    ]
    for cat, amt, desc in sample_expenses:
        db.add(
            ExpenseEntry(
                owner_id=demo_user.id,
                farm_plan_id=plan.id,
                category=cat,
                amount_inr=amt,
                entry_date=today - timedelta(days=30),
                description=desc,
            )
        )

    db.add(
        Reminder(
            owner_id=demo_user.id,
            farm_plan_id=plan.id,
            title="Check soil moisture & scout groundnut lower leaves for Tikka spots",
            category="spray",
            due_date=today + timedelta(days=3),
            status="pending",
            notes="Morning inspection before 9 AM",
        )
    )
    db.add(
        Reminder(
            owner_id=demo_user.id,
            farm_plan_id=None,
            title="Review iKhedut subsidy window & soil testing sample prep",
            category="scheme_deadline",
            due_date=today + timedelta(days=10),
            status="pending",
        )
    )

    db.commit()

