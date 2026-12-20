"""Medical report summarisation (text in). OCR of images/PDFs is a planned extension."""

from __future__ import annotations

import json
import logging
import re

import anthropic

from ..config import DISCLAIMER_EN, settings
from .assistant import _get_client

log = logging.getLogger(__name__)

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


def summarize(text: str) -> dict:
    if settings.use_llm:
        out = _claude(text)
        if out:
            return {**out, "engine": "claude", "disclaimer": DISCLAIMER_EN}
    return {**_rules(text), "engine": "rules", "disclaimer": DISCLAIMER_EN}


def _claude(text: str) -> dict | None:
    try:
        r = _get_client().beta.messages.create(
            model=settings.llm_model, max_tokens=6000,
            system=("Summarise this medical report for a patient in plain, simple English. Explain each abnormal "
                    "value in one sentence. Do not diagnose or recommend treatment; suggest questions to ask the doctor."),
            messages=[{"role": "user", "content": text[:30000]}],
            output_config={"effort": "low", "format": {"type": "json_schema", "schema": SCHEMA}},
            betas=["server-side-fallback-2026-07-01"], fallbacks="default",
        )
    except (anthropic.APIStatusError, anthropic.APIConnectionError, TypeError) as e:
        log.warning("Report summary via Claude failed (%s); using rules", type(e).__name__)
        return None
    if r.stop_reason in ("refusal", "max_tokens"):
        return None
    t = next((b.text for b in r.content if b.type == "text"), None)
    try:
        return json.loads(t) if t else None
    except json.JSONDecodeError:
        return None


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
