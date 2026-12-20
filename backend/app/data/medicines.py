"""Medicine reference data for Sehat Saathi (written fresh for this project).

Generic prices are the official Jan Aushadhi MRPs where the list has the same salt and strength
(see JAN_AUSHADHI); the rest, and all brand prices, are INDICATIVE rough per-10-unit figures.
Real brand prices vary by pharmacy, pack and month, so the UI labels each price with its source.

`cls` groups medicines that do the same job. Two different medicines from the same class on one
list usually means a duplicate, which is the most common real-world prescription mix-up.
Brand names are only search aliases so people can type what is printed on their strip.
"""

PRICE_BASIS = "Indicative synthetic price per 10 units, for demonstration. Check the real price at your pharmacy or Jan Aushadhi Kendra."
PRICE_BASIS_HI = "उदाहरण के लिए अनुमानित (सिंथेटिक) कीमत, प्रति 10 यूनिट। असली कीमत अपनी फ़ार्मेसी या जन औषधि केंद्र पर पूछें।"
PRICE_BASIS_JA = ("Generic price: official Jan Aushadhi MRP (per 10 units, from the government list). "
                  "Brand price is an indicative estimate; check it at your pharmacy.")
PRICE_BASIS_JA_HI = ("जेनेरिक कीमत: जन औषधि की सरकारी MRP (प्रति 10 यूनिट, सरकारी सूची से)। "
                     "ब्रांड की कीमत अनुमानित है; अपनी फ़ार्मेसी पर पूछें।")

