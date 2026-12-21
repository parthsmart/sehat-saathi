"""Government scheme check: which schemes may apply, what to bring, and the cost if covered.

Safety rules for this module:
- Every rule below cites the official page it came from and the date it was checked. Nothing is
  written from memory; when a fact could not be confirmed from an official source it is left out.
- The result is always "may apply, confirm at ...", never "you are eligible". PM-JAY eligibility comes
  from being on the beneficiary list, not from income, so the app does not ask for income.
- A rupee figure after coverage is shown only for PM-JAY, from the stored official package rates,
  and only at hospitals that list PM-JAY. ESIC and CGHS get directions and documents, not a figure.
"""

from __future__ import annotations

from sqlalchemy.orm import Session, selectinload

from ..ml import cost_model
from ..models import City, Hospital, Procedure
from .geo import haversine_km
from .money import inr
from .suitability import can_suggest, pmjay_status

CHECKED = "2026-12-21"

SCHEMES = {
    "pmjay": {
        "name": "Ayushman Bharat PM-JAY", "name_hi": "आयुष्मान भारत PM-JAY",
        "covers": "Cashless treatment up to ₹5 lakh per family per year for hospital stays at empanelled hospitals.",
        "covers_hi": "सूचीबद्ध अस्पतालों में भर्ती इलाज पर प्रति परिवार प्रति वर्ष ₹5 लाख तक कैशलेस इलाज।",
        "who": "Families on the PM-JAY beneficiary list. Check your name with Aadhaar or ration card.",
        "who_hi": "PM-JAY लाभार्थी सूची में शामिल परिवार। आधार या राशन कार्ड से अपना नाम जांचें।",
        "documents": ["Aadhaar card", "Ayushman card (or ration card to look up your name)"],
        "documents_hi": ["आधार कार्ड", "आयुष्मान कार्ड (या नाम खोजने के लिए राशन कार्ड)"],
        "where": "Ask for the Ayushman / Arogya Mitra desk at an empanelled hospital.",
        "where_hi": "सूचीबद्ध अस्पताल में आयुष्मान / आरोग्य मित्र डेस्क पर पूछें।",
        "check_url": "https://beneficiary.nha.gov.in",
        "source_url": "https://pmjay.gov.in",
    },
    "vay_vandana": {
        "name": "Ayushman Vay Vandana (age 70+)", "name_hi": "आयुष्मान वय वंदना (70+ उम्र)",
        "covers": ("Up to ₹5 lakh a year for people aged 70 or more, whatever their income. If the family is already "
                   "under PM-JAY, the senior gets a separate top-up of up to ₹5 lakh for themselves."),
        "covers_hi": ("70 या उससे ज़्यादा उम्र के लोगों के लिए, आय चाहे जो हो, सालाना ₹5 लाख तक। अगर परिवार पहले से PM-JAY में है, "
                      "तो बुज़ुर्ग को अपने लिए ₹5 लाख तक का अलग टॉप-अप मिलता है।"),
        "who": "Any Indian citizen aged 70 or above (age is read from Aadhaar).",
        "who_hi": "70 या उससे ज़्यादा उम्र का कोई भी भारतीय नागरिक (उम्र आधार से ली जाती है)।",
        "documents": ["Aadhaar card (e-KYC is required)"],
        "documents_hi": ["आधार कार्ड (e-KYC ज़रूरी)"],
        "where": "Enrol on the Ayushman app or the beneficiary portal, then use the card at an empanelled hospital.",
        "where_hi": "आयुष्मान ऐप या लाभार्थी पोर्टल पर नामांकन करें, फिर सूचीबद्ध अस्पताल में कार्ड इस्तेमाल करें।",
        "check_url": "https://beneficiary.nha.gov.in",
        "source_url": "https://www.nha.gov.in/img/resources/English_FAQs_related_to_the_benefits_for_senior_citizens.pdf",
    },
    "esic": {
        "name": "ESIC (Employees' State Insurance)", "name_hi": "ESIC (कर्मचारी राज्य बीमा)",
        "covers": "Medical care for the insured worker and their family at ESI dispensaries and hospitals.",
        "covers_hi": "बीमित कर्मचारी और उनके परिवार के लिए ESI डिस्पेंसरी और अस्पतालों में इलाज।",
        "who": ("Employees of ESI-covered establishments earning up to ₹21,000 a month (₹25,000 for persons "
                "with disabilities)."),
        "who_hi": "ESI के दायरे वाले संस्थानों के कर्मचारी जिनकी मासिक आय ₹21,000 तक है (दिव्यांगों के लिए ₹25,000)।",
        "documents": ["ESIC e-Pehchan card or insurance number", "Aadhaar card"],
        "documents_hi": ["ESIC ई-पहचान कार्ड या बीमा संख्या", "आधार कार्ड"],
        "where": "Start at your ESI dispensary; it refers you to an ESI or tie-up hospital.",
        "where_hi": "अपनी ESI डिस्पेंसरी से शुरू करें; वह ESI या टाई-अप अस्पताल में भेजती है।",
        "check_url": "https://esic.gov.in",
        "source_url": "https://esic.gov.in/coverage",
    },
    "cghs": {
        "name": "CGHS (Central Government Health Scheme)", "name_hi": "CGHS (केंद्र सरकार स्वास्थ्य योजना)",
        "covers": "Treatment at CGHS wellness centres and empanelled hospitals for card holders and their families.",
        "covers_hi": "कार्डधारकों और उनके परिवार के लिए CGHS वेलनेस सेंटर और सूचीबद्ध अस्पतालों में इलाज।",
        "who": ("Serving and retired central government employees and their families who hold a CGHS card "
                "(serving employees in CGHS-covered cities)."),
        "who_hi": "CGHS कार्ड वाले सेवारत और सेवानिवृत्त केंद्र सरकार कर्मचारी और उनके परिवार।",
        "documents": ["CGHS card", "Referral from your CGHS wellness centre for planned treatment"],
        "documents_hi": ["CGHS कार्ड", "योजनाबद्ध इलाज के लिए CGHS वेलनेस सेंटर का रेफ़रल"],
        "where": "Go to your CGHS wellness centre first for a referral.",
        "where_hi": "रेफ़रल के लिए पहले अपने CGHS वेलनेस सेंटर जाएं।",
        "check_url": "https://cghs.mohfw.gov.in",
        "source_url": "https://cghs.mohfw.gov.in",
    },
}

