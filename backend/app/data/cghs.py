"""CGHS OM 5-16/CGHS(HQ)/HEC/2024(PartI), Annexure I B, p.161.
Y cities checked 2026-12-21 against https://www.ugc.gov.in/pdfnews/3274906_HRA-circular.pdf
"""
PDF = "https://cdnbbsr.s3waas.gov.in/s35679fb79d04e9ed91e292858c54df4e8/uploads/2026/05/202605131840017647.pdf#page=161"
CITIES_Y = ("Lucknow", "Jaipur", "Kanpur", "Agra", "Patna", "Bhopal", "Indore", "Nagpur")
RATES = {
    (city, procedure): dict(city=city, code=code, name=name, non_nabh=base, nabh=accredited,
                            url=PDF, date="2025-10-03", effective="2025-10-13", as_of="2026-12-21")
    for city in CITIES_Y
    for procedure, code, name, base, accredited in (
        ("DX-ECG", "CI001", "Electrocardiogram (ECG)", 134, 158),
        ("DX-TMT", "CI002", "Treadmill Test (TMT)", 857, 1008),
    )
}