# id, salt, salt_hi, strength, form, cls, purpose_en, purpose_hi, brands, brand_price, generic_price
_ROWS = [
    ("telmisartan-40", "Telmisartan", "टेल्मिसार्टन", "40 mg", "tablet", "arb", "Blood pressure", "ब्लड प्रेशर", ["Telma", "Telmikind", "Telsar"], 120, 25),
    ("losartan-50", "Losartan", "लोसार्टन", "50 mg", "tablet", "arb", "Blood pressure", "ब्लड प्रेशर", ["Losar", "Repace", "Losacar"], 70, 15),
    ("amlodipine-5", "Amlodipine", "एम्लोडिपिन", "5 mg", "tablet", "ccb", "Blood pressure", "ब्लड प्रेशर", ["Amlong", "Stamlo", "Amlokind"], 40, 8),
    ("ramipril-5", "Ramipril", "रैमिप्रिल", "5 mg", "tablet", "acei", "Blood pressure, heart", "ब्लड प्रेशर, दिल", ["Cardace", "Ramistar"], 110, 22),
    ("metoprolol-50", "Metoprolol", "मेटोप्रोलोल", "50 mg", "tablet", "beta_blocker", "Blood pressure, heart rate", "ब्लड प्रेशर, धड़कन", ["Metolar", "Betaloc", "Starpress"], 60, 14),
    ("spironolactone-25", "Spironolactone", "स्पिरोनोलैक्टोन", "25 mg", "tablet", "k_sparing", "Fluid, heart, BP", "सूजन, दिल, बीपी", ["Aldactone"], 45, 12),
    ("furosemide-40", "Furosemide", "फ्यूरोसेमाइड", "40 mg", "tablet", "loop_diuretic", "Swelling, fluid", "सूजन, पानी", ["Lasix", "Frusenex"], 15, 5),
    ("metformin-500", "Metformin", "मेटफॉर्मिन", "500 mg", "tablet", "biguanide", "Diabetes", "डायबिटीज़", ["Glycomet", "Glyciphage", "Obimet"], 30, 7),
    ("glimepiride-1", "Glimepiride", "ग्लिमेपिराइड", "1 mg", "tablet", "sulfonylurea", "Diabetes", "डायबिटीज़", ["Amaryl", "Glimy", "Gemer"], 90, 12),
    ("gliclazide-80", "Gliclazide", "ग्लिक्लाज़ाइड", "80 mg", "tablet", "sulfonylurea", "Diabetes", "डायबिटीज़", ["Diamicron", "Reclide"], 85, 15),
    ("sitagliptin-100", "Sitagliptin", "सिटाग्लिप्टिन", "100 mg", "tablet", "dpp4", "Diabetes", "डायबिटीज़", ["Januvia", "Istavel", "Zita"], 180, 60),
    ("atorvastatin-10", "Atorvastatin", "एटोरवास्टेटिन", "10 mg", "tablet", "statin", "Cholesterol", "कोलेस्ट्रॉल", ["Atorva", "Lipitor", "Storvas"], 95, 12),
    ("rosuvastatin-10", "Rosuvastatin", "रोसुवास्टेटिन", "10 mg", "tablet", "statin", "Cholesterol", "कोलेस्ट्रॉल", ["Rosuvas", "Rozavel", "Crestor"], 150, 20),
    ("aspirin-75", "Aspirin (low dose)", "एस्पिरिन (कम डोज़)", "75 mg", "tablet", "antiplatelet_asa", "Prevents blood clots", "खून के थक्के से बचाव", ["Ecosprin", "Loprin", "Disprin CV"], 6, 3),
    ("clopidogrel-75", "Clopidogrel", "क्लोपिडोग्रेल", "75 mg", "tablet", "antiplatelet_p2y12", "Prevents blood clots", "खून के थक्के से बचाव", ["Clopivas", "Plavix", "Deplatt"], 90, 15),
    ("levothyroxine-50", "Levothyroxine", "लेवोथायरोक्सिन", "50 mcg", "tablet", "thyroid", "Thyroid", "थायरॉइड", ["Thyronorm", "Eltroxin", "Thyrox"], 20, 10),
    ("pantoprazole-40", "Pantoprazole", "पैंटोप्राज़ोल", "40 mg", "tablet", "ppi", "Acidity", "एसिडिटी", ["Pan", "Pantocid", "Pantop"], 150, 15),
    ("omeprazole-20", "Omeprazole", "ओमेप्राज़ोल", "20 mg", "capsule", "ppi", "Acidity", "एसिडिटी", ["Omez", "Ocid"], 60, 10),
    ("paracetamol-500", "Paracetamol", "पैरासिटामोल", "500 mg", "tablet", "paracetamol", "Fever, pain", "बुखार, दर्द", ["Crocin", "Dolo", "Calpol"], 20, 6),
    ("ibuprofen-400", "Ibuprofen", "आइबुप्रोफेन", "400 mg", "tablet", "nsaid", "Pain, swelling", "दर्द, सूजन", ["Brufen", "Ibugesic"], 25, 6),
    ("diclofenac-50", "Diclofenac", "डाइक्लोफेनाक", "50 mg", "tablet", "nsaid", "Pain, swelling", "दर्द, सूजन", ["Voveran", "Dynapar"], 30, 6),
    ("clarithromycin-500", "Clarithromycin", "क्लैरिथ्रोमाइसिन", "500 mg", "tablet", "macrolide", "Infection (antibiotic)", "इन्फेक्शन (एंटीबायोटिक)", ["Claribid", "Crixan"], 300, 90),
    ("azithromycin-500", "Azithromycin", "एज़िथ्रोमाइसिन", "500 mg", "tablet", "macrolide", "Infection (antibiotic)", "इन्फेक्शन (एंटीबायोटिक)", ["Azithral", "Azee", "Zithrox"], 240, 40),
    ("amoxicillin-500", "Amoxicillin", "एमोक्सिसिलिन", "500 mg", "capsule", "penicillin", "Infection (antibiotic)", "इन्फेक्शन (एंटीबायोटिक)", ["Mox", "Novamox"], 80, 25),
    ("calcium-500", "Calcium carbonate", "कैल्शियम कार्बोनेट", "500 mg", "tablet", "calcium", "Bones, calcium", "हड्डी, कैल्शियम", ["Shelcal", "Calcimax"], 70, 15),
    ("cetirizine-10", "Cetirizine", "सेटिरिज़िन", "10 mg", "tablet", "antihistamine", "Allergy", "एलर्जी", ["Cetzine", "Okacet", "Alerid"], 20, 4),
]

