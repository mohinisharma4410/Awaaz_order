"""Turns raw understood items into a checked draft order.

Rules that hold no matter which engine (LLM or offline) understood the speech:
  * prices always come from the catalog, never from the model
  * out-of-stock, unknown and unclear items are never guessed: the customer is asked
  * anything below 0.8 confidence is flagged amber "Please check" for the shopkeeper
"""
import lang as L

CHECK_BELOW = 0.8
ASK_ISSUES = ("ambiguous", "unclear_quantity")      # customer must answer these
UNAVAILABLE = ("not_in_catalog", "out_of_stock")    # dropped if customer says "send the rest"


def _convert(qty, unit, cat_unit):
    """Convert a spoken quantity to the catalog unit. Returns (qty, ok, guessed_unit)."""
    if qty is None:
        return None, False, False
    if unit is None or unit == cat_unit:
        # "do sabun" (2 pieces) is natural; "ek tel" for a litre item is a guess worth flagging
        return qty, True, unit is None and cat_unit in ("kg", "litre")
    if cat_unit == "kg" and unit == "g":
        return qty / 1000, True, False
    if cat_unit == "litre" and unit == "ml":
        return qty / 1000, True, False
    if {unit, cat_unit} <= {"packet", "piece"}:
        return qty, True, False
    return None, False, False


def finalize(raw_items, catalog, language, delivery_time=None, delivery_phrase=None,
             llm_reply=None, llm_question=None, llm_flagged=None):
    cat = {c["id"]: c for c in catalog}
    items = []
    for r in raw_items:
        if r.get("qty_only"):
            continue
        it = {
            "spoken": r.get("spoken") or r.get("name") or "",
            "matched_catalog_item": r.get("matched_catalog_item"),
            "options": [o for o in (r.get("options") or []) if o in cat],
            "quantity": None, "unit": None, "price": None, "line_total": None,
            "confidence": float(r.get("confidence") if r.get("confidence") is not None else 0.5),
            "issue": None,
        }
        c = cat.get(it["matched_catalog_item"])
        if c is None and len(it["options"]) == 1:
            c = cat[it["options"][0]]
            it["matched_catalog_item"] = c["id"]
        if c is None:
            it["matched_catalog_item"] = None
            it["issue"] = "ambiguous" if len(it["options"]) > 1 else "not_in_catalog"
            it["name"] = it["spoken"]
            it["quantity"], it["unit"] = r.get("quantity"), r.get("unit")
        else:
            it["name"] = c["name"]
            it["unit"] = c["unit"]
            qty, ok, guessed_unit = _convert(r.get("quantity"), r.get("unit"), c["unit"])
            if not c["in_stock"]:
                it["issue"] = "out_of_stock"
                it["quantity"] = qty
            elif not ok or not qty or qty <= 0:
                it["issue"] = "unclear_quantity"
            else:
                it["quantity"] = round(qty, 3)
                it["price"] = c["price"]
                it["line_total"] = round(qty * c["price"], 2)
                if guessed_unit:  # "ek tel" -> 1 litre: read back to customer and flag for shop
                    it["confidence"] = min(it["confidence"], 0.7)
        it["check"] = bool(it["issue"]) or it["confidence"] < CHECK_BELOW
        items.append(it)

    total = round(sum(i["line_total"] or 0 for i in items), 2)
    ask = [i for i in items if i["issue"] in ASK_ISSUES]
    unavailable = [i for i in items if i["issue"] in UNAVAILABLE]
    good = [i for i in items if not i["issue"]]

    p = L.phrases(language)
    if not items:
        question, needs, can_confirm = p["didnt_hear"], True, False
    elif ask:
        question, needs, can_confirm = _ask_question(ask[0], p, cat), True, False
    elif unavailable:
        lines = [p["out_of_stock" if i["issue"] == "out_of_stock" else "not_found"].format(item=i["spoken"])
                 for i in unavailable]
        if good:
            lines += [readback(good, delivery_phrase, language, with_question=False), p["rest_ok"]]
        question, needs, can_confirm = " ".join(lines), True, bool(good)
    else:
        question, needs, can_confirm = None, False, True

    # Prefer the LLM's own wording when it agrees with the checks above.
    if needs and llm_question and llm_flagged:
        question = llm_question
    reply = question if needs else (llm_reply or readback(good, delivery_phrase, language))

    return {
        "items": items, "total": total, "language_detected": language,
        "delivery_time": delivery_time, "delivery_phrase": delivery_phrase,
        "needs_clarification": needs, "clarification_question": question if needs else None,
        "can_confirm": can_confirm, "reply": reply,
        "needs_check": any(i["check"] for i in items),
    }


