"""Zero-key offline Hinglish/Tanglish NLU fallback.

Runs when OPENAI_API_KEY is not configured so anyone running `docker compose up` with zero
secret keys can still speak/type commands and test the entire kirana workflow end-to-end.
"""
import re
from typing import Any

from . import catalog, config, db, tools

# Hinglish, Tanglish, Devanagari, Tamil, and English number words -> numeric values.
NUMBER_WORDS: dict[str, float] = {
    "aadha": 0.5, "adha": 0.5, "half": 0.5, "arai": 0.5,
    "dedh": 1.5, "dhai": 2.5,
    "ek": 1, "one": 1, "oru": 1, "onnu": 1, "एक": 1, "ஒரு": 1,
    "do": 2, "two": 2, "rendu": 2, "irandu": 2, "दो": 2, "ரெண்டு": 2,
    "teen": 3, "three": 3, "moonu": 3, "moondru": 3, "तीन": 3, "மூணு": 3,
    "chaar": 4, "char": 4, "four": 4, "naalu": 4, "nalu": 4, "चार": 4, "நாலு": 4,
    "paanch": 5, "panch": 5, "five": 5, "anju": 5, "aindhu": 5, "पांच": 5, "पाँच": 5, "அஞ்சு": 5,
    "chhe": 6, "che": 6, "six": 6, "aaru": 6, "छह": 6, "ஆறு": 6,
    "saat": 7, "seven": 7, "ezhu": 7, "सात": 7, "ஏழு": 7,
    "aath": 8, "eight": 8, "ettu": 8, "आठ": 8, "எட்டு": 8,
    "nau": 9, "nine": 9, "onbadhu": 9, "नौ": 9,
    "das": 10, "ten": 10, "pathu": 10, "pattu": 10, "दस": 10, "பத்து": 10,
    "bees": 20, "twenty": 20, "iruvadhu": 20, "बीस": 20,
    "pachaas": 50, "fifty": 50, "aimbadhu": 50,
    "sau": 100, "hundred": 100, "nooru": 100,
}

UNITS = {"kg", "kilo", "kilogram", "packet", "packets", "pkt", "litre", "liter", "litres", "piece", "pieces", "pcs"}
FILLER = {"ne", "ko", "ka", "ki", "ke", "ku", "la", "aur", "and", "or", "with", "se", "mein", "me", "rupaye", "rupees", "rs"}

_pending_confirm: dict[str, dict[str, Any]] = {}


def _fmt_num(x: float) -> str:
    return f"{int(x)}" if x == int(x) else f"{x:g}"


def _token_num(tok: str) -> float | None:
    t = tok.strip().lower()
    if t in NUMBER_WORDS:
        return float(NUMBER_WORDS[t])
    if re.fullmatch(r"\d+(?:\.\d+)?", t):
        return float(t)
    return None


def _extract_numbers(text: str) -> list[float]:
    out = []
    for tok in catalog.norm(text).split():
        n = _token_num(tok)
        if n is not None:
            out.append(n)
    return out


def _find_customer(text: str) -> dict | None:
    norm_text = catalog.norm(text)
    words = [w for w in norm_text.split() if w not in catalog.HONORIFICS]
    best = None
    best_len = 0
    for c in db.customers():
        aliases = [catalog.norm(c["name"])] + [catalog.norm(a) for a in c["aliases"].split(",")]
        for a in aliases:
            if not a:
                continue
            if catalog._contains(norm_text, a) and len(a) > best_len:
                best, best_len = c, len(a)
        if not best:
            for w in words:
                if len(w) >= 4 and w.startswith(catalog.norm(c["name"])[:4]):
                    c2, _ = catalog.resolve_customer(w)
                    if c2 and c2["id"] == c["id"]:
                        return c
    return best


def _find_items(text: str) -> list[dict[str, Any]]:
    """Scan tokens left-to-right to pair quantities with products, handling multi-item utterances."""
    tokens = catalog.norm(text).split()
    products = db.products()
    alias_pairs: list[tuple[str, dict]] = []
    for p in products:
        als = [catalog.norm(p["name"])] + [catalog.norm(a) for a in p["aliases"].split(",")]
        for a in dict.fromkeys(als):
            if a:
                alias_pairs.append((a, p))
    alias_pairs.sort(key=lambda x: -len(x[0].split()))

    items: list[dict[str, Any]] = []
    pending_qty: float | None = None
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        n = _token_num(tok)
        if n is not None:
            pending_qty = n
            i += 1
            continue
        if tok in UNITS or tok in FILLER:
            i += 1
            continue
        matched = None
        matched_len = 0
        for alias, prod in alias_pairs:
            awords = alias.split()
            if tokens[i:i + len(awords)] == awords:
                matched, matched_len = prod, len(awords)
                break
        if matched:
            items.append({"name": matched["name"], "qty": pending_qty if pending_qty is not None else 1.0})
            pending_qty = None
            i += matched_len
            continue
        i += 1
    return items


