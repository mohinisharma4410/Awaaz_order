"""Offline order understanding: no API key needed.

Turns a transcript such as "bhaiya do kilo atta, ek litre tel, kal subah bhej dena"
into raw items using the catalog aliases plus number, unit and time words in
many Indian languages. It is deliberately cautious: anything unclear is left
for the customer to clarify instead of being guessed.

When an LLM key is configured, llm.py is used first and this is the fallback.
"""
import re
import unicodedata

# --- word lists --------------------------------------------------------------

NUMBERS = {
    # Latin / Hinglish / English
    "ek": 1, "one": 1, "do": 2, "two": 2, "teen": 3, "three": 3, "char": 4, "chaar": 4, "four": 4,
    "paanch": 5, "panch": 5, "five": 5, "chhe": 6, "chhah": 6, "six": 6, "saat": 7, "seven": 7,
    "aath": 8, "eight": 8, "nau": 9, "nine": 9, "das": 10, "ten": 10, "barah": 12, "baarah": 12,
    "twelve": 12, "dedh": 1.5, "derh": 1.5, "dhai": 2.5, "dhaai": 2.5, "sawa": 1.25, "aadha": 0.5,
    "adha": 0.5, "aadhi": 0.5, "adhi": 0.5, "half": 0.5, "paune": 0.75, "a": 1, "an": 1,
    # Devanagari: Hindi, Marathi, Nepali
    "एक": 1, "दो": 2, "दोन": 2, "दुई": 2, "तीन": 3, "चार": 4, "पांच": 5, "पाँच": 5, "पाच": 5,
    "छह": 6, "छः": 6, "सहा": 6, "सात": 7, "आठ": 8, "नौ": 9, "नऊ": 9, "दस": 10, "दहा": 10,
    "बारह": 12, "बारा": 12, "डेढ़": 1.5, "डेढ": 1.5, "दीड": 1.5, "ढाई": 2.5, "अडीच": 2.5,
    "सवा": 1.25, "आधा": 0.5, "आधी": 0.5, "अर्धा": 0.5, "अर्धी": 0.5, "अर्ध": 0.5, "पौना": 0.75,
    "पाऊण": 0.75,
    # Tamil
    "ஒரு": 1, "ஒன்று": 1, "இரண்டு": 2, "ரெண்டு": 2, "மூன்று": 3, "நான்கு": 4, "நாலு": 4,
    "ஐந்து": 5, "அஞ்சு": 5, "பத்து": 10, "அரை": 0.5, "ஒன்றரை": 1.5, "இரண்டரை": 2.5,
    # Telugu
    "ఒక": 1, "ఒకటి": 1, "రెండు": 2, "మూడు": 3, "నాలుగు": 4, "ఐదు": 5, "పది": 10, "అర": 0.5,
    "ఒకటిన్నర": 1.5, "రెండున్నర": 2.5,
    # Bengali / Assamese
    "এক": 1, "একটা": 1, "দুই": 2, "দু": 2, "দুটো": 2, "তিন": 3, "চার": 4, "পাঁচ": 5, "দশ": 10,
    "আধা": 0.5, "আধ": 0.5, "দেড়": 1.5, "আড়াই": 2.5,
    # Gujarati
    "એક": 1, "બે": 2, "ત્રણ": 3, "ચાર": 4, "પાંચ": 5, "દસ": 10, "અડધો": 0.5, "અડધું": 0.5,
    "અડધી": 0.5, "દોઢ": 1.5, "અઢી": 2.5,
    # Kannada
    "ಒಂದು": 1, "ಎರಡು": 2, "ಮೂರು": 3, "ನಾಲ್ಕು": 4, "ಐದು": 5, "ಹತ್ತು": 10, "ಅರ್ಧ": 0.5, "ಒಂದೂವರೆ": 1.5,
    # Malayalam
    "ഒരു": 1, "ഒന്ന്": 1, "രണ്ട്": 2, "മൂന്ന്": 3, "നാല്": 4, "അഞ്ച്": 5, "അര": 0.5,
    # Punjabi, Urdu, Odia
    "ਇੱਕ": 1, "ਦੋ": 2, "ਤਿੰਨ": 3, "ਚਾਰ": 4, "ਪੰਜ": 5, "ਅੱਧਾ": 0.5, "ਡੇਢ": 1.5,
    "ایک": 1, "دو": 2, "تین": 3, "آدھا": 0.5,
    "ଗୋଟିଏ": 1, "ଏକ": 1, "ଦୁଇ": 2, "ତିନି": 3, "ଅଧା": 0.5,
}
# Words that are also common verbs/articles ("bhej do" = send it). They only
# count as numbers right before a unit or an item.
GUARDED_NUMBERS = {"do", "a", "an", "दो", "دو"}

