"""Reference tables used to generate synthetic data.

Facility, doctor and price numbers below are synthetic, chosen to sit in the same ballpark as public Indian rate lists
(PM-JAY Health Benefit Package 2.0, CGHS rates) so demos look realistic. They are NOT real prices.
The exceptions are CITIES (real coordinates) and PMJAY_RATES at the bottom (real government rates).
"""

# name, state, tier, lat, lng
CITIES = [
    ("Lucknow", "Uttar Pradesh", 2, 26.8467, 80.9462),
    ("Kanpur", "Uttar Pradesh", 2, 26.4499, 80.3319),
    ("Varanasi", "Uttar Pradesh", 2, 25.3176, 82.9739),
    ("Agra", "Uttar Pradesh", 2, 27.1767, 78.0081),
    ("Jaipur", "Rajasthan", 2, 26.9124, 75.7873),
    ("Indore", "Madhya Pradesh", 2, 22.7196, 75.8577),
    ("Bhopal", "Madhya Pradesh", 2, 23.2599, 77.4126),
    ("Patna", "Bihar", 2, 25.5941, 85.1376),
    ("Nagpur", "Maharashtra", 2, 21.1458, 79.0882),
    ("Nashik", "Maharashtra", 2, 19.9975, 73.7898),
    ("Coimbatore", "Tamil Nadu", 2, 11.0168, 76.9558),
    ("Raipur", "Chhattisgarh", 2, 21.2514, 81.6296),
    ("Ranchi", "Jharkhand", 2, 23.3441, 85.3096),
    ("Dehradun", "Uttarakhand", 2, 30.3165, 78.0322),
    ("Gorakhpur", "Uttar Pradesh", 3, 26.7606, 83.3732),
    ("Bareilly", "Uttar Pradesh", 3, 28.3670, 79.4304),
    ("Ajmer", "Rajasthan", 3, 26.4499, 74.6399),
    ("Gaya", "Bihar", 3, 24.7914, 85.0002),
    ("Jabalpur", "Madhya Pradesh", 3, 23.1815, 79.9864),
    ("Madurai", "Tamil Nadu", 3, 9.9252, 78.1198),
    ("Prayagraj", "Uttar Pradesh", 2, 25.4358, 81.8463),
    ("Meerut", "Uttar Pradesh", 2, 28.9845, 77.7064),
    ("Aligarh", "Uttar Pradesh", 3, 27.8974, 78.0880),
    ("Moradabad", "Uttar Pradesh", 3, 28.8386, 78.7733),
    ("Jhansi", "Uttar Pradesh", 3, 25.4484, 78.5685),
    ("Ludhiana", "Punjab", 2, 30.9010, 75.8573),
    ("Amritsar", "Punjab", 2, 31.6340, 74.8723),
    ("Jalandhar", "Punjab", 3, 31.3260, 75.5762),
    ("Chandigarh", "Chandigarh", 2, 30.7333, 76.7794),
    ("Surat", "Gujarat", 2, 21.1702, 72.8311),
    ("Vadodara", "Gujarat", 2, 22.3072, 73.1812),
    ("Rajkot", "Gujarat", 2, 22.3039, 70.8022),
    ("Aurangabad", "Maharashtra", 2, 19.8762, 75.3433),
    ("Solapur", "Maharashtra", 3, 17.6599, 75.9064),
    ("Kolhapur", "Maharashtra", 3, 16.7050, 74.2433),
    ("Mysuru", "Karnataka", 2, 12.2958, 76.6394),
    ("Hubballi", "Karnataka", 3, 15.3647, 75.1240),
    ("Mangaluru", "Karnataka", 3, 12.9141, 74.8560),
    ("Vijayawada", "Andhra Pradesh", 2, 16.5062, 80.6480),
    ("Visakhapatnam", "Andhra Pradesh", 2, 17.6868, 83.2185),
    ("Guntur", "Andhra Pradesh", 3, 16.3067, 80.4365),
    ("Warangal", "Telangana", 3, 17.9689, 79.5941),
    ("Tiruchirappalli", "Tamil Nadu", 3, 10.7905, 78.7047),
    ("Salem", "Tamil Nadu", 3, 11.6643, 78.1460),
    ("Kochi", "Kerala", 2, 9.9312, 76.2673),
    ("Thiruvananthapuram", "Kerala", 2, 8.5241, 76.9366),
    ("Kozhikode", "Kerala", 3, 11.2588, 75.7804),
    ("Bhubaneswar", "Odisha", 2, 20.2961, 85.8245),
    ("Cuttack", "Odisha", 3, 20.4625, 85.8830),
    ("Guwahati", "Assam", 2, 26.1445, 91.7362),
    ("Siliguri", "West Bengal", 3, 26.7271, 88.3953),
    ("Durgapur", "West Bengal", 3, 23.5204, 87.3119),
    ("Jamshedpur", "Jharkhand", 2, 22.8046, 86.2029),
    ("Dhanbad", "Jharkhand", 3, 23.7957, 86.4304),
    ("Bilaspur", "Chhattisgarh", 3, 22.0797, 82.1409),
    ("Gwalior", "Madhya Pradesh", 2, 26.2183, 78.1828),
    ("Ujjain", "Madhya Pradesh", 3, 23.1765, 75.7885),
    ("Jodhpur", "Rajasthan", 2, 26.2389, 73.0243),
    ("Udaipur", "Rajasthan", 3, 24.5854, 73.7125),
    ("Kota", "Rajasthan", 2, 25.2138, 75.8648),
    ("Bikaner", "Rajasthan", 3, 28.0229, 73.3119),
    ("Haridwar", "Uttarakhand", 3, 29.9457, 78.1642),
    ("Jammu", "Jammu & Kashmir", 2, 32.7266, 74.8570),
    ("Srinagar", "Jammu & Kashmir", 2, 34.0837, 74.7973),
    ("Muzaffarpur", "Bihar", 3, 26.1209, 85.3647),
    ("Bhagalpur", "Bihar", 3, 25.2425, 86.9842),
    # Checked 2026-12-21. HRA Y (Belgaum) and Z (unlisted) per
    # https://www.ugc.gov.in/pdfnews/3274906_HRA-circular.pdf#page=4
    # https://wiki.openstreetmap.org/wiki/Belgaum
    ("Belagavi", "Karnataka", 2, 15.85727, 74.50693),
    # https://dvg.karnatakasmartcity.in/about-davanagere/?lang=en
    ("Davanagere", "Karnataka", 3, 14.46667, 75.98333),
    # HRA Y=2, Z=3 per https://www.ugc.gov.in/pdfnews/3274906_HRA-circular.pdf pp. 4–5
    # GeoNames CC BY 4.0, https://download.geonames.org/export/dump/cities15000.zip, 2026-12-21
    ("Tirunelveli", "Tamil Nadu", 3, 8.72742, 77.6838),  # https://www.geonames.org/1254361/
    ("Tiruppur", "Tamil Nadu", 2, 11.11541, 77.35456),  # https://www.geonames.org/1254348/
    ("Puducherry", "Puducherry", 2, 11.93381, 79.82979),  # https://www.geonames.org/1259425/
    ("Amravati", "Maharashtra", 2, 20.93333, 77.75),  # https://www.geonames.org/1278718/
    ("Bhilai", "Chhattisgarh", 2, 21.20919, 81.4285),  # https://www.geonames.org/1275971/
    ("Bhavnagar", "Gujarat", 2, 21.76287, 72.15331),  # https://www.geonames.org/1276032/
    ("Jamnagar", "Gujarat", 2, 22.47292, 70.06673),  # https://www.geonames.org/1269317/
    ("Bokaro", "Jharkhand", 2, 23.66934, 86.15161),  # https://www.geonames.org/1275362/
    ("Nanded", "Maharashtra", 2, 19.16023, 77.31497),  # https://www.geonames.org/1261977/
    ("Nellore", "Andhra Pradesh", 2, 14.44992, 79.98697),  # https://www.geonames.org/1261529/
    ("Kalaburagi", "Karnataka", 2, 17.33583, 76.83757),  # https://www.geonames.org/1270752/
    ("Erode", "Tamil Nadu", 2, 11.3428, 77.72741),  # https://www.geonames.org/1272013/
    ("Asansol", "West Bengal", 2, 23.68333, 86.98333),  # https://www.geonames.org/1278314/
    ("Saharanpur", "Uttar Pradesh", 2, 29.9679, 77.54522),  # https://www.geonames.org/1257806/
    ("Vellore", "Tamil Nadu", 3, 12.9184, 79.13255),  # https://www.geonames.org/1253286/
    ("Malegaon", "Maharashtra", 2, 20.54966, 74.53462),  # https://www.geonames.org/1264115/
    ("Jalgaon", "Maharashtra", 3, 21.00292, 75.56602),  # https://www.geonames.org/1269407/
    ("Kurnool", "Andhra Pradesh", 3, 15.82887, 78.03602),  # https://www.geonames.org/1265491/
    ("Patiala", "Punjab", 3, 30.33625, 76.3922),  # https://www.geonames.org/1260107/
    ("Akola", "Maharashtra", 3, 20.70957, 76.9981),  # https://www.geonames.org/1279105/
    ("Korba", "Chhattisgarh", 3, 22.3458, 82.69633),  # https://www.geonames.org/1266122/
    ("Thoothukudi", "Tamil Nadu", 3, 8.76735, 78.13425),  # https://www.geonames.org/8629640/
    ("Ballari", "Karnataka", 3, 15.14205, 76.92398),  # https://www.geonames.org/1276509/
    ("Agartala", "Tripura", 3, 23.83605, 91.27939),  # https://www.geonames.org/1279290/
    ("Kakinada", "Andhra Pradesh", 3, 16.96036, 82.23809),  # https://www.geonames.org/1268561/
    ("Latur", "Maharashtra", 3, 18.39721, 76.56784),  # https://www.geonames.org/1265014/
    ("Rajamahendravaram", "Andhra Pradesh", 3, 17.00517, 81.77784),  # https://www.geonames.org/1258932/
    ("Dhule", "Maharashtra", 3, 20.9013, 74.77737),  # https://www.geonames.org/1272691/
    ("Rohtak", "Haryana", 3, 28.89447, 76.58917),  # https://www.geonames.org/1258076/
    ("Ahilyanagar", "Maharashtra", 3, 19.09457, 74.73843),  # https://www.geonames.org/1279228/
    ("Kollam", "Kerala", 2, 8.88113, 76.58469),  # https://www.geonames.org/1259091/
    ("Bhilwara", "Rajasthan", 3, 25.34707, 74.64081),  # https://www.geonames.org/1275960/
    ("Brahmapur", "Odisha", 3, 19.31151, 84.7929),  # https://www.geonames.org/1275198/
    ("Muzaffarnagar", "Uttar Pradesh", 3, 29.47091, 77.70332),  # https://www.geonames.org/1262332/
    ("Kadapa", "Andhra Pradesh", 3, 14.47995, 78.82346),  # https://www.geonames.org/1273800/
    ("Mathura", "Uttar Pradesh", 3, 27.5035, 77.67215),  # https://www.geonames.org/1263364/
]

