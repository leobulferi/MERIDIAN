from __future__ import annotations

from fastapi import APIRouter

from meridian_backend.domain.schemas.glossary import GlossaryEntry
from meridian_backend.glossary import list_glossary

router = APIRouter(prefix="/glossary", tags=["glossary"])


@router.get("", response_model=list[GlossaryEntry])
def list_glossary_route() -> list[GlossaryEntry]:
    return list_glossary()
