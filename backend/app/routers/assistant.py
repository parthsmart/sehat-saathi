from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..db import get_db
from ..services import assistant, reports
from .facilities import emergency

router = APIRouter(prefix="/api", tags=["assistant"])


class Msg(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=4000)


class ChatIn(BaseModel):
    messages: list[Msg] = Field(min_length=1, max_length=40)
    lang: Literal["en", "hi"] | None = None
    lat: float | None = None
    lng: float | None = None


@router.post("/assistant/chat")
def chat(body: ChatIn, db: Session = Depends(get_db)):
    result = assistant.chat([m.model_dump() for m in body.messages], body.lang)
    if result.get("show_emergency") and body.lat is not None:
        result["nearest_emergency"] = emergency(body.lat, body.lng, 3, db)["results"]
    return result


class ReportIn(BaseModel):
    text: str = Field(min_length=10, max_length=60000)


@router.post("/reports/summarize")
def summarize(body: ReportIn):
    return reports.summarize(body.text)