SPECIALTIES = [
    "General Medicine", "Cardiology", "Orthopedics", "Obstetrics & Gynecology", "Pediatrics",
    "ENT", "Ophthalmology", "Dermatology", "Neurology", "Gastroenterology", "Urology",
    "Nephrology", "Oncology", "Pulmonology", "Psychiatry", "General Surgery", "Endocrinology",
    "Dentistry", "Radiology", "Pathology",
]

# code, name, name_hi, category, specialty, base_cost, los_days, pre_tests, follow_ups
PROCEDURES = [
    ("CONS-GEN", "General physician consultation", "सामान्य चिकित्सक परामर्श", "consultation", "General Medicine", 500, 0, [], 0),
    ("CONS-SPL", "Specialist consultation", "विशेषज्ञ परामर्श", "consultation", "General Medicine", 900, 0, [], 1),
    ("CONS-CARD", "Cardiologist consultation", "हृदय रोग विशेषज्ञ परामर्श", "consultation", "Cardiology", 1000, 0, ["ECG"], 1),
    ("DX-CBC", "Complete blood count (CBC)", "सीबीसी रक्त जांच", "diagnostic", "Pathology", 350, 0, [], 0),
    ("DX-LFT", "Liver function test", "लिवर फंक्शन टेस्ट", "diagnostic", "Pathology", 700, 0, [], 0),
    ("DX-KFT", "Kidney function test", "किडनी फंक्शन टेस्ट", "diagnostic", "Pathology", 700, 0, [], 0),
    ("DX-HBA1C", "HbA1c (diabetes)", "एचबीए1सी (मधुमेह)", "diagnostic", "Pathology", 500, 0, [], 0),
    ("DX-LIPID", "Lipid profile", "लिपिड प्रोफाइल", "diagnostic", "Pathology", 600, 0, [], 0),
    ("DX-XRAY", "X-ray (single view)", "एक्स-रे", "diagnostic", "Radiology", 450, 0, [], 0),
    ("DX-USG", "Ultrasound abdomen", "पेट का अल्ट्रासाउंड", "diagnostic", "Radiology", 1200, 0, [], 0),
    ("DX-ECG", "ECG", "ईसीजी", "diagnostic", "Cardiology", 300, 0, [], 0),
    ("DX-ECHO", "2D Echocardiography", "2डी इकोकार्डियोग्राफी", "diagnostic", "Cardiology", 2200, 0, [], 0),
    ("DX-TMT", "Treadmill test (TMT)", "ट्रेडमिल टेस्ट", "diagnostic", "Cardiology", 1800, 0, [], 0),
    ("DX-CT", "CT scan (head)", "सीटी स्कैन (सिर)", "diagnostic", "Radiology", 3500, 0, [], 0),
    ("DX-MRI", "MRI (brain / spine)", "एमआरआई (मस्तिष्क / रीढ़)", "diagnostic", "Radiology", 7000, 0, [], 0),
    ("PR-DIAL", "Haemodialysis (per session)", "डायलिसिस (प्रति सत्र)", "therapy", "Nephrology", 2500, 0, ["DX-KFT"], 0),
    ("PR-CHEMO", "Chemotherapy (per cycle)", "कीमोथेरेपी (प्रति चक्र)", "therapy", "Oncology", 22000, 1, ["DX-CBC", "DX-LFT"], 1),
    ("PR-ENDO", "Upper GI endoscopy", "एंडोस्कोपी", "procedure", "Gastroenterology", 3500, 0, ["DX-CBC"], 1),
    ("PR-ANGIO", "Coronary angiography", "कोरोनरी एंजियोग्राफी", "procedure", "Cardiology", 15000, 1, ["DX-ECG", "DX-ECHO", "DX-KFT"], 1),
    ("SX-PTCA", "Angioplasty with 1 stent (PTCA)", "एंजियोप्लास्टी (1 स्टेंट)", "surgery", "Cardiology", 180000, 3, ["DX-ECG", "DX-ECHO", "DX-KFT", "DX-CBC"], 3),
    ("SX-CABG", "Bypass surgery (CABG)", "बायपास सर्जरी (सीएबीजी)", "surgery", "Cardiology", 280000, 8, ["DX-ECHO", "PR-ANGIO", "DX-KFT", "DX-CBC"], 4),
    ("SX-NDEL", "Normal delivery", "सामान्य प्रसव", "surgery", "Obstetrics & Gynecology", 25000, 2, ["DX-CBC", "DX-USG"], 2),
    ("SX-CSEC", "Caesarean section (C-section)", "सिजेरियन ऑपरेशन", "surgery", "Obstetrics & Gynecology", 55000, 4, ["DX-CBC", "DX-USG"], 2),
    ("SX-HYST", "Hysterectomy (laparoscopic)", "गर्भाशय निकालना (लैप्रोस्कोपिक)", "surgery", "Obstetrics & Gynecology", 75000, 3, ["DX-CBC", "DX-USG", "DX-KFT"], 2),
    ("SX-APPX", "Appendectomy (laparoscopic)", "अपेंडिक्स ऑपरेशन", "surgery", "General Surgery", 55000, 3, ["DX-CBC", "DX-USG"], 2),
    ("SX-CHOLE", "Gallbladder removal (lap. cholecystectomy)", "पित्ताशय की थैली निकालना", "surgery", "General Surgery", 65000, 3, ["DX-CBC", "DX-USG", "DX-LFT"], 2),
    ("SX-HERN", "Hernia repair (mesh)", "हर्निया ऑपरेशन", "surgery", "General Surgery", 48000, 2, ["DX-CBC"], 2),
    ("SX-CAT", "Cataract surgery (phaco + IOL)", "मोतियाबिंद ऑपरेशन", "surgery", "Ophthalmology", 25000, 0, ["DX-CBC"], 3),
    ("SX-TKR", "Total knee replacement (one knee)", "घुटना प्रत्यारोपण (एक घुटना)", "surgery", "Orthopedics", 220000, 5, ["DX-XRAY", "DX-CBC", "DX-ECG", "DX-KFT"], 4),
    ("SX-THR", "Total hip replacement", "कूल्हा प्रत्यारोपण", "surgery", "Orthopedics", 250000, 6, ["DX-XRAY", "DX-CBC", "DX-ECG"], 4),
    ("SX-ACL", "ACL reconstruction (arthroscopic)", "एसीएल पुनर्निर्माण", "surgery", "Orthopedics", 120000, 2, ["DX-MRI", "DX-CBC"], 4),
    ("SX-PCNL", "Kidney stone removal (PCNL)", "गुर्दे की पथरी निकालना (पीसीएनएल)", "surgery", "Urology", 75000, 3, ["DX-USG", "DX-KFT", "DX-CBC"], 2),
    ("SX-TONS", "Tonsillectomy", "टॉन्सिल ऑपरेशन", "surgery", "ENT", 35000, 1, ["DX-CBC"], 1),
    ("SX-SPINE", "Lumbar spine surgery (discectomy)", "रीढ़ की सर्जरी (डिस्केक्टॉमी)", "surgery", "Neurology", 160000, 4, ["DX-MRI", "DX-CBC", "DX-ECG"], 3),
]

