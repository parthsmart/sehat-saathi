"""Training phrases for the symptom → specialty classifier.

Two sources:
1. `data/symptom2diagnosis.jsonl`: 1,065 English patient descriptions from the public
   gretelai/symptom_to_diagnosis dataset (Apache-2.0), each diagnosis mapped to the specialty a
   patient should see first. Its own train/test split is kept.
2. The phrases below: how people in Tier 2/3 India describe symptoms, in English, Hindi (Devanagari)
   and romanised Hindi, for every specialty the app routes to. Each phrase is combined with a few
   framings ("my father has…", "papa ko…", "2 din se") to make training sentences.

The test set (`data/triage_test.jsonl`) is written separately by hand, in different words, so the
reported accuracy is not measured on sentences the model has seen.
"""

from __future__ import annotations

import json
import random
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"

SEED: dict[str, dict[str, list[str]]] = {
    "General Medicine": {
        "en": ["fever with body ache", "feeling weak and tired all the time", "high fever and chills", "cold and runny nose with mild fever",
               "fever that comes every evening", "loss of appetite and weakness", "viral fever", "shivering with fever and headache",
               "body pain and fatigue for a week", "fever on and off with sweating at night"],
        "hi": ["बुखार और बदन दर्द", "बहुत कमजोरी लगती है", "तेज बुखार और ठंड लगना", "सर्दी जुकाम और हल्का बुखार", "रोज शाम को बुखार आता है",
               "भूख नहीं लगती और थकान", "शरीर में दर्द और थकावट", "कंपकंपी के साथ बुखार"],
        "hinglish": ["bukhar aur badan dard", "bahut kamzori lag rahi hai", "tez bukhar aur thand lag rahi", "sardi jukam aur halka bukhar",
                     "roz shaam ko bukhar aata hai", "bhookh nahi lagti thakan rehti hai", "body pain aur fever", "kapkapi ke saath bukhar"],
    },
    "Cardiology": {
        "en": ["heart racing and palpitations", "high blood pressure readings", "chest heaviness while climbing stairs", "breathless on walking with swollen feet",
               "irregular heartbeat", "bp is always high", "pain in chest on exertion that goes with rest", "heart beats very fast suddenly"],
        "hi": ["दिल की धड़कन तेज", "बीपी बढ़ा रहता है", "सीढ़ी चढ़ने पर सीने में भारीपन", "चलने पर सांस फूलती है और पैरों में सूजन", "धड़कन अनियमित है",
               "दिल घबराता है"],
        "hinglish": ["dil ki dhadkan tez", "bp high rehta hai", "seedhi chadhne par seene me bhaaripan", "chalne par saans phoolti hai pair sooj gaye",
                     "dhadkan kabhi tez kabhi dheemi", "dil ghabrata hai", "blood pressure badha hua hai"],
    },
    "Pulmonology": {
        "en": ["cough for more than two weeks", "wheezing and tight chest at night", "coughing up phlegm", "asthma attacks", "breathlessness with cough",
               "cough with blood in sputum", "dry cough that will not go away", "chest congestion and cough"],
        "hi": ["दो हफ्ते से ज्यादा खांसी", "रात को सांस में सीटी की आवाज", "बलगम वाली खांसी", "दमा", "खांसी के साथ सांस लेने में तकलीफ", "सूखी खांसी ठीक नहीं हो रही"],
        "hinglish": ["2 hafte se khansi", "raat ko saans me seeti", "balgam wali khansi", "dama ki problem", "khansi aur saans lene me dikkat",
                     "sukhi khansi theek nahi ho rahi", "chhati me jakdan aur khansi"],
    },
    "Gastroenterology": {
        "en": ["stomach pain and acidity", "burning in the chest after meals", "vomiting and loose motions", "yellow eyes and dark urine", "constipation for weeks",
               "bloating and gas", "blood in stool", "pain in upper abdomen", "indigestion and sour burps"],
        "hi": ["पेट दर्द और एसिडिटी", "खाने के बाद सीने में जलन", "उल्टी और दस्त", "आंखें पीली और पेशाब गहरा", "कब्ज", "पेट फूलना और गैस", "मल में खून",
               "पीलिया"],
        "hinglish": ["pet dard aur acidity", "khane ke baad jalan", "ulti aur dast", "aankhen peeli ho gayi", "kabz rehti hai", "pet phoolta hai gas banti hai",
                     "latrine me khoon", "piliya ho gaya", "khatti dakar aati hai"],
    },
    "Orthopedics": {
        "en": ["knee pain while walking", "lower back pain", "joint pain and stiffness in the morning", "shoulder pain cannot lift arm", "neck pain and stiffness",
               "fell and my wrist is swollen", "ankle twisted and swollen", "pain in heel", "possible fracture after a fall"],
        "hi": ["चलने पर घुटने में दर्द", "कमर दर्द", "जोड़ों में दर्द और अकड़न", "कंधे में दर्द हाथ ऊपर नहीं उठता", "गर्दन में दर्द", "गिरने से कलाई सूज गई",
               "पैर मुड़ गया और सूजन", "एड़ी में दर्द", "हड्डी टूटने का शक"],
        "hinglish": ["ghutne me dard chalne par", "kamar dard", "jodon me dard", "kandhe me dard haath nahi uthta", "gardan me dard akdan", "gir gaya kalai sooj gayi",
                     "pair mud gaya", "aedi me dard", "haddi toot gayi lagta hai"],
    },
    "Neurology": {
        "en": ["severe headache on one side", "migraine with light sensitivity", "dizziness and spinning", "numbness and tingling in hands", "memory loss in elderly",
               "tremors in hands", "frequent headaches", "fits in the past"],
        "hi": ["आधे सिर में तेज दर्द", "माइग्रेन", "चक्कर आना", "हाथों में झनझनाहट और सुन्नपन", "याददाश्त कमजोर होना", "हाथ कांपते हैं", "बार बार सिरदर्द"],
        "hinglish": ["aadhe sir me dard", "migraine ka dard", "chakkar aate hain", "haath pair me jhunjhuni", "yaaddasht kamzor ho rahi", "haath kaanpte hain",
                     "baar baar sir dard"],
    },
    "ENT": {
        "en": ["ear pain and discharge", "sore throat and difficulty swallowing", "blocked nose and sinus pain", "hearing loss", "ringing in ears", "tonsils swollen",
               "nose bleed", "hoarse voice for weeks"],
        "hi": ["कान में दर्द और पानी आना", "गले में खराश और निगलने में दर्द", "नाक बंद और साइनस", "कम सुनाई देना", "कान में सीटी बजना", "टॉन्सिल सूज गए",
               "नाक से खून", "आवाज बैठ गई"],
        "hinglish": ["kaan me dard aur paani", "gale me kharash nigalne me dard", "naak band sinus", "kam sunai deta hai", "kaan me seeti bajti hai", "tonsil sooj gaye",
                     "naak se khoon aaya", "awaaz baith gayi"],
    },
    "Ophthalmology": {
        "en": ["blurry vision", "red and itchy eyes", "cannot see clearly at night", "cloudy vision in old age", "eye pain and watering", "difficulty reading small print",
               "something fell in the eye"],
        "hi": ["धुंधला दिखना", "आंखें लाल और खुजली", "रात में साफ नहीं दिखता", "बुढ़ापे में धुंधला दिखना", "आंख में दर्द और पानी", "पढ़ने में दिक्कत",
               "आंख में कुछ चला गया"],
        "hinglish": ["dhundhla dikhta hai", "aankh laal aur khujli", "raat me saaf nahi dikhta", "aankh me jaala", "aankh me dard aur paani", "padhne me dikkat",
                     "aankh me kuch chala gaya"],
    },
    "Dermatology": {
        "en": ["itchy skin rash", "pimples on face", "hair fall", "white patches on skin", "ringworm", "dandruff and scalp itching", "red scaly patches on elbows",
               "rash after taking a new medicine", "blisters with yellow crust"],
        "hi": ["त्वचा पर खुजली वाले दाने", "चेहरे पर मुंहासे", "बाल झड़ना", "त्वचा पर सफेद दाग", "दाद", "रूसी और सिर में खुजली", "लाल पपड़ीदार चकत्ते"],
        "hinglish": ["skin par khujli wale daane", "chehre par muhase", "baal jhad rahe hain", "safed daag", "daad khaj khujli", "rusi aur sir me khujli",
                     "laal chakatte"],
    },
    "Obstetrics & Gynecology": {
        "en": ["irregular periods", "missed period possible pregnancy", "heavy bleeding during periods", "white discharge", "pregnancy checkup", "pain during periods",
               "trying to conceive", "pcos"],
        "hi": ["माहवारी अनियमित", "पीरियड नहीं आया गर्भ की जांच", "माहवारी में ज्यादा खून", "सफेद पानी", "गर्भावस्था की जांच", "माहवारी में दर्द", "बच्चा नहीं हो रहा"],
        "hinglish": ["periods irregular hain", "period miss ho gaya", "periods me zyada bleeding", "white discharge ki problem", "pregnancy checkup karwana hai",
                     "periods me bahut dard", "baby plan kar rahe hain ho nahi raha"],
    },
    "Pediatrics": {
        "en": ["my baby has fever", "child not eating well", "infant crying a lot and not sleeping", "toddler with loose motions", "vaccination for my child",
               "my son has cough and cold", "newborn has yellow skin", "my daughter is not gaining weight"],
        "hi": ["बच्चे को बुखार", "बच्चा खाना नहीं खाता", "शिशु बहुत रोता है", "बच्चे को दस्त", "बच्चे का टीका", "बेटे को खांसी जुकाम", "नवजात पीला है"],
        "hinglish": ["bachche ko bukhar", "baccha khana nahi khata", "baby bahut rota hai", "bachche ko dast", "bachche ka teeka lagwana hai", "bete ko khansi jukam",
                     "navjaat peela hai", "beti ka vajan nahi badh raha"],
    },
    "Urology": {
        "en": ["burning while passing urine", "kidney stone pain in the side", "frequent urination at night", "blood in urine", "weak urine flow in old man",
               "pain in lower abdomen with urine infection"],
        "hi": ["पेशाब में जलन", "पथरी का दर्द", "रात में बार बार पेशाब", "पेशाब में खून", "पेशाब की धार कमजोर", "पेशाब का संक्रमण"],
        "hinglish": ["peshab me jalan", "pathri ka dard", "raat me baar baar peshab", "peshab me khoon", "peshab ruk ruk ke aata hai", "urine infection"],
    },
    "Nephrology": {
        "en": ["high creatinine", "kidney failure on dialysis", "swelling of face and legs with less urine", "protein in urine", "kidney function abnormal"],
        "hi": ["क्रिएटिनिन बढ़ा है", "किडनी खराब डायलिसिस", "चेहरे और पैरों पर सूजन पेशाब कम", "पेशाब में प्रोटीन", "गुर्दे कमजोर"],
        "hinglish": ["creatinine badha hua", "kidney kharab dialysis", "chehre aur pairon me soojan peshab kam", "urine me protein", "gurde kamzor"],
    },
    "Endocrinology": {
        "en": ["high blood sugar", "diabetes not controlled", "thyroid problem", "always thirsty and urinating a lot", "weight gain and tiredness with thyroid",
               "sugar level very high"],
        "hi": ["शुगर बढ़ी है", "डायबिटीज कंट्रोल नहीं", "थायराइड", "बहुत प्यास और बार बार पेशाब", "वजन बढ़ना थायराइड"],
        "hinglish": ["sugar badhi hui", "diabetes control nahi", "thyroid ki problem", "bahut pyaas lagti hai", "sugar 300 aa rahi"],
    },
    "Psychiatry": {
        "en": ["feeling sad and hopeless", "anxiety and panic attacks", "cannot sleep at night", "too much stress", "no interest in anything", "overthinking and fear"],
        "hi": ["उदासी और निराशा", "घबराहट और बेचैनी", "रात को नींद नहीं आती", "बहुत तनाव", "किसी चीज़ में मन नहीं लगता", "डर लगता रहता है"],
        "hinglish": ["udaas rehta hoon", "ghabrahat aur bechaini", "neend nahi aati", "bahut tension hai", "kisi cheez me mann nahi lagta", "dar lagta rehta hai"],
    },
    "Dentistry": {
        "en": ["toothache", "bleeding gums", "cavity in tooth", "swollen gum and jaw pain", "sensitive teeth", "wisdom tooth pain"],
        "hi": ["दांत में दर्द", "मसूड़ों से खून", "दांत में कीड़ा", "मसूड़े सूजे", "ठंडा पानी लगता है दांत में", "अक्ल दाढ़ में दर्द"],
        "hinglish": ["daant me dard", "masoodon se khoon", "daant me keeda", "masoode sooj gaye", "thanda paani lagta hai daant me", "akal daadh me dard"],
    },
    "Oncology": {
        "en": ["lump in breast", "unexplained weight loss and lump", "non healing ulcer in mouth", "cancer treatment", "swelling in neck that keeps growing",
               "chemotherapy follow up"],
        "hi": ["स्तन में गांठ", "वजन घटना और गांठ", "मुंह में छाला ठीक नहीं होता", "कैंसर का इलाज", "गर्दन में गांठ बढ़ रही"],
        "hinglish": ["breast me gaanth", "vajan ghat raha aur gaanth", "munh me chhala theek nahi hota", "cancer ka ilaaj", "gardan me gaanth badh rahi"],
    },
    "General Surgery": {
        "en": ["swelling in groin", "hernia bulge", "piles with bleeding", "gallstones", "appendix pain in right lower abdomen", "abscess with pus", "varicose veins in legs"],
        "hi": ["जांघ के पास सूजन", "हर्निया", "बवासीर में खून", "पित्त की पथरी", "दाईं तरफ पेट के नीचे दर्द", "फोड़ा और मवाद", "पैरों में नसें फूली"],
        "hinglish": ["jaangh ke paas soojan", "hernia ka ubhaar", "bawaseer me khoon", "pitt ki pathri", "right side pet ke neeche dard", "foda aur pus",
                     "pairon me nase phooli"],
    },
}

