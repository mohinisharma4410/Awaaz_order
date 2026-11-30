"""LLM understanding via the Anthropic (Claude) API. Optional: set ANTHROPIC_API_KEY.

The model only *understands* the speech. Prices, stock and totals are re-checked
by orders.finalize() against the catalog, so the model cannot invent them.
"""
import json
import os
import re

MODEL = os.environ.get("LLM_MODEL", "claude-sonnet-5-5")

SYSTEM = """You take grocery orders for a small Indian shop (kirana). Customers speak any Indian
language, often mixed with English (Hinglish, Tanglish, etc.), in everyday words.

Return ONLY a JSON object, no other text:
{
 "intent": "order" | "confirm" | "cancel",
 "language_detected": one of [LANG_CODES],
 "items": [{"name": "<the words the customer used>", "quantity": number|null,
            "unit": "kg"|"g"|"litre"|"ml"|"packet"|"piece"|null,
            "matched_catalog_item": "<catalog id>"|null, "options": ["<id>", ...],
            "confidence": 0..1}],
 "delivery_time": "<short English, e.g. Tomorrow morning>"|null,
 "delivery_phrase": "<the customer's own words for the time, e.g. kal subah>"|null,
 "needs_clarification": true|false,
 "clarification_question": "<ONE short question in the customer's language>"|null,
 "reply": "<read-back in the customer's language ending with 'is that correct?'>"
}

Rules:
- Quantities in context: "do kilo"=2 kg, "dedh kilo"=1.5 kg, "dhai"=2.5, "sawa"=1.25, "aadha litre"=0.5 litre,
  "paav"=250 g, "ek dozen"=12 piece, "do sau gram"=200 g. Same ideas in every language
  (Marathi दीड/अडीच/अर्धा, Tamil அரை/கால், Telugu అర/పావు, Bengali দেড়/আড়াই, etc.).
- Match items to the catalog using names and aliases (any script). If an alias fits more than one
  item, set matched_catalog_item null and list the ids in "options".
- Do NOT guess. If an item is not in the catalog, is out of stock, matches several items, or its
  quantity/unit is unclear ("thoda", no number), keep it in items with matched_catalog_item null or
  quantity null, set needs_clarification true and ask ONE short question about the first problem.
  Example: "Which oil do you mean, sunflower or mustard?" (in the customer's language).
- If a number is said without a unit for an item sold by kg/litre (e.g. "ek tel"), use the catalog
  unit and confidence 0.7 so the read-back lets the customer check.
- Never invent prices, items or delivery promises. Never mention payment.
- Reply in the SAME language and script the customer used, simple words, one or two short sentences.
  Hinglish in Latin letters gets a Hinglish reply in Latin letters.
- If a current draft order is given, the new message is a correction or an answer to your last
  question: return the FULL updated item list. "haan / ok / theek hai / हो / ஆமா" with no changes
  means intent "confirm". "cancel / nahi chahiye kuch" for the whole order means intent "cancel".
- If the speech is empty or meaningless, return no items and a polite request to say it again or type.
"""


def available():
    return bool(os.environ.get("ANTHROPIC_API_KEY"))


def _catalog_brief(catalog):
    return [{"id": c["id"], "name": c["name"], "unit": c["unit"], "in_stock": c["in_stock"],
             "aliases": c["aliases"]} for c in catalog]


def understand(text, selected_lang, catalog, lang_codes, draft=None, history=None):
    import anthropic  # imported lazily so the app runs without the package configured

    client = anthropic.Anthropic()
    payload = {
        "catalog": _catalog_brief(catalog),
        "customer_selected_language": selected_lang,
        "message": text,
    }
    if draft:
        payload["current_draft"] = [{k: i.get(k) for k in ("spoken", "name", "quantity", "unit",
                                                            "matched_catalog_item", "options", "issue")}
                                    for i in draft.get("items", [])]
        payload["delivery_phrase"] = draft.get("delivery_phrase")
    if history:
        payload["conversation_so_far"] = history[-6:]
    msg = client.messages.create(
        model=MODEL,
        max_tokens=1500,
        system=SYSTEM.replace("[LANG_CODES]", ", ".join(lang_codes)),
        messages=[{"role": "user", "content": json.dumps(payload, ensure_ascii=False)}],
    )
    raw = "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")
    match = re.search(r"\{.*\}", raw, re.S)
    if not match:
        raise ValueError("LLM did not return JSON")
    return json.loads(match.group(0))


OWNER_SYSTEM = """Classify a shop owner's question about today's orders. Return ONLY JSON:
{"intent": "pending"|"count_today"|"who_ordered"|"sales_today"|"summary",
 "item_id": "<catalog id or null>", "language": "hi"|"hinglish"|"en"}"""


def classify_owner_question(text, catalog):
    import anthropic

    client = anthropic.Anthropic()
    msg = client.messages.create(
        model=MODEL, max_tokens=200, system=OWNER_SYSTEM,
        messages=[{"role": "user", "content": json.dumps(
            {"question": text, "catalog": [{"id": c["id"], "name": c["name"], "aliases": c["aliases"][:6]}
                                           for c in catalog]}, ensure_ascii=False)}],
    )
    raw = "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")
    return json.loads(re.search(r"\{.*\}", raw, re.S).group(0))
