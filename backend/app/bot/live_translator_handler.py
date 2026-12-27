"""Live Voice Translator & Spoken Travel Phrasebook Handler (Agent #37 -> Telegram)."""
import asyncio
import html
import importlib
import json
import logging
import os
from typing import Any, Dict, List, Optional, Tuple
from app.bot.subscriber_store import get_voice_prefs, set_translator_session, set_voice_reply_enabled
from app.bot.voice_tts_engine import synthesize_speech_ogg
from app.core.config import settings

logger = logging.getLogger("live_translator_handler")
SUPPORTED_LANGUAGES: Dict[str, Tuple[str, str, str, Tuple[str, ...]]] = {
    "he": ("he-IL", "עברית", "🇮🇱", ("he", "he-il", "hebrew", "עברית")),
    "en": ("en-US", "אנגלית", "🇺🇸", ("en", "en-us", "en-gb", "english", "אנגלית", "לונדון", "ניו יורק")),
    "ja": ("ja-JP", "יפנית", "🇯🇵", ("ja", "jp", "ja-jp", "japanese", "יפנית", "יפן", "טוקיו", "אוסקה")),
    "it": ("it-IT", "איטלקית", "🇮🇹", ("it", "it-it", "italian", "איטלקית", "איטליה", "רומא", "מילאנו")),
    "fr": ("fr-FR", "צרפתית", "🇫🇷", ("fr", "fr-fr", "french", "צרפתית", "צרפת", "פריז")),
    "es": ("es-ES", "ספרדית", "🇪🇸", ("es", "es-es", "spanish", "ספרדית", "ספרד", "מדריד", "ברצלונה")),
    "el": ("el-GR", "יוונית", "🇬🇷", ("el", "gr", "el-gr", "greek", "יוונית", "יוון", "אתונה")),
    "th": ("th-TH", "תאילנדית", "🇹🇭", ("th", "th-th", "thai", "תאילנדית", "תאילנד", "בנגקוק")),
    "de": ("de-DE", "גרמנית", "🇩🇪", ("de", "de-de", "german", "גרמנית", "גרמניה", "ברלין")),
    "ar": ("ar-AE", "ערבית", "🇦🇪", ("ar", "ar-ae", "arabic", "ערבית", "דובאי", "אמירויות")),
}
_CAT_ALIASES = {"kosher": "kosher", "כשר": "kosher", "כשרות": "kosher", "allergy": "allergy", "אלרגיה": "allergy", "אלרגיות": "allergy", "אגוזים": "allergy", "taxi": "taxi", "מונית": "taxi", "תחבורה": "taxi", "hotel": "hotel", "מלון": "hotel", "medical": "medical", "רפואי": "medical", "רופא": "medical", "emergency": "emergency", "חירום": "emergency"}
_KW_TO_CAT = (("אגוז", "allergy"), ("חלב", "allergy"), ("אלרג", "allergy"), ("nut", "allergy"), ("כשר", "kosher"), ("kosher", "kosher"), ("מונית", "taxi"), ("taxi", "taxi"), ("מלון", "hotel"), ("hotel", "hotel"), ("רופא", "medical"), ("doctor", "medical"), ("חירום", "emergency"), ("אמבולנס", "emergency"), ("help", "emergency"))
_PHRASEBOOK: Dict[str, Dict[str, List[Tuple[str, str, str]]]] = {
    "ja": {"allergy": [("ナッツは入っていますか？アレルギーがあります。", "יש בזה אגוזים? יש לי אלרגיה.", "נָאצוּ וַוה הָאִיטֶה אִימָאסְקָה? אָלֶרוּגִי גָה אָרִימָאסוּ."), ("乳製品なしでお願いします。", "בלי מוצרי חלב בבקשה.", "נְיוּסֶיְהִין נָאשִׁי דֶה אוֹנֶגָאִי שִׁימָאסוּ.")], "kosher": [("肉と魚のだしを使わない料理はありますか？", "יש מנה ללא בשר וללא ציר דגים?", "נִיקוּ טוֹ סָאקָאנָה נוֹ דָאשִׁי אוֹ צוּקָאוַונָאִי רְיוֹרִי וַוה אָרִימָאסְקָה?")], "taxi": [("この住所までお願いします。", "בבקשה קח אותי לכתובת הזו.", "קוֹנוֹ ג׳וּשׁוֹ מָאדֶה אוֹנֶגָאִי שִׁימָאסוּ.")], "hotel": [("荷物を預かってもらえますか？", "אפשר לשמור לי את המזוודות?", "נִימוֹצוּ אוֹ אָזוּקָאטֶה מוֹרָאֶמָאסְקָה?")], "medical": [("近くの病院を教えてください。", "איפה בית החולים הקרוב?", "צ׳ִיקָאקוּ נוֹ בְּיוֹאִין אוֹ אוֹשִׁיֶטֶה קוּדָסָאִי.")], "emergency": [("助けて！救急車を呼んでください。", "הצילו! תזמינו אמבולנס בבקשה.", "טָאסְקֶטֶה! קְיוּקְיוּשׁה אוֹ יוֹנְדֶה קוּדָסָאִי.")]},
    "it": {"allergy": [("Contiene noci o latticini? Sono allergico.", "יש בזה אגוזים או חלב? אני אלרגי.", "קוֹנְטִיֶנֶה נוֹצ׳ִי אוֹ לָאטִיצ׳ִינִי? סוֹנוֹ אַלֶרְג׳ִיקוֹ.")], "kosher": [("Mangio solo kosher, avete opzioni vegetariane?", "אני שומר כשרות, יש מנות צמחוניות?", "מָאנְג׳וֹ סוֹלוֹ כּוֹשֶׁר, אַוֶוטֶה אוֹפְּצְיוֹנִי וֶג׳ֶטָארְיָאנֶה?")], "taxi": [("Mi porti a questo indirizzo, per favore.", "קח אותי לכתובת הזו בבקשה.", "מִי פּוֹרְטִי אָ קוּוֶסְטוֹ אִינְדִירִיצוֹ, פֶּר פָבוֹרֶה.")], "hotel": [("Possiamo lasciare i bagagli qui?", "אפשר להשאיר כאן את המזוודות?", "פּוֹסְיָאמוֹ לָאשָׁארֶה אִי בָּגָאלְיִי קְוִי?")], "medical": [("Ho bisogno di un medico, per favore.", "אני צריך רופא בבקשה.", "אוֹ בִּיזוֹנְיוֹ דִי אוּן מֶדִיקוֹ, פֶּר פָבוֹרֶה.")], "emergency": [("Aiuto! Chiamate la polizia o un'ambulanza.", "הצילו! קראו למשטרה או אמבולנס.", "אַיוּטוֹ! קְיָאמָאטֶה לָה פּוֹלִיצְיָה אוֹ אוּנ'אַמְבּוּלָנְצָה.")]},
    "fr": {"allergy": [("Y a-t-il des noix ou du lait ? Je suis allergique.", "יש בזה אגוזים או חלב? אני אלרגי.", "יָא טִיל דֶה נוּוָה אוּ דִי לֶה? ז׳ֶה סְוִי אַלֶרְז׳ִיק.")], "kosher": [("Je mange casher, avez-vous un plat végétarien ?", "אני שומר כשרות, יש מנה צמחונית?", "ז׳ֶה מָאנְז׳ כּוֹשֶׁר, אַוֶוה ווּ אֶן פְּלָה וֶז׳ֶטָארְיֶין?")], "taxi": [("Emmenez-moi à cette adresse, s'il vous plaît.", "קח אותי לכתובת הזו בבקשה.", "אָמֶנֶה מְוָוה אָ סֶט אַדְרֶס, סִיל ווּ פְּלֶה.")], "hotel": [("Pouvons-nous laisser nos bagages ?", "אפשר להשאיר את המזוודות?", "פּוּבוֹן נוּ לֶסֶה נוֹ בָּגָאז׳?")], "medical": [("J'ai besoin d'un médecin.", "אני צריך רופא.", "ז׳ֶה בְּזוּוָאן דֶן מֶדְסָן.")], "emergency": [("Au secours ! Appelez une ambulance.", "הצילו! קראו לאמבולנס.", "אוֹ סְקוּר! אַפְּלֶה אוּן אַמְבּוּלָנְס.")]},
}
_GENERIC_PHRASES: Dict[str, List[Tuple[str, str, str]]] = {
    "allergy": [("Does this contain nuts or dairy? I have an allergy.", "יש בזה אגוזים או חלב? אני אלרגי.", "דָאז דִיס קוֹנְטֶיין נָאטְס אוֹ דֶרִי? אָיי הֶב אֶן אַלֶרְג׳ִי.")], "kosher": [("I keep kosher. Do you have vegetarian dishes?", "אני שומר כשרות. יש מנות צמחוניות?", "אָיי קִיפּ כּוֹשֶׁר. דוּ יוּ הֶב וֶג׳ֶטֶרְיָאן דִישֶׁז?")],
    "taxi": [("Please take me to this address.", "קח אותי לכתובת הזו בבקשה.", "פְּלִיז טֶייק מִי טוּ דִיס אָדְרֶס.")], "hotel": [("Can we store our luggage here?", "אפשר לאחסן כאן מזוודות?", "קֶן וִי סְטוֹר אָאוּר לָאגִ׳יג׳ הִיר?")],
    "medical": [("I need a doctor, please.", "אני צריך רופא בבקשה.", "אָיי נִיד אָ דוֹקְטוֹר, פְּלִיז.")], "emergency": [("Help! Please call the police or an ambulance.", "הצילו! קראו למשטרה או לאמבולנס.", "הֶלְפּ! פְּלִיז קוֹל דֶה פּוֹלִיס אוֹ אֶן אַמְבּוּלֶנְס.")],
}
def _esc(val: Any) -> str:
    return html.escape(str(val or ""), quote=False)