def _ask_question(item, p, cat):
    if item["issue"] == "ambiguous":
        names = [cat[o]["name"] for o in item["options"]]
        opts = (", ".join(names[:-1]) + f" {p['or_word']} " + names[-1]) if len(names) > 1 else names[0]
        return p["which"].format(item=item["spoken"], opts=opts)
    return p["how_much"].format(item=item["spoken"])


def fmt_qty(q, unit, language):
    p = L.phrases(language)
    if unit == "kg" and q < 1 and q not in p["frac"]:
        return f"{int(round(q * 1000))} {p['units']['g']}"
    if unit == "litre" and q < 1 and q not in p["frac"]:
        return f"{int(round(q * 1000))} {p['units']['ml']}"
    num = p["frac"].get(q) or (str(int(q)) if float(q).is_integer() else str(q))
    return f"{num} {p['units'].get(unit, '')}".strip()


def readback(items, delivery_phrase, language, with_question=True):
    """"2 kilo atta, 1 litre tel, kal subah. Sahi hai?" in the customer's own words."""
    p = L.phrases(language)
    parts = [f"{fmt_qty(i['quantity'], i['unit'], language)} {i['spoken']}" for i in items]
    text = ", ".join(parts)
    if delivery_phrase:
        text += f", {delivery_phrase}"
    text += "."
    return f"{text} {p['correct']}" if with_question else text


# --- corrections (offline engine) ---------------------------------------------

def merge_correction(draft_items, parsed_items):
    """Apply a spoken correction such as "atta teen kilo kar do" or "maggi hata do"."""
    items = [dict(i) for i in draft_items]
    for new in parsed_items:
        if new.get("qty_only"):
            # "ek kilo" answering "ghee kitna chahiye?"
            target = next((i for i in items if i.get("issue") in ASK_ISSUES), None)
            if target and new.get("quantity") is not None:
                target["quantity"], target["unit"] = new["quantity"], new.get("unit")
                if target.get("issue") == "unclear_quantity":
                    target["unit"] = new.get("unit")
            continue
        nid = new.get("matched_catalog_item")
        same = [i for i in items if nid and (i.get("matched_catalog_item") == nid or nid in (i.get("options") or []))]
        if not same and not nid:
            same = [i for i in items if i.get("spoken") == new.get("spoken")]
        if new.get("remove"):
            items = [i for i in items if i not in same]
            continue
        if same:
            target = same[0]
            target["matched_catalog_item"] = nid or target.get("matched_catalog_item")
            target["options"] = new.get("options") or []
            if nid:
                target["spoken"] = new["spoken"] if target.get("issue") != "unclear_quantity" else target["spoken"]
            if new.get("quantity") is not None:
                target["quantity"], target["unit"] = new["quantity"], new.get("unit")
            elif target.get("issue") in ("ambiguous",) and target.get("quantity") is not None:
                pass  # keep the quantity from the first sentence ("ek kilo dal" -> "toor")
            target["confidence"] = max(target.get("confidence", 0.5), new.get("confidence", 0.5))
        else:
            items.append(new)
    return items


def unfinalize(items):
    """Draft items back to raw form so they can be merged and re-checked."""
    return [{"spoken": i.get("spoken"), "matched_catalog_item": i.get("matched_catalog_item"),
             "options": i.get("options") or [], "quantity": i.get("quantity"),
             "unit": i.get("unit"), "confidence": i.get("confidence", 0.9), "issue": i.get("issue")}
            for i in items]
