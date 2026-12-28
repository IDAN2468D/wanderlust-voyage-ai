"""Agent #46 (/radar): FX spread, taxi/ride benchmark & tourist-trap negotiation radar."""
from __future__ import annotations

import hashlib
import html
import re
from typing import Any

from app.tools.swarm_v2.schemas import RadarRequest, RadarResponse, RadarVerdict, sanitize_text

FX_RATES_USD: dict[str, float] = {
    "USD": 1.0, "EUR": 0.92, "GBP": 0.79, "ILS": 3.68, "JPY": 152.0,
    "THB": 35.2, "CZK": 23.1, "HUF": 362.0, "AED": 3.67, "CHF": 0.88, "TRY": 34.2,
}
_SYMBOL_CCY = {"$": "USD", "€": "EUR", "₪": "ILS", "£": "GBP", "฿": "THB", "¥": "JPY"}
_VERDICT_BADGE: dict[RadarVerdict, str] = {"FAIR": "🟢 הוגן", "SLIGHTLY_HIGH": "🟡 מעט יקר", "TOURIST_TRAP": "🔴 מלכודת תיירים"}

# City -> (airport_usd, city_ride_usd, lang_code, aliases)
_CITY_BENCH: dict[str, tuple[float, float, str, tuple[str, ...]]] = {
    "bangkok": (14.0, 4.5, "th", ("bangkok", "בנגקוק")),
    "prague": (26.0, 9.0, "cs", ("prague", "פראג")),
    "rome": (54.0, 14.0, "it", ("rome", "roma", "רומא")),
    "paris": (60.0, 16.0, "fr", ("paris", "פריז")),
    "london": (72.0, 18.0, "en", ("london", "לונדון")),
    "athens": (42.0, 11.0, "el", ("athens", "אתונה")),
    "budapest": (30.0, 10.0, "hu", ("budapest", "בודפשט")),
    "barcelona": (40.0, 12.0, "es", ("barcelona", "ברצלונה")),
    "tokyo": (58.0, 17.0, "ja", ("tokyo", "טוקיו")),
    "dubai": (22.0, 10.0, "ar", ("dubai", "דובאי")),
    "lisbon": (20.0, 8.0, "en", ("lisbon", "ליסבון")),
    "amsterdam": (52.0, 16.0, "en", ("amsterdam", "אמסטרדם")),
    "berlin": (48.0, 14.0, "en", ("berlin", "ברלין")),
    "vienna": (42.0, 13.0, "en", ("vienna", "וינה")),
    "new york": (70.0, 20.0, "en", ("new york", "nyc", "ניו יורק")),
    "tel aviv": (44.0, 13.0, "he", ("tel aviv", "תל אביב")),
    "jerusalem": (58.0, 12.0, "he", ("jerusalem", "ירושלים")),
}

_NEGOTIATION: dict[str, tuple[str, str]] = {
    "th": ("ขอเปิดมิเตอร์ได้ไหมครับ / แพงไปหน่อย ลดได้ไหมครับ", "Khor perd meter dai mai krab / Paeng pai noi, lod dai mai krab?"),
    "it": ("Scusi, può accendere il tassametro? È un po' caro.", "Skuzi, pwo ac-chendere il tassametro? E un po' karo."),
    "fr": ("Excusez-moi, c'est un peu cher — pouvez-vous utiliser le compteur ?", "Ekskuzeh-mwa, seh un peh sher — puvez-vu utilizer leh konter?"),
    "es": ("Disculpe, es un poco caro. ¿Puede usar el taxímetro, por favor?", "Diskulpeh, es un poko karo. Pwedeh usar el taksimetro, por favor?"),
    "ja": ("すみません、少し高いです。メーターをお願いできますか？", "Sumimasen, sukoshi takai desu. Mētā o onegai dekimasu ka?"),
    "cs": ("Promiňte, to je trochu drahé. Můžete zapnout taxametr, prosím?", "Prominyte, to ye trokhu drahe. Muzhete zapnout taksametr, prosim?"),
    "hu": ("Elnézést, ez egy kicsit drága. Bekapcsolná a taxiórát, kérem?", "Elnezest, ez edy kichit draga. Bekapcholna a taksiorat, kerem?"),
    "el": ("Συγγνώμη, είναι λίγο ακριβό. Μπορείτε να βάλετε το ταξίμετρο;", "Singnomi, ine ligo akrivo. Borite na valete to taksimetro?"),
    "ar": ("لو سمحت، السعر مرتفع قليلاً. هل يمكنك تشغيل العداد؟", "Law samaht, as-si'r murtafi' qalilan. Hal yumkinuka tashghil al-'addad?"),
    "he": ("סליחה, זה קצת יקר — אפשר להפעיל מונה בבקשה?", "Slicha, ze ktzat yakar — efshar lehaf'il mone bevakasha?"),
    "en": ("Excuse me, that seems a bit high — could you use the meter or offer a fair local rate?", "Excuse me, that seems a bit high — could you use the meter?"),
}