FRAMES = {
    "en": ["{p}", "I have {p}", "my father has {p}", "my mother has {p} for 3 days", "{p} since last week", "wife has {p}", "suffering from {p} for a month",
           "{p}, what should I do", "I am 45 and have {p}", "{p} in Lucknow, which doctor"],
    "hi": ["{p}", "मुझे {p}", "पापा को {p}", "मेरी मां को 3 दिन से {p}", "पिछले हफ्ते से {p}", "पत्नी को {p}", "एक महीने से {p}", "{p} क्या करें",
           "{p} किस डॉक्टर को दिखाएं"],
    "hinglish": ["{p}", "mujhe {p}", "papa ko {p}", "meri mummy ko 3 din se {p}", "pichle hafte se {p}", "wife ko {p}", "ek mahine se {p}", "{p} kya karein",
                 "{p} kis doctor ko dikhaye"],
}


# Single words and short terms a triage nurse links to each specialty (English, Hindi, Hinglish).
# Each becomes a short training example, so the model knows the vocabulary, not just whole sentences.
VOCAB: dict[str, list[str]] = {
    "General Medicine": ["fever", "viral", "weakness", "fatigue", "chills", "malaria", "typhoid", "dengue", "flu", "sneezing", "common cold",
                         "बुखार", "जुकाम", "छींक", "कमजोरी", "थकान", "मलेरिया", "टाइफाइड", "डेंगू", "bukhaar", "bukhar", "jukam", "zukam", "chheenk",
                         "kamzori", "thakaan", "fever utar nahi raha"],
    "Cardiology": ["heart", "palpitations", "pounding heart", "hypertension", "blood pressure", "bp", "angina", "heart attack history", "ecg abnormal",
                   "chest heaviness", "दिल", "धड़कन", "बीपी", "रक्तचाप", "सीने में भारीपन", "dil", "dhadkan", "dil zor se dhadakta", "bp ki reading"],
    "Pulmonology": ["cough", "phlegm", "sputum", "wheeze", "wheezing", "asthma", "inhaler", "bronchitis", "tb", "tuberculosis", "pneumonia",
                    "breathless", "smoker cough", "खांसी", "बलगम", "दमा", "घरघराहट", "सांस फूलना", "टीबी", "khansi", "khaansi", "balgam",
                    "seeti ki awaaz", "saans ki takleef", "ghar ghar awaaz"],
    "Gastroenterology": ["acidity", "heartburn", "reflux", "acid in throat", "gas", "bloating", "indigestion", "constipation", "diarrhoea",
                         "loose stools", "vomiting", "jaundice", "liver", "black stools", "एसिडिटी", "गैस", "कब्ज", "दस्त", "उल्टी", "पीलिया",
                         "लिवर", "पेट भारी", "pet", "gas", "kabz", "pet saaf nahi", "dast", "ulti", "acidity", "pet bhaari"],
    "Orthopedics": ["knee", "knees", "back pain", "spine", "joint", "joints", "arthritis", "shoulder", "frozen shoulder", "neck", "hip", "ankle",
                    "wrist", "bone", "fracture", "sprain", "slip disc", "घुटना", "घुटने", "कमर", "जोड़", "कंधा", "गर्दन", "हड्डी", "मोच",
                    "ghutna", "ghutne", "kamar", "jod", "kandha", "gardan", "haddi", "moch", "sciatica"],
    "Neurology": ["headache", "migraine", "dizziness", "vertigo", "balance problem", "numbness", "tingling", "pins and needles", "tremor",
                  "seizure", "fits", "epilepsy", "memory loss", "forgetfulness", "dementia", "paralysis history", "सिरदर्द", "चक्कर",
                  "सुन्न", "झनझनाहट", "कंपन", "मिर्गी", "भूलना", "संतुलन", "sir dard", "chakkar", "sunn", "jhunjhuni", "mirgi", "bhoolna"],
    "ENT": ["ear", "ear pain", "ear discharge", "hearing", "deaf", "tinnitus", "throat", "sore throat", "tonsils", "snoring", "nose", "sinus",
            "blocked nose", "nosebleed", "voice", "hoarseness", "कान", "गला", "नाक", "साइनस", "टॉन्सिल", "आवाज", "kaan", "gala", "naak",
            "sinus", "kharaash", "awaaz", "kharatte"],
    "Ophthalmology": ["eye", "eyes", "vision", "blurry", "hazy vision", "cataract", "glasses", "spectacles", "red eye", "conjunctivitis",
                      "watery eyes", "eye injury", "night vision", "आंख", "आंखें", "नजर", "चश्मा", "मोतियाबिंद", "धुंधला", "aankh", "aankhen",
                      "nazar", "chashma", "motiyabind", "dhundhla", "aankh aana"],
    "Dermatology": ["skin", "rash", "itching", "itchy", "eczema", "psoriasis", "acne", "pimples", "hair fall", "hair loss", "dandruff",
                    "ringworm", "fungal", "white patches", "vitiligo", "sores", "त्वचा", "खुजली", "दाने", "मुंहासे", "बाल झड़ना", "दाद",
                    "सफेद दाग", "चकत्ते", "khujli", "daane", "muhase", "baal girna", "daad", "chakatte", "skin allergy"],
    "Obstetrics & Gynecology": ["period", "periods", "menstrual", "late period", "pregnancy", "pregnant", "antenatal", "white discharge",
                                "leucorrhoea", "pcos", "pcod", "infertility", "conceive", "uterus", "माहवारी", "पीरियड", "गर्भ",
                                "गर्भावस्था", "सफेद पानी", "बांझपन", "periods", "mahwari", "garbh", "pregnancy", "safed paani", "baby nahi ho raha"],
    "Pediatrics": ["baby", "infant", "newborn", "toddler", "child", "kid", "my son", "my daughter", "1 year old", "2 year old", "5 year old",
                   "vaccination", "growth", "not gaining weight", "breastfeeding", "बच्चा", "बच्चे", "शिशु", "नवजात", "बेटा", "बेटी",
                   "टीका", "दूध नहीं पीता", "baccha", "bachcha", "bachche", "shishu", "beta", "beti", "teeka", "chhota baccha"],
    "Urology": ["urine", "urination", "burning urine", "painful urination", "uti", "kidney stone", "stone pain", "renal colic", "prostate",
                "blood in urine", "frequent urination", "पेशाब", "पेशाब में जलन", "पथरी", "प्रोस्टेट", "peshab", "pathri", "urine infection",
                "pesaab", "prostate"],
    "Nephrology": ["kidney", "kidneys", "creatinine", "urea", "dialysis", "kidney failure", "ckd", "foamy urine", "protein in urine",
                   "puffy face", "kidney transplant", "किडनी", "गुर्दे", "क्रिएटिनिन", "डायलिसिस", "पेशाब में झाग", "kidney", "gurde",
                   "creatinine", "dialysis", "peshab me jhaag"],
    "Endocrinology": ["diabetes", "sugar", "blood sugar", "fasting sugar", "hba1c", "insulin", "thyroid", "hypothyroid", "goitre",
                      "excess thirst", "hormone", "obesity", "शुगर", "मधुमेह", "थायराइड", "इंसुलिन", "प्यास", "sugar", "madhumeh",
                      "thyroid", "insulin", "pyaas"],
    "Psychiatry": ["depression", "sad", "low mood", "crying", "anxiety", "worry", "panic", "stress", "insomnia", "sleep problem",
                   "overthinking", "racing thoughts", "lonely", "addiction", "उदास", "डिप्रेशन", "चिंता", "घबराहट", "तनाव", "नींद",
                   "अकेलापन", "udaas", "depression", "chinta", "ghabrahat", "tension", "neend", "akelapan", "nasha"],
    "Dentistry": ["tooth", "teeth", "toothache", "molar", "gums", "bleeding gums", "cavity", "wisdom tooth", "loose tooth", "broken tooth",
                  "bad breath", "दांत", "दाढ़", "मसूड़े", "कीड़ा", "daant", "daadh", "masoode", "keeda", "munh se badbu"],
    "Oncology": ["cancer", "tumour", "tumor", "malignancy", "biopsy", "chemotherapy", "radiation therapy", "lump", "growth", "mass",
                 "non healing ulcer", "कैंसर", "गांठ", "ट्यूमर", "बायोप्सी", "कीमो", "cancer", "gaanth", "tumour", "biopsy", "chemo"],
    "General Surgery": ["hernia", "bulge", "groin swelling", "umbilical swelling", "piles", "haemorrhoids", "fissure", "fistula", "anal pain",
                        "gallstones", "appendicitis", "abscess", "boil", "pus", "varicose veins", "हर्निया", "बवासीर", "भगंदर", "गुदा",
                        "फोड़ा", "मवाद", "पित्त की पथरी", "hernia", "bawaseer", "bhagandar", "foda", "mawaad", "pus", "naabhi ke paas ubhaar"],
}