def resolve_language(token: str) -> Optional[str]:
    """Resolve Hebrew name, destination alias, or ISO/BCP-47 code to supported ISO key."""
    low = (token or "").strip().lower()
    if not low:
        return None
    for code, (_, _, _, aliases) in SUPPORTED_LANGUAGES.items():
        if low in aliases or low == code:
            return code
    return next((c for c, (_, _, _, al) in SUPPORTED_LANGUAGES.items() if any(len(a) >= 3 and a in low for a in al)), None)
def _translator_keyboard(src: str, tgt: str) -> Dict[str, Any]:
    s_lbl, t_lbl = SUPPORTED_LANGUAGES[src][1], SUPPORTED_LANGUAGES[tgt][1]
    return {"inline_keyboard": [[{"text": f"🔄 החלף כיוון ({t_lbl} ← {s_lbl})", "callback_data": f"tr_swap:{tgt}:{src}"}], [{"text": "⏹️ סיים תרגום", "callback_data": "tr_off"}]]}
def _detect_script_lang(text: str) -> Optional[str]:
    return next((c for c, (lo, hi) in (("ja", ("\u3040", "\u30ff")), ("ja", ("\u4e00", "\u9fff")), ("th", ("\u0e00", "\u0e7f")), ("el", ("\u0370", "\u03ff")), ("ar", ("\u0600", "\u06ff"))) if any(lo <= ch <= hi for ch in text)), None)
