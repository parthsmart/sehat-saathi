"""Conversation-only navigation. No patient state is stored between requests."""
from __future__ import annotations

import re

from ..ml import bilingual, departments, triage, questions
from . import nlu, patient_context as pc, symptom_followup as sf

# Each prompt has a matching signal so volunteered details skip the question.
DURATION = (r"\b(?:today|yesterday|since|last|ago|recently|tonight|aaj|kal|parso|din|mahine|hafte|hafton|ghante)\b|\d*\s*(?:minutes?|hours?|days?|weeks?|months?|years?)\b|दिन|महीन|हफ्त|सप्ताह|साल|कल|आज|घंट|(?:सुबह|शाम|रात) से|(?:subah|shaam|raat) se",
            "When did this start?", "यह परेशानी कब शुरू हुई?")
CHANGE = (r"worse|worsening|improv|better|same|unchanged|stable|increas|badh|bad raha|kam ho|theek ho|बढ़|घट|कम हो|कम हुआ|वैस[ीाे]|wais[iae]|koi far[ak]|कोई फ़?र्क|कोई बदलाव नहीं|जैस[ीाे]",
          "Has it been getting better, worse, or staying about the same?", "यह तकलीफ़ बढ़ रही है, कम हो रही है या वैसी ही है?")
IMPACT = (r"stairs|walk|sleep|work|daily|सीढ़|चलने|सोने|काम",
          "Which daily activity is hardest because of this?", "इससे रोज़ का कौन सा काम सबसे ज़्यादा मुश्किल हो रहा है?")
# Topic, specialty, useful detail, English question, Hindi question
TOPICS = [
    (r"knees?|ghutn|घुटन[ाेों]", "Orthopedics", r"both|left|right|one knee|दोनों|बाएं|दाएं|एक घुट|दोनो|dono|ek ghut|baay|daay|बाय|दाय|बाएँ|दाएँ",
     "Is it one knee or both?", "दर्द एक घुटने में है या दोनों में?"),
    (r"headache|head hurts|sir (?:mein |me )?dard|सिरदर्द|सिर में दर्द|सिर दुख|sar (?:mein |me )?dard|sirdard", "Neurology", r"forehead|temple|behind|side|back of|माथ|तरफ़|पीछे|कनपटी|math[ae]|peeche|kanpati",
     "Where in your head do you feel the pain most?", "सिर के किस हिस्से में सबसे ज़्यादा दर्द है?"),
    (r"fever|bukha+r|बुख़?ार", "General Medicine", r"degrees?|thermometer|\b(?:3[5-9]|4[0-3]|9\d|10\d)\b|तापमान|डिग्री",
     "If you measured your temperature, what was the reading?", "अगर आपने तापमान मापा है, तो कितना था?"),
    (r"cough|khaa?n?s(?:i|t|na|\b)|खांस|खाँस", "Pulmonology", r"dry|phlegm|mucus|wet|su{1,2}kh[iy]|balgam|सूख|बलगम",
     "Is the cough dry or are you bringing up mucus?", "खाँसी सूखी है या बलगम आता है?"),
    (r"stomach|abdom|pet (?:mein |me )?dard|पेट|(?:pet|pait) (?:mein |me )?(?:jalan|marod|phool|dukh)", "Gastroenterology", r"lower|upper|left|right|navel|ऊपर|नीचे|नाभि|upar|neeche|nabhi",
     "Which part of your abdomen feels uncomfortable?", "पेट के किस हिस्से में तकलीफ़ है?"),
    (r"\brash|itch|खुजली|दाने|खुजाना|मुं?हास|मुहाँस|पिंपल|चकत्त|फुंसी|फुंसिय|\b(?:khujli|daane|muhase|chakatte|funsi)\b", "Dermatology", r"\b(?:arm|leg|face|neck|back|hand|gaal|chehre|haath|peeth|mathe|gardan|chin|pair|baazu)\b|हाथ|चेहर|पैर|गाल|पीठ|माथ|गर्दन|ठुड्डी|बांह",
     "Where on your body did it first appear?", "यह सबसे पहले शरीर के किस हिस्से पर दिखा?"),
    (r"periods?|माहवारी", "Obstetrics & Gynecology", r"last period|पिछली माहवारी",
     "When did your last period start?", "आपकी पिछली माहवारी कब शुरू हुई थी?"),
    (r"\beyes?\b|\baa?nkh|आँख|आंख", "Ophthalmology", r"left|right|both|dono|दोनों|एक आँख|एक आंख|ek aankh|ek ankh|बाईं|दाईं",
     "Is it affecting one eye or both?", "एक आँख में तकलीफ़ है या दोनों में?"),
    (r"back pain|kamar|कमर", "Orthopedics", r"lower|upper|middle|ऊपर|नीचे",
     "Is the discomfort in your upper or lower back?", "दर्द पीठ के ऊपरी हिस्से में है या नीचे?"),
]
COST = re.compile(r"\b(?:costs?|how much|price|charges?|fees?|budget|kharcha|kitna|estimate)\b|खर्च|कीमत|कितना|₹")
RESET = re.compile(r"\b(?:different (?:issue|problem|question)|new (?:problem|topic)|start over|instead|actually)\b|दूसरी समस्या")
GREETING = re.compile(r"(?:hi+|hello|hey|namaste|नमस्ते|help|can you help me)[ !?.।]*")
THANKS = re.compile(r"(?:thanks?(?: you)?|thank you|धन्यवाद|शुक्रिया|bye)[ !.।]*")