def _reply_lang(lang: str) -> str:
    return "ta" if lang == "ta" else "hi"


def _speak_reply(tool: str, res: dict, lang: str) -> str:
    l = _reply_lang(lang)
    latin = config.REPLY_SCRIPT == "latin"
    if not res.get("ok"):
        if res.get("shortages"):
            s = res["shortages"][0]
            if l == "ta":
                return (f"{s['product']} stock-la { _fmt_num(s['in_stock']) } {s['unit']} dhaan irukku. Adha mattum ezhudhavaa, illa full qty kodutheengala?"
                        if latin else f"{s['product']} ஸ்டாக்ல {_fmt_num(s['in_stock'])} {s['unit']} தான் இருக்கு. அத மட்டும் எழுதவா, இல்ல முழு அளவு கொடுத்தீங்களா?")
            return (f"{s['product']} stock mein sirf {_fmt_num(s['in_stock'])} {s['unit']} hai. Itna hi likhun ya poora diya hai?"
                    if latin else f"{s['product']} स्टॉक में सिर्फ़ {_fmt_num(s['in_stock'])} {s['unit']} है। इतना ही लिखूँ या पूरा दिया है?")
        if res.get("already_on_order"):
            if l == "ta":
                return (f"{res['product']} { _fmt_num(res['already_on_order']) } {res['unit']} already order-la irukku. Innum order pannavaa?"
                        if latin else f"{res['product']} {_fmt_num(res['already_on_order'])} {res['unit']} ஏற்கனவே order-ல இருக்கு. இன்னும் order பண்ணவா?")
            return (f"{res['product']} ka {_fmt_num(res['already_on_order'])} {res['unit']} pehle se order hai. Aur order karoon?"
                    if latin else f"{res['product']} का {_fmt_num(res['already_on_order'])} {res['unit']} पहले से order है। और order करूँ?")
        return res.get("hint") or res.get("error") or ("Kuch samajh nahi aaya, ek baar phir boliye." if l == "hi" else "Puriyala, innoru dhadava sollunga.")

    if tool == "add_credit":
        low = res.get("low_stock") or []
        low_note_hi = f" {low[0]['product']} kam ho gaya hai, order karoon?" if low else ""
        low_note_ta = f" {low[0]['product']} stock kammiya irukku, order pannalama?" if low else ""
        if l == "ta":
            return (f"Sari, {res['customer']} kanakku-la {_fmt_num(res['total'])} rupees ezhudhiten. Mothama {_fmt_num(res['new_balance'])} rupees baaki.{low_note_ta}"
                    if latin else f"சரி, {res['customer']} கணக்குல {_fmt_num(res['total'])} ரூபாய் எழுதிட்டேன். மொத்தம் {_fmt_num(res['new_balance'])} ரூபாய் பாக்கி.{low_note_ta}")
        return (f"Theek hai, {res['customer']} ke khaate mein {_fmt_num(res['total'])} rupaye likh diye. Ab total {_fmt_num(res['new_balance'])} rupaye baaki hai.{low_note_hi}"
                if latin else f"ठीक है, {res['customer']} के खाते में {_fmt_num(res['total'])} रुपये लिख दिए। अब total {_fmt_num(res['new_balance'])} रुपये बाकी है।{low_note_hi}")

    if tool == "record_payment":
        if l == "ta":
            return (f"Sari, {res['customer']} {_fmt_num(res['paid'])} rupees kuduthaanga. Ippo {_fmt_num(res['new_balance'])} rupees baaki."
                    if latin else f"சரி, {res['customer']} {_fmt_num(res['paid'])} ரூபாய் கொடுத்தாங்க. இப்போ {_fmt_num(res['new_balance'])} ரூபாய் பாக்கி.")
        return (f"Theek hai, {res['customer']} ka {_fmt_num(res['paid'])} rupaye jama ho gaya. Ab {_fmt_num(res['new_balance'])} rupaye baaki hai."
                if latin else f"ठीक है, {res['customer']} का {_fmt_num(res['paid'])} रुपये जमा हो गया। अब {_fmt_num(res['new_balance'])} रुपये बाकी है।")

    if tool == "check_balance":
        if l == "ta":
            return (f"{res['customer']} kanakku-la {_fmt_num(res['balance_due'])} rupees baaki irukku."
                    if latin else f"{res['customer']} கணக்குல {_fmt_num(res['balance_due'])} ரூபாய் பாக்கி இருக்கு.")
        return (f"{res['customer']} ka {_fmt_num(res['balance_due'])} rupaye baaki hai."
                if latin else f"{res['customer']} का {_fmt_num(res['balance_due'])} रुपये बाकी है।")

    if tool == "send_payment_reminder":
        if l == "ta":
            return (f"{res['customer']}-ku Telegram-la reminder anuppitten, pay pannalainna naane follow-up panren."
                    if latin else f"{res['customer']}-க்கு Telegram-ல reminder அனுப்பிட்டேன், pay பண்ணலைன்னா நானே follow-up பண்றேன்.")
        return (f"{res['customer']} ko Telegram pe reminder bhej diya, payment nahi aaya to main khud yaad dila dunga."
                if latin else f"{res['customer']} को Telegram पे reminder भेज दिया, payment नहीं आया तो मैं खुद याद दिला दूँगा।")

    if tool == "daily_summary":
        if l == "ta":
            return (f"Innaiku {_fmt_num(res['credit_given'])} rupees kadan, {_fmt_num(res['recovered'])} rupees vasool, motham {_fmt_num(res['outstanding'])} rupees baaki."
                    if latin else f"இன்னைக்கு {_fmt_num(res['credit_given'])} ரூபாய் கடன், {_fmt_num(res['recovered'])} ரூபாய் வசூல், மொத்தம் {_fmt_num(res['outstanding'])} ரூபாய் பாக்கி.")
        return (f"Aaj {_fmt_num(res['credit_given'])} rupaye udhaar, {_fmt_num(res['recovered'])} rupaye vasooli aur total {_fmt_num(res['outstanding'])} rupaye baaki hai."
                if latin else f"आज {_fmt_num(res['credit_given'])} रुपये उधार, {_fmt_num(res['recovered'])} रुपये वसूली और total {_fmt_num(res['outstanding'])} रुपये बाकी है।")

    if tool == "update_stock":
        if l == "ta":
            return (f"{res['product']} stock update aayiduchu, ippo {_fmt_num(res['stock'])} {res['unit']} irukku."
                    if latin else f"{res['product']} ஸ்டாக் அப்டேட் ஆயிடுச்சு, இப்போ {_fmt_num(res['stock'])} {res['unit']} இருக்கு.")
        return (f"{res['product']} ka stock update ho gaya, ab {_fmt_num(res['stock'])} {res['unit']} bacha hai."
                if latin else f"{res['product']} का स्टॉक अपडेट हो गया, अब {_fmt_num(res['stock'])} {res['unit']} बचा है।")

    if tool == "check_stock":
        if l == "ta":
            return (f"{res['product']} ippo {_fmt_num(res['stock'])} {res['unit']} irukku, vilai {_fmt_num(res['price'])} rupees."
                    if latin else f"{res['product']} இப்போ {_fmt_num(res['stock'])} {res['unit']} இருக்கு, விலை {_fmt_num(res['price'])} ரூபாய்.")
        return (f"{res['product']} abhi {_fmt_num(res['stock'])} {res['unit']} hai, daam {_fmt_num(res['price'])} rupaye."
                if latin else f"{res['product']} अभी {_fmt_num(res['stock'])} {res['unit']} है, दाम {_fmt_num(res['price'])} रुपये।")

    if tool == "place_reorder":
        if l == "ta":
            return (f"{res['product']} {_fmt_num(res['qty'])} {res['unit']} supplier-ku order anuppitten."
                    if latin else f"{res['product']} {_fmt_num(res['qty'])} {res['unit']} supplier-க்கு order அனுப்பிட்டேன்.")
        return (f"{res['product']} ka {_fmt_num(res['qty'])} {res['unit']} supplier ko order bhej diya hai."
                if latin else f"{res['product']} का {_fmt_num(res['qty'])} {res['unit']} supplier को order भेज दिया है।")

    if tool == "add_customer":
        if l == "ta":
            return (f"Pudhu customer {res['customer']} khata-la add pannitten."
                    if latin else f"புது customer {res['customer']} கணக்குல சேர்த்துட்டேன்.")
        return (f"Naya customer {res['customer']} khaate mein jod diya hai."
                if latin else f"नया customer {res['customer']} खाते में जोड़ दिया है।")

    if tool == "set_product_price":
        if l == "ta":
            return (f"{res['product']} pudhu vilai {_fmt_num(res['new_price'])} rupees per {res['unit']} set pannitten."
                    if latin else f"{res['product']} புதிய விலை {_fmt_num(res['new_price'])} ரூபாய் set பண்ணிட்டேன்.")
        return (f"{res['product']} ka naya rate {_fmt_num(res['new_price'])} rupaye per {res['unit']} kar diya hai."
                if latin else f"{res['product']} का नया दाम {_fmt_num(res['new_price'])} रुपये प्रति {res['unit']} कर दिया है।")

    return "Ho gaya."


