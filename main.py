"""
נקודת הכניסה. בוחרים בהרצה איזה סוכן להפעיל:

    python main.py --mode api  "כמה מבחנים נשארו?"
    python main.py --mode sdk  "אילו הגשות יש השבוע?"
    python main.py --mode both "עוד כמה זמן נגמרים הלימודים?"
    python main.py --mode both          <- מצב שיחה (כותבים שאלות עד 'יציאה')
"""
import argparse
import time


def build_agents(mode: str, verbose: bool) -> list:
    """יוצר את הסוכנים שנבחרו.

    ה-import נעשה כאן ולא בראש הקובץ: כך אפשר להריץ --mode api
    גם בלי שהספרייה של ה-SDK מותקנת.
    """
    agents = []
    if mode in ("api", "both"):
        from api_agent import ApiAgent
        agents.append(ApiAgent(verbose=verbose))
    if mode in ("sdk", "both"):
        try:
            from sdk_agent import SdkAgent
        except ImportError:
            raise SystemExit("ספריית ה-SDK לא מותקנת. הריצי: pip install google-genai")
        agents.append(SdkAgent(verbose=verbose))
    return agents


def ask(agents: list, question: str) -> None:
    for agent in agents:
        print(f"\n===== סוכן {agent.name} =====")
        start = time.perf_counter()
        try:
            answer = agent.run(question)
        except Exception as e:
            answer = f"שגיאה: {e}"
        elapsed = time.perf_counter() - start
        print(f"{answer}\n({elapsed:.1f} שניות)")


def main() -> None:
    parser = argparse.ArgumentParser(description="סוכן ללוח המבחנים - API / SDK")
    parser.add_argument("--mode", choices=["api", "sdk", "both"], default="both",
                        help="איזה סוכן להריץ (ברירת מחדל: שניהם)")
    parser.add_argument("--quiet", action="store_true", help="לא להדפיס את קריאות הכלים")
    parser.add_argument("question", nargs="*", help="השאלה (בלי שאלה = מצב שיחה)")
    args = parser.parse_args()

    agents = build_agents(args.mode, verbose=not args.quiet)

    if args.question:
        ask(agents, " ".join(args.question))
        return

    print("מצב שיחה. כתבי שאלה, או 'יציאה' כדי לסיים.")
    while True:
        question = input("\nשאלה: ").strip()
        if question in ("יציאה", "exit", "quit"):
            break
        if question:
            ask(agents, question)


if __name__ == "__main__":
    main()
