"""Offline tests for the zero-key local NLU engine and customer history API.

Runs with OPENAI_API_KEY='', AGORA_APP_ID='', MURF_API_KEY='', TELEGRAM_BOT_TOKEN=''.
"""
import os
import sys
import tempfile
from pathlib import Path

os.environ["DB_PATH"] = str(Path(tempfile.mkdtemp()) / "nlu_test.db")
os.environ["OPENAI_API_KEY"] = ""
os.environ["LLM_API_KEY"] = ""
os.environ["AGORA_APP_ID"] = ""
os.environ["MURF_API_KEY"] = ""
os.environ["TELEGRAM_BOT_TOKEN"] = ""
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402
from backend.main import app  # noqa: E402

results: list[bool] = []


def check(cond: bool, msg: str) -> None:
    results.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + msg)


def main() -> None:
    with TestClient(app) as client:
        client.post("/api/reset")

        # 1. Main screens & health work with zero secret keys
        h = client.get("/api/health").json()
        check(h["ok"] and not h["integrations"]["llm"] and not h["integrations"]["agora"], "health ok with zero secret keys")

        # 2. Hinglish multi-item udhaar via zero-key NLU
        r = client.post("/api/chat", json={"message": "Ramesh ne do kilo chawal aur ek Surf liya, udhaar mein likh do", "lang": "hi"}).json()
        check(r.get("offline_nlu") and r["actions"][0]["tool"] == "add_credit" and r["actions"][0]["result"]["total"] == 230,
              "zero-key NLU parses Hinglish multi-item credit (230)")

        # 3. Tanglish balance check & reminder
        r = client.post("/api/chat", json={"message": "Murugan ku evvalavu baaki?", "lang": "ta"}).json()
        check(r["actions"][0]["tool"] == "check_balance" and r["actions"][0]["result"]["balance_due"] == 950,
              "zero-key NLU checks Murugan balance (950)")

        r = client.post("/api/chat", json={"message": "Murugan ku reminder anuppu", "lang": "ta"}).json()
        check(r["actions"][0]["tool"] == "send_payment_reminder" and r["actions"][0]["result"]["dry_run"],
              "zero-key NLU triggers Telegram dry-run reminder")

        # 4. Customer addition + price update via voice/chat
        r = client.post("/api/chat", json={"message": "Naya customer Vikash add karo", "lang": "hi"}).json()
        check(r["actions"][0]["tool"] == "add_customer" and r["actions"][0]["result"]["customer"] == "Vikash",
              "zero-key NLU adds new customer Vikash")

        r = client.post("/api/chat", json={"message": "Chawal ka rate 65 kar do", "lang": "hi"}).json()
        check(r["actions"][0]["tool"] == "set_product_price" and r["actions"][0]["result"]["new_price"] == 65,
              "zero-key NLU updates Rice price to 65")

        # 5. Customer payment + daily summary
        r = client.post("/api/chat", json={"message": "Ramesh ne 100 rupaye de diye", "lang": "hi"}).json()
        check(r["actions"][0]["tool"] == "record_payment" and r["actions"][0]["result"]["paid"] == 100,
              "zero-key NLU records payment (100)")

        r = client.post("/api/chat", json={"message": "Aaj ka hisaab batao", "lang": "hi"}).json()
        check(r["actions"][0]["tool"] == "daily_summary" and r["actions"][0]["result"]["recovered"] == 100,
              "zero-key NLU returns daily summary")

        # 6. Customer history drawer API + direct remind endpoint
        state = client.get("/api/state").json()
        ramesh = next(c for c in state["customers"] if c["name"] == "Ramesh")
        hist = client.get(f"/api/customers/{ramesh['id']}/history").json()
        check(hist["customer"]["name"] == "Ramesh" and len(hist["entries"]) >= 2,
              "customer history endpoint returns itemized ledger")

        rem = client.post(f"/api/customers/{ramesh['id']}/remind").json()
        check(rem["ok"] and rem["dry_run"], "customer direct remind endpoint works in dry-run")

    print(f"\n{sum(results)}/{len(results)} zero-key NLU & khata checks passed")
    raise SystemExit(0 if all(results) else 1)


main()