def _parse_new_customer(message: str, default_lang: str) -> tuple[str, str]:
    lower = message.lower()
    lang = "ta" if any(k in lower for k in ("tamil", "ta ", "தமிழ்")) else ("hi" if "hindi" in lower else default_lang)
    cleaned = re.sub(
        r"\b(naya|new|pudhu|add|customer|jod|jodo|add karo|pannu|karo|tamil|hindi|please|mein|khaate|khata)\b",
        " ",
        message,
        flags=re.IGNORECASE,
    )
    name = " ".join(cleaned.split()).strip(" ,.?!-")
    return name, lang


def _route_intent(session_id: str, message: str, lang: str) -> tuple[str, dict[str, Any]] | None:
    text = catalog.norm(message)
    words = set(text.split())

    # Pending multi-turn confirmation (oversell / extra order / advance)
    if session_id in _pending_confirm and words & {"haan", "han", "yes", "ok", "seri", "aam", "confirm", "full", "poora", "karo", "pannu"}:
        tool_name, args = _pending_confirm.pop(session_id)
        return tool_name, args

    if any(k in text for k in ("hisaab", "hisab", "summary", "kanakku sollu", "aaj ka", "innaiku")):
        return "daily_summary", {}

    if any(k in text for k in ("naya customer", "new customer", "pudhu customer", "add customer", "customer add")):
        name, cust_lang = _parse_new_customer(message, lang)
        return "add_customer", {"customer_name": name, "language": cust_lang}

    cust = _find_customer(message)
    items = _find_items(message)
    nums = _extract_numbers(message)

    if any(k in text for k in ("rate", "price", "daam", "vilai")) and items and nums:
        return "set_product_price", {"product_name": items[0]["name"], "new_price": nums[-1]}

    if any(k in text for k in ("reminder", "yaad dila", "anuppu", "bhejo", "bhej")):
        if cust:
            return "send_payment_reminder", {"customer_name": cust["name"]}

    if any(k in text for k in ("order", "reorder", "manga", "mangao")) and items:
        qty = nums[0] if nums else None
        return "place_reorder", {"product_name": items[0]["name"], **({"qty": qty} if qty else {})}

    if any(k in text for k in ("aaya", "vandhuchu", "restock", "stock")) and items and not cust:
        if "check" in text or "kitna" in text or "evvalavu" in text or not nums:
            return "check_stock", {"product_name": items[0]["name"]}
        return "update_stock", {"product_name": items[0]["name"], "qty_change": items[0]["qty"]}

    if any(k in text for k in ("de diya", "de diye", "diya", "paid", "pay pann", "kudutha", "vasool", "jama")) and cust and nums:
        method = "upi" if "upi" in text else "cash"
        return "record_payment", {"customer_name": cust["name"], "amount": nums[-1], "method": method}

    if any(k in text for k in ("baaki", "balance", "kitna", "evvalavu")) and cust and not items:
        return "check_balance", {"customer_name": cust["name"]}

    if cust and items:
        return "add_credit", {"customer_name": cust["name"], "items": items}

    if items and any(k in text for k in ("stock", "check", "price", "rate")):
        return "check_stock", {"product_name": items[0]["name"]}

    return None