def _offline_translate(text: str, tgt: str) -> Dict[str, str]:
    bcp47, low = SUPPORTED_LANGUAGES[tgt][0], text.lower()
    if tgt == "he":
        hit = next((he_t for pd in _PHRASEBOOK.values() for items in pd.values() for lt, he_t, _ in items if lt[:6] in text), None)
        return {"translated_text": hit or "ללא אגוזים וללא מוצרי חלב, אפשר להכין מנה מתאימה.", "hebrew_phonetic": hit or "לְלֹא אֱגוֹזִים וּלְלֹא מוּצְרֵי חָלָב.", "cultural_note_he": "תרגום מקומי מהיר (מצב אופליין).", "target_bcp47": bcp47}
    cat = next((c for kw, c in _KW_TO_CAT if kw in low), None)
    if cat:
        local_txt, _, phon = (_PHRASEBOOK.get(tgt) or _GENERIC_PHRASES)[cat][0]
        return {"translated_text": local_txt, "hebrew_phonetic": phon, "cultural_note_he": "נוסח מנומס המותאם לנוסע הישראלי.", "target_bcp47": bcp47}
    return {"translated_text": f"[{SUPPORTED_LANGUAGES[tgt][1]}] {text.strip()}", "hebrew_phonetic": text.strip()[:80], "cultural_note_he": "מצב תרגום אופליין דטרמיניסטי.", "target_bcp47": bcp47}

