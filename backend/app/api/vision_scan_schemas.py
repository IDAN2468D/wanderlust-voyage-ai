"""Pydantic v2 schemas for Agent #36 — Multimodal Receipt & Menu Vision Scanner."""
import re
from typing import List, Literal, Optional
from pydantic import BaseModel, Field, field_validator

CurrencyCode = Literal["ILS", "USD", "EUR"]
ScanMode = Literal["menu", "receipt"]
LanguageCode = Literal["he", "en"]
KosherRiskFlag = Literal[
    "kosher_friendly",
    "dairy_meat_mix",
    "non_kosher_ingredient",
    "verify_locally",
]

_IL_DATE_RE = re.compile(r"^\d{2}/\d{2}/\d{4}$")


class MoneyAmounts(BaseModel):
    """Multi-currency converted prices in ILS, USD, and EUR."""

    ils: float = Field(ge=0)
    usd: float = Field(ge=0)
    eur: float = Field(ge=0)


class MenuDishItem(BaseModel):
    """Single parsed menu dish with translation, dietary flags, and prices."""

    original_name: str = Field(..., min_length=1, max_length=200)
    translated_name: str = Field(..., min_length=1, max_length=200)
    description: str = Field(default="", max_length=400)
    original_price: float = Field(ge=0)
    original_currency: str = Field(default="JPY", min_length=3, max_length=6)
    converted_prices: MoneyAmounts
    allergens: List[str] = Field(default_factory=list)
    kosher_flag: KosherRiskFlag = "verify_locally"
    warning_note: Optional[str] = None


class ReceiptLineItem(BaseModel):
    """Single itemized receipt row."""

    description: str = Field(..., min_length=1, max_length=200)
    quantity: float = Field(default=1.0, gt=0)
    unit_price: float = Field(default=0.0, ge=0)
    line_total: float = Field(default=0.0, ge=0)
    converted_prices: MoneyAmounts


class VisionScanRequest(BaseModel):
    """JSON base64 request payload for POST /api/v1/vision/scan-menu-receipt."""

    image_base64: str = Field(..., min_length=4)
    mime_type: Optional[str] = Field(default=None, max_length=64)
    mode: ScanMode = "menu"
    target_currency: CurrencyCode = "ILS"
    language: LanguageCode = "he"
    room_code: Optional[str] = Field(default=None, max_length=128)
    paid_by: Optional[str] = Field(default=None, max_length=80)
    stream: bool = False


class GroupRoomSyncResult(BaseModel):
    """Outcome of pushing a scanned receipt total into a live group trip room."""

    synced: bool = False
    room_code: Optional[str] = None
    paid_by: Optional[str] = None
    amount_ils: Optional[float] = None
    event_id: Optional[str] = None
    status: str = "skipped"
    message: str = ""


class VisionScanResponse(BaseModel):
    """Unified response contract for menu translation and receipt OCR modes."""

    mode: ScanMode
    target_currency: CurrencyCode = "ILS"
    language: LanguageCode = "he"
    fallback_used: bool = False
    disclaimer: str
    notice: str
    stage: str = "[STAGE: RECEIPT_MENU_VISION]"
    original_currency: str = "JPY"
    dishes: List[MenuDishItem] = Field(default_factory=list)
    merchant_name: Optional[str] = None
    receipt_date: Optional[str] = Field(default=None, description="Receipt date in DD/MM/YYYY format.")
    items: List[ReceiptLineItem] = Field(default_factory=list)
    subtotal: Optional[float] = Field(default=None, ge=0)
    tax: Optional[float] = Field(default=None, ge=0)
    tip: Optional[float] = Field(default=None, ge=0)
    total: Optional[float] = Field(default=None, ge=0)
    converted_total: Optional[MoneyAmounts] = None
    group_room_sync: Optional[GroupRoomSyncResult] = None

    @field_validator("receipt_date")
    @classmethod
    def _validate_receipt_date(cls, value: Optional[str]) -> Optional[str]:
        if value is not None and not _IL_DATE_RE.match(value):
            raise ValueError("receipt_date must use DD/MM/YYYY format.")
        return value