# Names only: official pages for these could not be confirmed today, so no cover amounts or rules are given.
STATE_SCHEMES = {
    "Maharashtra": "Mahatma Jyotiba Phule Jan Arogya Yojana",
    "Tamil Nadu": "Chief Minister's Comprehensive Health Insurance Scheme",
    "Telangana": "Rajiv Aarogyasri",
    "Andhra Pradesh": "Aarogyasri",
    "West Bengal": "Swasthya Sathi",
    "Odisha": "Gopabandhu Jan Arogya Yojana",
    "Kerala": "Karunya Arogya Suraksha Padhathi (KASP)",
}

STATUS_TEXT = {
    "likely": ("Likely to apply: confirm before treatment.", "लागू होने की संभावना: इलाज से पहले पुष्टि करें।"),
    "check": ("May apply: check your name.", "लागू हो सकती है: अपना नाम जांचें।"),
    "unlikely": ("Probably does not apply from what you told us.", "आपकी जानकारी के अनुसार शायद लागू नहीं।"),
}


def _scheme(key: str, status: str, reason: str, reason_hi: str) -> dict:
    s = SCHEMES[key]
    return {"id": key, **s, "status": status, "status_text": STATUS_TEXT[status][0],
            "status_text_hi": STATUS_TEXT[status][1], "reason": reason, "reason_hi": reason_hi, "checked_on": CHECKED}


def check(db: Session, *, age: int | None = None, ayushman_card: str = "not_sure", esic: bool = False,
          cghs: bool = False, state: str | None = None, city: str | None = None, procedure_code: str | None = None,
          lat: float | None = None, lng: float | None = None, hospital_category: str = "private",
          limit: int = 5) -> dict:
    """ayushman_card: 'yes' | 'no' | 'not_sure'."""
    c = db.query(City).filter(City.name.ilike(city)).first() if city else None
    if c:
        state = state or c.state
        if lat is None:
            lat, lng = c.lat, c.lng

    senior = age is not None and age >= 70
    out = []
    if ayushman_card == "yes":
        out.append(_scheme("pmjay", "likely", "You said the family has an Ayushman card.",
                           "आपने बताया कि परिवार के पास आयुष्मान कार्ड है।"))
    else:
        out.append(_scheme("pmjay", "check",
                           "PM-JAY depends on being on the beneficiary list, not on income. It takes two minutes to check.",
                           "PM-JAY लाभार्थी सूची पर निर्भर है, आय पर नहीं। जांचने में दो मिनट लगते हैं।"))
    if senior:
        out.append(_scheme("vay_vandana", "likely", "The patient is 70 or older, so income does not matter.",
                           "मरीज़ 70 या उससे ज़्यादा उम्र का है, इसलिए आय मायने नहीं रखती।"))
    if esic:
        out.append(_scheme("esic", "likely", "You said the patient or a family earner is insured under ESIC.",
                           "आपने बताया कि मरीज़ या परिवार का कमाने वाला ESIC में बीमित है।"))
    if cghs:
        out.append(_scheme("cghs", "likely", "You said the family holds a CGHS card.",
                           "आपने बताया कि परिवार के पास CGHS कार्ड है।"))

    state_scheme = None
    if state and state in STATE_SCHEMES:
        state_scheme = {
            "state": state, "name": STATE_SCHEMES[state],
            "text": (f"{state} also runs {STATE_SCHEMES[state]}. Ask the hospital's scheme desk or the state health "
                     "department whether you qualify."),
            "text_hi": (f"{state} में {STATE_SCHEMES[state]} योजना भी है। अस्पताल की योजना डेस्क या राज्य स्वास्थ्य विभाग से "
                        "पूछें कि क्या आप पात्र हैं।"),
            "checked_on": CHECKED,
        }

    coverage = _pmjay_coverage(db, procedure_code, c, lat, lng, hospital_category, limit,
                               covered_likely=ayushman_card == "yes" or senior) if procedure_code else None
    return {
        "schemes": out,
        "state_scheme": state_scheme,
        "coverage": coverage,
        "disclaimer": ("This is a guide, not a decision on eligibility. Only the scheme can confirm cover. "
                       "Never pay anyone to get a scheme card."),
        "disclaimer_hi": "यह केवल मार्गदर्शन है, पात्रता का फ़ैसला नहीं। कवर की पुष्टि सिर्फ़ योजना ही कर सकती है। "
                         "योजना कार्ड के लिए किसी को पैसे न दें।",
        "checked_on": CHECKED,
    }