def vocab_rows() -> list[dict]:
    from . import triage
    rows = [{"text": w, "specialty": s, "lang": "vocab", "source": "vocab"} for s, ws in VOCAB.items() for w in ws]
    rows += [{"text": w, "specialty": s, "lang": "vocab", "source": "keywords"}
             for s, ws in triage.SPECIALTY_KEYWORDS.items() for w in ws]
    return rows


def public_rows(split: str) -> list[dict]:
    rows = []
    with open(DATA / "symptom2diagnosis.jsonl", encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            if r["split"] == split:
                rows.append({"text": r["text"], "specialty": r["specialty"], "lang": "en", "source": "symptom2diagnosis"})
    return rows


# Additional authored examples for lower-recall specialties on the development set.
EXTRA = {
    "ENT": {
        "en": ["loss of hearing on the left", "persistent hoarse voice", "earwax blocking hearing", "sinus congestion"],
        "hi": ["सुनाई कम देता है", "आवाज बैठी हुई है", "कान से पानी निकलता है", "गले के टॉन्सिल सूजे हैं"],
        "hinglish": ["sunai kam deta hai", "gala baith gaya", "kaan beh raha hai", "naak ki haddi tedhi"],
    },
    "Endocrinology": {
        "en": ["underactive thyroid gland", "diabetes control review", "raised HbA1c"],
        "hi": ["थायराइड हार्मोन कम है", "मधुमेह नियंत्रण में नहीं", "इंसुलिन की जांच"],
        "hinglish": ["sugar control nahi ho rahi", "thyroid gland ki dikkat", "diabetes ka followup"],
    },
    "General Surgery": {
        "en": ["groin hernia repair", "anal fissure problem", "gallstone operation"],
        "hi": ["पित्त की थैली का ऑपरेशन", "बवासीर के मस्से", "नाभि का हर्निया"],
        "hinglish": ["bawaseer ke masse", "nabhi ka hernia", "gall bladder operation"],
    },
    "Neurology": {
        "en": ["recurring seizures", "migraine with aura", "involuntary shaking of limbs"],
        "hi": ["मिर्गी के दौरे आते हैं", "हाथ पैर कांपते हैं", "नसों में झनझनाहट"],
        "hinglish": ["mirgi ka daura", "haath pair kaanpte hain", "baar baar migraine"],
    },
    "Obstetrics & Gynecology": {
        "en": ["irregular menstrual cycle", "antenatal visit", "painful menstruation"],
        "hi": ["गर्भावस्था की जांच", "अनियमित मासिक धर्म", "सफेद पानी की समस्या"],
        "hinglish": ["mahina time par nahi aata", "pregnancy checkup", "periods irregular hain"],
    },
    "Ophthalmology": {
        "en": ["eyesight getting weaker", "cataract review", "double vision"],
        "hi": ["दृष्टि कमजोर हो रही है", "आंख से पानी बहता है", "मोतियाबिंद की जाँच"],
        "hinglish": ["nazar kamzor ho gayi", "aankh se paani nikalta", "chashme ka number badha"],
    },
}


# Short descriptions of common referral reasons, authored for training.
MORE_EXAMPLES = {
    "Ophthalmology": {
        "en": ["foggy vision with cataracts", "persistent eye strain"],
        "hi": ["पलक में सूजन है", "धूप में आंखें चुभती हैं"],
        "hinglish": ["aankh me dhund dikhti", "nazar ka test chahiye"],
    },
    "Pediatrics": {
        "en": ["routine toddler checkup", "infant growth review"],
        "hi": ["शिशु के विकास की जांच", "बच्ची का टीका लगवाना है"],
        "hinglish": ["baby ka teeka lagana hai", "bachhe ki growth kam hai"],
    },
    "Cardiology": {
        "en": ["irregular pulse at rest", "review after cardiac bypass"],
        "hi": ["दिल की धड़कन अनियमित है", "हृदय वाल्व की समस्या"],
        "hinglish": ["dil ki dhadkan ruk ruk ke", "heart valve checkup"],
    },
    "Dermatology": {
        "en": ["patches of scaly skin", "persistent acne on cheeks"],
        "hi": ["त्वचा सूख कर फटती है", "चेहरे पर फुंसियां हैं"],
        "hinglish": ["skin me daag aur khujli", "cheeks par pimples"],
    },
    "Pulmonology": {
        "en": ["chronic bronchitis review", "wheezing with exertion"],
        "hi": ["दमे की पुरानी शिकायत है", "फेफड़ों में संक्रमण"],
        "hinglish": ["saans me seeti ki sound", "purana dama hai"],
    },
    "General Medicine": {
        "en": ["fever with aching muscles", "ongoing fatigue and chills"],
        "hi": ["बुखार के साथ अकड़न है", "थकावट और बदन दर्द है"],
        "hinglish": ["halka bukhar aur susti", "viral fever hua hai"],
    },
    "Dentistry": {
        "en": ["broken dental filling", "pain when chewing on a molar"],
        "hi": ["दांत में छेद है", "मसूड़ों की सफाई करवानी है"],
        "hinglish": ["daant ki filling nikal gayi", "daadh me keeda hai"],
    },
    "Urology": {
        "en": ["enlarged prostate symptoms", "repeated urinary infections"],
        "hi": ["मूत्र में जलन है", "प्रोस्टेट का इलाज करवाना है"],
        "hinglish": ["urine pass karne me jalan", "prostate ki jaanch"],
    },
    "Nephrology": {
        "en": ["review of impaired kidney function", "renal failure care"],
        "hi": ["किडनी की कार्यक्षमता घटी है", "डायलिसिस की जरूरत बताई है"],
        "hinglish": ["creatinine badha hua mila", "kidney failure ka treatment"],
    },
    "Oncology": {
        "en": ["follow up after tumour radiation", "cancer treatment planning"],
        "hi": ["कैंसर की दवा पर सलाह", "कीमो के बाद की जांच"],
        "hinglish": ["cancer ka follow up", "chemotherapy centre bataye"],
    },
    "Gastroenterology": {
        "en": ["acid reflux after meals", "frequent indigestion and belching"],
        "hi": ["पेट की जलन और अपच", "बार बार खट्टी डकारें"],
        "hinglish": ["pet me acidity rehti", "gas aur badhazmi ki problem"],
    },
    "Orthopedics": {
        "en": ["ankle sprain after running", "stiffness in knee joint"],
        "hi": ["टखने में मोच आ गई", "घुटने का जोड़ अकड़ता है"],
        "hinglish": ["kandhe ka joint dukhta", "haddi toot gayi hai"],
    },
    "ENT": {
        "en": ["muffled sounds in both ears", "drainage from the ear", "repeated tonsil infections"],
        "hi": ["कान का पर्दा फट गया", "नाक से सांस लेने में रुकावट", "सुनने में परेशानी है"],
        "hinglish": ["kaan me mail jama hai", "tonsil ki takleef", "awaaz baith jaati hai"],
    },
    "General Surgery": {
        "en": ["painful anal abscess", "surgical consult for gall bladder stones", "inguinal swelling from hernia"],
        "hi": ["भगंदर की तकलीफ", "अपेंडिक्स की सर्जरी", "पेट का हर्निया दिखाना है"],
        "hinglish": ["piles ka operation", "appendix nikalwana hai", "bhagandar ka ilaj"],
    },
    "Neurology": {
        "en": ["epilepsy medication review", "tremors in my hands", "nerve conduction problems"],
        "hi": ["दौरे पड़ने की पुरानी बीमारी है", "नस की कमजोरी", "कंपकंपी और हाथों में कंपन"],
        "hinglish": ["hath me tremor", "epilepsy ka checkup", "daure padte rehte hain"],
    },
    "Endocrinology": {
        "en": ["high blood sugar on repeat tests", "thyroid hormone imbalance"],
        "hi": ["डायबिटीज का फॉलोअप", "थायराइड का स्तर बिगड़ा है"],
        "hinglish": ["blood glucose bahut badha", "thyroid test gadbad hai"],
    },
    "Psychiatry": {
        "en": ["repeated anxious thoughts", "depressed mood with insomnia"],
        "hi": ["कई हफ्तों से उदासी और बेचैनी महसूस कर रहा हूँ", "घबराहट से सो नहीं पाता"],
        "hinglish": ["depression ke liye madad", "ghabrahat aur darr lagta hai"],
    },
    "Obstetrics & Gynecology": {
        "en": ["prenatal consultation", "missed menstrual periods"],
        "hi": ["गर्भवती महिला की नियमित देखभाल", "माहवारी रुक गई है"],
        "hinglish": ["mahavari me takleef", "garbhavastha ki dekhbhal"],
    },
}


def seed_rows(frames_per_phrase: int = 4, seed: int = 11) -> list[dict]:
    rng = random.Random(seed)
    rows = []
    for spec, by_lang in SEED.items():
        for lang, phrases in by_lang.items():
            for p in phrases:
                for fr in rng.sample(FRAMES[lang], frames_per_phrase):
                    rows.append({"text": fr.format(p=p), "specialty": spec, "lang": lang, "source": "seed"})
    return rows


def training_rows() -> list[dict]:
    additions = [dict(text=text, specialty=spec, lang=lang, source="extra_v4" if examples is MORE_EXAMPLES else "handwritten")
                 for examples in (EXTRA, MORE_EXAMPLES) for spec, groups in examples.items() for lang, texts in groups.items() for text in texts]
    return public_rows("train") + seed_rows() + vocab_rows() + additions


def test_rows(name: str = "triage_test.jsonl") -> list[dict]:
    with open(DATA / name, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]