async def chat_once(session_id: str, message: str, lang: str) -> dict:
    """Execute one voice/text turn locally without requiring an external LLM key."""
    l = _reply_lang(lang)
    db.log_turn("user", message, l, "offline-nlu")
    routed = _route_intent(session_id, message, l)
    if not routed:
        reply = ("Maaf kijiye, samajh nahi aaya. Jaise boliye: 'Ramesh ne do kilo chawal liya' ya 'Aaj ka hisaab batao'."
                 if l == "hi" else
                 "Puriyala. Udhaaranam: 'Murugan anna rendu kilo arisi vaanginaar' alladhu 'Innaiku kanakku sollu'.")
        db.log_turn("assistant", reply, l, "offline-nlu")
        return {"reply": reply, "actions": [], "offline_nlu": True}

    tool_name, args = routed
    result = await tools.execute(tool_name, args)
    if not result.get("ok"):
        if result.get("shortages"):
            _pending_confirm[session_id] = (tool_name, {**args, "confirm_oversell": True})
        elif result.get("already_on_order"):
            _pending_confirm[session_id] = (tool_name, {**args, "confirm_extra": True})
        elif "more than the balance due" in str(result.get("error", "")):
            _pending_confirm[session_id] = (tool_name, {**args, "confirm_advance": True})

    actions = [{"tool": tool_name, "args": args, "result": result}]
    reply = _speak_reply(tool_name, result, l)
    db.log_turn("assistant", reply, l, "offline-nlu", [{"tool": tool_name, "ok": result.get("ok")}])
    return {"reply": reply, "actions": actions, "offline_nlu": True}


def reset_sessions() -> None:
    _pending_confirm.clear()
