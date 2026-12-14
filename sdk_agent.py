"""
סוכן בשיטת SDK - משתמשים בספרייה הרשמית של גוגל (google-genai).

הלוגיקה זהה לגמרי לסוכן ה-API! ההבדלים:
  - אין URL ואין headers: ה-Client מטפל בזה.
  - במקום מילונים בונים אובייקטים (types.Content, types.Part ...).
  - התשובה חוזרת כאובייקט עם שדות נוחים (response.function_calls).

שימי לב: ה-SDK יודע גם להריץ כלים לבד (Automatic Function Calling).
כאן כיבינו את זה בכוונה, כדי שהלולאה תהיה גלויה ותוכלי להשוות לגרסת ה-API.
"""
import json

from google import genai
from google.genai import types

from config import GEMINI_API_KEY, MAX_STEPS, MODEL, SYSTEM_PROMPT, THINKING_LEVEL
from tools import TOOL_DECLARATIONS, run_tool


class SdkAgent:
    name = "SDK"

    def __init__(self, verbose: bool = True):
        if not GEMINI_API_KEY:
            raise RuntimeError("חסר GEMINI_API_KEY (בקובץ .env או במשתנה סביבה)")
        self.verbose = verbose
        # ה-Client מחזיק את המפתח ויודע לאיזו כתובת לפנות
        self.client = genai.Client(api_key=GEMINI_API_KEY)
        self.config = types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            # אותם תיאורי כלים בדיוק כמו ב-API
            tools=[types.Tool(function_declarations=TOOL_DECLARATIONS)],
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
            thinking_config=(types.ThinkingConfig(thinking_level=THINKING_LEVEL)
                             if THINKING_LEVEL else None),
        )

    def run(self, question: str, trace: list | None = None) -> str:
        """מריץ את הסוכן. אם מעבירים רשימה ב-trace, נרשמות בה כל קריאות הכלים."""
        contents = [types.Content(role="user", parts=[types.Part(text=question)])]

        for step in range(1, MAX_STEPS + 1):
            # קריאה אחת לפונקציה - מאחורי הקלעים זו אותה בקשת HTTP
            response = self.client.models.generate_content(
                model=MODEL, contents=contents, config=self.config
            )

            # שומרים את תשובת המודל בהיסטוריה
            contents.append(response.candidates[0].content)

            # ה-SDK כבר מצא בשבילנו את בקשות הכלים
            function_calls = response.function_calls
            if not function_calls:
                return (response.text or "").strip()

            response_parts = []
            for call in function_calls:
                args = dict(call.args or {})
                result = run_tool(call.name, args)
                if trace is not None:
                    trace.append({"step": step, "tool": call.name, "args": args, "result": result})
                if self.verbose:
                    print(f"  [SDK | סבב {step}] {call.name}({json.dumps(args, ensure_ascii=False)})"
                          f" -> {json.dumps(result, ensure_ascii=False)[:120]}")
                response_parts.append(
                    types.Part.from_function_response(name=call.name, response=result)
                )
            contents.append(types.Content(role="user", parts=response_parts))

        return "הגעתי למספר הסבבים המקסימלי בלי תשובה סופית."