QUARTER_WORDS = {"paav", "pav", "pao", "pau", "quarter", "पाव", "पावभर", "கால்", "పావు", "পোয়া", "પા", "ಕಾಲು"}
MULTIPLIERS = {"sau": 100, "hundred": 100, "सौ": 100, "शंभर": 100, "நூறு": 100, "వంద": 100, "শো": 100,
               "સો": 100, "ನೂರು": 100}

UNITS = {}
for unit, words in {
    "kg": "kg kgs kilo kilos kilogram kilograms किलो किग्रा किलोग्राम கிலோ కిలో కిలోలు কেজি কিলো કિલો ಕಿಲೋ ಕೆಜಿ കിലോ ਕਿਲੋ کلو କିଲୋ",
    "g": "g gm gms gram grams ग्राम ग्रॅम கிராம் గ్రాము గ్రాములు গ্রাম ગ્રામ ಗ್ರಾಂ ഗ്രാം ਗ੍ਰਾਮ گرام",
    "litre": "l ltr litre liter litres liters लीटर लिटर லிட்டர் లీటర్ లీటరు লিটার લિટર ಲೀಟರ್ ലിറ്റർ ਲੀਟਰ لیٹر ଲିଟର",
    "ml": "ml मिली एमएल",
    "packet": "packet packets pack pkt पैकेट पाकीट पॅकेट पाकिट பாக்கெட் ప్యాకెట్ ప్యాకెట్లు প্যাকেট પેકેટ ಪ್ಯಾಕೆಟ್ പാക്കറ്റ് ਪੈਕਟ پیکٹ",
    "piece": "piece pieces pc pcs nag पीस नग பீஸ்",
    "dozen": "dozen darjan दर्जन डझन டஜன் డజను ডজন ડઝન ಡಜನ್",
}.items():
    for w in words.split():
        UNITS[w] = unit

VAGUE = set("thoda thodi thora kuch some little थोड़ा थोडा थोड़ी थोडी थोडं थोडे கொஞ்சம் కొంచెం একটু થોડું ಸ್ವಲ್ಪ കുറച്ച് ਥੋੜ੍ਹਾ".split())

SEPARATORS = set(", aur and plus और एवं तथा आणि व अनि மற்றும் மேலும் మరియు ও আর এবং અને ಮತ್ತು ഒപ്പം ਅਤੇ اور ଏବଂ ଆଉ".split())

REMOVE_WORDS = set("nahi nahin nhi mat hatao hata remove cancel delete नहीं नही मत हटाओ हटा नको काढा काढून "
                   "வேண்டாம் వద్దు লাগবে না નથી ના ಬೇಡ വേണ്ട ਨਹੀਂ نہیں".split())
YES_WORDS = set("haan haa ha han hanji haanji yes yeah yep ok okay theek thik sahi done bilkul confirm bhej "
                "हाँ हां हा जी ठीक सही बिल्कुल हो बरोबर चालेल ஆம் ஆமா சரி అవును సరే হ্যাঁ হ্যা ঠিক হুম "
                "હા બરાબર ಹೌದು ಸರಿ അതെ ശരി ਹਾਂ ਠੀਕ جی ہاں ହଁ".split())
NO_WORDS = set("nahi nahin no nope galat नहीं नही गलत नाही चूक இல்லை தப்பு కాదు లేదు না ভুল ના ખોટું "
               "ಇಲ್ಲ ತಪ್ಪು ഇല്ല ਨਹੀਂ نہیں ନା".split())