# Price multipliers relative to a Tier-2 private hospital
CATEGORY_MULT = {"government": 0.22, "trust": 0.6, "private": 1.0, "corporate": 1.55}
TIER_MULT = {1: 1.35, 2: 1.0, 3: 0.82}
ROOM_MULT = {"general": 1.0, "semi_private": 1.25, "private": 1.55, "deluxe": 1.95}

# Share of the total bill by cost head, per procedure category (sums to 1)
COST_HEADS = {
    "consultation": {"Doctor fee": 1.0},
    "diagnostic": {"Test charges": 0.9, "Reporting / consumables": 0.1},
    "therapy": {"Procedure charges": 0.45, "Medicines & drugs": 0.35, "Room & nursing": 0.1, "Consumables": 0.1},
    "procedure": {"Procedure charges": 0.5, "Doctor / specialist fee": 0.2, "Room & nursing": 0.1, "Medicines": 0.1, "Consumables": 0.1},
    "surgery": {
        "Surgeon & anaesthetist fee": 0.28, "OT charges": 0.17, "Room & nursing": 0.18,
        "Implants & consumables": 0.17, "Medicines": 0.12, "In-patient diagnostics": 0.08,
    },
}

COST_HEADS_HI = {
    "Doctor fee": "डॉक्टर की फीस", "Test charges": "जांच शुल्क", "Reporting / consumables": "रिपोर्ट व उपभोग्य सामग्री",
    "Procedure charges": "प्रक्रिया शुल्क", "Medicines & drugs": "दवाइयाँ", "Room & nursing": "कमरा व नर्सिंग",
    "Consumables": "उपभोग्य सामग्री", "Doctor / specialist fee": "डॉक्टर / विशेषज्ञ की फीस", "Medicines": "दवाइयाँ",
    "Surgeon & anaesthetist fee": "सर्जन व एनेस्थीसिया शुल्क", "OT charges": "ऑपरेशन थिएटर शुल्क",
    "Implants & consumables": "इम्प्लांट व उपभोग्य सामग्री", "In-patient diagnostics": "भर्ती के दौरान जांचें",
}

