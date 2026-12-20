"""Medical report summarisation (text in; scan.py turns photos/PDFs into text)."""

from __future__ import annotations

import re

from ..config import DISCLAIMER_EN
from . import llm

# name pattern, low, high, unit
REF_RANGES = {
    "hemoglobin": (r"h(a)?emoglobin|\bhb\b", 12.0, 17.0, "g/dL"),
    "wbc": (r"\bwbc\b|total leu[ck]ocyte", 4000, 11000, "/µL"),
    "platelets": (r"platelet", 150000, 450000, "/µL"),
    "fasting glucose": (r"fasting (blood )?(glucose|sugar)|\bfbs\b", 70, 100, "mg/dL"),
    "hba1c": (r"hba1c", 4.0, 5.7, "%"),
    "creatinine": (r"creatinine", 0.6, 1.3, "mg/dL"),
    "total cholesterol": (r"total cholesterol", 0, 200, "mg/dL"),
    "ldl": (r"\bldl\b", 0, 100, "mg/dL"),
    "tsh": (r"\btsh\b", 0.4, 4.5, "mIU/L"),
}

SCHEMA = {
    "type": "object",
    "properties": {
        "summary": {"type": "string"},
        "findings": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "test": {"type": "string"}, "value": {"type": "string"},
                    "status": {"type": "string", "enum": ["normal", "low", "high", "unclear"]},
                    "plain_meaning": {"type": "string"},
                },
                "required": ["test", "value", "status", "plain_meaning"],
                "additionalProperties": False,
            },
        },
        "questions_for_doctor": {"type": "array", "items": {"type": "string"}},
        "suggested_specialty": {"type": "string"},
    },
    "required": ["summary", "findings", "questions_for_doctor", "suggested_specialty"],
    "additionalProperties": False,
}


SYSTEM = ("Summarise this medical report for a patient in plain, simple English. Explain each abnormal value in "
          "one sentence. Copy test values exactly as written in the report. Do not diagnose or recommend treatment; "
          "suggest questions to ask the doctor.")

_NUM = re.compile(r"\d+(?:\.\d+)?")


def summarize(text: str) -> dict:
    """Free LLM providers first (same layer as the rest of the app), checked against the report text;
    the rules engine is the fallback and the authority on status for the tests it knows."""
    rules = _rules(text)
    for name in llm.extractors()[:2]:
        out = _checked(llm.call_json(name, SYSTEM, text[:30000], SCHEMA, 2000), text, rules)
        if out:
            return {**out, "engine": name, "disclaimer": DISCLAIMER_EN}
    return {**rules, "engine": "rules", "disclaimer": DISCLAIMER_EN}


def _checked(out: dict | None, text: str, rules: dict) -> dict | None:
    """Reject malformed replies; drop findings whose numbers are not in the report; let the rules
    engine decide normal/low/high for tests it has reference ranges for."""
    if not isinstance(out, dict) or not isinstance(out.get("summary"), str) or not isinstance(out.get("findings"), list):
        return None
    source = set(_NUM.findall(text.replace(",", "")))
    known = {f["test"]: f["status"] for f in rules["findings"]}
    findings = []
    for f in out["findings"]:
        if not isinstance(f, dict) or not all(isinstance(f.get(k), str) for k in ("test", "value", "plain_meaning")):
            continue
        nums = _NUM.findall(f["value"].replace(",", ""))
        if nums and not all(n in source for n in nums):
            continue  # value not found in the report: likely hallucinated
        status = f.get("status") if f.get("status") in ("normal", "low", "high", "unclear") else "unclear"
        for name, (pat, *_r) in REF_RANGES.items():
            if name in known and re.search(pat, f["test"], re.I):
                status = known[name]
                break
        findings.append({"test": f["test"], "value": f["value"], "status": status, "plain_meaning": f["plain_meaning"]})
    if not findings and rules["findings"]:
        findings = rules["findings"]
    qs = [q for q in out.get("questions_for_doctor") or [] if isinstance(q, str)][:6] or rules["questions_for_doctor"]
    spec = out.get("suggested_specialty") if isinstance(out.get("suggested_specialty"), str) else rules["suggested_specialty"]
    return {"summary": out["summary"], "findings": findings, "questions_for_doctor": qs, "suggested_specialty": spec}


def _rules(text: str) -> dict:
    findings = []
    for line in text.splitlines():
        for name, (pat, lo, hi, unit) in REF_RANGES.items():
            if re.search(pat, line, re.I):
                m = re.search(r"(\d+(?:\.\d+)?)", line.split(":", 1)[-1].replace(",", ""))
                if not m:
                    continue
                v = float(m.group(1))
                status = "low" if v < lo else "high" if v > hi else "normal"
                findings.append({"test": name, "value": f"{m.group(1)} {unit}", "status": status,
                                 "plain_meaning": f"Typical range is about {lo}–{hi} {unit}; this is {status}."})
                break
    abnormal = [f for f in findings if f["status"] != "normal"]
    summary = (f"Found {len(findings)} recognised values; {len(abnormal)} outside the typical range."
               if findings else "Could not recognise standard lab values in this text.")
    return {"summary": summary, "findings": findings,
            "questions_for_doctor": [f"What does my {f['test']} result mean for me?" for f in abnormal][:4],
            "suggested_specialty": "General Medicine"}