FILLER = set("""bhaiya bhaiyya bhai didi dada anna akka please plz pls ji bhej bhejo bhejna bhejdo dena dedo de
dijiye dijie chahiye chaiye hai hain ka ki ke wala wali bhi mujhe hume humko mere liye ghar order karna kar lana
lao send need want i me my the of bring give tak ko se hi wo yeh sir madam uncle aunty also please
भैया भाई दीदी दादा जी भेज देना दीजिए दीजिये चाहिए है हैं का की के वाला वाली भी मुझे हमें लिए भेजो भेजना
लाना तक को से पाठवा पाठव द्या हवे हवं हवी पाहिजे आहे मला आम्हाला अण्णा ताई पर्यंत ला
அண்ணா அக்கா வேண்டும் வேணும் அனுப்புங்க அனுப்புங்கள் கொடுங்க தாங்க కావాలి పంపండి అన్నా ఇవ్వండి
দাদা দিন চাই পাঠিয়ে দেবেন দিবেন দেজો દેજો જોઈએ મોકલો મોકલજો ભાઈ ಬೇಕು ಕಳುಹಿಸಿ ಅಣ್ಣಾ ಕೊಡಿ
വേണം അയക്കൂ ചേട്ടാ ਚਾਹੀਦਾ ਭੇਜੋ ਵੀਰ""".split())

DAY_WORDS = {
    "Today": "aaj today आज இன்று ఈరోజు আজ આજે ಇಂದು ഇന്ന് ਅੱਜ آج ଆଜି",
    "Tomorrow": "kal tomorrow कल उद्या भोलि நாளை రేపు কাল আগামীকাল કાલે આવતીકાલે ನಾಳೆ നാളെ ਕੱਲ੍ਹ کل କାଲି",
    "As soon as possible": "abhi turant jaldi now asap अभी तुरंत जल्दी लगेच ताबडतोब இப்போது உடனே ఇప్పుడే వెంటనే "
                           "এখনই তাড়াতাড়ি હમણાં તરત ಈಗಲೇ ತಕ್ಷಣ ഇപ്പോൾ ਹੁਣੇ ابھی",
}
PART_WORDS = {
    "morning": "subah subeh morning सुबह सकाळी बिहान காலை ఉదయం সকালে সকাল સવારે ಬೆಳಿಗ್ಗೆ രാവിലെ ਸਵੇਰੇ صبح ସକାଳ",
    "afternoon": "dopahar dupahar afternoon दोपहर दुपारी மதியம் మధ్యాహ్నం দুপুরে બપોરે ಮಧ್ಯಾಹ್ನ ഉച്ചയ്ക്ക് ਦੁਪਹਿਰ",
    "evening": "shaam sham evening शाम संध्याकाळी सायंकाळी साँझ மாலை సాయంత్రం সন্ধ্যায় বিকেলে સાંજે ಸಂಜೆ വൈകുന്നേരം ਸ਼ਾਮ شام ସନ୍ଧ୍ୟା",
    "night": "raat night रात रात्री இரவு రాత్రి রাতে રાત્રે ರಾತ್ರಿ രാത്രി ਰਾਤ رات ରାତି",
}
CLOCK_WORDS = set("baje bje oclock pm am बजे वाजता மணிக்கு గంటలకు টায় વાગ્યે ಗಂಟೆಗೆ മണിക്ക് ਵਜੇ بجے".split())
DAY_LOOKUP = {w: k for k, v in DAY_WORDS.items() for w in v.split()}
PART_LOOKUP = {w: k for k, v in PART_WORDS.items() for w in v.split()}

DRAVIDIAN = ("taml", "telu", "knda", "mlym")


# --- normalisation -----------------------------------------------------------

def _ascii_digits(text):
    return "".join(str(unicodedata.digit(c)) if unicodedata.category(c) == "Nd" else c for c in text)