_ITEM_USD: list[tuple[tuple[str, ...], float]] = [
    (("coffee", "קפה", "espresso"), 4.0),
    (("water", "מים"), 2.0),
    (("beer", "בירה"), 5.5),
    (("meal", "lunch", "dinner", "ארוחה", "אוכל"), 18.0),
    (("souvenir", "מזכרת"), 12.0),
]


def get_mid_market_rate(base: str, quote: str) -> float:
    """Return deterministic mid-market FX conversion rate from base to quote."""
    b, q = base.upper(), quote.upper()
    return FX_RATES_USD.get(q, 1.0) / FX_RATES_USD.get(b, 1.0)


def _match_city(text: str) -> tuple[str, tuple[float, float, str, tuple[str, ...]]]:
    low = text.lower()
    for key, val in _CITY_BENCH.items():
        if key in low or any(a in low for a in val[3]):
            return key, val
    return "global", (35.0, 12.0, "en", ())


def get_negotiation_phrase(city: str) -> dict[str, str]:
    """Return polite local negotiation phrase, phonetic hint, and ISO lang code."""
    _, (_, _, lang, _) = _match_city(city)
    phrase, phonetic = _NEGOTIATION.get(lang, _NEGOTIATION["en"])
    return {"negotiation_phrase": phrase, "negotiation_phonetic": phonetic, "local_lang_code": lang}


def _classify(markup_pct: float) -> RadarVerdict:
    if markup_pct <= 10.0:
        return "FAIR"
    return "SLIGHTLY_HIGH" if markup_pct <= 25.0 else "TOURIST_TRAP"


def parse_radar_command(text: str) -> dict[str, Any]:
    """Parse natural EN/HE /radar input into city, mode, item_or_route, quoted_price, currency."""
    clean = sanitize_text(text, 220)
    pair_m = re.search(r"\b([A-Za-z]{3})\s*/\s*([A-Za-z]{3})\b", clean)
    ccy_m = re.search(r"\b(USD|EUR|GBP|ILS|JPY|THB|CZK|HUF|AED|CHF|TRY)\b", clean, re.I)
    sym_m = re.search(r"([$€₪£฿¥])", clean)
    num_m = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:[$€₪£฿¥]|[A-Za-z]{3})?\s*$", clean) or re.search(r"(\d+(?:[.,]\d+)?)", clean)
    quoted = float(num_m.group(1).replace(",", ".")) if num_m else 1.0
    if pair_m:
        mode, item = "fx", f"{pair_m.group(1).upper()}/{pair_m.group(2).upper()}"
        currency = pair_m.group(2).upper()
    else:
        currency = ccy_m.group(1).upper() if ccy_m else (_SYMBOL_CCY[sym_m.group(1)] if sym_m else "EUR")
        low = clean.lower()
        mode = "taxi" if any(w in low for w in ("taxi", "uber", "bolt", "מונית", "הסעה", "airport", "שדה")) else ("fx" if any(w in low for w in ("fx", "exchange", "המרה", "שער")) else "item")
        item = re.sub(r"(\d+(?:[.,]\d+)?)\s*(?:[$€₪£฿¥]|[A-Za-z]{3})?\s*$", "", clean).strip(" ,-") or mode
    city_key, _ = _match_city(clean)
    city = clean.split()[0] if city_key == "global" and clean.split() else city_key.title()
    return {"city": city, "mode": mode, "item_or_route": item[:200], "quoted_price": max(0.01, quoted), "currency": currency}


