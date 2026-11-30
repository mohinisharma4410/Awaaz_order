"""The six acceptance tests from the brief, run against the offline engine (no API keys).

Run:  python -m pytest tests -q
"""
import importlib
import os
import sys
import tempfile

import pytest

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "..", "server"))


@pytest.fixture()
def client(monkeypatch):
    db_file = os.path.join(tempfile.mkdtemp(), "test.db")
    monkeypatch.setenv("AWAAZ_DB", db_file)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("WISPR_API_KEY", raising=False)
    import db
    importlib.reload(db)
    import app
    importlib.reload(app)
    from fastapi.testclient import TestClient
    c = TestClient(app.app)
    c.app_module = app
    c.db_file = db_file
    return c


def understand(c, text, draft=None, language="auto"):
    return c.post("/api/understand", json={"text": text, "language": language, "draft": draft}).json()


def sample(c, sid):
    return next(s for s in c.app_module.SAMPLES if s["id"] == sid)


# 1. Tapping a sample creates an order card with the correct items and total.
@pytest.mark.parametrize("sid,expected,total", [
    ("hi", {"Atta (Wheat Flour)": 2, "Sugar": 1, "Milk": 0.5, "Bath Soap": 2}, 245),
    ("mr", {"Rice": 1.5, "Toor Dal": 0.5, "Biscuits": 1}, 180),
    ("hinglish", {"Atta (Wheat Flour)": 2, "Sunflower Oil": 1, "Tea (Chai Patti)": 1}, 370),
    ("ta", {"Rice": 2, "Sunflower Oil": 1}, 270),
])
def test_1_samples(client, sid, expected, total):
    d = understand(client, sample(client, sid)["text"])["draft"]
    assert {i["name"]: i["quantity"] for i in d["items"]} == expected
    assert d["total"] == total
    assert d["can_confirm"] and not d["needs_clarification"]
    assert d["delivery_time"]


def test_1b_spoken_quantities(client):
    d = understand(client, "paav kilo chini, dedh kilo atta, ek dozen ande, do sau gram poha")["draft"]
    q = {i["name"]: i["quantity"] for i in d["items"]}
    assert q == {"Sugar": 0.25, "Atta (Wheat Flour)": 1.5, "Eggs": 12, "Poha": 0.2}


# 2. Unclear / out-of-stock items trigger a question and are not guessed.
def test_2_clarification(client):
    d = understand(client, sample(client, "tricky")["text"])["draft"]
    issues = {i["spoken"]: i["issue"] for i in d["items"]}
    assert issues == {"dal": "ambiguous", "maggi": "out_of_stock", "pyaaz": "not_in_catalog", "ghee": "unclear_quantity"}
    assert d["needs_clarification"] and d["clarification_question"]
    assert not d["can_confirm"]
    assert d["total"] == 0  # nothing priced by guessing
    assert all(i["check"] for i in d["items"])


# 3. Customer can confirm or correct by voice (voice → text → same endpoint).
def test_3_correct_then_confirm(client):
    d = understand(client, sample(client, "hinglish")["text"])["draft"]
    r = understand(client, "nahi", d)
    assert r["intent"] == "change"
    d = understand(client, "atta teen kilo kar do", d)["draft"]
    assert next(i for i in d["items"] if i["name"].startswith("Atta"))["quantity"] == 3
    d = understand(client, "chai patti hata do", d)["draft"]
    assert len(d["items"]) == 2
    assert understand(client, "haan theek hai", d)["intent"] == "confirm"


def test_3b_answering_questions(client):
    d = understand(client, sample(client, "tricky")["text"])["draft"]
    d = understand(client, "toor wali", d)["draft"]
    d = understand(client, "aadha litre", d)["draft"]
    assert d["can_confirm"]
    assert understand(client, "haan", d)["intent"] == "confirm"
    r = client.post("/api/orders", json={"customer_name": "Asha Kumari", "draft": d}).json()
    names = [i["name"] for i in r["order"]["items"]]
    assert names == ["Toor Dal", "Ghee"]  # unavailable items dropped, not guessed
    assert r["order"]["status"] == "New" and r["order"]["customer_name"] == "Asha"


# 4. Shopkeeper sees the new order, edits it, approves it, status changes.
def test_4_shopkeeper_flow(client):
    d = understand(client, sample(client, "hinglish")["text"])["draft"]
    order = client.post("/api/orders", json={"customer_name": "Ravi", "draft": d}).json()["order"]
    listed = client.get("/api/orders").json()
    assert listed[0]["id"] == order["id"]  # newest first
    items = [{"matched_catalog_item": i["matched_catalog_item"], "quantity": i["quantity"]} for i in order["items"]]
    items[0]["quantity"] = 5           # edit quantity
    items[1]["matched_catalog_item"] = "item09"  # swap to Mustard Oil
    items.pop(2)                       # remove tea
    edited = client.patch(f"/api/orders/{order['id']}", json={"items": items}).json()
    assert edited["total"] == 5 * 45 + 170
    approved = client.patch(f"/api/orders/{order['id']}", json={"status": "Confirmed"}).json()
    assert approved["status"] == "Confirmed" and not approved["needs_check"]
    assert client.patch(f"/api/orders/{order['id']}", json={"status": "Packed"}).json()["status"] == "Packed"


def test_4b_no_auto_confirm_and_no_approval_with_problems(client):
    d = understand(client, sample(client, "tricky")["text"])["draft"]
    assert client.post("/api/orders", json={"customer_name": "X", "draft": d}).status_code == 400
    o = client.post("/api/orders", json={"customer_name": "Y", "draft": understand(client, "ek litre doodh")["draft"]}).json()["order"]
    assert o["status"] == "New"
    bad = [{"matched_catalog_item": None, "quantity": 1, "spoken": "pyaaz"}]
    client.patch(f"/api/orders/{o['id']}", json={"items": bad})
    assert client.patch(f"/api/orders/{o['id']}", json={"status": "Confirmed"}).status_code == 400


# 5. "What is pending today?" returns the right count.
def test_5_owner_question(client):
    base = client.post("/api/ask", json={"text": "what is pending today?"}).json()["data"]["pending"]
    assert base == 3  # seeded: 2 New + 1 Confirmed
    d = understand(client, sample(client, "mr")["text"])["draft"]
    o = client.post("/api/orders", json={"customer_name": "Meena", "draft": d}).json()["order"]
    assert client.post("/api/ask", json={"text": "aaj kya pending hai?"}).json()["data"]["pending"] == 4
    client.patch(f"/api/orders/{o['id']}", json={"status": "Rejected"})
    r = client.post("/api/ask", json={"text": "आज क्या बाकी है?"}).json()
    assert r["data"]["pending"] == 3 and r["lang"] == "hi"
    who = client.post("/api/ask", json={"text": "who ordered sugar?"}).json()
    assert who["data"]["names"] == ["Sunita"]


# 6. Data survives a refresh (and a server restart).
def test_6_persistence(client):
    d = understand(client, sample(client, "ta")["text"])["draft"]
    oid = client.post("/api/orders", json={"customer_name": "Kavya", "draft": d}).json()["order"]["id"]
    import db
    importlib.reload(db)  # fresh connection, same file
    assert db.get_order(oid)["customer_name"] == "Kavya"
    assert len(db.list_catalog()) == 20
