"""Give the 100 stress replies to Amazon Quick through the same tools and checks as the demo.

Each reply gets its own synthetic transaction, so one reply cannot hide another.
"""
import json
import tempfile
import threading
import time
from pathlib import Path

from .data import ROOT, load_json, load_jsonl
from .service import OPERATIONS, Service, content_hash
from .transactions import classify

REPLIES = "data/replies_stress.jsonl"


class StressService(Service):
    def _all(self):
        config = self.config()
        sender = {m["message_id"]: m["from_sales_id"] for m in load_jsonl(REPLIES)}
        rows = [{"transaction_id": e["transaction_id"], "customer_name": "Demo Customer", "bond_code": "DEMO-BOND-1",
                 "maturity_date": str(config["reference_date"]), "sales_id": sender[e["message_id"]], "status": "open"}
                for e in load_json("expected/replies_stress.json")]
        return classify(rows, set(self.sales()), config["reference_date"], config["window_days"])


def prepare(db_path):
    service = StressService(db_path, replies_path=REPLIES)
    for t in service.transactions(OPERATIONS):
        reminder = service.reminder(OPERATIONS, t["transaction_id"])
        service.approve(OPERATIONS, t["transaction_id"], content_hash(reminder))
        service.send(OPERATIONS, t["transaction_id"])
    return service


def run(public_url, port, target):
    """Wait until every reply has a label, then save exactly what Quick returned."""
    from .mcp import credentials_from_env, make_mcp_server
    if (ROOT / target).exists():
        raise SystemExit(f"{target} exists. One run per file.")
    with tempfile.TemporaryDirectory() as folder:
        service = prepare(Path(folder) / "stress.db")
        server = make_mcp_server(service, port, public_url, credentials_from_env())
        threading.Thread(target=server.serve_forever, daemon=True).start()
        total, before = len(load_jsonl(REPLIES)), -1
        print(f"Waiting for Quick: {total} replies", flush=True)
        while True:
            output = service._latest_output()
            done = len({item["message_id"] for item in output})
            if done != before:
                print(time.strftime("%H:%M:%S"), f"{done} of {total} labelled", flush=True)
                before = done
                if output:  # Keep partial results: a missing label is a result too.
                    (ROOT / target).write_text(json.dumps(output, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
            if done == total:
                break
            time.sleep(2)
        for row in service.audit(OPERATIONS):
            if row["actor"] == "QUICK":
                print(row["at"], row["action"], row["detail"][:300], flush=True)
