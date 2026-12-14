"""
שרת מקומי קטן לממשק הגרפי.

    python server.py

פותח את הדפדפן בכתובת http://127.0.0.1:8000
השרת רץ רק על המחשב שלך - המפתח לא יוצא לשום מקום חוץ מגוגל.

נקודות קצה:
  GET  /               -> דף הממשק (web/index.html)
  GET  /api/overview   -> סיכום הלוח (בלי מודל! ישר מהכלים - לכן מיידי)
  POST /api/ask        -> שאלה לסוכן/ים. {"question": "...", "mode": "api|sdk|both"}
"""
import json
import threading
import time
import webbrowser
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import config  # טוען את .env ואת truststore
from tools import _load_schedule, get_items, get_today

HOST, PORT = "127.0.0.1", 8000
WEB_DIR = config.PROJECT_DIR / "web"

_agents = {}
_agents_lock = threading.Lock()


def get_agent(name: str):
    """יוצר כל סוכן פעם אחת בלבד, בפעם הראשונה שצריך אותו."""
    with _agents_lock:
        if name not in _agents:
            if name == "api":
                from api_agent import ApiAgent
                _agents[name] = ApiAgent(verbose=True)
            else:
                try:
                    from sdk_agent import SdkAgent
                except ImportError:
                    raise RuntimeError("ספריית ה-SDK לא מותקנת. הריצי: pip install google-genai")
                _agents[name] = SdkAgent(verbose=True)
        return _agents[name]


def run_one(name: str, question: str) -> dict:
    start = time.perf_counter()
    trace = []
    try:
        answer, error = get_agent(name).run(question, trace=trace), None
    except Exception as e:
        answer, error = None, str(e)
    return {
        "agent": name.upper(),
        "answer": answer,
        "error": error,
        "trace": trace,
        "seconds": round(time.perf_counter() - start, 1),
    }


def ask(question: str, mode: str) -> list:
    names = ["api", "sdk"] if mode == "both" else [mode]
    # במצב "שניהם" הסוכנים רצים במקביל - כך מחכים רק לאיטי מביניהם
    with ThreadPoolExecutor(max_workers=2) as pool:
        return list(pool.map(lambda n: run_one(n, question), names))


def overview() -> dict:
    data = _load_schedule()
    t = get_today()
    today = date.fromisoformat(t["today"])

    def days_left(d: str) -> int:
        return (date.fromisoformat(d) - today).days

    upcoming = [dict(i, days_left=days_left(i["date"]))
                for i in data["items"] if i["date"] >= t["today"]][:7]

    start = date.fromisoformat(data["semester_start"])
    end = date.fromisoformat(data["semester_end"])
    progress = (today - start).days / max((end - start).days, 1)

    return {
        "today": t,
        "semester": data["semester_name"],
        "semester_end": data["semester_end"],
        "semester_end_hebrew": data["semester_end_hebrew"],
        "days_to_end": max(days_left(data["semester_end"]), 0),
        "progress": round(min(max(progress, 0), 1) * 100),
        "exams_left": get_items("מבחן", t["today"])["count"],
        "week_submissions": get_items("הגשה", t["week_start"], t["week_end"])["count"],
        "upcoming": upcoming,
        "items": data["items"],  # כל הלוח - בשביל מפת החום של השבועות
        "model": config.MODEL,
    }


class Handler(BaseHTTPRequestHandler):
    def _send(self, code: int, body: bytes, content_type: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj, code: int = 200) -> None:
        self._send(code, json.dumps(obj, ensure_ascii=False).encode("utf-8"),
                   "application/json; charset=utf-8")

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            html = (WEB_DIR / "index.html").read_bytes()
            self._send(200, html, "text/html; charset=utf-8")
        elif self.path == "/api/overview":
            self._json(overview())
        else:
            self._json({"error": "not found"}, 404)

    def do_POST(self):
        if self.path != "/api/ask":
            return self._json({"error": "not found"}, 404)
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length) or b"{}")
        question = (body.get("question") or "").strip()
        mode = body.get("mode", "both")
        if not question or mode not in ("api", "sdk", "both"):
            return self._json({"error": "שאלה או מצב לא תקינים"}, 400)
        self._json({"results": ask(question, mode)})

    def log_message(self, *args):  # שקט בטרמינל, חוץ מקריאות הכלים
        pass


if __name__ == "__main__":
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    url = f"http://{HOST}:{PORT}"
    print(f"הממשק פועל בכתובת {url}  (Ctrl+C לעצירה)")
    threading.Timer(1, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nלהתראות!")
