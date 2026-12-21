"""Sach ya Jhooth? Paste text directly or review text returned by /api/scan first."""
from typing import Literal

from fastapi import APIRouter, Response
from pydantic import BaseModel, Field

from ..services import factcheck

router = APIRouter(prefix="/api/factcheck", tags=["factcheck"])


class Message(BaseModel):
    text: str = Field(min_length=10, max_length=4000)
    lang: Literal["hi", "en", "hinglish"] | None = None


@router.post("")
def check(body: Message, response: Response):
    response.headers["Cache-Control"] = "no-store"
    return factcheck.check(body.text, body.lang)


@router.get("/examples")
def examples():
    return [dict(label="Made-up demo example", label_hi="काल्पनिक उदाहरण", text=text) for text in (
        "आयुष्मान कार्ड बनवाने के लिए 500 रुपये भेजें। अपना ओटीपी बताएं।",
        "Antibiotics cure viral fever.",
        "Sugar normal hai, insulin band kar do.",
        "दस्त में ओआरएस पानी की कमी दूर करता है।",
    )]