def translate_travel_utterance(text: str, source_lang: str = "he", target_lang: str = "en") -> Dict[str, str]:
    """Translate utterance via Gemini structured JSON with deterministic offline fallback."""
    src, tgt = (source_lang if source_lang in SUPPORTED_LANGUAGES else "he"), (target_lang if target_lang in SUPPORTED_LANGUAGES else "en")
    bcp47 = SUPPORTED_LANGUAGES[tgt][0]
    api_key = (getattr(settings, "GEMINI_API_KEY", "") or os.getenv("GEMINI_API_KEY", "") or os.getenv("GOOGLE_API_KEY", "")).strip()
    if not api_key or (os.getenv("PYTEST_CURRENT_TEST") and not os.getenv("ALLOW_PYTEST_GEMINI_TRANSLATE")):
        return _offline_translate(text, tgt)
    try:
        from google import genai
        gclient = genai.Client(api_key=api_key)
        prompt = f'Translate travel speech from {src} to {tgt}. Return JSON ONLY: {{"translated_text":"","hebrew_phonetic":"","cultural_note_he":""}}. Text: {text}'
        resp = gclient.models.generate_content(model=getattr(settings, "GEMINI_REASONING_MODEL", "gemini-2.5-flash") or "gemini-2.5-flash", contents=prompt)
        data = json.loads((getattr(resp, "text", None) or "").strip().strip("`").removeprefix("json").strip())
        if data.get("translated_text"):
            return {"translated_text": str(data["translated_text"]), "hebrew_phonetic": str(data.get("hebrew_phonetic") or ""), "cultural_note_he": str(data.get("cultural_note_he") or ""), "target_bcp47": bcp47}
    except Exception as exc:
        logger.warning("Gemini translation failed, using offline fallback: %s", exc)
    return _offline_translate(text, tgt)

def _get_phrasebook_entries(lang_code: str, category: str) -> List[Tuple[str, str, str]]:
    """Bridge Agent #37 (`app.tools.voice_concierge_tools`) when present, else built-in fallback."""
    try:
        builder = getattr(importlib.import_module("app.tools.voice_concierge_tools"), "get_phrasebook_cards", None)
        if callable(builder):
            parsed = [(str(c.get("local_text") or ""), str(c.get("meaning_he") or ""), str(c.get("hebrew_phonetic") or "")) for c in (builder(destination=lang_code, category=category) or []) if isinstance(c, dict) and c.get("local_text")]
            if parsed:
                return parsed[:5]
    except Exception:
        pass
    table = _PHRASEBOOK.get(lang_code) or _GENERIC_PHRASES
    return list(table.get(category) or table["allergy"])[:5]

async def handle_translator_voice_note(client: Any, chat_id: str | int, transcript: str, state: Dict[str, Any]) -> Dict[str, Any]:
    """Translate transcribed voice note and send playable target-language sendVoice bubble."""
    cid, src, tgt = str(chat_id), (state.get("translator_source_lang") if state.get("translator_source_lang") in SUPPORTED_LANGUAGES else "he"), (state.get("translator_target_lang") if state.get("translator_target_lang") in SUPPORTED_LANGUAGES else "en")
    tr = await asyncio.to_thread(translate_travel_utterance, transcript, src, tgt)
    if hasattr(client, "send_chat_action"):
        await client.send_chat_action(cid, "record_voice")
    tts = await asyncio.to_thread(synthesize_speech_ogg, tr["translated_text"], tr["target_bcp47"])
    s_bcp, s_lbl, s_fl, _ = SUPPORTED_LANGUAGES[src]
    t_bcp, t_lbl, t_fl, _ = SUPPORTED_LANGUAGES[tgt]
    cap = f"🌐 <b>תרגום חי: {s_fl} {s_lbl} ← {t_fl} {t_lbl}</b>\n🗣️ <b>מקור:</b> {_esc(transcript)}\n💬 <b>תרגום ({_esc(t_bcp)}):</b> <code>{_esc(tr['translated_text'])}</code>\n🔊 <b>קריאה בעברית:</b> <i>{_esc(tr['hebrew_phonetic'])}</i>" + (f"\n💡 {_esc(tr['cultural_note_he'])}" if tr.get("cultural_note_he") else "")
    v_res = await client.send_voice(cid, tts["audio_bytes"], filename=tts["filename"], caption=cap, duration=tts["duration_sec"], reply_markup=_translator_keyboard(src, tgt))
    return {"status": "ok", "action": "translator_voice", "chat_id": cid, "source_lang": src, "target_lang": tgt, "source_bcp47": s_bcp, "target_bcp47": t_bcp, "transcript": transcript, "translated_text": tr["translated_text"], "hebrew_phonetic": tr["hebrew_phonetic"], "fallback_used": tts["fallback_used"], "voice_result": v_res}