def _benchmark_for_request(req: RadarRequest) -> tuple[float, str]:
    key, (air_usd, ride_usd, _, _) = _match_city(req.city)
    ccy = req.currency.upper()
    if req.mode == "fx":
        pair = re.search(r"([A-Za-z]{3})\s*/\s*([A-Za-z]{3})", req.item_or_route)
        if pair:
            return round(get_mid_market_rate(pair.group(1), pair.group(2)), 4), pair.group(2).upper()
        return round(get_mid_market_rate("EUR", ccy), 4), ccy
    if req.mode == "taxi":
        low = req.item_or_route.lower()
        base_usd = air_usd if any(w in low for w in ("airport", "שדה", "תעופה", "bkk", "prg", "fco")) else ride_usd
        return round(base_usd * FX_RATES_USD.get(ccy, 1.0), 2), ccy
    low = req.item_or_route.lower()
    base_usd = next((p for keys, p in _ITEM_USD if any(k in low for k in keys)), 15.0)
    if key == "bangkok":
        base_usd *= 0.65
    return round(base_usd * FX_RATES_USD.get(ccy, 1.0), 2), ccy


def analyze_tourist_quote(req: RadarRequest | dict[str, Any]) -> RadarResponse:
    """Compare a quoted tourist price/rate against deterministic benchmarks and classify risk."""
    model = req if isinstance(req, RadarRequest) else RadarRequest.model_validate({"chat_id": 0, **req})
    bench, ccy = _benchmark_for_request(model)
    markup = round(((model.quoted_price - bench) / bench) * 100.0, 2) if bench > 0 else 0.0
    verdict = _classify(markup)
    neg = get_negotiation_phrase(model.city)
    if verdict == "FAIR":
        advice = f"מחיר הוגן ביחס לשוק המקומי ({bench:g} {ccy}). ניתן לאשר בביטחון."
    elif verdict == "SLIGHTLY_HIGH":
        advice = f"מחיר מעט גבוה מהממוצע ({bench:g} {ccy}, פער {markup:+.1f}%). מומלץ להתמקח בעדינות או לבדוק אפליקציה."
    else:
        advice = f"זהירות — מלכודת תיירים! פער של {markup:+.1f}% מעל מחיר השוק ({bench:g} {ccy}). אל תסכימו לפני מיקוח/מונה."
    rid = hashlib.sha256(f"{model.city}:{model.mode}:{model.item_or_route}:{model.quoted_price}".encode("utf-8")).hexdigest()[:10]
    return RadarResponse(
        radar_id=rid,
        city=model.city,
        mode=model.mode,
        item_or_route=model.item_or_route,
        quoted_price=model.quoted_price,
        benchmark_price=bench,
        currency=ccy,
        markup_pct=markup,
        verdict=verdict,
        advice_he=advice,
        bargain_phrase_local=neg["negotiation_phrase"],
        bargain_phonetic=neg["negotiation_phonetic"],
        voice_supported=True,
    )


def format_radar_card_html(resp: RadarResponse, quote_id: str) -> tuple[str, dict[str, Any]]:
    """Format traffic-light Telegram HTML alert card with pronunciation callback button."""
    badge = _VERDICT_BADGE[resp.verdict]
    safe_qid = re.sub(r"[^a-zA-Z0-9_-]+", "_", quote_id).strip("_")[:48] or resp.radar_id
    text = (
        f"{badge} · <b>{html.escape(resp.city)}</b> ({html.escape(resp.mode.upper())})\n"
        f"פריט/מסלול: {html.escape(resp.item_or_route)}\n"
        f"הצעה שקיבלת: <b>{resp.quoted_price:g} {html.escape(resp.currency)}</b>\n"
        f"מחיר שוק הוגן: <b>{resp.benchmark_price:g} {html.escape(resp.currency)}</b> ({resp.markup_pct:+.1f}%)\n\n"
        f"💡 {html.escape(resp.advice_he)}\n"
        f"🗣 <b>משפט מיקוח מנומס:</b>\n"
        f"<code>{html.escape(resp.bargain_phrase_local)}</code>\n"
        f"<i>{html.escape(resp.bargain_phonetic)}</i>"
    )
    keyboard = {"inline_keyboard": [[{"text": "🔊 השמע משפט מיקוח", "callback_data": f"rd_voice:{safe_qid}"[:64]}]]}
    return text, keyboard
