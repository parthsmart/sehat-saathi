from typing import Literal

from fastapi import APIRouter, HTTPException
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field

from ..services import scan as scanner

router = APIRouter(prefix="/api", tags=["scan"])


class ScanIn(BaseModel):
    # base64 (optionally a data: URL). 8 MB file is ~11 MB of base64.
    data: str = Field(min_length=8, max_length=12_000_000)
    mime: Literal["image/jpeg", "image/png", "image/webp", "application/pdf"]


@router.post("/scan")
async def scan(body: ScanIn):
    """Photo or PDF of a quotation, bill or lab report -> plain text for the user to review."""
    try:
        return await run_in_threadpool(scanner.scan, body.data, body.mime)
    except scanner.ScanError as e:
        raise HTTPException(e.status, detail=e.code) from None
