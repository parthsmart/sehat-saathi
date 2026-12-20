"""Questions and safety checks for multi-symptom messages. No diagnosis inference."""
import re

from ..ml import symptom_groups as sg

# A signal means the user already supplied this detail.
DETAILS = {
    "nose": (r"season|dust|pollen|trigger|dhool|mausam|धूल|मौसम|पराग",
             "Does this happen around dust or pollen?", "क्या धूल या पराग के संपर्क में आने पर ऐसा होता है?",
             "Kya dhool ya pollen ke aas-paas aisa hota hai?"),
    "head": (r"first time|before|recurr|often|pehle|baar baar|पहली बार|पहले|बार[ -]बार",
             "Have you had headaches like this before?", "क्या पहले भी ऐसा सिरदर्द हुआ है?",
             "Kya pehle bhi aisa sir dard hua hai?"),
    "aches": (r"dry|mucus|phlegm|sukh[iy]|balgam|सूख|बलगम",
              "Is the cough dry or are you bringing up mucus?", "खाँसी सूखी है या बलगम आता है?",
              "Khansi sukhi hai ya balgam bhi aata hai?"),
    "chills": (r"thermometer|temperature|degrees|तापमान|डिग्री|\b(?:3[5-9]|4[0-3]|9\d|10\d)\b",
               "What temperature did you measure, if any?", "अगर बुखार मापा है तो कितना था?",
               "Agar temperature check kiya hai, toh kitna tha?"),
    "joints": (r"knee|ankle|wrist|finger|ghutn|kalai|घुटन|कलाई|टखन",
               "Which joints hurt most?", "किन जोड़ों में सबसे ज़्यादा दर्द है?",
               "Kin jodon mein sabse zyada dard hai?"),
    "abdomen": (r"lower|upper|left|right|navel|ऊपर|नीचे|नाभि|upar|neeche|nabhi",
                "Where in your abdomen is the pain strongest?", "पेट में सबसे ज़्यादा दर्द कहाँ है?",
                "Pet mein sabse zyada dard kahan hai?"),
    "taste": (r"smell|scent|soongh|khushboo|सूंघ|सूँघ|गंध",
              "Has your sense of smell changed too?", "क्या सूँघने की क्षमता में भी बदलाव आया है?",
              "Kya soonghne mein bhi farq lag raha hai?"),
    "thirst": (sg.TERMS["urine"], "Are you urinating more often than usual?",
               "क्या सामान्य से ज़्यादा बार पेशाब आ रहा है?", "Kya pehle se zyada baar peshab aa raha hai?"),
    "vision": (sg.TERMS["blur"], "Have you noticed any change in your vision?",
               "क्या आपको देखने में भी कोई बदलाव लगा है?", "Kya dekhne mein bhi koi farq laga hai?"),
}
REFERRAL = re.compile(r"referred me to a specialist|doctor (?:said|suggested|recommended).{0,20}specialist|doctor ne specialist (?:ko dikhane|se milne)|डॉक्टर ने विशेषज्ञ से मिलने")
FIRST = {
    "nose": ("runny nose and sneezing", "नाक बहना और छींक आना", "Naak behna aur chheenk aana"),
    "head": ("headache and nausea", "सिरदर्द और मतली", "Sir dard aur ulti jaisa lagna"),
}


def safety(turns):
    """Check the user's own history, including a short answer to a safety question."""
    text = " ".join(t["content"].lower() for t in turns if t["role"] == "user")
    signals = sg.features(text)
    for a, b in zip(turns, turns[1:]):
        if a["role"] != "assistant" or b["role"] != "user":
            continue
        if re.search(r"^(?:yes|haan?|han|ji|हाँ|हां|जी)(?:$|[ ,.!।])", b["content"].strip().lower()):
            for topic, key in (("thirst", "urine"), ("vision", "blur")):
                if any(q in a["content"] for q in DETAILS[topic][1:]):
                    signals.add(key)
    if "tight" in signals or ("head" in signals and signals & {"blur", "light"}):
        return "emergency"
    if {"thirst", "urine"} <= signals:
        if signals & {"abdomen", "nausea"} or re.search(r"vomit|confus|sleepy|rapidly worse|उल्टी|बेहोश|ulti", text):
            return "emergency"
        return "urgent"
    if "breath" in signals or ("head" in signals and re.search(r"vomit|उल्टी हो|ulti ho", text)):
        return "urgent"
    return None


def topic_for(text):
    signals = sg.features(text)
    topic = sg.predict(signals)
    # Require literal evidence before using wording that presupposes a symptom.
    required = {"head": "head", "nose": "nose", "aches": "cough", "joints": "joint",
                "abdomen": "abdomen", "chills": "fever", "taste": "taste",
                "thirst": "thirst", "vision": "head"}
    if topic == "head" and "nausea" not in signals:
        return None
    if topic == "nose" and "sneeze" not in signals:
        return None
    if topic in required and required[topic] in signals:
        return topic
    return None
