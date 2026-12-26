# trip-expense-menu-vision Specification

## Purpose
Provide instant multimodal analysis of foreign restaurant menus (translation, kosher/allergen flags, currency conversion) and itemized receipts with 1-click export to the Live Group Trip Room expense splitter.

## ADDED Requirements

### Requirement: Foreign Menu Translation with Allergen & Kosher Guardrails
The system SHALL analyze an uploaded menu image (`mode: "menu"`) and return structured dishes with original name, Hebrew/English translation, detected allergen tags, kosher-risk flags (`kosher_friendly`, `dairy_meat_mix`, `non_kosher_ingredient`, `verify_locally`), and converted prices in `ILS`, `USD`, and `EUR`.

#### Scenario: Traveler scans a Japanese ramen menu in Tokyo
- **WHEN** a user submits a menu photo (`mode: "menu"`, `target_currency: "ILS"`) to `POST /api/v1/vision/scan-menu-receipt`
- **THEN** the endpoint streams `[STAGE: RECEIPT_MENU_VISION]` and returns each dish translated to Hebrew with pork/shellfish flags highlighted and `JPY` prices converted to `₪`.

### Requirement: Itemized Receipt OCR & Group Room Expense Sync
The system SHALL parse an uploaded receipt image (`mode: "receipt"`) into merchant name, receipt date (`DD/MM/YYYY`), itemized lines, subtotal, tax/tip, and grand total in original currency + `ILS/USD/EUR`, optionally posting the expense directly to an active `room_code` in `live-group-trip-room`.

#### Scenario: Group dinner receipt pushed directly to Live Group Trip Room
- **WHEN** a user uploads a receipt with `room_code` and `paid_by` populated
- **THEN** the backend extracts the itemized total, converts it to `ILS`, appends the expense to the room's shared ledger, and emits a live room SSE update.

### Requirement: In-Memory Safety, Telegram Hook & Deterministic Fallback
The system SHALL validate image size (`<= 8 MB`) and MIME type in memory without writing files to disk, support Telegram photo captions (`/menu`, `/receipt`), and return deterministic structured fallback data when Gemini Vision API keys are absent.

#### Scenario: Oversized or invalid file uploaded
- **WHEN** a client uploads a payload exceeding 8 MB or a non-image MIME type
- **THEN** the endpoint rejects the request with HTTP `400` and a localized Hebrew/English error message.

#### Scenario: Offline / Render fallback mode
- **WHEN** `GEMINI_API_KEY` is unset or external Vision API fails
- **THEN** `receipt_menu_vision_tools.py` returns a deterministic, schema-valid sample menu or receipt analysis marked `fallback_used: true` with an informational notice.