def _pmjay_coverage(db: Session, code: str, city: City | None, lat, lng, hospital_category: str, limit: int,
                    covered_likely: bool) -> dict | None:
    proc = db.get(Procedure, code)
    if proc is None:
        return None
    tier = city.tier if city else 2
    est = cost_model.estimate(db, proc.code, city_tier=tier, hospital_category=hospital_category)
    without = est["total_with_likely_extras"]
    pk = cost_model.pmjay_package(proc, tier)

    hospitals = []
    if lat is not None:
        rows = db.query(Hospital).options(selectinload(Hospital.city)).filter(Hospital.accepts_pmjay.is_(True)).all()
        rows = [h for h in rows if proc.category in ("consultation", "diagnostic") or proc.specialty in h.specialties]
        rows = [h for h in rows if can_suggest(h, proc)]
        near = sorted(((haversine_km(lat, lng, h.lat, h.lng), h) for h in rows), key=lambda t: t[0])[:limit]
        hospitals = [{"id": h.id, "name": h.name, "city": h.city.name, "category": h.category,
                      "distance_km": round(d, 1), "source": h.source, **pmjay_status(h)} for d, h in near]

    if pk is None:
        return {
            "procedure": {"code": proc.code, "name": proc.name, "name_hi": proc.name_hi},
            "in_pmjay_package_list": False,
            "if_not_covered": without,
            "if_covered": None,
            "text": "We don't have a PM-JAY package for this treatment. Ask the hospital's Ayushman desk.",
            "text_hi": "इस इलाज के लिए हमारे पास PM-JAY पैकेज नहीं है। अस्पताल की आयुष्मान डेस्क से पूछें।",
            "nearby_pmjay_hospitals": hospitals,
        }
    return {
        "procedure": {"code": proc.code, "name": proc.name, "name_hi": proc.name_hi},
        "in_pmjay_package_list": True,
        "package": pk,
        "covered_likely": covered_likely,
        "if_not_covered": without,
        "if_covered": {"treatment": 0,
                       "note": "The scheme pays the hospital the package rate. Travel, food and stay for the family "
                               "are still yours.",
                       "note_hi": "योजना अस्पताल को पैकेज दर देती है। परिवार का आना-जाना, खाना और ठहरना आपका ही खर्च है।"},
        "text": (f"If covered, PM-JAY pays the hospital {inr(pk['total'])} for this package, so the treatment "
                 f"itself should cost you nothing. Without cover, expect about {inr(without['typical'])}."),
        "text_hi": (f"कवर होने पर PM-JAY इस पैकेज के लिए अस्पताल को {inr(pk['total'])} देता है, इसलिए इलाज का खर्च आपको नहीं "
                    f"देना चाहिए। कवर के बिना लगभग {inr(without['typical'])} का अनुमान है।"),
        "nearby_pmjay_hospitals": hospitals,
        "hospitals_note": ("PM-JAY listing in our data is an assumption (public hospitals take it), not the official list. "
                           "Confirm empanelment with the hospital or on pmjay.gov.in before you travel."),
        "hospitals_note_hi": "हमारे डेटा में PM-JAY सूची एक अनुमान है (सरकारी अस्पताल इसे लेते हैं), आधिकारिक सूची नहीं। जाने से पहले अस्पताल या pmjay.gov.in पर पुष्टि करें।",
    }
