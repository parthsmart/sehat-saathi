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
PRICE_BASIS_JA_ONLY = ("Official Jan Aushadhi MRP (per 10 units, from the government list). "
                       "No brand price is available, so no saving is shown.")
PRICE_BASIS_JA_ONLY_HI = ("जन औषधि की सरकारी MRP (प्रति 10 यूनिट, सरकारी सूची से)। "
                          "ब्रांड की कीमत उपलब्ध नहीं है, इसलिए बचत नहीं दिखाई गई है।")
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


# Single-ingredient PMBI products, same URL and access date as JAN_AUSHADHI.
# ID, salt, strength, form, therapeutic class, drug code, exact product, units, MRP
_ADDITIONS = [
    ('aceclofenac-100', 'Aceclofenac', '100 mg', 'tablet', 'nsaid', 2, 'Aceclofenac Tablets IP 100 mg', 10, 8.25),
    ('etoricoxib-120', 'Etoricoxib', '120 mg', 'tablet', 'nsaid', 12, 'Etoricoxib Tablets IP 120 mg', 10, 35.63),
    ('etoricoxib-90', 'Etoricoxib', '90 mg', 'tablet', 'nsaid', 13, 'Etoricoxib Tablets IP 90 mg', 10, 31.97),
    ('ibuprofen-200', 'Ibuprofen', '200 mg', 'tablet', 'nsaid', 15, 'Ibuprofen Tablets IP 200 mg', 10, 3.09),
    ('indomethacin-25', 'Indomethacin', '25 mg', 'capsule', 'nsaid', 17, 'Indomethacin Capsules IP 25 mg', 10, 13.41),
    ('naproxen-500', 'Naproxen', '500 mg', 'tablet', 'nsaid', 523, 'Naproxen Tablets IP 500 mg', 15, 45.0),
    ('naproxen-250', 'Naproxen', '250 mg', 'tablet', 'nsaid', 1359, 'Naproxen Tablets IP 250 mg', 15, 23.72),
    ('piroxicam-20', 'Piroxicam', '20 mg', 'capsule', 'nsaid', 513, 'Piroxicam Capsules IP 20 mg', 10, 9.28),
    ('etodolac-300', 'Etodolac', '300 mg', 'tablet', 'nsaid', 717, 'Etodolac Tablets IP 300mg', 10, 35.06),
    ('pregabalin-75', 'Pregabalin', '75 mg', 'capsule', 'gabapentinoid', 3, 'Pregabalin Capsules IP 75 mg', 10, 22.69),
    ('pregabalin-150', 'Pregabalin', '150 mg', 'tablet', 'gabapentinoid', 2133, 'Pregabalin Tablets IP 150mg', 10, 28.13),
    ('gabapentin-300', 'Gabapentin', '300 mg', 'capsule', 'gabapentinoid', 901, 'Gabapentin Capsules IP 300mg', 10, 28.36),
    ('gabapentin-100', 'Gabapentin', '100 mg', 'tablet', 'gabapentinoid', 1319, 'Gabapentin Tablets IP 100 mg', 10, 15.88),
    ('azithromycin-250', 'Azithromycin', '250 mg', 'tablet', 'macrolide', 18, 'Azithromycin Tablets IP 250 mg', 6, 42.19),
    ('clarithromycin-250', 'Clarithromycin', '250 mg', 'tablet', 'macrolide', 740, 'Clarithromycin Tablets IP 250 mg', 10, 76.88),
    ('roxithromycin-150', 'Roxithromycin', '150 mg', 'tablet', 'macrolide', 105, 'Roxithromycin Tablets IP 150 mg', 10, 26.25),
    ('roxithromycin-300', 'Roxithromycin', '300 mg', 'tablet', 'macrolide', 106, 'Roxithromycin Tablets IP 300 mg', 10, 46.88),
    ('cefadroxil-500', 'Cefadroxil', '500 mg', 'tablet', 'cephalosporin', 52, 'Cefadroxil Tablets IP 500 mg', 10, 22.69),
    ('cefixime-100', 'Cefixime', '100 mg', 'tablet', 'cephalosporin', 54, 'Cefixime Tablets IP 100 mg', 10, 28.88),
    ('cefixime-200', 'Cefixime', '200 mg', 'tablet', 'cephalosporin', 55, 'Cefixime Tablets IP 200 mg', 10, 52.55),
    ('cefpodoxime-200', 'Cefpodoxime', '200 mg', 'tablet', 'cephalosporin', 66, 'Cefpodoxime Tablets IP 200 mg', 10, 72.19),
    ('cephalexin-500', 'Cephalexin', '500 mg', 'capsule', 'cephalosporin', 82, 'Cephalexin Capsules IP 500mg', 10, 46.88),
    ('ciprofloxacin-250', 'Ciprofloxacin', '250 mg', 'tablet', 'fluoroquinolone', 85, 'Ciprofloxacin Hydrochloride Tablets IP 250 mg', 10, 10.31),
    ('ciprofloxacin-500', 'Ciprofloxacin', '500 mg', 'tablet', 'fluoroquinolone', 86, 'Ciprofloxacin Hydrochloride Tablets IP 500 mg', 10, 20.63),
    ('levofloxacin-250', 'Levofloxacin', '250 mg', 'tablet', 'fluoroquinolone', 95, 'Levofloxacin Tablets IP 250mg', 10, 16.88),
    ('levofloxacin-500', 'Levofloxacin', '500 mg', 'tablet', 'fluoroquinolone', 96, 'Levofloxacin Tablets IP 500mg', 10, 34.03),
    ('norfloxacin-400', 'Norfloxacin', '400 mg', 'tablet', 'fluoroquinolone', 99, 'Norfloxacin Tablets IP 400 mg', 10, 19.69),
    ('ofloxacin-200', 'Ofloxacin', '200 mg', 'tablet', 'fluoroquinolone', 101, 'Ofloxacin Tablets IP 200mg', 10, 14.44),
    ('ofloxacin-400', 'Ofloxacin', '400 mg', 'tablet', 'fluoroquinolone', 102, 'Ofloxacin Tablets IP 400mg', 10, 36.09),
    ('moxifloxacin-400', 'Moxifloxacin', '400 mg', 'tablet', 'fluoroquinolone', 391, 'Moxifloxacin Tablets 400 mg', 5, 61.88),
    ('tinidazole-300', 'Tinidazole', '300 mg', 'tablet', 'nitroimidazole', 107, 'Tinidazole Tablets IP 300 mg', 10, 12.19),
    ('tinidazole-500', 'Tinidazole', '500 mg', 'tablet', 'nitroimidazole', 108, 'Tinidazole Tablets IP 500 mg', 10, 15.0),
    ('ornidazole-500', 'Ornidazole', '500 mg', 'tablet', 'nitroimidazole', 210, 'Ornidazole Tablets IP 500mg', 10, 23.44),
    ('glibenclamide-2.5', 'Glibenclamide', '2.5 mg', 'tablet', 'sulfonylurea', 133, 'Glibenclamide Tablets IP 2.5 mg', 10, 2.89),
    ('glibenclamide-5', 'Glibenclamide', '5 mg', 'tablet', 'sulfonylurea', 134, 'Glibenclamide Tablets IP 5 mg', 10, 5.68),
    ('glimepiride-2', 'Glimepiride', '2 mg', 'tablet', 'sulfonylurea', 138, 'Glimepiride Tablets IP 2mg', 10, 5.68),
    ('glimepiride-4', 'Glimepiride', '4 mg', 'tablet', 'sulfonylurea', 748, 'Glimepiride Tablets IP 4mg', 10, 8.25),
    ('glipizide-5', 'Glipizide', '5 mg', 'tablet', 'sulfonylurea', 141, 'Glipizide Tablet IP 5 mg', 10, 4.74),
    ('pioglitazone-30', 'Pioglitazone', '30 mg', 'tablet', 'thiazolidinedione', 147, 'Pioglitazone Tablets IP 30mg', 10, 13.62),
    ('pioglitazone-15', 'Pioglitazone', '15 mg', 'tablet', 'thiazolidinedione', 1009, 'Pioglitazone Tablets IP 15 mg', 10, 9.08),
    ('acarbose-50', 'Acarbose', '50 mg', 'tablet', 'alpha_glucosidase', 369, 'Acarbose Tablets IP 50 mg', 10, 63.94),
    ('acarbose-25', 'Acarbose', '25 mg', 'tablet', 'alpha_glucosidase', 1488, 'Acarbose Tablets IP 25 mg', 10, 37.5),
    ('voglibose-0.3', 'Voglibose', '0.3 mg', 'tablet', 'alpha_glucosidase', 367, 'Voglibose Tablets IP 0.3 mg', 10, 15.88),
    ('voglibose-0.2', 'Voglibose', '0.2 mg', 'tablet', 'alpha_glucosidase', 371, 'Voglibose Tablets IP 0.2 mg', 10, 12.47),
    ('teneligliptin-20', 'Teneligliptin', '20 mg', 'tablet', 'dpp4', 1075, 'Teneligliptin Tablets IP 20mg', 10, 20.63),
    ('famotidine-20', 'Famotidine', '20 mg', 'tablet', 'h2_blocker', 191, 'Famotidine Tablets IP 20 mg', 14, 2.81),
    ('famotidine-40', 'Famotidine', '40 mg', 'tablet', 'h2_blocker', 192, 'Famotidine Tablets IP 40 mg', 14, 4.99),
    ('fexofenadine-180', 'Fexofenadine', '180 mg', 'tablet', 'antihistamine', 247, 'Fexofenadine Tablets IP 180 mg', 10, 35.06),
    ('loratadine-10', 'Loratadine', '10 mg', 'tablet', 'antihistamine', 562, 'Loratadine Tablets IP 10mg', 10, 9.38),
    ('pheniramine-25', 'Pheniramine', '25 mg', 'tablet', 'antihistamine', 253, 'Pheniramine Maleate Tablets IP 25 mg', 15, 4.69),
    ('promethazine-25', 'Promethazine', '25 mg', 'tablet', 'antihistamine', 485, 'Promethazine Tablets IP 25 mg', 10, 6.56),
    ('ebastine-10', 'Ebastine', '10 mg', 'tablet', 'antihistamine', 881, 'Ebastine Tablets IP 10mg', 10, 18.75),
    ('hydroxyzine-10', 'Hydroxyzine', '10 mg', 'tablet', 'antihistamine', 915, 'Hydroxyzine Hydrochloride Tablets IP 10mg', 10, 7.94),
    ('hydroxyzine-25', 'Hydroxyzine', '25 mg', 'tablet', 'antihistamine', 1662, 'Hydroxyzine Tablets IP 25mg', 15, 11.25),
    ('montelukast-5', 'Montelukast', '5 mg', 'tablet', 'leukotriene_antagonist', 250, 'Montelukast Sodium Tablets IP 5mg', 10, 15.47),
    ('montelukast-10', 'Montelukast', '10 mg', 'tablet', 'leukotriene_antagonist', 251, 'Montelukast Sodium Tablets IP 10mg', 10, 20.42),
    ('salbutamol-2', 'Salbutamol', '2 mg', 'tablet', 'beta2_agonist', 256, 'Salbutamol Tablets IP 2mg', 10, 0.94),
    ('salbutamol-4', 'Salbutamol', '4 mg', 'tablet', 'beta2_agonist', 260, 'Salbutamol Tablets IP 4 mg', 10, 1.88),
    ('atenolol-50', 'Atenolol', '50 mg', 'tablet', 'beta_blocker', 265, 'Atenolol Tablets IP 50 mg', 14, 6.81),
    ('atenolol-25', 'Atenolol', '25 mg', 'tablet', 'beta_blocker', 793, 'Atenolol Tablets IP 25mg', 14, 6.19),
    ('metoprolol-25', 'Metoprolol', '25 mg', 'tablet', 'beta_blocker', 290, 'Metoprolol Tablets IP 25 mg', 10, 6.81),
    ('nebivolol-5', 'Nebivolol', '5 mg', 'tablet', 'beta_blocker', 421, 'Nebivolol Tablets IP 5 mg', 10, 25.78),
    ('nebivolol-2.5', 'Nebivolol', '2.5 mg', 'tablet', 'beta_blocker', 976, 'Nebivolol Tablets IP 2.5mg', 10, 16.5),
    ('nebivolol-10', 'Nebivolol', '10 mg', 'tablet', 'beta_blocker', 2712, 'Nebivolol Hydrochloride Tablets IP 10 mg', 10, 42.19),
    ('bisoprolol-5', 'Bisoprolol', '5 mg', 'tablet', 'beta_blocker', 423, 'Bisoprolol Tablets 5 mg', 10, 15.47),
    ('carvedilol-3.125', 'Carvedilol', '3.125 mg', 'tablet', 'beta_blocker', 424, 'Carvedilol Tablets IP 3.125 mg', 10, 7.94),
    ('carvedilol-6.25', 'Carvedilol', '6.25 mg', 'tablet', 'beta_blocker', 821, 'Carvedilol Tablets IP 6.25mg', 10, 7.94),
    ('carvedilol-12.5', 'Carvedilol', '12.5 mg', 'tablet', 'beta_blocker', 2090, 'Carvedilol Tablets IP 12.5 mg', 10, 14.06),
    ('propranolol-40', 'Propranolol', '40 mg', 'tablet', 'beta_blocker', 434, 'Propranolol Tablets IP 40 mg', 10, 6.81),
    ('propranolol-10', 'Propranolol', '10 mg', 'tablet', 'beta_blocker', 1026, 'Propranolol Tablets IP 10mg', 10, 5.68),
    ('propranolol-20', 'Propranolol', '20 mg', 'tablet', 'beta_blocker', 2457, 'Propranolol Tablets IP 20mg', 10, 5.63),
    ('atorvastatin-20', 'Atorvastatin', '20 mg', 'tablet', 'statin', 267, 'Atorvastatin Tablets IP 20mg', 10, 12.47),
    ('atorvastatin-40', 'Atorvastatin', '40 mg', 'tablet', 'statin', 456, 'Atorvastatin Tablets IP 40 mg', 10, 22.69),
    ('atorvastatin-5', 'Atorvastatin', '5 mg', 'tablet', 'statin', 2076, 'Atorvastatin Tablets IP 5mg', 10, 10.32),
    ('atorvastatin-80', 'Atorvastatin', '80 mg', 'tablet', 'statin', 2148, 'Atorvastatin Tablets IP 80mg', 10, 32.81),
    ('simvastatin-10', 'Simvastatin', '10 mg', 'tablet', 'statin', 295, 'Simvastatin Tablets IP 10mg', 10, 10.31),
    ('simvastatin-20', 'Simvastatin', '20 mg', 'tablet', 'statin', 296, 'Simvastatin Tablets IP 20mg', 10, 15.0),
    ('rosuvastatin-20', 'Rosuvastatin', '20 mg', 'tablet', 'statin', 418, 'Rosuvastatin Tablets IP 20 mg', 10, 29.49),
    ('rosuvastatin-5', 'Rosuvastatin', '5 mg', 'tablet', 'statin', 1044, 'Rosuvastatin Tablets IP 5mg', 10, 13.62),
    ('rosuvastatin-40', 'Rosuvastatin', '40 mg', 'tablet', 'statin', 1784, 'Rosuvastatin Tablets IP 40mg', 10, 45.38),
    ('diltiazem-30', 'Diltiazem', '30 mg', 'tablet', 'ccb', 271, 'Diltiazem Tablets IP 30 mg', 10, 11.34),
    ('diltiazem-60', 'Diltiazem', '60 mg', 'tablet', 'ccb', 272, 'Diltiazem Tablets IP 60 mg', 10, 15.94),
    ('verapamil-80', 'Verapamil', '80 mg', 'tablet', 'ccb', 455, 'Verapamil Tablets IP 80 mg', 10, 8.56),
    ('verapamil-40', 'Verapamil', '40 mg', 'tablet', 'ccb', 2140, 'Verapamil Tablets IP 40mg', 10, 4.22),
    ('cilnidipine-20', 'Cilnidipine', '20 mg', 'tablet', 'ccb', 837, 'Cilnidipine Tablets IP 20mg', 10, 20.42),
    ('cilnidipine-10', 'Cilnidipine', '10 mg', 'tablet', 'ccb', 1565, 'Cilnidipine Tablets IP 10 mg', 10, 17.02),
    ('cilnidipine-5', 'Cilnidipine', '5 mg', 'tablet', 'ccb', 1566, 'Cilnidipine Tablets IP 5 mg', 10, 11.34),
    ('enalapril-5', 'Enalapril', '5 mg', 'tablet', 'acei', 275, 'Enalapril Tablets IP 5 mg', 10, 5.68),
    ('enalapril-2.5', 'Enalapril', '2.5 mg', 'tablet', 'acei', 2163, 'Enalapril Maleate Tablets IP 2.5mg', 10, 6.56),
    ('lisinopril-5', 'Lisinopril', '5 mg', 'tablet', 'acei', 286, 'Lisinopril Tablets IP 5mg', 10, 10.31),
    ('lisinopril-10', 'Lisinopril', '10 mg', 'tablet', 'acei', 1149, 'Lisinopril Tablets IP 10mg', 15, 21.56),
    ('ramipril-2.5', 'Ramipril', '2.5 mg', 'tablet', 'acei', 293, 'Ramipril Tablets IP 2.5 mg', 10, 7.94),
    ('ramipril-10', 'Ramipril', '10 mg', 'tablet', 'acei', 2192, 'Ramipril Tablets IP 10mg', 10, 20.63),
    ('losartan-25', 'Losartan', '25 mg', 'tablet', 'arb', 288, 'Losartan Tablets IP 25mg', 10, 7.94),
    ('telmisartan-20', 'Telmisartan', '20 mg', 'tablet', 'arb', 299, 'Telmisartan Tablets IP 20mg', 10, 11.34),
    ('telmisartan-80', 'Telmisartan', '80 mg', 'tablet', 'arb', 1813, 'Telmisartan Tablets IP 80mg', 10, 24.96),
    ('valsartan-80', 'Valsartan', '80 mg', 'tablet', 'arb', 454, 'Valsartan Tablets IP 80 mg', 10, 34.03),
    ('valsartan-40', 'Valsartan', '40 mg', 'tablet', 'arb', 2139, 'Valsartan Tablets IP 40 mg', 10, 18.75),
    ('escitalopram-10', 'Escitalopram', '10 mg', 'tablet', 'ssri', 321, 'Escitalopram Tablets IP 10 mg', 10, 10.32),
    ('escitalopram-20', 'Escitalopram', '20 mg', 'tablet', 'ssri', 322, 'Escitalopram Tablets IP 20 mg', 10, 18.75),
    ('escitalopram-5', 'Escitalopram', '5 mg', 'tablet', 'ssri', 1944, 'Escitalopram Tablets IP 5 mg', 10, 8.25),
    ('fluoxetine-20', 'Fluoxetine', '20 mg', 'capsule', 'ssri', 325, 'Fluoxetine Hydrochloride Capsules IP 20mg', 10, 9.08),
    ('sertraline-50', 'Sertraline', '50 mg', 'tablet', 'ssri', 1049, 'Sertraline Tablets IP 50mg', 10, 18.57),
    ('sertraline-100', 'Sertraline', '100 mg', 'tablet', 'ssri', 1050, 'Sertraline Tablets IP 100mg', 10, 20.63),
    ('sertraline-25', 'Sertraline', '25 mg', 'tablet', 'ssri', 1051, 'Sertraline Tablets IP 25mg', 10, 14.06),
    ('fluvoxamine-100', 'Fluvoxamine', '100 mg', 'tablet', 'ssri', 1124, 'Fluvoxamine Maleate Tablets IP 100mg', 10, 69.38),
    ('prednisolone-5', 'Prednisolone', '5 mg', 'tablet', 'corticosteroid', 329, 'Prednisolone Tablets IP 5 mg', 15, 7.5),
    ('prednisolone-10', 'Prednisolone', '10 mg', 'tablet', 'corticosteroid', 330, 'Prednisolone Tablets IP 10 mg', 10, 8.44),
    ('dexamethasone-0.5', 'Dexamethasone', '0.5 mg', 'tablet', 'corticosteroid', 333, 'Dexamethasone Tablets IP 0.5 mg', 10, 1.88),
    ('deflazacort-6', 'Deflazacort', '6 mg', 'tablet', 'corticosteroid', 502, 'Deflazacort Tablets 6 mg', 6, 14.75),
    ('allopurinol-100', 'Allopurinol', '100 mg', 'tablet', 'xanthine_oxidase_inhibitor', 336, 'Allopurinol Tablets IP 100 mg', 10, 10.31),
    ('allopurinol-300', 'Allopurinol', '300 mg', 'tablet', 'xanthine_oxidase_inhibitor', 2222, 'Allopurinol Tablets IP 300 mg', 10, 30.29),
    ('febuxostat-40', 'Febuxostat', '40 mg', 'tablet', 'xanthine_oxidase_inhibitor', 888, 'Febuxostat Tablets 40mg', 10, 20.63),
    ('febuxostat-80', 'Febuxostat', '80 mg', 'tablet', 'xanthine_oxidase_inhibitor', 889, 'Febuxostat Tablets 80mg', 10, 35.07),
    ('torsemide-20', 'Torsemide', '20 mg', 'tablet', 'loop_diuretic', 457, 'Torsemide Tablets IP 20 mg', 10, 20.42),
    ('torsemide-40', 'Torsemide', '40 mg', 'tablet', 'loop_diuretic', 1827, 'Torsemide Tablets IP 40mg', 15, 46.88),
    ('torsemide-5', 'Torsemide', '5 mg', 'tablet', 'loop_diuretic', 1828, 'Torsemide Tablets IP 5mg', 15, 10.32),
    ('torsemide-100', 'Torsemide', '100 mg', 'tablet', 'loop_diuretic', 2138, 'Torsemide Tablets IP 100mg', 10, 46.88),
    ('torsemide-10', 'Torasemide', '10 mg', 'tablet', 'loop_diuretic', 422, 'Torasemide Tablets IP 10mg', 15, 17.53),
    ('indapamide-1.5', 'Indapamide', '1.5 mg', 'tablet', 'thiazide', 438, 'Indapamide Tablets IP 1.5 mg', 10, 24.38),
    ('hydrochlorothiazide-12.5', 'Hydrochlorothiazide', '12.5 mg', 'tablet', 'thiazide', 912, 'Hydrochlorothiazide Tablets IP 12.5mg', 10, 5.63),
    ('hydrochlorothiazide-25', 'Hydrochlorothiazide', '25 mg', 'tablet', 'thiazide', 2691, 'Hydrochlorothiazide Tablets IP 25 mg', 10, 8.44),
    ('chlorthalidone-12.5', 'Chlorthalidone', '12.5 mg', 'tablet', 'thiazide', 832, 'Chlorthalidone Tablets IP 12.5mg', 10, 14.75),
    ('chlorthalidone-6.25', 'Chlorthalidone', '6.25 mg', 'tablet', 'thiazide', 1283, 'Chlorthalidone Tablets IP 6.25 mg', 10, 10.32),
    ('lansoprazole-15', 'Lansoprazole', '15 mg', 'capsule', 'ppi', 488, 'Lansoprazole Capsules IP 15 mg', 10, 20.63),
    ('esomeprazole-40', 'Esomeprazole', '40 mg', 'tablet', 'ppi', 484, 'Esomeprazole Tablets IP 40 mg', 10, 21.55),
    ('paracetamol-650', 'Paracetamol', '650 mg', 'tablet', 'paracetamol', 511, 'Paracetamol Tablets IP 650 mg', 15, 15.47),
    ('paracetamol-1000', 'Paracetamol', '1000 mg', 'tablet', 'paracetamol', 2060, 'Paracetamol Tablets IP 1000 Mg', 10, 15.0),
    ('itraconazole-100', 'Itraconazole', '100 mg', 'capsule', 'azole', 384, 'Itraconazole Capsules 100 mg', 4, 24.96),
    ('itraconazole-200', 'Itraconazole', '200 mg', 'capsule', 'azole', 1456, 'Itraconazole Capsules 200 mg', 4, 36.3),
    ('itraconazole-130', 'Itraconazole', '130 mg', 'capsule', 'azole', 2695, 'Itraconazole Capsules 130mg', 10, 70.31),
    ('itraconazole-65', 'Itraconazole', '65 mg', 'capsule', 'azole', 2696, 'Itraconazole Capsules 65mg', 10, 42.19),
    ('terbinafine-250', 'Terbinafine', '250 mg', 'tablet', 'allylamine', 387, 'Terbinafine Tablets IP 250mg', 7, 42.28),
    ('carbimazole-10', 'Carbimazole', '10 mg', 'tablet', 'antithyroid', 505, 'Carbimazole Tablets IP 10 mg', 100, 79.41),
    ('carbimazole-5', 'Carbimazole', '5 mg', 'tablet', 'antithyroid', 507, 'Carbimazole Tablets IP 5 mg', 10, 11.34),
    ('levetiracetam-500', 'Levetiracetam', '500 mg', 'tablet', 'sv2a', 508, 'Levetiracetam Tablets IP 500 mg', 10, 69.83),
    ('levetiracetam-1000', 'Levetiracetam', '1000 mg', 'tablet', 'sv2a', 1680, 'Levetiracetam Tablets IP 1000 mg', 10, 112.5),
    ('levetiracetam-250', 'Levetiracetam', '250 mg', 'tablet', 'sv2a', 1681, 'Levetiracetam Tablets IP 250 mg', 10, 28.13),
    ('levetiracetam-750', 'Levetiracetam', '750 mg', 'tablet', 'sv2a', 1682, 'Levetiracetam Tablets IP 750 mg', 10, 92.82),
    ('amitriptyline-25', 'Amitriptyline', '25 mg', 'tablet', 'tca', 785, 'Amitriptyline Hydrochloride Tablets IP 25mg', 15, 9.08),
    ('amitriptyline-10', 'Amitriptyline', '10 mg', 'tablet', 'tca', 786, 'Amitriptyline Hydrochloride Tablets IP 10mg', 10, 6.81),
    ('amitriptyline-75', 'Amitriptyline', '75 mg', 'tablet', 'tca', 1905, 'Amitriptyline Hydrochloride Tablets IP 75 mg', 10, 18.75),
    ('amitriptyline-50', 'Amitriptyline', '50 mg', 'tablet', 'tca', 1906, 'Amitriptyline Hydrochloride Tablets IP 50 mg', 10, 14.06),
    ('nortriptyline-25', 'Nortriptyline', '25 mg', 'tablet', 'tca', 762, 'Nortriptyline Tablets IP 25mg', 10, 15.0),
    ('nortriptyline-10', 'Nortriptyline', '10 mg', 'tablet', 'tca', 2125, 'Nortriptyline Tablets IP 10mg', 10, 9.38),
    ('imipramine-25', 'Imipramine', '25 mg', 'tablet', 'tca', 917, 'Imipramine Hydrochloride Tablets IP 25mg', 10, 4.69),
    ('drotaverine-40', 'Drotaverine', '40 mg', 'tablet', 'antispasmodic', 879, 'Drotaverine Hydrochloride Tablets IP 40mg', 10, 7.5),
    ('drotaverine-80', 'Drotaverine', '80 mg', 'tablet', 'antispasmodic', 1607, 'Drotaverine Hydrochloride Tablets IP 80 mg', 15, 20.63),
    ('dicyclomine-10', 'Dicyclomine', '10 mg', 'tablet', 'antimuscarinic', 183, 'Dicyclomine Tablets IP 10mg', 10, 0.94),
    ('betahistine-8', 'Betahistine', '8 mg', 'tablet', 'antivertigo', 316, 'Betahistine Tablets IP 8 mg', 10, 9.08),
    ('betahistine-16', 'Betahistine', '16 mg', 'tablet', 'antivertigo', 1525, 'Betahistine Tablets IP 16 mg', 15, 16.5),
    ('betahistine-24', 'Betahistine', '24 mg', 'tablet', 'antivertigo', 1526, 'Betahistine Tablets IP 24 mg', 15, 22.5),
    ('loperamide-2', 'Loperamide', '2 mg', 'capsule', 'antimotility', 483, 'Loperamide Capsules IP 2 mg', 10, 7.22),
    ('bisacodyl-5', 'Bisacodyl', '5 mg', 'tablet', 'stimulant_laxative', 180, 'Bisacodyl Tablets IP 5mg', 10, 6.19),
    ('amoxicillin-250', 'Amoxicillin', '250 mg', 'capsule', 'penicillin', 44, 'Amoxycillin Capsules IP 250mg', 10, 13.13),
    ('doxycycline-100', 'Doxycycline', '100 mg', 'capsule', 'tetracycline', 92, 'Doxycycline Capsules IP 100mg', 10, 15.88),
    ('aciclovir-400', 'Aciclovir', '400 mg', 'tablet', 'antiviral', 29, 'Aciclovir Tablets IP 400 mg', 10, 41.25),
    ('ondansetron-4', 'Ondansetron', '4 mg', 'tablet', 'antiemetic', 209, 'Ondansetron Tablets IP 4 mg', 10, 6.81),
    ('baclofen-10', 'Baclofen', '10 mg', 'tablet', 'muscle_relaxant', 518, 'Baclofen Tablets IP 10 mg', 10, 12.1),
]
for mid, salt, strength, form, cls, code, product, pack, mrp in _ADDITIONS:
    JAN_AUSHADHI[mid] = (code, product, pack, mrp)
    # No sourced brand price, so none is stored and no saving is shown.
    _ROWS.append((mid, salt, salt, strength, form, cls, "", "", [], None, None))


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