# Official Jan Aushadhi (PMBJP) MRPs, read from janaushadhi.gov.in "Product & MRP List" on 2026-12-21.
# id -> (Jan Aushadhi drug code, product name as listed, units per pack, MRP of that pack in Rs.)
# Medicines not here (no matching single-salt product and strength in the list) keep the indicative price.
JAN_AUSHADHI_AS_OF = "2026-12-21"
JAN_AUSHADHI_URL = "https://janaushadhi.gov.in/product-portfolio/product-mrp-list"
JAN_AUSHADHI = {
    "telmisartan-40": (300, "Telmisartan Tablets IP 40mg", 10, 12.38),
    "losartan-50": (289, "Losartan Tablets IP 50mg", 10, 12.47),
    "amlodipine-5": (264, "Amlodipine Tablets IP 5mg", 10, 5.68),
    "ramipril-5": (294, "Ramipril Tablets IP 5 mg", 10, 10.32),
    "spironolactone-25": (449, "Spironolactone Tablets IP 25 mg", 15, 20.63),
    "furosemide-40": (279, "Frusemide Tablets IP 40 mg", 10, 4.94),
    "metformin-500": (145, "Metformin Hydrochloride Tablets IP 500mg", 10, 6.81),
    "glimepiride-1": (137, "Glimepiride Tablets IP 1mg", 10, 4.54),
    "gliclazide-80": (136, "Gliclazide Tablets IP 80 mg", 10, 24.75),
    "sitagliptin-100": (1803, "Sitagliptin Phosphate Tablets IP 100mg", 10, 82.50),
    "atorvastatin-10": (266, "Atorvastatin Tablets IP 10mg", 10, 9.08),
    "rosuvastatin-10": (759, "Rosuvastatin Tablets IP 10mg", 15, 19.28),
    "clopidogrel-75": (269, "Clopidogrel Tablets IP 75mg", 10, 19.28),
    "levothyroxine-50": (1221, "Thyroxine Sodium Tablets IP 50mcg", 100, 55.65),
    "pantoprazole-40": (212, "Pantoprazole Gastro Resistant Tablets IP 40 mg", 10, 12.47),
    "omeprazole-20": (207, "Omeprazole Gastro-resistant Capsules IP 20 mg", 10, 10.21),
    "paracetamol-500": (23, "Paracetamol Tablets IP 500 mg", 10, 6.56),
    "ibuprofen-400": (16, "Ibuprofen Tablets IP 400 mg", 15, 9.08),
    "diclofenac-50": (11, "Diclofenac Gastro-Resistant Tablets IP 50 mg", 10, 5.68),
    "clarithromycin-500": (380, "Clarithromycin Tablets IP 500 mg", 4, 67.50),
    "azithromycin-500": (72, "Azithromycin Tablets IP 500 mg", 3, 39.38),
    "amoxicillin-500": (45, "Amoxycillin Capsules IP 500mg", 10, 36.09),
}


def _entry(r) -> dict:
    m = {"id": r[0], "salt": r[1], "salt_hi": r[2], "strength": r[3], "form": r[4], "cls": r[5],
         "purpose": r[6], "purpose_hi": r[7], "brands": r[8], "brand_price_per_10": r[9],
         "generic_price_per_10": r[10], "generic_source": "indicative", "jan_aushadhi": None}
    ja = JAN_AUSHADHI.get(r[0])
    if ja:
        code, name, units, mrp = ja
        m["generic_price_per_10"] = round(mrp / units * 10, 2)
        m["generic_source"] = "jan_aushadhi"
        m["jan_aushadhi"] = {"drug_code": code, "product": name, "pack": units, "mrp": mrp,
                             "as_of": JAN_AUSHADHI_AS_OF, "url": JAN_AUSHADHI_URL}
    return m


CATALOGUE = [_entry(r) for r in _ROWS]
BY_ID = {m["id"]: m for m in CATALOGUE}