# Use the same question identity across languages, even after a language switch.
HINGLISH = re.compile(r"\b(?:hai|hain|mujhe|mera|meri|mere|dard|bukhar|khansi|ghutne|aankh|kharcha|kaise|namaste|chahiye|kahan|kab|dikhana|par|mujhko|khaa?n?s(?:i|ta|ti)?|khujli|chehre|daane|bukhaar|hoon|hota|hoti|ghutna|ghutno|ankh|raha|rahi|se|mein|ko|wali|khaans)\b")
# Specialty -> English subject, Hindi subject, Romanized subject, detail question
SUBJECTS = {
    "Orthopedics": ("knee pain", "घुटने का दर्द", "Ghutne mein dard", "Dard ek ghutne mein hai ya dono mein?"),
    "Neurology": ("headache", "सिरदर्द", "Sir mein dard", "Sir ke kis hisse mein sabse zyada dard hai?"),
    "General Medicine": ("fever", "बुखार", "Bukhar", "Agar temperature check kiya hai, toh kitna tha?"),
    "Pulmonology": ("cough", "खाँसी", "Khansi", "Khansi sukhi hai ya balgam bhi aata hai?"),
    "Gastroenterology": ("stomach discomfort", "पेट में दर्द", "Pet mein dard", "Pet ke kis hisse mein dard hai?"),
    "Dermatology": ("skin problem", "त्वचा की परेशानी", "Skin ki problem", "Sabse pehle yeh kahan dikha?"),
    "Obstetrics & Gynecology": ("change in your cycle", "माहवारी में बदलाव", "Periods mein badlav", "Last period kab shuru hua tha?"),
    "Ophthalmology": ("eye discomfort", "आँख में तकलीफ़", "Aankh mein takleef", "Ek aankh mein dikkat hai ya dono mein?"),
    "back": ("back pain", "कमर दर्द", "Kamar mein dard", "Dard peeth ke upar hai ya neeche?"),
}


# The learned topic is only a hypothesis until confirmed by the user.
CONFIRM = {
    "skin": ("Dermatology", "Is this a skin concern?", "क्या परेशानी त्वचा पर है?", "Kya dikkat skin par hai?"),
    "cough": ("Pulmonology", "Are you coughing?", "क्या आपको खाँसी आ रही है?", "Kya aapko khansi aa rahi hai?"),
    "fever": ("General Medicine", "Do you feel feverish?", "क्या आपको बुखार जैसा लग रहा है?", "Kya bukhar jaisa lag raha hai?"),
    "head": ("Neurology", "Is your head hurting?", "क्या आपके सिर में दर्द है?", "Kya sir mein dard hai?"),
    "stomach": ("Gastroenterology", "Is it in your abdomen?", "क्या तकलीफ़ पेट में है?", "Kya takleef pet mein hai?"),
    "eye": ("Ophthalmology", "Is it affecting your eyes?", "क्या तकलीफ़ आँखों में है?", "Kya dikkat aankhon mein hai?"),
    "knee": ("Orthopedics", "Is it your knee that hurts?", "क्या दर्द घुटने में है?", "Kya dard ghutne mein hai?"),
}
YES = re.compile(r"^(?:yes|haan?|han|ji|हाँ|हां|जी)(?:$|[ ,.!।])")


