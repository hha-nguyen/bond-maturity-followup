"""python3 -m followup serve | slack-check | demo | evaluate | export"""
import argparse
import csv
import json

from .data import ROOT, load_jsonl


def write(path, text):
    target = ROOT / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    print(f"Wrote {path}")


def export():
    """Files for Quick: IDs and text only, no customer names."""
    from .service import OPERATIONS, Service
    for name in ("dev", "holdout"):
        items = [{k: m[k] for k in ("message_id", "thread_transaction_id", "body")}
                 for m in load_jsonl(f"data/replies_{name}.jsonl")]
        write(f"quick/input/{name}.json", json.dumps(items, ensure_ascii=False, indent=1) + "\n")
    # Without the reference date, Quick reads "today" as the real date.
    fields = ["reference_date", "transaction_id", "bond_code", "maturity_date", "days_to_maturity", "sales_id", "status", "decision", "explanation"]
    import tempfile
    with tempfile.TemporaryDirectory() as folder:
        service = Service(f"{folder}/x.db")
        today = service.config()["reference_date"]
        rows = [{**row, "reference_date": today} for row in service.transactions(OPERATIONS)]
    with open(ROOT / "quick/input/snapshot.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fields, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print("Wrote quick/input/snapshot.csv")


def main():
    parser = argparse.ArgumentParser(prog="followup")
    commands = parser.add_subparsers(dest="command", required=True)
    serve = commands.add_parser("serve", help="start the local web page")
    serve.add_argument("--port", type=int, default=8080)
    serve.add_argument("--db", default=str(ROOT / "demo.db"))
    serve.add_argument("--reset", action="store_true", help="start with an empty database")
    serve.add_argument("--slack", action="store_true", help="use a real Slack workspace")
    serve.add_argument("--replies", default="data/replies_holdout.jsonl", help="simulated inbox to use without --slack")
    serve.add_argument("--quick", metavar="PUBLIC_URL", help="also open the two MCP tools for Amazon Quick, see docs/reference/quick-automation.md")
    serve.add_argument("--quick-port", type=int, default=8095)
    commands.add_parser("slack-check", help="test the Slack token and channels")
    commands.add_parser("demo", help="run the workflow and write evidence/demo-output.md")
    commands.add_parser("evaluate", help="score saved Quick outputs, write evidence/quick-results.md")
    commands.add_parser("export", help="write the input files for Quick")
    stress = commands.add_parser("stress", help="let Quick label the 100 stress replies through the tools, once")
    stress.add_argument("--quick", metavar="PUBLIC_URL", required=True)
    stress.add_argument("--quick-port", type=int, default=8095)
    stress.add_argument("--save", default="quick/runs/stress-1.json")
    args = parser.parse_args()

    if args.command == "serve":
        from pathlib import Path
        from .service import Service
        from .web import make_server
        if args.reset:
            Path(args.db).unlink(missing_ok=True)
        slack = None
        if args.slack:
            from .slack import Slack, token_from_env
            slack = Slack(token_from_env())
        service = Service(args.db, replies_path=args.replies, slack=slack)
        server = make_server(service, args.port, live=bool(args.quick))
        if args.quick:
            import threading
            from .mcp import credentials_from_env, make_mcp_server
            tools = make_mcp_server(service, args.quick_port, args.quick, credentials_from_env())
            threading.Thread(target=tools.serve_forever, daemon=True).start()
            print(f"Quick tools: {args.quick}/mcp -> 127.0.0.1:{args.quick_port}")
        print(f"Open http://127.0.0.1:{args.port}  (Ctrl+C to stop)")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
    elif args.command == "slack-check":
        from .data import load_csv
        from .slack import Slack, SlackError, SlackUnknown, channel_name, token_from_env
        slack = Slack(token_from_env())
        try:
            print("Workspace:", slack.call("auth.test")["team"])
        except (SlackError, SlackUnknown) as error:
            raise SystemExit(f"Slack: {error}")
        for s in load_csv("data/sales.csv"):
            try:
                slack.channel(s["sales_id"])
                print(f"OK       #{channel_name(s['sales_id'])}  {s['name']}")
            except (SlackError, SlackUnknown) as error:
                print(f"MISSING  {s['name']}: {error}")
    elif args.command == "stress":
        from .stress import run as run_stress
        run_stress(args.quick, args.quick_port, args.save)
    elif args.command == "demo":
        from .demo import run
        write("evidence/demo-output.md", run())
    elif args.command == "evaluate":
        from .evaluate import report
        from .charts import draw
        write("evidence/quick-results.md", report())
        for path, body in draw().items():
            write(path, body)
    else:
        export()


main()
