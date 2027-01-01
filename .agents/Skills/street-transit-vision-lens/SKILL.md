---
name: street-transit-vision-lens
description: 'RAM-only (<=5MB, magic-byte validated) AR vision decoder for foreign transit ticket kiosks, parking/ZTL signs, supermarket kosher/allergen labels, and OTC pharmacy labels with mandatory Hebrew disclaimers (Agent #49).'
license: MIT
---

# Street Sign, Transit Machine & Product AR Vision Lens (Agent #49)

## Protocol Flow
1. Validate uploaded bytes strictly in memory (`<= 5 MB`, magic bytes for `JPEG`, `PNG`, `WEBP` only; HTTP `413` on oversize, `400` on invalid format/MIME mismatch). **Never persist images to disk/DB or store PII/GPS.**
2. Scrub card-like or plate-like numeric sequences from OCR text (`redact_ocr_pii`).
3. Classify into `transit_kiosk`, `parking_ztl_sign`, `supermarket_product`, `pharmacy_label`, or `general_sign` and emit color-coded verdicts (`SAFE_CLEAR`, `CAUTION`, `RISK_WARNING`) with step-by-step Hebrew guidance.
4. Always attach the mandatory Hebrew informational (non-medical-advice) disclaimer on `pharmacy_label` responses and verification notice on `parking_ztl_sign`.
5. Expose `POST /api/v1/vision/street-lens`, FastMCP tool `analyze_street_transit_product_photo`, SSE `[STAGE: STREET_VISION_LENS]`, and Telegram `/lens` caption handler.
6. Provide deterministic offline fallback (`fallback_used=True`, 5s `httpx` timeout).