# Class pairs (or class + class) with a known reason to check with a doctor or pharmacist.
# Wording rules: say "may", explain in plain words, never tell anyone to stop or change a dose.
# severity: "check" = worth asking about, "important" = ask before taking together.
INTERACTIONS = [
    ({"antiplatelet_asa"}, {"antiplatelet_p2y12"}, "check",
     "Often prescribed together on purpose after a heart problem or stent, but together they raise bleeding risk. Tell your doctor about black stools, blood in urine or unusual bruising.",
     "दिल की समस्या या स्टेंट के बाद अक्सर जानबूझकर साथ दी जाती हैं, पर साथ में खून बहने का खतरा बढ़ता है। काला मल, पेशाब में खून या असामान्य नील दिखे तो डॉक्टर को बताएं।"),
    ({"nsaid"}, {"antiplatelet_asa", "antiplatelet_p2y12"}, "important",
     "Painkillers like ibuprofen or diclofenac with a blood thinner may raise the risk of stomach bleeding.",
     "आइबुप्रोफेन या डाइक्लोफेनाक जैसी दर्द की दवा खून पतला करने वाली दवा के साथ पेट में खून बहने का खतरा बढ़ा सकती है।"),
    ({"nsaid"}, {"arb", "acei", "loop_diuretic"}, "important",
     "Regular painkillers like ibuprofen or diclofenac may weaken blood-pressure medicine and strain the kidneys.",
     "आइबुप्रोफेन या डाइक्लोफेनाक जैसी दर्द की दवा रोज़ लेने से बीपी की दवा का असर कम हो सकता है और किडनी पर ज़ोर पड़ सकता है।"),
    ({"arb"}, {"acei"}, "important",
     "Two medicines that act on the same blood-pressure pathway are rarely combined; together they may raise potassium and affect the kidneys.",
     "बीपी के एक ही रास्ते पर काम करने वाली दो दवाएं कम ही साथ दी जाती हैं; साथ में पोटैशियम बढ़ सकता है और किडनी पर असर हो सकता है।"),
    ({"arb", "acei"}, {"k_sparing"}, "important",
     "Together these may raise potassium in the blood. Your doctor may want a blood test.",
     "साथ में ये खून में पोटैशियम बढ़ा सकती हैं। डॉक्टर खून की जांच करवाना चाह सकते हैं।"),
    ({"statin"}, {"macrolide"}, "check",
     "Some antibiotics (especially clarithromycin) may raise statin levels and the chance of muscle pain. Mention your cholesterol medicine when an antibiotic is prescribed.",
     "कुछ एंटीबायोटिक (खासकर क्लैरिथ्रोमाइसिन) स्टेटिन का स्तर बढ़ाकर मांसपेशियों में दर्द का खतरा बढ़ा सकती हैं। एंटीबायोटिक लिखवाते समय कोलेस्ट्रॉल की दवा बताएं।"),
    ({"antiplatelet_p2y12"}, {"ppi"}, "check",
     "Some acidity medicines (especially omeprazole) may reduce how well clopidogrel works. Ask whether a different acidity medicine suits you better.",
     "कुछ एसिडिटी की दवाएं (खासकर ओमेप्राज़ोल) क्लोपिडोग्रेल का असर कम कर सकती हैं। पूछें कि क्या कोई दूसरी एसिडिटी की दवा बेहतर रहेगी।"),
    ({"thyroid"}, {"calcium", "ppi"}, "check",
     "Calcium or acidity medicine may stop thyroid tablets from being absorbed. Thyroid tablets are usually taken alone on an empty stomach, hours apart from these.",
     "कैल्शियम या एसिडिटी की दवा थायरॉइड की गोली का असर कम कर सकती है। थायरॉइड की गोली आमतौर पर खाली पेट, इनसे कुछ घंटे अलग ली जाती है।"),
    ({"sulfonylurea"}, {"macrolide"}, "check",
     "Some antibiotics may make sugar-lowering tablets act more strongly. Watch for low-sugar signs: sweating, shaking, confusion.",
     "कुछ एंटीबायोटिक शुगर की गोली का असर बढ़ा सकती हैं। शुगर कम होने के लक्षण देखें: पसीना, कांपना, घबराहट।"),
]

DISCLAIMER = ("This is a short check of common combinations, not a complete list. "
              "Do not stop or change any medicine on your own; ask your doctor or pharmacist.")
DISCLAIMER_HI = ("यह आम दवा-जोड़ियों की छोटी जांच है, पूरी सूची नहीं। "
                 "कोई भी दवा अपने आप बंद या कम-ज़्यादा न करें; डॉक्टर या फ़ार्मासिस्ट से पूछें।")
