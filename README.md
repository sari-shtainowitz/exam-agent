# סוכן ללוח המבחנים – API מול SDK

אותו סוכן בשתי גרסאות: אחת מדברת עם Gemini ישירות ב-HTTP (API), והשנייה דרך הספרייה הרשמית (SDK).

## מבנה

| קובץ | תפקיד |
|---|---|
| `data/exams.json` | לוח המבחנים (מבחנים, הגשות, אירועים) |
| `config.py` | הגדרות משותפות: מפתח, מודל, הוראות מערכת |
| `tools.py` | הכלים ותיאור שלהם למודל, **משותף לשני הסוכנים** |
| `api_agent.py` | סוכן API עם `requests` |
| `sdk_agent.py` | סוכן SDK עם `google-genai` |
| `main.py` | הרצה בטרמינל ובחירת מצב |
| `server.py` + `web/index.html` | הממשק הגרפי |

## התקנה

```
pip install -r requirements.txt
```
מעתיקים את `.env.example` ל-`.env` וממלאים בו את המפתח מ-Google AI Studio.

## ממשק גרפי

```
python server.py
```
הדפדפן נפתח לבד בכתובת http://127.0.0.1:8000. הפתקים והרשימה "הבא בתור" מחושבים ישר מהכלים, בלי מודל, ולכן הם מיידיים.

## הרצה בטרמינל

```
python main.py --mode api  "כמה מבחנים נשארו?"
python main.py --mode sdk  "אילו הגשות יש השבוע?"
python main.py --mode both "עוד כמה זמן נגמרים הלימודים?"
python main.py                      # מצב שיחה, שני הסוכנים
```
`--quiet` מסתיר את הדפסת קריאות הכלים.

## הלולאה של הסוכן (זהה בשתי הגרסאות)

1. שולחים למודל את השאלה ואת רשימת הכלים.
2. אם המודל ביקש כלי, מריצים אותו ב-`run_tool` ומחזירים לו את התוצאה.
3. חוזרים לשלב 2, עד שהמודל עונה בטקסט, או עד שמגיעים ל-`MAX_STEPS`.

## ההבדל בין API ל-SDK

| | API | SDK |
|---|---|---|
| חיבור | בונים URL ו-headers לבד | `genai.Client(api_key=...)` |
| שליחה | `requests.post(url, json=body)` | `client.models.generate_content(...)` |
| מבנה הבקשה | מילונים ורשימות | אובייקטים (`types.Content`, `types.Part`) |
| קריאת התשובה | `data["candidates"][0]["content"]["parts"]` | `response.function_calls`, `response.text` |
| תלות | רק `requests` | ספריית גוגל |

מאחורי הקלעים שתי הגרסאות שולחות **אותה בקשת HTTP לאותו שרת**.

## מהירות

ב-`config.py`, ההגדרה `THINKING_LEVEL=LOW` מורידה את זמן ה"חשיבה" של המודל. אם המודל שלך לא תומך בהגדרה הזו ומחזיר שגיאה 400, שימי ב-`.env` שורה `THINKING_LEVEL=` עם ערך ריק.
