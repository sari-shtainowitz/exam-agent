"""
הגדרות משותפות לשני הסוכנים.

המפתח לא נכתב בקוד! הוא נקרא ממשתנה סביבה או מקובץ .env
(שלא מעלים ל-GitHub).
"""
import os
from pathlib import Path

# NetFree: בדיקת תעודות SSL דרך Windows (כמו הדפדפן), בלי לכבות את האבטחה.
# נמצא כאן כי כל הקבצים מייבאים את config - כך זה חל על שני הסוכנים ועל השרת.
try:
    import truststore
    truststore.inject_into_ssl()
except ImportError:
    pass

PROJECT_DIR = Path(__file__).resolve().parent


def _load_dotenv() -> None:
    """טוען קובץ .env פשוט (KEY=VALUE בכל שורה) בלי ספרייה חיצונית."""
    env_file = PROJECT_DIR / ".env"
    if not env_file.exists():
        return
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
# שמות המודלים מתחלפים - בדקי ב-AI Studio איזה מודל זמין לך בחינם
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.7-flash")
# כתובת הבסיס של ה-API (משמשת רק את סוכן ה-API)
BASE_URL = os.getenv("GEMINI_BASE_URL", "https://generativelanguage.googleapis.com/v1beta")
# כמה סבבים של "מודל -> כלי -> מודל" מותר לכל היותר (הגנה מלולאה אינסופית)
MAX_STEPS = int(os.getenv("MAX_STEPS", "6"))
# כמה "לחשוב" לפני תשובה. מודלי Gemini 3 חושבים הרבה כברירת מחדל - וזה איטי.
# לשאלות פשוטות כמו שלנו LOW מספיק ומהיר בהרבה. ערך ריק = ברירת המחדל של המודל.
THINKING_LEVEL = os.getenv("THINKING_LEVEL", "LOW").strip().upper()

DATA_FILE = PROJECT_DIR / "data" / "exams.json"

# הוראות המערכת - זהות לשני הסוכנים
SYSTEM_PROMPT = (
    "את/ה עוזר/ת לימודים שעונה על שאלות לגבי לוח המבחנים וההגשות של הסטודנטית. "
    "אינך יודע/ת מה התאריך היום ומה כתוב בלוח - תמיד השתמש/י בכלים כדי לברר. "
    "שבוע מתחיל ביום ראשון ונגמר ביום שבת. "
    "ענה/י בעברית, בקצרה ובצורה ברורה, וציין/י גם את התאריך העברי כשהוא קיים."
)
