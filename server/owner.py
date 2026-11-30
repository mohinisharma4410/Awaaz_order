"""Owner questions: "what is pending today?", "aaj kitne order aaye?", "atta kisne manga?"

The answer is always computed from saved orders, never made up by a model.
An LLM (if configured) only helps decide which question was asked.
"""
import datetime as dt
import re

import lang as L
import llm
import parser_rules as P

PENDING = ("New", "Confirmed", "Packed")


def _today(orders):
    start = dt.datetime.combine(dt.date.today(), dt.time()).timestamp()
    return [o for o in orders if o["created_at"] >= start]


def _intent(text, catalog):
    t = text.lower()
    item = None
    index = P.build_alias_index(catalog)
    toks = P.tokenize(text)
    for i in range(len(toks)):
        m = P.match_at(toks, i, index)
        if m:
            item = m[2][0]
            break
    if re.search(r"who|kisne|kis ne|किसने|किस ने|कौन|कोणी|कोणाला", t):
        return "who_ordered", item
    if re.search(r"pending|baaki|baki|बाकी|लंबित|बचे|remaining|left", t):
        return "pending", item
    if re.search(r"sale|kamai|kamaai|revenue|total|बिक्री|कमाई|कुल|कितने का|kitne ka|rupay|rupees", t):
        return "sales_today", item
    if re.search(r"how many|kitne|kitna|कितने|कितना|किती|count|orders today", t):
        return "count_today", item
    if item:
        return "who_ordered", item
    return None, item


def answer(text, orders, catalog, ui_lang="en"):
    script = L.script_of(text)
    if script == "deva":
        lang = "hi"
    elif script == "latin":
        lang = "hinglish" if L.detect_language(text) == "hinglish" else "en"
    else:
        lang = ui_lang if ui_lang in ("hi", "en") else "en"

    intent, item = _intent(text, catalog)
    if intent is None and llm.available():
        try:
            r = llm.classify_owner_question(text, catalog)
            intent, item = r.get("intent"), r.get("item_id") or item
            lang = r.get("language") or lang
        except Exception:
            pass
    intent = intent or "summary"

    today = _today(orders)
    by = {s: [o for o in today if o["status"] == s] for s in ("New", "Confirmed", "Packed", "Delivered", "Rejected")}
    n_pending = sum(len(by[s]) for s in PENDING)
    T = TEXT[lang]

    if intent == "pending":
        if n_pending == 0:
            return T["none_pending"], lang, {"pending": 0}
        return T["pending"].format(n=n_pending, new=len(by["New"]), conf=len(by["Confirmed"]),
                                   packed=len(by["Packed"])), lang, {"pending": n_pending}
    if intent == "count_today":
        return T["count"].format(n=len(today), d=len(by["Delivered"]), p=n_pending), lang, {"count": len(today)}
    if intent == "sales_today":
        live = [o for o in today if o["status"] != "Rejected"]
        return T["sales"].format(amt=int(sum(o["total"] for o in live)), n=len(live)), lang, {}
    if intent == "who_ordered":
        cat = {c["id"]: c for c in catalog}
        if not item or item not in cat:
            return T["which_item"], lang, {}
        names = [o["customer_name"] for o in today
                 if any(i.get("matched_catalog_item") == item for i in o["items"]) and o["status"] != "Rejected"]
        if not names:
            return T["nobody"].format(item=cat[item]["name"]), lang, {"names": []}
        return T["who"].format(item=cat[item]["name"], names=", ".join(dict.fromkeys(names))), lang, {"names": names}
    return T["summary"].format(n=len(today), p=n_pending, new=len(by["New"])), lang, {}


TEXT = {
    "en": dict(
        pending="{n} orders pending today: {new} new to approve, {conf} to pack, {packed} to deliver.",
        none_pending="Nothing pending today. All done!",
        count="{n} orders today. {d} delivered, {p} still pending.",
        sales="Today's orders add up to ₹{amt} across {n} orders.",
        who="{item} was ordered by {names}.", nobody="Nobody ordered {item} today.",
        which_item="Which item do you mean? Please say the item name.",
        summary="{n} orders today, {p} pending, {new} waiting for your approval."),
    "hinglish": dict(
        pending="Aaj {n} order pending hain: {new} naye approve karne hain, {conf} pack karne hain, {packed} deliver karne hain.",
        none_pending="Aaj kuch pending nahi hai. Sab ho gaya!",
        count="Aaj {n} order aaye. {d} deliver ho gaye, {p} baaki hain.",
        sales="Aaj ke {n} order ka total ₹{amt} hai.",
        who="{item} {names} ne manga hai.", nobody="Aaj kisi ne {item} nahi manga.",
        which_item="Kaun sa saamaan? Naam boliye.",
        summary="Aaj {n} order, {p} pending, {new} aapki approval ke liye."),
    "hi": dict(
        pending="आज {n} ऑर्डर बाकी हैं: {new} नए मंज़ूर करने हैं, {conf} पैक करने हैं, {packed} पहुँचाने हैं।",
        none_pending="आज कुछ बाकी नहीं है। सब हो गया!",
        count="आज {n} ऑर्डर आए। {d} पहुँच गए, {p} बाकी हैं।",
        sales="आज के {n} ऑर्डर का कुल ₹{amt} है।",
        who="{item} {names} ने मँगाया है।", nobody="आज किसी ने {item} नहीं मँगाया।",
        which_item="कौन सा सामान? नाम बोलिए।",
        summary="आज {n} ऑर्डर, {p} बाकी, {new} आपकी मंज़ूरी के लिए।"),
}
