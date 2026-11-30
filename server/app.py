"""Awaaz Order: web server. Run with:  python server/app.py   (then open http://localhost:8000)"""
import logging
import os
import sys
import time
import uuid
from typing import Optional

sys.path.insert(0, os.path.dirname(__file__))

from dotenv_lite import load_env  # noqa: E402

load_env(os.path.join(os.path.dirname(__file__), "..", ".env"))

from fastapi import Body, FastAPI, HTTPException, Request  # noqa: E402
from fastapi.responses import FileResponse  # noqa: E402
from fastapi.staticfiles import StaticFiles  # noqa: E402
from pydantic import BaseModel  # noqa: E402

import db  # noqa: E402
import lang as L  # noqa: E402
import llm  # noqa: E402
import orders as O  # noqa: E402
import owner  # noqa: E402
import parser_rules as P  # noqa: E402
import speech  # noqa: E402

log = logging.getLogger("awaaz")
logging.basicConfig(level=logging.INFO)

ROOT = os.path.join(os.path.dirname(__file__), "..")
AUDIO_DIR = os.path.join(ROOT, "data", "audio")
os.makedirs(AUDIO_DIR, exist_ok=True)

app = FastAPI(title="Awaaz Order")

SAMPLES = [
    {"id": "hi", "label": "हिन्दी", "language": "hi",
     "text": "भैया दो किलो आटा, एक किलो चीनी, आधा लीटर दूध और दो साबुन, आज शाम तक भेज देना"},
    {"id": "mr", "label": "मराठी", "language": "mr",
     "text": "दादा, दीड किलो तांदूळ, अर्धा किलो तूरडाळ आणि एक पाकीट बिस्किट, उद्या सकाळी पाठवा"},
    {"id": "hinglish", "label": "Hinglish", "language": "hinglish",
     "text": "bhaiya do kilo atta, ek litre tel aur ek packet chai patti, kal subah bhej dena"},
    {"id": "ta", "label": "தமிழ்", "language": "ta",
     "text": "அண்ணா, இரண்டு கிலோ அரிசி, ஒரு லிட்டர் எண்ணெய், நாளை காலை அனுப்புங்க"},
    {"id": "tricky", "label": "Unclear ❓", "language": "hinglish",
     "text": "ek kilo dal, do packet maggi, ek kilo pyaaz aur thoda ghee"},
]

SEED_ORDERS = [
    ("Sunita", "hi", "भैया एक किलो चीनी और दो पैकेट बिस्कुट शाम को भेज देना", "New", 50),
    ("Ravi", "hinglish", "bhaiya ek litre doodh aur do anda abhi bhej do", "Confirmed", 30),
    ("Lakshmi", "ta", "இரண்டு கிலோ அரிசி, ஒரு பாக்கெட் உப்பு, ஒரு எண்ணெய், நாளை காலை", "New", 10),
]


def seed_orders():
    catalog = db.list_catalog()
    for name, lang, text, status, mins_ago in SEED_ORDERS:
        parsed = P.parse(text, catalog)
        d = O.finalize(parsed["items"], catalog, lang, parsed["delivery_time"], parsed["delivery_phrase"])
        db.insert_order(dict(customer_name=name, language=lang, transcript=text, audio_reference=None,
                             items=d["items"], total=d["total"], delivery_time=_delivery_label(d),
                             status=status, needs_check=d["needs_check"],
                             created_at=time.time() - mins_ago * 60))


def _delivery_label(d):
    if d.get("delivery_time") and d.get("delivery_phrase"):
        return f"{d['delivery_time']} ({d['delivery_phrase']})"
    return d.get("delivery_time") or d.get("delivery_phrase")


if db.init():
    seed_orders()


# --- config & catalog ---------------------------------------------------------

@app.get("/api/config")
def config():
    return {"wispr": speech.wispr_available(), "llm": llm.available(), "model": llm.MODEL if llm.available() else None,
            "languages": L.languages_for_client(),
            "greetings": {c: L.greeting(c if c != "auto" else "hi") for c in L.LANGUAGES},
            "phrases": {c: {k: L.phrases(c)[k] for k in ("what_change", "confirmed", "didnt_hear")}
                        for c in L.LANGUAGES},
            "samples": SAMPLES}


@app.get("/api/catalog")
def get_catalog():
    return db.list_catalog()


class CatalogItem(BaseModel):
    name: str
    unit: str
    price: float
    in_stock: bool = True
    aliases: list[str] = []


@app.post("/api/catalog")
def add_item(item: CatalogItem):
    _check_unit(item.unit)
    return {"id": db.save_catalog_item(item.model_dump())}


@app.put("/api/catalog/{item_id}")
def edit_item(item_id: str, item: CatalogItem):
    _check_unit(item.unit)
    db.save_catalog_item(item.model_dump(), item_id)
    return {"id": item_id}


