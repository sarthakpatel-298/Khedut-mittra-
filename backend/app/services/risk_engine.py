from __future__ import annotations

from typing import Any

from app.core.provenance import DataSource
from app.db.models import WeatherObservation


def evaluate_weather_risks(
    observations: list[WeatherObservation], data_source: DataSource
) -> list[dict[str, Any]]:
    """Deterministic agronomic risk rules over 7-day forecast weather."""
    alerts: list[dict[str, Any]] = []
    if not observations:
        return alerts

    max_rain = max(o.rainfall_mm for o in observations)
    max_temp = max(o.temp_max_c for o in observations)
    min_temp = min(o.temp_min_c for o in observations)
    max_hum = max(o.humidity_pct for o in observations)
    max_wind = max(o.wind_kmph for o in observations)

    if max_rain >= 30.0:
        alerts.append(
            {
                "alert_type": "heavy_rain",
                "severity": "critical" if max_rain >= 60 else "warning",
                "metric": f"{max_rain:.1f} mm/day",
                "title": {
                    "en": "Heavy Rainfall Alert",
                    "gu": "ભારે વરસાદની ચેતવણી",
                    "hi": "भारी वर्षा चेतावनी",
                },
                "message": {
                    "en": f"Forecast shows up to {max_rain:.1f} mm rain in the next 7 days. Risk of waterlogging in black cotton/groundnut soils.",
                    "gu": f"આગામી ૭ દિવસમાં {max_rain:.1f} મિમી સુધી વરસાદની શક્યતા. કાળી જમીનમાં પાણી ભરાવાનું જોખમ.",
                    "hi": f"अगले 7 दिनों में {max_rain:.1f} मिमी तक वर्षा संभव। काली मिट्टी में जलभराव का जोखिम।",
                },
                "action": {
                    "en": "Clear drainage channels, pause irrigation & chemical sprays, and protect harvested produce.",
                    "gu": "નિતાર નાળા સાફ રાખો, પિયત/છંટકાવ મુલતવી રાખો અને કાપણી કરેલ પાકને ઢાંકો.",
                    "hi": "जल निकासी नालियां साफ करें, सिंचाई व स्प्रे रोकें और कटी उपज सुरक्षित रखें।",
                },
                "source_tag": data_source.value,
            }
        )
    elif max_rain >= 10.0:
        alerts.append(
            {
                "alert_type": "moderate_rain",
                "severity": "advisory",
                "metric": f"{max_rain:.1f} mm/day",
                "title": {
                    "en": "Light-to-Moderate Rain Expected",
                    "gu": "હળવાથી મધ્યમ વરસાદની શક્યતા",
                    "hi": "हल्की से मध्यम बारिश की संभावना",
                },
                "message": {
                    "en": f"Expected rain up to {max_rain:.1f} mm. Adjust irrigation and plan fertilizer application accordingly.",
                    "gu": f"{max_rain:.1f} મિમી સુધી વરસાદ સંભવિત. તે મુજબ પિયત અને ખાતરનું આયોજન કરો.",
                    "hi": f"{max_rain:.1f} मिमी तक वर्षा संभव। सिंचाई और खाद की योजना उसी अनुसार बनाएं।",
                },
                "action": {
                    "en": "Delay pesticide spraying if rain probability is high to avoid wash-off.",
                    "gu": "વરસાદની શક્યતા હોય ત્યારે દવા છંટકાવ ટાળો.",
                    "hi": "बारिश के दौरान कीटनाशक छिड़काव से बचें।",
                },
                "source_tag": data_source.value,
            }
        )

    if max_temp >= 38.0:
        alerts.append(
            {
                "alert_type": "heatwave",
                "severity": "warning" if max_temp >= 41.0 else "advisory",
                "metric": f"{max_temp:.1f} °C",
                "title": {
                    "en": "High Temperature / Heat Stress",
                    "gu": "વધુ તાપમાન / ગરમીનું જોખમ",
                    "hi": "उच्च तापमान / गर्मी का तनाव",
                },
                "message": {
                    "en": f"Daytime temperature may reach {max_temp:.1f} °C. Higher evapotranspiration and flower drop risk.",
                    "gu": f"દિવસનું તાપમાન {max_temp:.1f} °C સુધી જઈ શકે છે. પાકને વધુ પાણીની જરૂર પડી શકે.",
                    "hi": f"दिन का तापमान {max_temp:.1f} °C तक पहुंच सकता है। नमी की कमी का खतरा।",
                },
                "action": {
                    "en": "Irrigate during early morning or evening hours and mulch where feasible.",
                    "gu": "સવારે વહેલા અથવા સાંજે પિયત આપો અને શક્ય હોય તો મલ્ચિંગ કરો.",
                    "hi": "सुबह जल्दी या शाम को सिंचाई करें और संभव हो तो मल्चिंग अपनाएं।",
                },
                "source_tag": data_source.value,
            }
        )

    if min_temp <= 11.0:
        alerts.append(
            {
                "alert_type": "cold_watch",
                "severity": "warning" if min_temp <= 8.0 else "advisory",
                "metric": f"{min_temp:.1f} °C",
                "title": {
                    "en": "Low Night Temperature Watch",
                    "gu": "રાત્રે ઠંડી વધવાની શક્યતા",
                    "hi": "रात में कम तापमान की चेतावनी",
                },
                "message": {
                    "en": f"Minimum temp may drop to {min_temp:.1f} °C. Sensitive rabi crops (cumin) need monitoring.",
                    "gu": f"લઘુત્તમ તાપમાન {min_temp:.1f} °C સુધી નીચે જઈ શકે. જીરું જેવા પાકનું ધ્યાન રાખો.",
                    "hi": f"न्यूनतम तापमान {min_temp:.1f} °C तक गिर सकता है। जीरा जैसी फसलों की निगरानी रखें।",
                },
                "action": {
                    "en": "Provide light evening irrigation if frost-like cold develops.",
                    "gu": "વધુ ઠંડી/ધુમ્મસમાં સાંજે હળવું પિયત આપવું મદદરૂપ થાય છે.",
                    "hi": "अधिक ठंड या पाले में शाम की हल्की सिंचाई सहायक होती है।",
                },
                "source_tag": data_source.value,
            }
        )

    if max_hum >= 78.0:
        alerts.append(
            {
                "alert_type": "high_humidity_fungal",
                "severity": "advisory",
                "metric": f"{max_hum:.0f}% RH",
                "title": {
                    "en": "Fungal Disease Watch (High Humidity)",
                    "gu": "ફૂગજન્ય રોગોનું જોખમ (વધુ ભેજ)",
                    "hi": "फफूंद रोग जोखिम (अधिक नमी)",
                },
                "message": {
                    "en": f"Humidity reaches {max_hum:.0f}%. Favorable conditions for Groundnut Tikka spot, Cumin blight, or Paddy blast.",
                    "gu": f"ભેજ {max_hum:.0f}% સુધી રહેશે. મગફળીમાં ટીક્કા, જીરામાં કાળીયો કે ડાંગરમાં બ્લાસ્ટ માટે અનુકૂળ.",
                    "hi": f"नमी {max_hum:.0f}% तक रहेगी। मूंगफली टिक्का, जीरा झुलसा व धान ब्लास्ट का खतरा।",
                },
                "action": {
                    "en": "Scout lower leaves in the morning and photograph any suspicious spots.",
                    "gu": "સવારે નીચલા પાન તપાસો અને શંકાસ્પદ ડાઘનો ફોટો પાડીને ચકાસો.",
                    "hi": "सुबह निचली पत्तियों की जांच करें और धब्बे दिखने पर फोटो लेकर जांचें।",
                },
                "source_tag": data_source.value,
            }
        )

    if max_wind >= 32.0:
        alerts.append(
            {
                "alert_type": "strong_wind",
                "severity": "advisory",
                "metric": f"{max_wind:.0f} km/h",
                "title": {
                    "en": "Strong Wind Advisory",
                    "gu": "તેજ પવનની સલાહ",
                    "hi": "तेज हवा की सलाह",
                },
                "message": {
                    "en": f"Wind gusts may reach {max_wind:.0f} km/h. Avoid spraying during peak winds to prevent drift.",
                    "gu": f"પવનની ઝડપ {max_wind:.0f} કિમી/કલાક સુધી. છંટકાવ ટાળો.",
                    "hi": f"हवा की गति {max_wind:.0f} किमी/घंटा तक। छिड़काव से बचें।",
                },
                "action": {
                    "en": "Spray only during calm morning hours and secure tarpaulins/shade nets.",
                    "gu": "શાંત સવારમાં જ છંટકાવ કરો અને તાડપત્રી સુરક્ષિત બાંધો.",
                    "hi": "शांत सुबह में ही स्प्रे करें और तिरपाल सुरक्षित बांधें।",
                },
                "source_tag": data_source.value,
            }
        )

    total_rain = sum(o.rainfall_mm for o in observations)
    max_rain_prob = max(o.rain_probability_pct for o in observations)
    min_hum = min(o.humidity_pct for o in observations)

    # Dry conditions / moisture stress watch
    if total_rain < 2.0 and max_temp >= 30.0 and min_hum <= 48.0:
        alerts.append(
            {
                "alert_type": "dry_conditions",
                "category": "weather",
                "severity": "advisory",
                "metric": f"{total_rain:.1f} mm / 7d",
                "title": {
                    "en": "Dry Conditions / Soil Moisture Watch",
                    "gu": "સૂકું હવામાન / ભેજની અછત",
                    "hi": "शुष्क मौसम / नमी की कमी",
                },
                "message": {
                    "en": f"Very low rainfall ({total_rain:.1f} mm over 7 days) with warm daytime conditions. Non-irrigated crops may face moisture stress.",
                    "gu": f"આગામી ૭ દિવસમાં ખૂબ ઓછો વરસાદ ({total_rain:.1f} મિમી). બિન-પિયત પાકમાં ભેજ ઘટવાનું જોખમ.",
                    "hi": f"अगले 7 दिनों में बहुत कम बारिश ({total_rain:.1f} मिमी)। असिंचित फसलों में नमी की कमी का जोखिम।",
                },
                "action": {
                    "en": "Schedule light critical-stage irrigation (drip/furrow) during morning/evening and conserve soil moisture with mulching.",
                    "gu": "સવારે કે સાંજે હળવું પિયત આપો અને શક્ય હોય તો મલ્ચિંગ કરીને ભેજ જાળવો.",
                    "hi": "सुबह या शाम को हल्की सिंचाई करें और मल्चिंग द्वारा नमी बचाएं।",
                },
                "source_tag": data_source.value,
            }
        )

    # Harvesting-related risk alert
    if max_rain >= 8.0 or max_rain_prob >= 45.0:
        alerts.append(
            {
                "alert_type": "harvest_risk",
                "category": "harvest",
                "severity": "warning" if max_rain >= 20.0 else "advisory",
                "metric": f"{max_rain_prob:.0f}% rain prob.",
                "title": {
                    "en": "Harvesting & Post-Harvest Risk",
                    "gu": "કાપણી અને સંગ્રહ જોખમ",
                    "hi": "कटाई एवं भंडारण जोखिम",
                },
                "message": {
                    "en": f"Rain probability reaches {max_rain_prob:.0f}% (up to {max_rain:.1f} mm). Wet harvest increases fungal/aflatoxin risk in groundnut & cumin.",
                    "gu": f"વરસાદની શક્યતા {max_rain_prob:.0f}% છે. ભીના પાકથી મગફળી/જીરામાં ફૂગ અને ગુણવત્તા ઘટવાનું જોખમ.",
                    "hi": f"बारिश की संभावना {max_rain_prob:.0f}% है। गीली फसल से मूंगफली व जीरे में फफूंद का जोखिम बढ़ता है।",
                },
                "action": {
                    "en": "Postpone threshing or open drying, cover cut bundles with waterproof tarpaulins, and move dry produce to raised storage.",
                    "gu": "ખળામાં સૂકવણી/થ્રેસિંગ મુલતવી રાખો, કાપેલો પાક તાડપત્રીથી ઢાંકો અને ઊંચી જગ્યાએ સંગ્રહ કરો.",
                    "hi": "खुली सुखाई/थ्रेशिंग टालें, कटी उपज को तिरपाल से ढकें और सूखे स्थान पर रखें।",
                },
                "source_tag": data_source.value,
            }
        )

    if not alerts:
        alerts.append(
            {
                "alert_type": "favorable",
                "severity": "info",
                "metric": "Normal",
                "title": {
                    "en": "Favorable Weather Conditions",
                    "gu": "ખેતી માટે સાનુકૂળ હવામાન",
                    "hi": "खेती के लिए अनुकूल मौसम",
                },
                "message": {
                    "en": "No major weather extremes detected for the next 7 days.",
                    "gu": "આગામી ૭ દિવસમાં કોઈ મોટી હવામાન ચેતવણી નથી.",
                    "hi": "अगले 7 दिनों में कोई प्रमुख मौसमी खतरा नहीं है।",
                },
                "action": {
                    "en": "Good window for routine field scouting, weeding, and planned nutrition.",
                    "gu": "નિયમિત ખેતર નિરીક્ષણ, નીંદામણ અને ખાતર માટે યોગ્ય સમય.",
                    "hi": "नियमित निगरानी, निराई और खाद प्रबंधन के लिए अच्छा समय।",
                },
                "source_tag": data_source.value,
            }
        )

    return alerts

