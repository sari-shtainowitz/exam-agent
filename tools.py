"""
הכלים של הסוכן - משותפים לגרסת ה-API ולגרסת ה-SDK.

בקובץ שני חלקים:
1. הפונקציות עצמן - קוד פייתון רגיל שרץ אצלנו במחשב.
2. התיאור שלהן (TOOL_DECLARATIONS) - מה שנשלח למודל כדי שיידע
   אילו כלים קיימים, מה כל אחד עושה ואילו פרמטרים הוא מקבל.

המודל אף פעם לא מריץ את הפונקציות בעצמו! הוא רק מבקש
"תפעילי את get_items עם הפרמטרים האלה", והקוד שלנו מריץ ומחזיר לו תוצאה.
"""
import json
from datetime import date, timedelta

from config import DATA_FILE

HEBREW_WEEKDAYS = ["שני", "שלישי", "רביעי", "חמישי", "שישי", "שבת", "ראשון"]


def _load_schedule() -> dict:
    with open(DATA_FILE, encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# 1. הפונקציות
# ---------------------------------------------------------------------------

def get_today() -> dict:
    """מחזיר את התאריך של היום, היום בשבוע, ותחילת וסוף השבוע הנוכחי."""
    today = date.today()
    # weekday(): שני=0 ... ראשון=6. נחשב כמה ימים עברו מיום ראשון
    days_since_sunday = (today.weekday() + 1) % 7
    week_start = today - timedelta(days=days_since_sunday)
    week_end = week_start + timedelta(days=6)
    return {
        "today": today.isoformat(),
        "weekday": HEBREW_WEEKDAYS[today.weekday()],
        "week_start": week_start.isoformat(),
        "week_end": week_end.isoformat(),
    }


def get_items(item_type: str = "הכל", from_date: str = "", to_date: str = "") -> dict:
    """מחזיר פריטים מהלוח לפי סוג וטווח תאריכים (כולל הקצוות)."""
    items = _load_schedule()["items"]
    result = []
    for item in items:
        if item_type != "הכל" and item["type"] != item_type:
            continue
        # תאריכים בפורמט YYYY-MM-DD אפשר להשוות כמחרוזות
        if from_date and item["date"] < from_date:
            continue
        if to_date and item["date"] > to_date:
            continue
        result.append(item)
    return {"count": len(result), "items": result}


def get_semester_end() -> dict:
    """מחזיר את תאריך סוף המחצית."""
    data = _load_schedule()
    return {
        "semester": data["semester_name"],
        "end_date": data["semester_end"],
        "end_date_hebrew": data["semester_end_hebrew"],
    }


def days_between(from_date: str, to_date: str) -> dict:
    """מחשב כמה ימים יש בין שני תאריכים."""
    d1 = date.fromisoformat(from_date)
    d2 = date.fromisoformat(to_date)
    days = (d2 - d1).days
    return {"days": days, "weeks": round(days / 7, 1)}


# טבלה שמקשרת בין שם הכלי (כמו שהמודל מכיר אותו) לבין הפונקציה
TOOL_FUNCTIONS = {
    "get_today": get_today,
    "get_items": get_items,
    "get_semester_end": get_semester_end,
    "days_between": days_between,
}


def run_tool(name: str, args: dict) -> dict:
    """מריץ כלי לפי השם שהמודל ביקש. שגיאה מוחזרת למודל במקום להפיל את התוכנית."""
    func = TOOL_FUNCTIONS.get(name)
    if func is None:
        return {"error": f"אין כלי בשם {name}"}
    try:
        return func(**(args or {}))
    except Exception as e:  # המודל יקבל את השגיאה ויוכל לנסות שוב
        return {"error": str(e)}


# ---------------------------------------------------------------------------
# 2. התיאור שנשלח למודל (JSON Schema בפורמט של Gemini)
#    התיאורים (description) חשובים מאוד - לפיהם המודל מחליט באיזה כלי להשתמש.
# ---------------------------------------------------------------------------

TOOL_DECLARATIONS = [
    {
        "name": "get_today",
        "description": "מחזיר את תאריך היום, היום בשבוע, ותאריכי תחילת וסוף השבוע הנוכחי (ראשון עד שבת).",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "get_items",
        "description": "מחזיר מבחנים, הגשות ואירועים מלוח המבחנים, עם אפשרות לסנן לפי סוג וטווח תאריכים.",
        "parameters": {
            "type": "object",
            "properties": {
                "item_type": {
                    "type": "string",
                    "enum": ["מבחן", "הגשה", "אירוע", "חופש", "הכל"],
                    "description": "סוג הפריט. 'הכל' מחזיר את כל הסוגים.",
                },
                "from_date": {
                    "type": "string",
                    "description": "תאריך התחלה בפורמט YYYY-MM-DD (כולל). ריק = מההתחלה.",
                },
                "to_date": {
                    "type": "string",
                    "description": "תאריך סיום בפורמט YYYY-MM-DD (כולל). ריק = עד הסוף.",
                },
            },
        },
    },
    {
        "name": "get_semester_end",
        "description": "מחזיר את תאריך סוף המחצית (סוף הלימודים).",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "days_between",
        "description": "מחשב את מספר הימים בין שני תאריכים בפורמט YYYY-MM-DD.",
        "parameters": {
            "type": "object",
            "properties": {
                "from_date": {"type": "string", "description": "תאריך מוקדם"},
                "to_date": {"type": "string", "description": "תאריך מאוחר"},
            },
            "required": ["from_date", "to_date"],
        },
    },
]