@app.delete("/api/catalog/{item_id}")
def remove_item(item_id: str):
    db.delete_catalog_item(item_id)
    return {"ok": True}


def _check_unit(unit):
    if unit not in ("kg", "litre", "packet", "piece"):
        raise HTTPException(400, "unit must be kg, litre, packet or piece")


# --- speech -----------------------------------------------------------------

class SttReq(BaseModel):
    audio_b64: str              # 16 kHz mono WAV, base64 (prepared in the browser)
    language: str = "auto"


@app.post("/api/stt")
def stt(req: SttReq):
    import base64
    wav = base64.b64decode(req.audio_b64)
    audio_id = _save_audio(wav, "wav")
    if not speech.wispr_available():
        raise HTTPException(501, detail={"message": "No WISPR_API_KEY set", "audio_id": audio_id})
    dictionary = sorted({a for c in db.list_catalog() for a in c["aliases"] if a.isascii()})
    try:
        text, detected = speech.wispr_transcribe(wav, req.language, dictionary)
    except Exception as e:
        log.warning("Wispr failed: %s", e)
        raise HTTPException(502, detail={"message": str(e), "audio_id": audio_id})
    return {"text": text, "detected_language": detected, "audio_id": audio_id}


@app.post("/api/audio")
async def upload_audio(request: Request):
    """Keep the raw recording so the shopkeeper can replay it."""
    body = await request.body()
    ext = "webm" if "webm" in request.headers.get("content-type", "") else "mp4" \
        if "mp4" in request.headers.get("content-type", "") else "wav"
    return {"audio_id": _save_audio(body, ext)}


def _save_audio(data, ext):
    if len(data) > 25 * 1024 * 1024:
        raise HTTPException(413, "audio too large")
    audio_id = f"{uuid.uuid4().hex[:12]}.{ext}"
    with open(os.path.join(AUDIO_DIR, audio_id), "wb") as f:
        f.write(data)
    return audio_id


@app.get("/audio/{audio_id}")
def get_audio(audio_id: str):
    path = os.path.join(AUDIO_DIR, os.path.basename(audio_id))
    if not os.path.exists(path):
        raise HTTPException(404)
    return FileResponse(path)


@app.get("/api/tts")
def tts(text: str, lang: str = "hi"):
    try:
        path = speech.tts_mp3(text[:600], lang)
    except Exception as e:  # usually no internet to reach Google's voice service
        log.warning("gTTS failed: %s", e)
        raise HTTPException(503, "voice service unreachable")
    if not path:
        raise HTTPException(404, "no voice for this language")
    return FileResponse(path, media_type="audio/mpeg")


# --- understanding ------------------------------------------------------------

class UnderstandReq(BaseModel):
    text: str
    language: str = "auto"
    draft: Optional[dict] = None
    history: Optional[list] = None


@app.post("/api/understand")
def understand(req: UnderstandReq):
    catalog = db.list_catalog()
    text = (req.text or "").strip()
    prev_lang = (req.draft or {}).get("language_detected")
    lang = L.detect_language(text, req.language) if text else (prev_lang or _pick(req.language))
    if req.draft and prev_lang and L.script_of(text) == L.lang_info(prev_lang)[6]:
        lang = prev_lang  # stay in the language the conversation started in
    if not text:
        return {"intent": "order", "engine": "rules", "draft": O.finalize([], catalog, lang)}

    if llm.available():
        try:
            return _understand_llm(text, req, catalog, lang)
        except Exception as e:
            log.warning("LLM failed, using offline rules: %s", e)

    parsed = P.parse(text, catalog)
    if req.draft:
        if not parsed["items"] and P.is_yes(text):
            return {"intent": "confirm", "engine": "rules", "draft": req.draft}
        if not parsed["items"] and P.is_no(text):
            return {"intent": "change", "engine": "rules", "draft": req.draft,
                    "reply": L.phrases(lang)["what_change"]}
        items = O.merge_correction(O.unfinalize(req.draft["items"]), parsed["items"])
        dt_en = parsed["delivery_time"] or req.draft.get("delivery_time")
        dt_ph = parsed["delivery_phrase"] or req.draft.get("delivery_phrase")
    else:
        items, dt_en, dt_ph = parsed["items"], parsed["delivery_time"], parsed["delivery_phrase"]
    return {"intent": "order", "engine": "rules", "draft": O.finalize(items, catalog, lang, dt_en, dt_ph)}


class Recheck(BaseModel):
    draft: dict


@app.post("/api/recheck")
def recheck(req: Recheck):
    """Re-check a draft after the customer removed an item by tapping."""
    d = req.draft
    return O.finalize(O.unfinalize(d.get("items", [])), db.list_catalog(), d.get("language_detected") or "hi",
                      d.get("delivery_time"), d.get("delivery_phrase"))


def _pick(code):
    return "hi" if code == "auto" else code


