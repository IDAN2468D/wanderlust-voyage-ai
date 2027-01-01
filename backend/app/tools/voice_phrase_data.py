"""Supplemental shopping phrases and English glosses for Agent #37 phrasebook."""

from __future__ import annotations

from typing import Dict, List, Tuple

# (local_text, meaning_he, hebrew_phonetic)
SHOPPING_PHRASES: Dict[str, List[Tuple[str, str, str]]] = {
    "he": [
        (
            "כמה זה עולה? האם יש אפשרות להחזר מע\"מ (Tax-Free)?",
            "כמה זה עולה? יש החזר מע\"מ?",
            "כַּמָּה זֶה עוֹלֶה? הַאִם יֵשׁ הֶחְזֵר מַע\"מ?",
        )
    ],
    "en": [
        (
            "How much does this cost? Do you offer Tax-Free shopping?",
            "כמה זה עולה? יש כאן קנייה פטורה ממס?",
            "הָאוּ מָאץ׳ דָאז דִיס קוֹסְט? דוּ יוּ אוֹפֶר טָאקְס פְרִי שׁוֹפִּינְג?",
        )
    ],
    "ja": [
        (
            "これはいくらですか？免税できますか？",
            "כמה זה עולה? אפשר לקבל פטור ממס (Tax-Free)?",
            "קוֹרֶה וַוה אִיקוּרָה דֶסְקָה? מֶנְזֶיי דֶקִימָאסְקָה?",
        )
    ],
    "it": [
        (
            "Quanto costa questo? Fate il rimborso Tax-Free?",
            "כמה זה עולה? יש החזר Tax-Free?",
            "קְוַואנְטוֹ קוֹסְטָה קְוֶוסְטוֹ? פָאטֶה אִיל רִימְבּוֹרְסוֹ טָאקְס-פְרִי?",
        )
    ],
    "fr": [
        (
            "Combien ça coûte ? Proposez-vous la détaxe ?",
            "כמה זה עולה? יש החזר מס (Détaxe)?",
            "קוֹמְבְּיֶין סָה קוּט? פְּרוֹפּוֹזֶה-ווּ לָה דֶטָאקְס?",
        )
    ],
    "es": [
        (
            "¿Cuánto cuesta esto? ¿Tienen Tax-Free?",
            "כמה זה עולה? יש החזר Tax-Free?",
            "קְוַואנְטוֹ קְוֶוסְטָה אֶסְטוֹ? טְיֶנֶן טָאקְס-פְרִי?",
        )
    ],
    "el": [
        (
            "Πόσο κοστίζει αυτό; Υπάρχει Tax-Free;",
            "כמה זה עולה? יש כאן Tax-Free?",
            "פּוֹסוֹ קוֹסְטִיזִי אַפְטוֹ? אִיפָּרְחִי טָאקְס-פְרִי?",
        )
    ],
    "th": [
        (
            "อันนี้ราคาเท่าไหร่ครับ ขอทำ Tax Refund ได้ไหมครับ",
            "כמה זה עולה? אפשר לעשות החזר מס?",
            "אַן-נִי רָאקָה טָאוֹ-רָאי קְרָאפּ? קוֹ טָאם טָאקְס רִיפַנְד דָאי מָאי קְרָאפּ?",
        )
    ],
    "de": [
        (
            "Wie viel kostet das? Bieten Sie Tax-Free an?",
            "כמה זה עולה? יש אצלכם Tax-Free?",
            "וִי פִיל קוֹסְטֶט דָאס? בִּיטֶן זִי טָאקְס-פְרִי אַן?",
        )
    ],
    "ar": [
        (
            "كم سعر هذا؟ هل يوجد استرداد ضريبة (Tax-Free)؟",
            "כמה זה עולה? יש החזר מס (Tax-Free)?",
            "כַּם סִעְר הָאדָ׳א? הָל יוּגַ׳ד אִסְתִרְדָאד דַ׳רִיבַּה?",
        )
    ],
}

ENGLISH_MEANINGS: Dict[str, str] = {
    "allergy": "Does this contain nuts or dairy? I have an allergy.",
    "kosher": "I keep kosher. Do you have vegetarian or fish-only dishes?",
    "taxi": "Please take me to this address.",
    "hotel": "Can we store our luggage here?",
    "medical": "I need a doctor or the nearest hospital, please.",
    "emergency": "Help! Please call the police or an ambulance.",
    "shopping": "How much does this cost? Do you offer Tax-Free shopping?",
}

SHOW_TO_LOCAL_HINTS: Dict[str, Tuple[str, str]] = {
    "he": ("הצג מסך זה למקומי", "Show this screen to a local"),
    "en": ("הצג מסך זה למקומי", "Show this screen to a local"),
}

VOICE_FALLBACK_TEMPLATES: Dict[str, Dict[str, str]] = {
    "en": {
        "weather": "For {dest} ({today}), expect mild travel conditions around 20-26C. Pack breathable layers and a light evening jacket.",
        "kosher": "In {dest}, prioritize verified kosher or vegetarian spots and confirm nut/dairy allergies with the card below. Typical casual meal estimate: {sym}{meal_est}.",
        "budget": "Your live budget estimate for {dest} keeps a 10% safety buffer in {currency}. Average casual meal is around {sym}{meal_est} per traveler.",
        "safety": "Always keep embassy details and emergency numbers saved offline in {dest}. Tap the emergency phrase card to show local responders instantly.",
        "phrasebook": "I prepared spoken phrase cards for {dest} with phonetic guides. Tap Listen or Show to Local for instant communication.",
        "general": "I heard your question about {dest}. For {today}, check the suggested phrase cards below or ask about weather, kosher food, budget, or safety.",
    },
    "he": {
        "weather": "עבור {dest} (נכון ל-{today}), מומלץ להיערך בשכבות קלות ועליונית לערב. מזג האוויר מתאים להליכה בעיר עם מטרייה קומפקטית ליתר ביטחון.",
        "kosher": "ב{dest}, כדאי לבדוק מראש מסעדות כשרות או צמחוניות ולהציג למלצר את כרטיס האלרגיות המוכן למטה. תקציב ממוצע לארוחה קלה הוא כ-{sym}{meal_est}.",
        "budget": "חישוב התקציב ל{dest} שומר כרית ביטחון של 10% במטבע {currency}. ארוחה יומיומית ממוצעת נעה סביב {sym}{meal_est} לסועד.",
        "safety": "ב{dest} חשוב לשמור מספרי חירום ושגרירות זמינים במצב לא מקוון. תוכלו לפתוח את כרטיס החירום ולהציג אותו במסך מלא במקרה הצורך.",
        "phrasebook": "הכנתי עבורכם כרטיסי שיחון מוקלטים ל{dest} כולל תעתיק עברי קריא. לחצו על השמעה או הצגה למקומי במסך מלא.",
        "general": "קיבלתי את השאלה לגבי {dest} נכון לתאריך {today}. אפשר להשמיע את הביטויים המוכנים למטה או לשאול על מזג אוויר, אוכל כשר, תקציב וחירום.",
    },
}
