from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, field_validator

from meridian_backend.domain.models import ALLOWED_CURRENCIES


class PortfolioRead(BaseModel):
    id: int
    name: str
    base_currency: str
    is_demo: bool
    created_at: datetime
    updated_at: datetime


class PortfolioCreate(BaseModel):
    name: str
    base_currency: str = "EUR"

    @field_validator("name")
    @classmethod
    def _validate_name(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Name cannot be empty.")
        return stripped

    @field_validator("base_currency")
    @classmethod
    def _validate_currency(cls, value: str) -> str:
        normalized = value.upper()
        if normalized not in ALLOWED_CURRENCIES:
            allowed = ", ".join(sorted(ALLOWED_CURRENCIES))
            raise ValueError(f"Unsupported base currency '{value}'. Allowed values: {allowed}.")
        return normalized


class PortfolioUpdate(BaseModel):
    name: str | None = None

    @field_validator("name")
    @classmethod
    def _validate_name(cls, value: str | None) -> str | None:
        if value is None:
            return value
        stripped = value.strip()
        if not stripped:
            raise ValueError("Name cannot be empty.")
        return stripped


class AccountRead(BaseModel):
    id: int
    portfolio_id: int
    name: str
    broker: str | None
    currency: str
    allow_negative_cash: bool
    created_at: datetime
    updated_at: datetime


class AccountCreate(BaseModel):
    name: str
    broker: str | None = None
    currency: str = "EUR"
    allow_negative_cash: bool = False

    @field_validator("name")
    @classmethod
    def _validate_name(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Name cannot be empty.")
        return stripped

    @field_validator("currency")
    @classmethod
    def _validate_currency(cls, value: str) -> str:
        normalized = value.upper()
        if normalized not in ALLOWED_CURRENCIES:
            allowed = ", ".join(sorted(ALLOWED_CURRENCIES))
            raise ValueError(f"Unsupported currency '{value}'. Allowed values: {allowed}.")
        return normalized


class AccountUpdate(BaseModel):
    name: str | None = None
    broker: str | None = None
    allow_negative_cash: bool | None = None

    @field_validator("name")
    @classmethod
    def _validate_name(cls, value: str | None) -> str | None:
        if value is None:
            return value
        stripped = value.strip()
        if not stripped:
            raise ValueError("Name cannot be empty.")
        return stripped