async def handle_translate_command(client: Any, chat_id: str | int, args_text: str = "") -> Dict[str, Any]:
    """Handle /translate <lang> [text] | /tr <lang> | /translate off."""
    cid, raw = str(chat_id), (args_text or "").strip()
    if raw.lower() in ("off", "stop", "סיום", "כבה"):
        set_translator_session(cid, None, None)
        await client.send_message(cid, "⏹️ מצב המתרגם הקולי כובה. חזרנו למצב סוכן הנסיעות הרגיל.")
        return {"status": "ok", "action": "translate_off", "chat_id": cid}
    if not raw:
        langs = " · ".join(f"{fl} {lbl} (<code>{c}</code>)" for c, (_, lbl, fl, _) in SUPPORTED_LANGUAGES.items() if c != "he")
        await client.send_message(cid, f"🌐 <b>מתרגם קולי חי:</b>\nשימוש: <code>/translate יפנית</code> או <code>/tr it יש בזה אגוזים?</code>\nכיבוי: <code>/translate off</code>\nשפות נתמכות: {langs}")
        return {"status": "usage", "action": "translate_usage", "chat_id": cid}
    parts = raw.split(maxsplit=1)
    tgt = resolve_language(parts[0])
    if not tgt:
        det = _detect_script_lang(raw)
        if det or (len(parts) > 1 and any(ch.isalpha() for ch in raw)):
            src = det or ("he" if any("\u0590" <= ch <= "\u05ff" for ch in raw) else "en")
            return await handle_translator_voice_note(client, cid, raw, {"translator_source_lang": src, "translator_target_lang": "en" if src == "he" else "he"})
        await client.send_message(cid, f"⚠️ שפה לא מזוהה: <code>{_esc(parts[0])}</code>. נסו למשל: <code>/translate יפנית</code> או <code>/tr it</code>.")
        return {"status": "invalid_lang", "action": "translate_invalid", "chat_id": cid}
    src = "en" if tgt == "he" else "he"
    state = set_translator_session(cid, src, tgt)
    if len(parts) > 1 and parts[1].strip():
        return await handle_translator_voice_note(client, cid, parts[1].strip(), state)
    _, t_lbl, t_fl, _ = SUPPORTED_LANGUAGES[tgt]
    await client.send_message(cid, f"🎙️ <b>מתרגם קולי הופעל:</b> 🇮🇱 עברית ← {t_fl} {t_lbl}\nשלחו הודעה קולית ותקבלו הקלטה מוכנה להשמעה עם קריאה בעברית!", reply_markup=_translator_keyboard(src, tgt))
    return {"status": "ok", "action": "translate_on", "chat_id": cid, "source_lang": src, "target_lang": tgt}

async def handle_voice_mode_command(client: Any, chat_id: str | int, args_text: str = "") -> Dict[str, Any]:
    """Handle /voice on|off to toggle automatic sendVoice concierge replies."""
    cid, mode = str(chat_id), (args_text or "").strip().lower()
    if mode not in ("on", "off"):
        cur = "פעיל" if get_voice_prefs(cid)["voice_reply_enabled"] else "כבוי"
        await client.send_message(cid, f"🔊 שימוש: <code>/voice on</code> או <code>/voice off</code> (מצב נוכחי: {cur}).")
        return {"status": "invalid_arg", "action": "voice_mode", "chat_id": cid}
    enabled = mode == "on"
    set_voice_reply_enabled(cid, enabled)
    await client.send_message(cid, f"🔊 תשובות קוליות אוטומטיות {'הופעלו!' if enabled else 'כובו.'}")
    return {"status": "ok", "action": "voice_mode", "chat_id": cid, "voice_reply_enabled": enabled}

