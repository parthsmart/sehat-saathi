"""Patient context and urgent navigation checks. Never infer age from symptom duration."""
import re

AGE = ("How old is the person with symptoms?", "जिसे तकलीफ़ है उसकी उम्र कितनी है?", "Jise takleef hai unki umar kitni hai?")
BABY = ("For a baby, please include months.", "शिशु की उम्र महीनों में बताएं।", "Baby ki age months mein batayein.")
WEIGHT = ("Are you able to put weight on your legs when walking?",
          "क्या आप पैरों पर वजन डालकर चल पा रहे हैं?",
          "Kya aap pairon par wazan daal kar chal paa rahe hain?")
CHILD = re.compile(r"\b(?:child|kid|baby|infant|toddler|newborn|bachch?a|bachch?e|bachch?i)\b|बच्च|शिशु")
FAMILY = re.compile(r"\b(?:my son|my daughter|mera beta|meri beti|beta|bete|beti)\b|बेटा|बेटी|बेटे")
KNEE = re.compile(r"knee|ghutn|घुटन[ाेों]")
FEVER = re.compile(r"fever|bukha+r|बुख़?ार")
WORSE = re.compile(r"getting worse|worsening|got worse|badh rah|बढ़ रह|badhta ja|बढ़ता जा")
UNABLE = re.compile(r"(?:cannot|can't|unable to|won't|can no longer|can barely) (?:walk|stand|bear weight|put (?:any )?weight|move (?:my |the )?knee)|(?:chal|wazan|vajan|khad[ai]).{0,20}(?:nahi|nhi)|(?:चल|वजन|खड़).{0,18}नहीं|badly swollen|severely swollen|knee (?:is )?deformed")
NO = re.compile(r"^(?:no|nope|nahin?|nhi|नहीं|नही)(?:$|[ ,.!।])")
YEARS = r"(?:years?|yrs?|y/o|saal|sal|साल|वर्ष)"
MONTHS = r"(?:months?|mos?|maheene|mahine|mahina|महीने|महीना|महीनों|माह)"
AGE_VALUE = re.compile(rf"(?<!\d)(\d{{1,3}})[ -]*({YEARS}|{MONTHS})(?![a-z])")
AGE_CUE = re.compile(r"(?:\bage(?:d)?(?: is)?|\bi am|\bi'm|\bmain|\bumar|उम्र|उम्र है|मेरी उम्र|daughter is|son is)\s*[:=]?\s*(\d{1,3})(?!\d)")
OLD = re.compile(r"^[ -]*(?:old|ka\b|ki\b|ke\b|का|की|के|उम्र)")
AGE_REPLY = re.compile(rf"^(\d{{1,3}})(?:[ -]*({YEARS}|{MONTHS}))?[.!। ]*$")


def patient(turns):
    """Return 'child', 'adult', 'infant', or None and remove age spans before duration matching."""
    group, lines, previous = None, [], ""
    for m in turns:
        line = m["content"].lower().strip()
        if m["role"] == "assistant":
            previous = line
            continue
        if CHILD.search(line) or re.search(r"my (?:little|young) (?:son|daughter)", line):
            group = group or "child-unspecified"
        if re.search(r"\badult\b|वयस्क", line):
            group = "adult"
        asked = any(q.lower() in previous for q in AGE)
        match = AGE_REPLY.fullmatch(line) if asked else None
        if not match:
            for val in AGE_VALUE.finditer(line):
                prefix, suffix = line[:val.start()], line[val.end():]
                if OLD.match(suffix) or (not re.match(r"^\s*(?:se\b|से|ago)", suffix)
                                         and re.search(r"(?:age|aged|umar|उम्र|son is|daughter is|i am|i'm|mera beta|meri beti|मेरा बेटा|मेरी बेटी)\s*[:=]?\s*$", prefix)):
                    match = val
                    break
        if not match and (FAMILY.search(line) or CHILD.search(line)):
            match = re.search(r"\b(\d{1,2})[ -]*(years?|yrs?|months?)[ -]*(?:child|baby|son|daughter|boy|girl)\b", line)
        if not match:
            cue = AGE_CUE.search(line)
            if cue and not re.match(r"\s*(?:days?|hours?|din|दिन|घंटे|weeks?|months?|years?|saal|साल)", line[cue.end():]):
                match = cue
        if match:
            value = int(match[1])
            unit = match[2] if match.lastindex == 2 else ""
            if re.fullmatch(MONTHS, unit or ""):
                group = "infant" if value < 6 else "child" if value < 216 else "adult"
            elif 0 <= value <= 120:
                group = "infant" if value == 0 else "child" if value < 18 else "adult"
            line = line[:match.start()] + " " + line[match.end():]
        lines.append(line)
        previous = ""
    return group, " ".join(lines)


def urgent(turns):
    group, text = patient(turns)
    unable_reply = any(any(q in a["content"] for q in WEIGHT) and NO.search(b["content"].lower().strip())
                       for a,b in zip(turns,turns[1:]) if a["role"] == "assistant" and b["role"] == "user")
    if KNEE.search(text) and (UNABLE.search(text) or unable_reply
                             or (FEVER.search(text) and re.search(r"hot knee|knee.{0,18}(?:hot|red)|लाल|गरम|garam",text))):
        return True
    return bool(FEVER.search(text) and (group == "infant" or re.search(r"newborn|नवजात|\d+[ -]weeks?[ -]old", text)))