HOSPITAL_PREFIXES = ["City", "Sanjeevani", "Arogya", "Jeevan", "Shree", "Sai", "Medilife", "CarePoint",
                     "Navjeevan", "Swasthya", "Lifeline", "Metro", "Sunrise", "Apex", "Dhanvantari"]
DOCTOR_FIRST = ["Amit", "Priya", "Rahul", "Neha", "Suresh", "Anita", "Vikram", "Kavita", "Rajesh", "Sunita",
                "Arjun", "Pooja", "Manoj", "Deepa", "Sanjay", "Meera", "Rohit", "Shalini", "Alok", "Ritu"]
DOCTOR_LAST = ["Sharma", "Verma", "Gupta", "Singh", "Yadav", "Mishra", "Patel", "Iyer", "Reddy", "Joshi",
               "Agarwal", "Tiwari", "Pandey", "Nair", "Khan", "Das", "Chauhan", "Mehta"]

# Official Ayushman Bharat PM-JAY package rates (Health Benefit Package 2022), in rupees.
# These are REAL government rates, not synthetic: what the scheme pays an empanelled hospital,
# so an eligible family pays nothing. Tier columns follow the HBP city tiers
# (Z = Tier 3, Y = Tier 2, X = Tier 1). "implant" is paid on top where the package lists one.
# Source: HBP 2022 master list as published by a State Health Agency
# (https://www.sachis.in/assets/HBP-2022.pdf), checked line by line on 2026-12-20.
PMJAY_SOURCE = "Ayushman Bharat PM-JAY Health Benefit Package 2022 (National Health Authority)"
PMJAY_SOURCE_URL = "https://www.sachis.in/assets/HBP-2022.pdf"
# our code: (HBP procedure code, HBP name, tier3, tier2, tier1, implant or None, implant note)
PMJAY_RATES = {
    "SX-CAT": ("SE020A", "Phaco emulsification with foldable hydrophobic acrylic IOL", 4500, 5300, 5700, 3000, "foldable IOL"),
    "SX-PTCA": ("MC011A", "PTCA, inclusive of diagnostic angiogram", 50800, 57700, 60900, 34128, "drug-eluting stent, plus GST"),
    "SX-CABG": ("SV004A", "Coronary artery bypass grafting (CABG)", 162400, 184500, 194900, None, ""),
    "SX-CSEC": ("SO057A", "Caesarean delivery", 12000, 14100, 15000, None, ""),
    "SX-HYST": ("SO010E", "Laparoscopic hysterectomy (TLH)", 20000, 23400, 25000, None, ""),
    "SX-APPX": ("SG017B", "Lap. appendicectomy", 20000, 23400, 25000, None, ""),
    "SX-CHOLE": ("SG039C", "Cholecystectomy without CBD exploration, lap.", 31100, 36400, 38900, None, ""),
    "SX-HERN": ("SG050B", "Groin hernia repair, inguinal, lap.", 20000, 23400, 25000, 1500, "mesh"),
    "SX-TKR": ("SB039A", "Primary total knee replacement", 36400, 41300, 43600, 55000, "knee implant"),
    "SX-THR": ("SB038A", "Total hip replacement, cemented", 61600, 69900, 73900, None, ""),
    "SX-ACL": ("SB049A", "Reconstruction of anterior cruciate ligament with implant and brace", 32200, 36500, 38600, 17000, "implant; brace extra"),
    "SX-PCNL": ("SU007A", "PCNL (percutaneous nephrolithotomy)", 45000, 52700, 56300, None, ""),
    "SX-TONS": ("SL016A", "Tonsillectomy", 12200, 14300, 15300, None, ""),
    "SX-SPINE": ("SN033A", "Microscopic / endoscopic lumbar discectomy (one level)", 42200, 48000, 50700, None, ""),
    "PR-DIAL": ("MG072D", "Chronic haemodialysis (per session)", 1500, 1800, 1800, None, ""),
}