def confirmed_topic(turns):
    for a, b in zip(turns, turns[1:]):
        if a["role"] == "assistant" and b["role"] == "user" and YES.search(b["content"].strip().lower()):
            for spec, *prompts in CONFIRM.values():
                if a["content"] in prompts:
                    return next(t for t in TOPICS if t[1] == spec)
    return None


def current_turns(messages):
    turns = messages[-20:]
    start = 0
    topic = None
    pricing = False
    for i, m in enumerate(turns):
        if m["role"] != "user":
            continue
        line = m["content"].lower()
        found = next((item for item in TOPICS if re.search(item[0], line)), None)
        if not found and HINGLISH.search(line) and re.search(r"\bpimples?\b", line):
            found = next(item for item in TOPICS if item[1] == "Dermatology")
        if (RESET.search(line) or (found and topic and found != topic and not re.search(r"\balso\b|भी|along with|saath", line))
                or (pricing and found and not COST.search(line) and re.search(r"pain|hurts?|दर्द|dard|fever", line))):
            start, topic = i, None
            pricing = False
        pricing = pricing or bool(COST.search(line))
        if found:
            topic = found
    return turns[start:], topic or confirmed_topic(turns[start:]), pricing


def respond(messages: list[dict], lang: str, *, auto: bool = True) -> dict:
    hi = lang == "hi"
    turns = messages[-20:]
    users = [m["content"].strip().lower() for m in turns if m["role"] == "user"]
    last = users[-1] if users else ""
    roman = auto and not hi and HINGLISH.search(last)

    def say(en, hindi, hinglish=None):
        if roman and hinglish:
            return hinglish
        return hindi if hi else en

    def answer(text="", question="", specs=None, estimate=None):
        result = {"reply": " ".join(filter(None, [text, question])), "language": lang,
                  "urgency": "routine", "specialties": specs or [], "suggested_tests": [],
                  "follow_up_questions": [question] if question else []}
        if estimate:
            result["estimate"] = estimate
        return result

    # Separate what the user said from what the assistant merely asked about.
    if THANKS.fullmatch(last):
        return answer(say("You're welcome. Take care.", "आपका स्वागत है। अपना ध्यान रखें।"))
    if GREETING.fullmatch(last):
        return answer(question=say("Hi! What would you like help with — a symptom, finding care, or a treatment cost?",
                                   "नमस्ते! आपको लक्षण, डॉक्टर ढूँढने या इलाज के खर्च में किस बारे में मदद चाहिए?"))

    turns, topic, pricing = current_turns(turns)
    roman = auto and not hi and any(HINGLISH.search(m["content"].lower()) for m in turns if m["role"] == "user")
    group, symptom_text = pc.patient(turns)
    said = " ".join(m["content"] for m in turns if m["role"] == "user")
    low = said.lower()
    asked = "\n".join(m["content"] for m in turns if m["role"] == "assistant")

    if sf.safety(turns) == "urgent" or pc.urgent(turns) or (group == "infant" and topic and topic[1] == "General Medicine"):
        result = answer(say("Please get urgent in-person medical care now. Don't wait for another chat reply.",
                            "अभी नज़दीकी अस्पताल में तुरंत जाँच कराएं। चैट के जवाब का इंतज़ार न करें।",
                            "Abhi nazdeeki hospital mein urgent check-up karayein. Chat ka intezar na karein."))
        result["urgency"] = "urgent"
        return result

    if pricing:
        details = nlu._rules(said, lang)
        code, city = details["procedure_code"], details["city"]
        # A knee symptom alone doesn't imply a knee replacement.
        if code == "SX-TKR" and not re.search(r"replacement|tkr|surgery|operation|ऑपरेशन|प्रत्यारोपण", low):
            code = None
        if code and "estimate" in asked.lower():
            latest = nlu._rules(last, lang)
            city = latest["city"] or city
            code = latest["procedure_code"] or code
        if not code:
            if "treatment or test" in asked or "इलाज या जाँच" in asked:
                return answer(say("The Cost Estimator lets you browse available procedures and tests.",
                                  "खर्च के अनुमान में आप उपलब्ध इलाज और जाँच की सूची देख सकते हैं।"))
            return answer(question=say("Which treatment or test do you want to price?",
                                       "किस इलाज या जाँच का खर्च जानना चाहते हैं?"))
        if not city and "Which city" not in asked and "किस शहर" not in asked and "Kis sheher" not in asked:
            return answer(question=say("Which city should I use for the estimate?", "किस शहर में खर्च का अनुमान चाहिए?", "Kis sheher ka kharcha dekhna hai?"))
        return answer(say(f"Open the estimate for {city} and check the hospital and room type." if city else
                          "Open the estimate and select your city before comparing costs.",
                          f"{city} का अनुमान खोलकर अस्पताल और कमरे का प्रकार जाँचें।" if city else
                          "अनुमान खोलकर पहले अपना शहर चुनें।",
                          f"{city} ka estimate kholkar hospital aur room type check kar lein." if city else
                          "Estimate kholkar apna sheher chunein."), estimate={"code": code, "city": city})

    # A department lookup never substitutes for the symptom interview.
    if not topic and not pc.WORSE.search(low) and not departments.SYMPTOM.search(low):
        pending = departments.pending(turns)
        if pending and re.fullmatch(r"(?:yes|haan?|han|ji|हाँ|हां|जी|ji haan|जी हाँ)[ .!।]*", last):
            return answer(say("Choose Find nearby to see options. Confirm OPD hours with the clinic.",
                              "‘पास में खोजें’ चुनें। ओपीडी का समय क्लिनिक से पक्का कर लें।",
                              "Find nearby se options dekhein. OPD ka time clinic se confirm kar lein."),
                          specs=[{"specialty": pending, "reason": say("You requested this department.",
                                 "आपने यह विभाग चुना है।", "Aapne yeh department chuna hai.")}])
        if pending and pc.NO.fullmatch(last):
            return answer(question=say("Which department or symptom can I help with?",
                                       "आप किस विभाग या तकलीफ़ के बारे में पूछना चाहते हैं?",
                                       "Kis department ya takleef ke baare mein poochna hai?"))
        request = departments.requested(last)
        if request and not any(q in asked for q in departments.prompts(request[0])):
            result = answer(question=say(*departments.prompts(request[0])))
            result["question_source"] = request[1]
            return result

    is_child = group in ("child", "infant", "child-unspecified")
    age_asked = any(q in asked for q in pc.AGE)
    worsening = pc.WORSE.search(low)
    if pc.KNEE.search(low) and worsening and not any(q in asked for q in pc.WEIGHT) and not re.search(
            r"can walk|can bear weight|able to walk|chal sak|चल सक", low):
        result = answer(say("Since the pain is worsening, please seek care promptly.",
                            "दर्द बढ़ रहा है, इसलिए जल्द डॉक्टर से मिलें।",
                            "Dard badh raha hai, isliye jaldi doctor se milein."), say(*pc.WEIGHT))
        result["urgency"] = "soon"
        return result

    if not age_asked and ((not group and pc.FAMILY.search(low)) or
                           (group == "child-unspecified" and (pc.FEVER.search(low) or (topic and topic[1] == "General Medicine")))):
        return answer(question=say(*pc.AGE) + " " + say(*pc.BABY))

    direct = re.search(r"which (doctor|specialist)|who should|where (can|should)|nearby|near me|find (care|a doctor)|कौन से डॉक्टर|किस डॉक्टर|किसे दिखा|kis doctor|kisko dikha|kaun se doctor", last)
    cluster = sf.topic_for(symptom_text)
    learned = bilingual.predict(symptom_text) if triage.HINDI_RE.search(low) or HINGLISH.search(low) else None
    checked = any(q in asked for _, *variants in CONFIRM.values() for q in variants)
    if learned and not topic and not cluster and not checked and not direct and not worsening:
        result = answer(question=say(*CONFIRM[learned][1:]))
        result["question_source"] = "local-bilingual"
        return result

    specs = triage.match_specialties(said)
    # A model can propose a question for an otherwise unrecognized description.
    # Its output must never become a diagnosis, urgency or specialty.
    family = questions.predict(symptom_text) if not topic and not checked and not cluster else None
    model_asked = any(q in asked for variants in questions.QUESTIONS.values() for q in variants)
    if family and not model_asked and not worsening and not re.search(r"which doctor|who should", last):
        result = answer(question=say(*questions.QUESTIONS[family]))
        result["question_source"] = "local-tfidf"
        return result
    if topic:
        specs = [{"specialty": topic[1], "reason": say("Relevant to the concern you described.", "आपकी बताई तकलीफ़ के आधार पर।")}]
    elif not cluster and not model_asked and not any(k in low for words in triage.SPECIALTY_KEYWORDS.values() for k in words):
        if re.search(r"pain|hurt|dard|दर्द", low) and "Where do you feel" not in asked and "कहाँ दर्द" not in asked and "Dard kahan" not in asked:
            return answer(question=say("Where do you feel the pain?", "आपको कहाँ दर्द है?", "Dard kahan ho raha hai?"))
        if "bothering you" not in asked and "क्या परेशानी" not in asked and "Kya dikkat ho" not in asked:
            return answer(question=say("What is bothering you most right now?", "अभी आपको सबसे ज़्यादा क्या परेशानी है?", "Kya dikkat ho rahi hai, thoda aur batayenge?"))
        return answer(say("You can describe it in your own words, or use Find care to look for a general physician.",
                          "अपने शब्दों में बताएं या सामान्य चिकित्सक खोजने के लिए ‘इलाज खोजें’ खोलें।",
                          "Aap apne shabdon mein bata sakte hain ya Find care se general physician dhoondh sakte hain."),
                      specs=[{"specialty": "General Medicine", "reason": say("Initial assessment.", "शुरुआती जाँच के लिए।", "Pehli jaanch ke liye.")}])

    name = specs[0]["specialty"]
    onset = (*DURATION, "Yeh kab se ho raha hai?")
    detail = (*IMPACT, "Roz ke kis kaam mein sabse zyada dikkat ho rahi hai?")
    learned_detail = False
    if topic:
        subject, hindi_subject, roman_subject, question = SUBJECTS["back" if topic == TOPICS[-1] else name]
        onset = (DURATION[0], f"When did the {subject} start?", f"{hindi_subject} कब से है?", f"{roman_subject} kab se hai?")
        detail = (*topic[2:], question)
        if name == "Pulmonology" and (learned == "cough" or "Khansi ke saath" in asked or "खाँसी के साथ" in asked):
            learned_detail = True
            detail = (topic[2], topic[3], "खाँसी के साथ बलगम आता है या खाँसी सूखी है?",
                      "Khansi ke saath balgam aata hai ya khansi sukhi hai?")
        # If the location is already known, the classifier can select a more useful skin question.
        if learned == "skin" and name == "Dermatology" and re.search(topic[2], symptom_text) and not any(q in asked for q in (*topic[3:], question)):
            learned_detail = True
            detail = (r"spread|phail|fail rah|फैल", *questions.QUESTIONS["skin"])
    if cluster:
        detail = sf.DETAILS[cluster]
        if cluster in sf.FIRST:
            en_subject, hi_subject, roman_subject = sf.FIRST[cluster]
            onset = (DURATION[0], f"When did the {en_subject} start?",
                     f"{hi_subject} कब शुरू हुए?", f"{roman_subject} kab shuru hua?")
    prompts = [onset, (*CHANGE, "Ab takleef kam ho rahi hai, badh rahi hai ya waisi hi hai?")]
    if not model_asked or topic or cluster:
        prompts.insert(1, detail)

    for signal, en, hindi, hinglish in prompts:
        if en == onset[1] and re.search(r"When did .* start\?|कब (?:से है|शुरू हु)|kab (?:se hai|shuru hua|se ho raha hai)\?", asked):
            continue
        if not cluster and topic and en == topic[3] and any(q in asked for q in (*topic[3:], question)):
            continue
        if direct or worsening or re.search(signal, symptom_text) or any(q in asked for q in (en, hindi, hinglish)):
            continue
        lead = ""
        if topic == TOPICS[0] and "stairs" in low and "stairs" not in asked:
            lead = say("You mentioned trouble on stairs.", "आपने सीढ़ियों पर तकलीफ़ बताई है।",
                       "Aapne seedhiyan chadhne mein dikkat batayi.")
        result = answer(lead, say(en, hindi, hinglish))
        if cluster and en in (detail[1], onset[1]):
            result["question_source"] = "symptom-groups"
        elif learned_detail and en == detail[1]:
            result["question_source"] = "local-bilingual"
        return result

    if group is None and not age_asked and (not direct or cluster):
        lead = ""
        if worsening and not any(q in asked for q in pc.WEIGHT):
            lead = say("Please arrange a prompt check-up while we narrow this down.",
                       "जल्द डॉक्टर से जाँच कराएं।", "Jaldi doctor se check-up karayein.")
        result = answer(lead, say(*pc.AGE))
        if worsening:
            result["urgency"] = "soon"
        return result

    if is_child:
        name = "Pediatrics"
        doctor = say("a pediatrician", "बाल रोग विशेषज्ञ", "bachchon ke doctor (pediatrician)")
        reason = say("A first point of care for children.", "बच्चों की शुरुआती जाँच के लिए।", "Bachchon ki pehli jaanch ke liye.")
    elif (group == "adult" and cluster in ("head", "nose") and sf.REFERRAL.search(low)
          and not re.search(r"\b(?:not|never|nahi|nhi)\b|नहीं", low)):
        if cluster == "head":
            name = "Neurology"
            doctor = say("a neurologist", "न्यूरोलॉजिस्ट", "neurologist")
        else:
            name = "ENT"
            doctor = say("an ENT doctor", "कान, नाक और गले के डॉक्टर", "ENT doctor")
        reason = say("You mentioned a doctor's referral. Follow the department on your referral.",
                     "आपने रेफ़रल बताया है। पर्ची पर लिखे विभाग को प्राथमिकता दें।",
                     "Aapne referral bataya hai. Parchi par likhe department ko priority dein.")
    elif topic and name in ("Orthopedics", "Dermatology", "Ophthalmology", "Obstetrics & Gynecology") and (group or direct):
        doctor = say(*{
            "Orthopedics": ("an orthopedic doctor", "हड्डी और जोड़ के डॉक्टर", "haddi aur jodon ke doctor"),
            "Dermatology": ("a dermatologist", "त्वचा विशेषज्ञ", "skin specialist"),
            "Ophthalmology": ("an eye doctor", "आँखों के डॉक्टर", "aankhon ke doctor"),
            "Obstetrics & Gynecology": ("a gynecologist", "स्त्री रोग विशेषज्ञ", "gynecologist"),
        }[name])
        reason = say("For the specific concern you described.", "आपकी बताई तकलीफ़ के लिए।", "Aapki batayi hui takleef ke liye.")
    else:
        name = "General Medicine"
        doctor = say("a general physician", "सामान्य चिकित्सक", "general physician")
        reason = say("For an initial assessment and referral if needed.", "शुरुआती जाँच और ज़रूरत पर रेफ़रल के लिए।",
                     "Pehli jaanch aur zaroorat par referral ke liye.")
    text = say(f"Start with {doctor}. Choose Find nearby below to see local options.",
               f"पहले {doctor} से मिलें। नज़दीकी विकल्प देखने के लिए ‘पास में खोजें’ चुनें।",
               f"Pehle {doctor} se milein. Paas ke options ke liye Find nearby chunein.")
    if name in ("ENT", "Neurology"):
        text = say(f"If your referral names a department, follow it. Otherwise, you could start with {doctor}.",
                   f"पर्ची पर विभाग लिखा हो तो वहीं जाएँ। अगर नहीं, तो {doctor} से मिल सकते हैं।",
                   f"Parchi par department likha hai toh wahin jaayein. Warna {doctor} se mil sakte hain.")
    if worsening:
        text = say(f"Since this is getting worse, please see {doctor} promptly.",
                   f"तकलीफ़ बढ़ रही है। जल्द {doctor} से मिलें।",
                   f"Takleef badh rahi hai. Jaldi {doctor} se milein.")
    specs = [{"specialty": name, "reason": reason}]
    if "nearby clinic or planning" in asked or "पास का क्लिनिक" in asked or "clinic dhoondhna" in asked:
        return answer(say("Use Find nearby below to check local options and opening hours.",
                          "नीचे ‘पास में खोजें’ चुनकर क्लिनिक देखें।",
                          "Neeche Find nearby se paas ke clinics dekhein."), specs=specs)
    if text in asked:
        return answer(question=say("Would you like help finding a nearby clinic or planning the visit?",
                                   "क्या आपको पास का क्लिनिक खोजने या विज़िट की तैयारी में मदद चाहिए?",
                                   "Paas mein clinic dhoondhna hai ya visit plan karni hai?"))
    result = answer(text, specs=specs)
    if worsening:
        result["urgency"] = "soon"
    return result