def norm_token(t):
    """Make spelling variants meet: 'chaawal'->'chaval', 'doodh'->'dudh', nukta removed."""
    if t.isascii():
        t = t.lower().replace("aa", "a").replace("ee", "i").replace("oo", "u").replace("w", "v")
        t = re.sub(r"(.)\1+", r"\1", t)
        return t
    return t.replace("़", "").replace("ँ", "ं")  # nukta, chandrabindu -> anusvara


def tokenize(text):
    text = _ascii_digits(text).lower()
    text = re.sub(r"(\d)([^\d\s.,])", r"\1 \2", text)
    text = re.sub(r"([^\d\s.,])(\d)", r"\1 \2", text)
    text = re.sub(r"(?<!\d)\.|\.(?!\d)", " , ", text)
    text = re.sub(r"[,;।॥!?\n]", " , ", text)
    text = re.sub(r"[()\"'“”‘’\-:]", " ", text)
    return text.split()


def _is_dravidian(tok):
    return any(0x0B80 <= ord(c) <= 0x0D7F for c in tok)


# --- catalog alias index -----------------------------------------------------

def build_alias_index(catalog):
    """[(normalised alias tokens, alias text, item_id)], longest first."""
    index = []
    for item in catalog:
        for alias in item["aliases"] + [item["name"]]:
            toks = tuple(norm_token(t) for t in tokenize(alias))
            if toks:
                index.append((toks, alias, item["id"]))
    index.sort(key=lambda x: -len(x[0]))
    return index


def match_at(tokens, i, index):
    """Longest alias starting at tokens[i] -> (length, alias, [item_ids], confidence) or None."""
    best = None
    for toks, alias, item_id in index:
        n = len(toks)
        if best and n < best[0]:
            break
        window = tokens[i:i + n]
        if len(window) < n:
            continue
        normed = [norm_token(t) for t in window]
        if normed == list(toks):
            conf = 0.95
        elif (normed[:-1] == list(toks[:-1]) and _is_dravidian(window[-1]) and len(toks[-1]) >= 3
              and normed[-1].startswith(toks[-1])):
            conf = 0.75  # e.g. Tamil "அரிசியும்" (and rice) -> "அரிசி"
        else:
            continue
        if best and best[0] == n:
            if item_id not in best[2]:
                best[2].append(item_id)
        else:
            best = [n, " ".join(window), [item_id], conf]
    return best


# --- quantity ----------------------------------------------------------------

def _number(tok):
    if re.fullmatch(r"\d+(\.\d+)?", tok):
        return float(tok)
    return NUMBERS.get(tok, NUMBERS.get(norm_token(tok)))


def extract_qty(tokens, item_follows=False):
    """Read quantity and unit from a few tokens. Returns (qty or None, unit or None, vague, used_idx)."""
    value, unit, vague, used = None, None, False, set()
    for i, tok in enumerate(tokens):
        nxt = tokens[i + 1] if i + 1 < len(tokens) else None
        if tok in VAGUE:
            vague = True
            used.add(i)
            continue
        if tok in UNITS:
            u = UNITS[tok]
            used.add(i)
            if u == "dozen":
                value = (value or 1) * 12
                unit = "piece"
            else:
                unit = u
            continue
        if tok in QUARTER_WORDS:
            value = (value or 1) * 0.25
            unit = unit or "kg"
            used.add(i)
            continue
        if tok in MULTIPLIERS and value is not None:
            value *= MULTIPLIERS[tok]
            used.add(i)
            continue
        n = _number(tok)
        if n is None:
            continue
        if tok in GUARDED_NUMBERS:
            ok = (nxt is not None and (nxt in UNITS or nxt in QUARTER_WORDS or nxt in MULTIPLIERS)) or \
                 (nxt is None and item_follows)
            if not ok:
                continue
        used.add(i)
        value = n if value is None else value  # first number wins ("ek ek" etc.)
    return value, unit, vague, used


# --- delivery time -----------------------------------------------------------