def _understand_llm(text, req, catalog, lang):
    r = llm.understand(text, req.language, catalog, list(L.LANGUAGES), req.draft, req.history)
    detected = r.get("language_detected")
    if detected in L.LANGUAGES and detected != "auto":
        lang = detected
    intent = r.get("intent", "order")
    if intent == "confirm" and req.draft:
        return {"intent": "confirm", "engine": "llm", "draft": req.draft}
    if intent == "cancel":
        return {"intent": "cancel", "engine": "llm", "draft": req.draft, "reply": r.get("reply")}
    prev = req.draft or {}
    d = O.finalize(r.get("items") or [], catalog, lang,
                   r.get("delivery_time") or prev.get("delivery_time"),
                   r.get("delivery_phrase") or prev.get("delivery_phrase"),
                   llm_reply=r.get("reply"), llm_question=r.get("clarification_question"),
                   llm_flagged=r.get("needs_clarification"))
    return {"intent": "order", "engine": "llm", "draft": d}


# --- orders -----------------------------------------------------------------

class NewOrder(BaseModel):
    customer_name: str
    language: str = "hi"
    transcript: str = ""
    audio_reference: Optional[str] = None
    draft: dict


@app.post("/api/orders")
def create_order(req: NewOrder):
    name = (req.customer_name or "").strip().split(" ")[0][:30]
    if not name:
        raise HTTPException(400, "first name needed")
    catalog = db.list_catalog()
    d = req.draft
    re_checked = O.finalize(O.unfinalize(d.get("items", [])), catalog, d.get("language_detected") or req.language,
                            d.get("delivery_time"), d.get("delivery_phrase"))
    if any(i["issue"] in O.ASK_ISSUES for i in re_checked["items"]):
        raise HTTPException(400, "Some items still need an answer")
    kept = [i for i in re_checked["items"] if not i["issue"]]  # unavailable items are dropped
    if not kept:
        raise HTTPException(400, "No items to order")
    order = db.insert_order(dict(
        customer_name=name, language=re_checked["language_detected"], transcript=req.transcript,
        audio_reference=req.audio_reference, items=kept, total=round(sum(i["line_total"] for i in kept), 2),
        delivery_time=_delivery_label(re_checked), status="New",   # never auto-confirmed
        needs_check=any(i["check"] for i in kept)))
    return {"order": order, "say": L.phrases(re_checked["language_detected"])["confirmed"]}


@app.get("/api/orders")
def get_orders():
    return db.list_orders()


NEXT = {"New": {"Confirmed", "Rejected"}, "Confirmed": {"Packed", "Rejected"},
        "Packed": {"Delivered", "Rejected"}, "Delivered": set(), "Rejected": {"New"}}


@app.patch("/api/orders/{order_id}")
def edit_order(order_id: str, change: dict = Body(...)):
    order = db.get_order(order_id)
    if not order:
        raise HTTPException(404)
    catalog = db.list_catalog()
    cat = {c["id"]: c for c in catalog}
    fields = {}
    if "items" in change:  # shopkeeper edited quantity / swapped / removed items
        raw = []
        for i in change["items"]:
            c = cat.get(i.get("matched_catalog_item"))
            raw.append({"spoken": i.get("spoken") or (c["name"] if c else ""),
                        "matched_catalog_item": c["id"] if c else None,
                        "quantity": float(i["quantity"]) if i.get("quantity") not in (None, "") else None,
                        "unit": c["unit"] if c else None, "confidence": 1.0})  # reviewed by a human
        d = O.finalize(raw, catalog, order["language"] or "en")
        fields.update(items=d["items"], total=d["total"], needs_check=d["needs_check"])
    if "status" in change:
        new = change["status"]
        if new not in NEXT.get(order["status"], set()):
            raise HTTPException(400, f"Cannot move from {order['status']} to {new}")
        items = fields.get("items", order["items"])
        if new == "Confirmed":
            if not items or any(i.get("issue") or i.get("quantity") is None for i in items):
                raise HTTPException(400, "Fix or remove the highlighted items before approving")
            fields["needs_check"] = False
            fields["items"] = [dict(i, check=False) for i in items]
        fields["status"] = new
    return db.update_order(order_id, **fields) if fields else order


# --- owner questions ----------------------------------------------------------

class Ask(BaseModel):
    text: str
    ui_lang: str = "en"


@app.post("/api/ask")
def ask(req: Ask):
    text, lang, data = owner.answer(req.text, db.list_orders(), db.list_catalog(), req.ui_lang)
    return {"answer": text, "lang": lang, "data": data}


@app.post("/api/reset-demo")
def reset_demo():
    db.clear_orders()
    db.seed_catalog()
    seed_orders()
    return {"ok": True}


app.mount("/", StaticFiles(directory=os.path.join(ROOT, "static"), html=True), name="static")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=os.environ.get("HOST", "0.0.0.0"), port=int(os.environ.get("PORT", 8000)))
