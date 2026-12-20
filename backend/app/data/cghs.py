"""CGHS OM 5-16/CGHS(HQ)/HEC/2024(PartI), Annexure I B and C, checked 2026-12-21.

Use the city schedule on pp. 109 and 212, not legacy model tiers. Paragraph 2(c)
extends Y prices to the North-East (including Agartala) and Jammu & Kashmir.
"""
from .reference import CITIES

PDF = "https://cdnbbsr.s3waas.gov.in/s35679fb79d04e9ed91e292858c54df4e8/uploads/2026/05/202605131840017647.pdf"
# Explicit assignments avoid assuming a rate for future cities.
Y = set("""
Vijayawada Warangal Visakhapatnam Guntur Nellore Guwahati Patna Chandigarh Bhilai Raipur
Rajkot Jamnagar Bhavnagar Vadodara Surat Srinagar Jammu Jamshedpur Dhanbad Ranchi Bokaro
Belagavi Hubballi Mangaluru Mysuru Kalaburagi Kozhikode Kochi Thiruvananthapuram Kollam
Gwalior Indore Bhopal Jabalpur Ujjain Amravati Nagpur Aurangabad Nashik Solapur Kolhapur
Malegaon Nanded Cuttack Bhubaneswar Puducherry Amritsar Jalandhar Ludhiana Bikaner Jaipur
Jodhpur Kota Ajmer Salem Tiruppur Coimbatore Tiruchirappalli Madurai Erode Moradabad Meerut
Aligarh Agra Bareilly Lucknow Kanpur Prayagraj Gorakhpur Varanasi Saharanpur Jhansi Dehradun
Asansol Siliguri Durgapur Agartala
""".split())
Z = set("""
Gaya Bilaspur Udaipur Haridwar Muzaffarpur Bhagalpur Davanagere Tirunelveli Vellore Jalgaon
Kurnool Patiala Akola Korba Thoothukudi Ballari Kakinada Latur Rajamahendravaram Dhule Rohtak
Ahilyanagar Bhilwara Brahmapur Muzaffarnagar Kadapa Mathura
""".split())

# Procedure, CGHS code, published name, then (PDF page, non-NABH, NABH) by tier.
TARIFFS = (
    ("DX-HBA1C", "LB122", "Glycosylated Haemoglobin (HbA1c)", (116, 230, 270), (219, 204, 240)),
    ("DX-KFT", "LB123", "Kidney Function Test (KFT)- (Sr.Creatinine,Blood Urea,BUN,Sr.Uric Acid,"
     "Sr.Sodium,Sr.Potassium,Urine R/E)", (116, 383, 450), (219, 340, 400)),
    ("DX-LFT", "LB124", "Liver Function Test (LFT)", (116, 383, 450), (219, 340, 400)),
    ("DX-LIPID", "LB125", "Lipid Profile (Total cholesterol ,Triglycerides, LDL, HDL,VLDL)",
     (116, 375, 441), (219, 333, 392)),
    ("DX-ECHO", "RI001", "2D echocardiography", (124, 1128, 1328), (227, 1003, 1180)),
    ("DX-ECG", "CI001", "Electrocardiogram (ECG)", (161, 134, 158), (264, 119, 140)),
    ("DX-TMT", "CI002", "Treadmill Test (TMT)", (161, 857, 1008), (264, 762, 896)),
    ("PR-ANGIO", "CI016", "Coronary Angiography", (162, 10251, 12060), (265, 9112, 10720)),
    ("PR-ENDO", "MG001", "Gastroscopy/Upper GI Endoscopy with or without Biopsy",
     (169, 3060, 3600), (271, 2720, 3200)),
)

RATES = {}
for city, *_ in CITIES:
    if city not in Y | Z:
        continue
    tier = 2 if city in Y else 3
    for procedure, code, name, y, z in TARIFFS:
        page, base, accredited = y if tier == 2 else z
        RATES[city, procedure] = dict(city=city, tier=tier, code=code, name=name, non_nabh=base,
                                      nabh=accredited, url=f"{PDF}#page={page}", date="2025-10-03",
                                      effective="2025-10-13", as_of="2026-12-21")