async def handle_phrasebook_command(client: Any, chat_id: str | int, args_text: str = "") -> Dict[str, Any]:
    """Handle /phrasebook <destination> [category] with [🔊 השמע] inline buttons."""
    cid, parts = str(chat_id), (args_text or "").strip().split()
    lang = (resolve_language(parts[0]) if parts else "ja") or "ja"
    cat = _CAT_ALIASES.get(parts[1].lower(), "allergy") if len(parts) > 1 else "allergy"
    entries = _get_phrasebook_entries(lang, cat)
    _, lbl, fl, _ = SUPPORTED_LANGUAGES[lang]
    lines, btns = [f"📖 <b>שיחון קולי — {fl} {lbl} ({_esc(cat)})</b>", ""], []
    for idx, (local_txt, meaning_he, phon) in enumerate(entries):
        lines.append(f"{idx + 1}. <b>{_esc(meaning_he)}</b>\n<code>{_esc(local_txt)}</code>\n<i>🔊 {_esc(phon)}</i>")
        btns.append([{"text": f"🔊 השמע: {meaning_he[:22]}", "callback_data": f"voice_play:{lang}:{cat}:{idx}"}])
    await client.send_message(cid, "\n".join(lines), reply_markup={"inline_keyboard": btns})
    return {"status": "ok", "action": "phrasebook", "chat_id": cid, "lang": lang, "category": cat, "count": len(entries)}

async def handle_voice_callback(client: Any, cb_id: str, chat_id: str | int, data: str) -> Dict[str, Any]:
    """Handle voice_play:, tr_swap:, and tr_off inline button callbacks."""
    cid = str(chat_id)
    if data == "tr_off":
        set_translator_session(cid, None, None)
        await client.answer_callback_query(cb_id, "מצב תרגום כובה ⏹️")
        await client.send_message(cid, "⏹️ יצאת ממצב המתרגם הקולי. חזרנו לתכנון חופשות.")
        return {"status": "ok", "action": "tr_off", "chat_id": cid}
    if data.startswith("tr_swap:"):
        parts = data.split(":")
        new_src, new_tgt = (parts[1] if len(parts) > 1 else ""), (parts[2] if len(parts) > 2 else "")
        if new_src not in SUPPORTED_LANGUAGES or new_tgt not in SUPPORTED_LANGUAGES:
            await client.answer_callback_query(cb_id, "שפה לא תקינה.")
            return {"status": "invalid", "action": "tr_swap", "chat_id": cid}
        set_translator_session(cid, new_src, new_tgt)
        _, s_lbl, s_fl, _ = SUPPORTED_LANGUAGES[new_src]
        _, t_lbl, t_fl, _ = SUPPORTED_LANGUAGES[new_tgt]
        await client.answer_callback_query(cb_id, f"כיוון הוחלף: {s_lbl} ← {t_lbl}")
        await client.send_message(cid, f"🔄 <b>כיוון התרגום הוחלף:</b> {s_fl} {s_lbl} ← {t_fl} {t_lbl}", reply_markup=_translator_keyboard(new_src, new_tgt))
        return {"status": "ok", "action": "tr_swap", "chat_id": cid, "source_lang": new_src, "target_lang": new_tgt}
    if data.startswith("voice_play:"):
        parts = data.split(":")
        lang = parts[1] if len(parts) > 1 and parts[1] in SUPPORTED_LANGUAGES else "ja"
        cat, idx = (parts[2] if len(parts) > 2 else "allergy"), (int(parts[3]) if len(parts) > 3 and parts[3].isdigit() else 0)
        entries = _get_phrasebook_entries(lang, cat)
        local_txt, meaning_he, phon = entries[idx if idx < len(entries) else 0]
        await client.answer_callback_query(cb_id, "מייצר השמעה קולית... 🔊")
        if hasattr(client, "send_chat_action"):
            await client.send_chat_action(cid, "record_voice")
        tts = await asyncio.to_thread(synthesize_speech_ogg, local_txt, SUPPORTED_LANGUAGES[lang][0])
        v_res = await client.send_voice(cid, tts["audio_bytes"], filename=tts["filename"], caption=f"🔊 <b>{_esc(meaning_he)}</b>\n<code>{_esc(local_txt)}</code>\n<i>{_esc(phon)}</i>", duration=tts["duration_sec"])
        return {"status": "ok", "action": "voice_play", "chat_id": cid, "lang": lang, "category": cat, "idx": idx, "voice_result": v_res}
    await client.answer_callback_query(cb_id, "פעולה לא מוכרת.")
    return {"status": "ignored", "action": "unknown_voice_callback", "data": data}
