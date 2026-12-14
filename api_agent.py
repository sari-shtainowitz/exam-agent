"""
סוכן בשיטת API - מדברים עם השרת של Gemini ישירות ב-HTTP.

כאן אנחנו עושים הכל בעצמנו:
  - בונים את כתובת ה-URL
  - שמים את המפתח ב-header
  - בונים את גוף הבקשה כ-JSON (מילונים ורשימות)
  - מפרקים בעצמנו את ה-JSON שחוזר
"""
import json

import requests

from config import BASE_URL, GEMINI_API_KEY, MAX_STEPS, MODEL, SYSTEM_PROMPT, THINKING_LEVEL
from tools import TOOL_DECLARATIONS, run_tool


class ApiAgent:
    name = "API"

    def __init__(self, verbose: bool = True):
        if not GEMINI_API_KEY:
            raise RuntimeError("חסר GEMINI_API_KEY (בקובץ .env או במשתנה סביבה)")
        self.verbose = verbose
        self.url = f"{BASE_URL}/models/{MODEL}:generateContent"
        self.headers = {
            "x-goog-api-key": GEMINI_API_KEY,
            "Content-Type": "application/json",
        }

    def _send(self, contents: list) -> dict:
        """שולח בקשה אחת לשרת ומחזיר את ה-JSON שחזר."""
        body = {
            "system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
            "contents": contents,  # כל ההיסטוריה של השיחה עד עכשיו
            "tools": [{"function_declarations": TOOL_DECLARATIONS}],
        }
        if THINKING_LEVEL:
            body["generationConfig"] = {"thinkingConfig": {"thinkingLevel": THINKING_LEVEL}}
        response = requests.post(self.url, headers=self.headers, json=body, timeout=120)
        if response.status_code != 200:
            raise RuntimeError(f"שגיאה מהשרת {response.status_code}: {response.text[:300]}")
        return response.json()

    def run(self, question: str, trace: list | None = None) -> str:
        """מריץ את הסוכן. אם מעבירים רשימה ב-trace, נרשמות בה כל קריאות הכלים."""
        # ההיסטוריה מתחילה בשאלה של המשתמשת
        contents = [{"role": "user", "parts": [{"text": question}]}]

        for step in range(1, MAX_STEPS + 1):
            data = self._send(contents)

            # מפרקים את התשובה ידנית: candidates -> [0] -> content
            model_content = data["candidates"][0]["content"]
            # שומרים את תשובת המודל בהיסטוריה בדיוק כמו שהיא
            contents.append(model_content)

            parts = model_content.get("parts", [])
            # האם המודל ביקש להפעיל כלים?
            function_calls = [p["functionCall"] for p in parts if "functionCall" in p]

            if not function_calls:
                # אין בקשות לכלים -> זו התשובה הסופית
                return "".join(p.get("text", "") for p in parts if not p.get("thought")).strip()

            # מריצים כל כלי שהמודל ביקש ומחזירים לו את התוצאות
            response_parts = []
            for call in function_calls:
                name = call["name"]
                args = call.get("args", {})
                result = run_tool(name, args)
                if trace is not None:
                    trace.append({"step": step, "tool": name, "args": args, "result": result})
                if self.verbose:
                    print(f"  [API | סבב {step}] {name}({json.dumps(args, ensure_ascii=False)})"
                          f" -> {json.dumps(result, ensure_ascii=False)[:120]}")
                response_parts.append(
                    {"functionResponse": {"name": name, "response": result}}
                )
            # התוצאות נשלחות בתור הודעה חדשה, ואז חוזרים לראש הלולאה
            contents.append({"role": "user", "parts": response_parts})

        return "הגעתי למספר הסבבים המקסימלי בלי תשובה סופית."