def extract_delivery(tokens):
    """Find words like 'kal subah' / 'उद्या सकाळी' / '5 baje'. Returns (english, phrase, used_idx)."""
    day = part = clock = None
    used = []
    for i, tok in enumerate(tokens):
        if tok in DAY_LOOKUP and day is None:
            day = DAY_LOOKUP[tok]
            used.append(i)
        elif tok in PART_LOOKUP and part is None:
            part = PART_LOOKUP[tok]
            used.append(i)
        elif tok in CLOCK_WORDS and i > 0 and _number(tokens[i - 1]) is not None:
            clock = f"{tokens[i - 1]} {'pm' if tok == 'pm' else 'am' if tok == 'am' else 'o’clock'}"
            used.extend([i - 1, i])
    if not used:
        return None, None, set()
    english = " ".join(x for x in [day or ("Today" if part or clock else None), part,
                                   f"at {clock}" if clock else None] if x)
    phrase = " ".join(tokens[i] for i in sorted(used))
    return english.strip().capitalize(), phrase, set(used)


# --- main parse --------------------------------------------------------------

def _segments(tokens, skip):
    seg = []
    for i, tok in enumerate(tokens):
        if i in skip:
            continue
        if tok in SEPARATORS:
            if seg:
                yield seg
            seg = []
        else:
            seg.append(tok)
    if seg:
        yield seg


def parse(text, catalog):
    """Return {'items': [raw items], 'delivery_time', 'delivery_phrase'}."""
    index = build_alias_index(catalog)
    tokens = tokenize(text)
    delivery_en, delivery_phrase, delivery_idx = extract_delivery(tokens)
    items = []
    for seg in _segments(tokens, delivery_idx):
        # find item mentions in this segment
        mentions, i = [], 0
        while i < len(seg):
            m = match_at(seg, i, index)
            if m:
                mentions.append((i, i + m[0], m))
                i += m[0]
            else:
                i += 1
        removal = any(t in REMOVE_WORDS for t in seg)
        if not mentions:
            qty, unit, vague, used = extract_qty(seg)
            rest = [t for j, t in enumerate(seg) if j not in used and t not in FILLER
                    and t not in YES_WORDS and t not in NO_WORDS and _number(t) is None]
            if (qty is not None or vague) and rest:
                items.append(dict(spoken=" ".join(rest), matched_catalog_item=None, options=[],
                                  quantity=qty, unit=unit, confidence=0.9, vague=vague, unknown=True,
                                  remove=removal))
            elif qty is not None or vague:
                items.append(dict(qty_only=True, quantity=qty, unit=unit, vague=vague))
            continue
        # quantity words sit before the item ("do kilo atta") or after it ("maggi do packet")
        first_start = mentions[0][0]
        post_mode = first_start == 0 and extract_qty(seg[mentions[0][1]:(mentions[1][0] if len(mentions) > 1 else len(seg))])[0] is not None
        for k, (start, end, m) in enumerate(mentions):
            if post_mode:
                stop = mentions[k + 1][0] if k + 1 < len(mentions) else len(seg)
                qty, unit, vague, _ = extract_qty(seg[end:stop])
            else:
                begin = mentions[k - 1][1] if k > 0 else 0
                qty, unit, vague, _ = extract_qty(seg[begin:start], item_follows=True)
                if qty is None and not vague and k == len(mentions) - 1:
                    qty, unit, vague, _ = extract_qty(seg[end:])
            _, alias, ids, conf = m
            items.append(dict(spoken=alias, matched_catalog_item=ids[0] if len(ids) == 1 else None,
                              options=ids if len(ids) > 1 else [], quantity=qty, unit=unit,
                              confidence=conf, vague=vague, remove=removal))
    return {"items": items, "delivery_time": delivery_en, "delivery_phrase": delivery_phrase}


def is_yes(text):
    toks = [t for t in tokenize(text) if t != ","]
    return bool(toks) and len(toks) <= 5 and any(t in YES_WORDS for t in toks) and not any(t in NO_WORDS for t in toks)


def is_no(text):
    toks = [t for t in tokenize(text) if t != ","]
    return bool(toks) and len(toks) <= 3 and all(t in NO_WORDS or t in FILLER for t in toks)
