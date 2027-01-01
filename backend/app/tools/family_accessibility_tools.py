"""Deterministic engine for Agent #56 — Family & Accessibility Balancer."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from app.api.family_balancer_schemas import (
    FAMILY_BALANCER_DISCLAIMER_HE,
    ActivityAccessibilityFlag,
    AgeGroup,
    FamilyBalanceRequest,
    FamilyBalanceResponse,
    FrictionLevel,
)

AGE_WALK_CAP_KM: dict[AgeGroup, float] = {
    "toddler_0_3": 4.0, "kid_4_11": 6.5, "teen_12_17": 9.5,
    "adult": 10.0, "senior_65_plus": 4.5,
}
_EASY_KW = (
    "museum", "aquarium", "gallery", "cruise", "boat", "ferry", "hop-on",
    "bus", "tram", "cafe", "restaurant", "mall", "planetarium", "opera",
    "theatre", "theater", "library", "show", "מוזיאון", "אקווריום", "גלריה",
    "שייט", "אוטובוס", "בית קפה", "מסעדה", "קניון", "ספרייה", "הצגה",
)
_HIGH_KW = (
    "acropolis hill", "parthenon", "montmartre", "sacre-coeur", "sacre coeur",
    "spanish steps", "alhambra", "hill", "stairs", "steps", "steep", "climb",
    "spire", "tower", "castle", "citadel", "fortress", "hike", "trek", "trail",
    "gorge", "canyon", "cobblestone", "ruins", "viewpoint", "ridge", "cliff",
    "מדרגות", "גבעה", "עלייה", "מצודה", "טירה", "מגדל", "תצפית", "מסלול",
    "טרק", "אבני מרצפת", "עתיקות", "מונמארטר", "אקרופוליס",
)
_MOD_KW = (
    "market", "bazaar", "park", "garden", "zoo", "palace", "square", "plaza",
    "beach", "promenade", "old town", "theme park", "queue", "fair",
    "שוק", "פארק", "גן", "גן חיות", "ארמון", "כיכר", "חוף", "טיילת", "עיר עתיקה",
)


def parse_dmy_date(date_str: str) -> datetime:
    """Validate and parse DD/MM/YYYY date strings strictly."""
    return datetime.strptime(date_str.strip(), "%d/%m/%Y")


def compute_walk_cap_km(age_groups: list[AgeGroup], step_free: bool) -> float:
    """Derive weakest-link safe daily walking cap (<= 5.0km for toddler/senior)."""
    base = min(AGE_WALK_CAP_KM[g] for g in age_groups)
    has_vuln = "toddler_0_3" in age_groups or "senior_65_plus" in age_groups
    cap = base - (0.5 if step_free else 0.0)
    if has_vuln:
        cap = min(cap, 5.0)
    return round(max(3.5, min(10.0, cap)), 1)


def compute_rest_window(age_groups: list[AgeGroup]) -> str:
    """Return mandatory afternoon nap/rest block tailored to group age mix."""
    if "toddler_0_3" in age_groups:
        return "13:30-15:30"
    if "senior_65_plus" in age_groups:
        return "13:30-15:00"
    if "kid_4_11" in age_groups:
        return "14:00-15:00"
    return "14:30-15:00"


def _step_free_hint_he(activity: str, lower: str, city: str) -> str:
    """Provide concrete step-free / elevator guidance for high-friction venues."""
    if "acropolis" in lower or "parthenon" in lower or "אקרופוליס" in lower:
        return (
            "להזמין מראש כניסה דרך מעלית הנגישות במדרון הצפוני של האקרופוליס "
            "(לברר זמינות טכנית באותו יום) או להשקיף ממוזיאון האקרופוליס הממוזג."
        )
    if "montmartre" in lower or "sacre" in lower or "מונמארטר" in lower:
        return "לעלות בפוניקולר מונמארטר (Funiculaire) ולדלג על גרם המדרגות התלול."
    if any(k in lower for k in ("tower", "spire", "מגדל")):
        return "לבחור קומת תצפית נגישה במעלית בלבד ולהזמין שעה ייעודית ללא תור."
    if any(k in lower for k in ("hike", "trail", "gorge", "canyon", "מסלול", "טרק")):
        return f"להחליף במסלול טיילת שטוח ומוצל במרכז {city} או בשייט פנורמי."
    return f"לברר כניסה ללא מדרגות/מעלית עבור '{activity}' או להחליף במוזיאון ממוזג ב{city}."


def evaluate_activity(
    activity: str, city: str, has_vuln: bool, step_free: bool
) -> ActivityAccessibilityFlag:
    """Classify an activity into EASY / MODERATE / HIGH_FRICTION with Hebrew notes."""
    lower = activity.lower()
    if any(kw in lower for kw in _EASY_KW):
        return ActivityAccessibilityFlag(
            activity=activity,
            friction_level="EASY",
            note_he="מסלול נוח, ממוזג או שטוח יחסית — מתאים לעגלות, פעוטות ומבוגרים.",
        )
    if any(kw in lower for kw in _HIGH_KW):
        if step_free or has_vuln:
            level: FrictionLevel = "HIGH_FRICTION" if step_free else "MODERATE"
            note = (
                "זוהה אתר עם מדרגות, שיפוע תלול או אבני מרצפת מאתגרות לעגלה/הליכה איטית."
                if step_free
                else "מאמץ הליכה/שיפוע משמעותי — מומלץ לתכנן הפסקות ישיבה ושעות קרירות."
            )
            return ActivityAccessibilityFlag(
                activity=activity, friction_level=level, note_he=note,
                step_free_alternative_he=_step_free_hint_he(activity, lower, city),
            )
        return ActivityAccessibilityFlag(
            activity=activity, friction_level="MODERATE",
            note_he="כולל עליות או מדרגות; מתאים למבוגרים פעילים עם הפסקת מים.",
        )
    if any(kw in lower for kw in _MOD_KW):
        alt = (
            "להימנע משעות השיא (12:00–15:30) ולשלב בית קפה ממוזג כתחנת מנוחה."
            if (step_free or has_vuln)
            else None
        )
        return ActivityAccessibilityFlag(
            activity=activity,
            friction_level="MODERATE",
            note_he="אזור פתוח ורחב ידיים — מומלץ לתכנן נקודות צל וישיבה כל 25–30 דקות.",
            step_free_alternative_he=alt,
        )
    return ActivityAccessibilityFlag(
        activity=activity,
        friction_level="MODERATE" if (step_free or has_vuln) else "EASY",
        note_he=(
            "רמת נגישות לא מוגדרת מראש — מומלץ לאמת מעלית ודרכי גישה לפני ההגעה."
            if (step_free or has_vuln)
            else "פעילות סטנדרטית ללא אינדיקציה למכשולי נגישות חריגים."
        ),
        step_free_alternative_he=f"לשמור גיבוי מקורה ונגיש בקרבת מקום ב{city}." if step_free else None,
    )


def _compute_pacing_score(
    flags: list[ActivityAccessibilityFlag], has_vuln: bool, step_free: bool
) -> int:
    """Compute balanced family pacing score from 0 to 100."""
    score = 96
    hi_pen = 14 if (step_free or has_vuln) else 6
    mod_pen = 5 if (step_free or has_vuln) else 2
    for flag in flags:
        if flag.friction_level == "HIGH_FRICTION":
            score -= hi_pen
        elif flag.friction_level == "MODERATE":
            score -= mod_pen
    cap = 4 if has_vuln else 6
    if len(flags) > cap:
        score -= (len(flags) - cap) * 5
    return max(0, min(100, score))


def build_family_checklist(
    age_groups: list[AgeGroup], step_free: bool, rest_window: str
) -> list[str]:
    """Generate tailored Hebrew family pacing and accessibility checklist."""
    items = [
        f"לשמור על חלון מנוחה יומי קבוע ({rest_window}) במלון או בחלל ממוזג.",
        "לוודא מראש שעות פתיחה, זמינות מעליות ותנאי נגישות ישירות מול כל אתר.",
        "להצטייד במים, כובע ונעליים נוחות להליכה מדורגת עם הפסקות.",
    ]
    if "toddler_0_3" in age_groups:
        items.append("לארוז תיק החתלה, חטיפים ועגלה מתקפלת קלה לתחבורה ציבורית.")
        items.append("לשלב עצירה בגן שעשועים או מרחב דשא מוצל לפריקת אנרגיה.")
    if "senior_65_plus" in age_groups:
        items.append("לתכנן הפסקת ישיבה מוצלת כל 20–30 דקות וארוחת ערב מוקדמת (18:00–19:00).")
        items.append("לשאת תרופות יומיות ובקבוק מים בתיק היד הנגיש.")
    if step_free:
        items.append("לתכנן נסיעות תחבורה ציבורית עם תחנות בעלות מעלית פעילה בלבד.")
    if "kid_4_11" in age_groups and "toddler_0_3" not in age_groups:
        items.append("לשלב תחנת הפסקה אינטראקטיבית או גלידרייה בין אתרי תרבות.")
    return items


def balance_family_accessibility(req: FamilyBalanceRequest) -> FamilyBalanceResponse:
    """Run deterministic multi-generational pacing and accessibility balancing."""
    has_vuln = "toddler_0_3" in req.age_groups or "senior_65_plus" in req.age_groups
    max_walk = compute_walk_cap_km(req.age_groups, req.needs_stroller_or_step_free)
    rest_window = compute_rest_window(req.age_groups)
    flags = [evaluate_activity(a, req.city, has_vuln, req.needs_stroller_or_step_free) for a in req.planned_activities]
    return FamilyBalanceResponse(
        city=req.city,
        recommended_max_walk_km=max_walk,
        mandatory_rest_window=rest_window,
        pacing_score=_compute_pacing_score(flags, has_vuln, req.needs_stroller_or_step_free),
        activity_flags=flags,
        family_checklist_he=build_family_checklist(req.age_groups, req.needs_stroller_or_step_free, rest_window),
        disclaimer_he=FAMILY_BALANCER_DISCLAIMER_HE,
    )


def build_stage_telemetry(resp: FamilyBalanceResponse) -> dict[str, Any]:
    """Build [STAGE: FAMILY_BALANCER] SSE payload per OpenSpec contract."""
    return {
        "agent": "family_accessibility_agent",
        "stage": "FAMILY_BALANCER",
        "recommended_max_walk_km": resp.recommended_max_walk_km,
        "pacing_score": resp.pacing_score,
        "title": f"[STAGE: FAMILY_BALANCER] איזון משפחה ונגישות עבור {resp.city}",
    }
