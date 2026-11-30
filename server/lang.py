"""Languages, voices and the short phrases the app speaks back.

Every customer language has:
  - wispr:  ISO 639-1 codes sent to the Wispr Flow API (None = let Wispr auto-detect)
  - stt:    BCP-47 code for the browser SpeechRecognition fallback
  - tts:    gTTS voice code (None = use the browser's own voice if it has one)
  - approx: True when the voice is a close neighbour, not the language itself
  - script: main writing system, used to sanity-check auto-detection
"""

LANGUAGES = {
    # code       English name   native name     wispr         stt      tts    approx script
    "auto":     ("Auto-detect", "Auto",          None,         "hi-IN", "hi",  False, None),
    "hinglish": ("Hinglish",    "Hinglish",      ["hi", "en"], "hi-IN", "hi",  False, "latin"),
    "en":       ("English",     "English",       ["en"],       "en-IN", "en",  False, "latin"),
    "hi":       ("Hindi",       "हिन्दी",          ["hi"],       "hi-IN", "hi",  False, "deva"),
    "mr":       ("Marathi",     "मराठी",          ["mr"],       "mr-IN", "mr",  False, "deva"),
    "ta":       ("Tamil",       "தமிழ்",          ["ta"],       "ta-IN", "ta",  False, "taml"),
    "te":       ("Telugu",      "తెలుగు",         ["te"],       "te-IN", "te",  False, "telu"),
    "bn":       ("Bengali",     "বাংলা",          ["bn"],       "bn-IN", "bn",  False, "beng"),
    "gu":       ("Gujarati",    "ગુજરાતી",        ["gu"],       "gu-IN", "gu",  False, "gujr"),
    "kn":       ("Kannada",     "ಕನ್ನಡ",          ["kn"],       "kn-IN", "kn",  False, "knda"),
    "ml":       ("Malayalam",   "മലയാളം",        ["ml"],       "ml-IN", "ml",  False, "mlym"),
    "pa":       ("Punjabi",     "ਪੰਜਾਬੀ",         ["pa"],       "pa-IN", "pa",  False, "guru"),
    "or":       ("Odia",        "ଓଡ଼ିଆ",          ["or"],       "or-IN", None,  False, "orya"),
    "as":       ("Assamese",    "অসমীয়া",        ["as"],       "as-IN", "bn",  True,  "beng"),
    "ur":       ("Urdu",        "اردو",          ["ur"],       "ur-IN", "ur",  False, "arab"),
    "ne":       ("Nepali",      "नेपाली",         ["ne"],       "ne-NP", "ne",  False, "deva"),
    "kok":      ("Konkani",     "कोंकणी",         None,         "hi-IN", "mr",  True,  "deva"),
    "mai":      ("Maithili",    "मैथिली",         None,         "hi-IN", "hi",  True,  "deva"),
    "sa":       ("Sanskrit",    "संस्कृतम्",       ["sa"],       "hi-IN", "hi",  True,  "deva"),
    "doi":      ("Dogri",       "डोगरी",          None,         "hi-IN", "hi",  True,  "deva"),
    "sd":       ("Sindhi",      "سنڌي",          ["sd"],       "ur-IN", "ur",  True,  "arab"),
    "ks":       ("Kashmiri",    "کٲشُر",          ["ks"],       "ur-IN", "ur",  True,  "arab"),
    "mni":      ("Manipuri",    "মৈতৈলোন্",       None,         "bn-IN", "bn",  True,  "beng"),
    "brx":      ("Bodo",        "बड़ो",           None,         "hi-IN", "hi",  True,  "deva"),
    "sat":      ("Santali",     "ᱥᱟᱱᱛᱟᱲᱤ",        None,         "hi-IN", None,  False, "olck"),
}


def lang_info(code):
    return LANGUAGES.get(code) or LANGUAGES["hi"]


def languages_for_client():
    out = []
    for code, (name, native, wispr, stt, tts, approx, script) in LANGUAGES.items():
        out.append({"code": code, "name": name, "native": native, "stt": stt,
                    "tts": tts, "approx": approx, "script": script})
    return out


# --- Script detection -------------------------------------------------------

SCRIPT_RANGES = [
    (0x0900, 0x097F, "deva"), (0x0980, 0x09FF, "beng"), (0x0A00, 0x0A7F, "guru"),
    (0x0A80, 0x0AFF, "gujr"), (0x0B00, 0x0B7F, "orya"), (0x0B80, 0x0BFF, "taml"),
    (0x0C00, 0x0C7F, "telu"), (0x0C80, 0x0CFF, "knda"), (0x0D00, 0x0D7F, "mlym"),
    (0x0600, 0x06FF, "arab"), (0x1C50, 0x1C7F, "olck"), (0xABC0, 0xABFF, "mtei"),
]
SCRIPT_DEFAULT_LANG = {"deva": "hi", "beng": "bn", "guru": "pa", "gujr": "gu", "orya": "or",
                       "taml": "ta", "telu": "te", "knda": "kn", "mlym": "ml", "arab": "ur",
                       "olck": "sat", "mtei": "mni"}

MARATHI_MARKERS = {"आणि", "उद्या", "सकाळी", "पाठवा", "द्या", "हवे", "हवं", "नको", "आहे", "किती",
                   "दादा", "तांदूळ", "डाळ", "तूरडाळ", "पाकीट", "अर्धा", "दीड", "साखर", "संध्याकाळी",
                   "लगेच", "पीठ", "दोन", "पाच", "अडीच", "वाजता", "बरोबर", "हो"}
NEPALI_MARKERS = {"छ", "चाहियो", "पठाउनुहोस्", "भोलि", "बिहान", "दिनुहोस्", "तपाईं"}
HINGLISH_MARKERS = {"kilo", "bhaiya", "bhaiyya", "aur", "kal", "subah", "dena", "chahiye", "ek",
                    "atta", "aata", "chawal", "tel", "doodh", "dudh", "bhej", "kitna", "haan", "nahi",
                    "aadha", "dedh", "paav", "shaam", "aaj", "abhi", "patti", "chai", "cheeni", "dal",
                    "daal", "anda", "ande", "sabun", "do", "teen", "char", "bhi", "wala", "thoda",
                    "kisne", "manga", "mangaya", "kitne", "aaye", "hain", "hai", "kya", "baaki", "nahin"}


def script_of(text):
    counts = {}
    for ch in text:
        cp = ord(ch)
        if ("a" <= ch.lower() <= "z"):
            counts["latin"] = counts.get("latin", 0) + 1
            continue
        for lo, hi, name in SCRIPT_RANGES:
            if lo <= cp <= hi:
                counts[name] = counts.get(name, 0) + 1
                break
    if not counts:
        return None
    return max(counts, key=counts.get)


def detect_language(text, selected="auto"):
    """Best guess at the language the customer actually used."""
    words = set(text.lower().replace(",", " ").replace("।", " ").split())
    script = script_of(text)
    if script is None:
        return selected if selected != "auto" else "hi"
    # Respect the customer's manual choice when the script agrees with it.
    if selected != "auto" and lang_info(selected)[6] == script:
        if selected == "en" and words & HINGLISH_MARKERS:
            return "hinglish"
        return selected
    if script == "latin":
        return "hinglish" if len(words & HINGLISH_MARKERS) >= 2 else "en"
    if script == "deva":
        if words & MARATHI_MARKERS:
            return "mr"
        if words & NEPALI_MARKERS:
            return "ne"
        return "hi"
    if script == "beng" and any(c in text for c in "ৰৱ"):
        return "as"
    return SCRIPT_DEFAULT_LANG.get(script, "hi")


# --- Phrases spoken back (used when no LLM is configured) -------------------
# With an LLM key, replies are written by the model in any language. These are
# the offline fallback, and the guaranteed-correct greeting/thank-you lines.

PHRASES = {
    "en": dict(greet="Hello! Tell me what you need.", correct="Is that correct?",
               not_found="{item} is not available in our shop.", out_of_stock="{item} is out of stock right now.",
               how_much="How much {item} do you need?", which="Which {item} do you mean: {opts}?",
               didnt_hear="Sorry, I could not hear clearly. Please say it again or type it.",
               confirmed="Thank you! Your order has been sent to the shop.",
               what_change="Okay, tell me what to change.", rest_ok="Shall I send the rest of the order?",
               or_word="or", units=dict(kg="kilo", g="gram", litre="litre", ml="ml", packet="packet", piece=""),
               frac={0.25: "quarter", 0.5: "half", 0.75: "three quarter", 1.5: "one and a half", 2.5: "two and a half"}),
    "hinglish": dict(greet="Namaste! Boliye, aapko kya chahiye?", correct="Sahi hai?",
               not_found="{item} hamari dukaan mein nahi hai.", out_of_stock="{item} abhi stock mein nahi hai.",
               how_much="{item} kitna chahiye?", which="Kaun sa {item}: {opts}?",
               didnt_hear="Maaf kijiye, saaf sunai nahi diya. Phir se boliye ya likh dijiye.",
               confirmed="Dhanyavaad! Aapka order dukaan ko bhej diya gaya hai.",
               what_change="Theek hai, batayiye kya badalna hai?", rest_ok="Baaki order bhej doon?",
               or_word="ya", units=dict(kg="kilo", g="gram", litre="litre", ml="ml", packet="packet", piece=""),
               frac={0.25: "paav", 0.5: "aadha", 0.75: "paune", 1.5: "dedh", 2.5: "dhai"}),
    "hi": dict(greet="नमस्ते! बोलिए, आपको क्या चाहिए?", correct="क्या यह सही है?",
               not_found="{item} हमारी दुकान में नहीं है।", out_of_stock="{item} अभी स्टॉक में नहीं है।",
               how_much="{item} कितना चाहिए?", which="कौन सा {item}: {opts}?",
               didnt_hear="माफ़ कीजिए, साफ़ सुनाई नहीं दिया। फिर से बोलिए या लिख दीजिए।",
               confirmed="धन्यवाद! आपका ऑर्डर दुकान को भेज दिया गया है।",
               what_change="ठीक है, बताइए क्या बदलना है?", rest_ok="बाकी ऑर्डर भेज दूँ?",
               or_word="या", units=dict(kg="किलो", g="ग्राम", litre="लीटर", ml="एमएल", packet="पैकेट", piece=""),
               frac={0.25: "पाव", 0.5: "आधा", 0.75: "पौना", 1.5: "डेढ़", 2.5: "ढाई"}),
    "mr": dict(greet="नमस्कार! सांगा, तुम्हाला काय हवं आहे?", correct="हे बरोबर आहे का?",
               not_found="{item} आमच्या दुकानात नाही.", out_of_stock="{item} सध्या स्टॉकमध्ये नाही.",
               how_much="{item} किती हवं?", which="कोणतं {item}: {opts}?",
               didnt_hear="माफ करा, नीट ऐकू आलं नाही. पुन्हा सांगा किंवा लिहा.",
               confirmed="धन्यवाद! तुमची ऑर्डर दुकानात पाठवली आहे.",
               what_change="ठीक आहे, काय बदलायचं ते सांगा.", rest_ok="बाकी ऑर्डर पाठवू का?",
               or_word="की", units=dict(kg="किलो", g="ग्रॅम", litre="लिटर", ml="एमएल", packet="पाकीट", piece=""),
               frac={0.25: "पाव", 0.5: "अर्धा", 0.75: "पाऊण", 1.5: "दीड", 2.5: "अडीच"}),
    "ta": dict(greet="வணக்கம்! உங்களுக்கு என்ன வேண்டும் சொல்லுங்கள்.", correct="இது சரியா?",
               not_found="{item} எங்கள் கடையில் இல்லை.", out_of_stock="{item} இப்போது ஸ்டாக்கில் இல்லை.",
               how_much="{item} எவ்வளவு வேண்டும்?", which="எந்த {item}: {opts}?",
               didnt_hear="மன்னிக்கவும், சரியாகக் கேட்கவில்லை. மீண்டும் சொல்லுங்கள் அல்லது டைப் செய்யுங்கள்.",
               confirmed="நன்றி! உங்கள் ஆர்டர் கடைக்கு அனுப்பப்பட்டது.",
               what_change="சரி, என்ன மாற்ற வேண்டும் என்று சொல்லுங்கள்.", rest_ok="மீதி ஆர்டரை அனுப்பட்டுமா?",
               or_word="அல்லது", units=dict(kg="கிலோ", g="கிராம்", litre="லிட்டர்", ml="மி.லி", packet="பாக்கெட்", piece=""),
               frac={0.25: "கால்", 0.5: "அரை", 1.5: "ஒன்றரை", 2.5: "இரண்டரை"}),
    "te": dict(greet="నమస్కారం! మీకు ఏమి కావాలో చెప్పండి.", correct="ఇది సరైనదేనా?",
               not_found="{item} మా షాపులో లేదు.", out_of_stock="{item} ఇప్పుడు స్టాక్‌లో లేదు.",
               how_much="{item} ఎంత కావాలి?", which="ఏ {item}: {opts}?",
               didnt_hear="క్షమించండి, సరిగా వినబడలేదు. మళ్ళీ చెప్పండి లేదా టైప్ చేయండి.",
               confirmed="ధన్యవాదాలు! మీ ఆర్డర్ షాపుకు పంపబడింది.",
               what_change="సరే, ఏమి మార్చాలో చెప్పండి.", rest_ok="మిగతా ఆర్డర్ పంపించనా?",
               or_word="లేదా", units=dict(kg="కిలో", g="గ్రాము", litre="లీటర్", ml="ఎం.ఎల్", packet="ప్యాకెట్", piece=""),
               frac={0.25: "పావు", 0.5: "అర", 1.5: "ఒకటిన్నర", 2.5: "రెండున్నర"}),
    "bn": dict(greet="নমস্কার! বলুন, আপনার কী লাগবে?", correct="এটা কি ঠিক আছে?",
               not_found="{item} আমাদের দোকানে নেই।", out_of_stock="{item} এখন স্টকে নেই।",
               how_much="{item} কতটা লাগবে?", which="কোন {item}: {opts}?",
               didnt_hear="দুঃখিত, পরিষ্কার শুনতে পেলাম না। আবার বলুন বা লিখে দিন।",
               confirmed="ধন্যবাদ! আপনার অর্ডার দোকানে পাঠানো হয়েছে।",
               what_change="ঠিক আছে, কী বদলাতে হবে বলুন।", rest_ok="বাকি অর্ডারটা পাঠিয়ে দেব?",
               or_word="নাকি", units=dict(kg="কেজি", g="গ্রাম", litre="লিটার", ml="এমএল", packet="প্যাকেট", piece=""),
               frac={0.25: "এক পোয়া", 0.5: "আধা", 1.5: "দেড়", 2.5: "আড়াই"}),
    "gu": dict(greet="નમસ્તે! બોલો, તમારે શું જોઈએ છે?", correct="શું આ બરાબર છે?",
               not_found="{item} અમારી દુકાનમાં નથી.", out_of_stock="{item} હમણાં સ્ટોકમાં નથી.",
               how_much="{item} કેટલું જોઈએ?", which="કયું {item}: {opts}?",
               didnt_hear="માફ કરશો, બરાબર સંભળાયું નહીં. ફરીથી બોલો અથવા લખો.",
               confirmed="આભાર! તમારો ઓર્ડર દુકાને મોકલી દીધો છે.",
               what_change="ઠીક છે, શું બદલવું છે તે કહો.", rest_ok="બાકીનો ઓર્ડર મોકલી દઉં?",
               or_word="કે", units=dict(kg="કિલો", g="ગ્રામ", litre="લિટર", ml="એમએલ", packet="પેકેટ", piece=""),
               frac={0.25: "પા", 0.5: "અડધો", 1.5: "દોઢ", 2.5: "અઢી"}),
    "kn": dict(greet="ನಮಸ್ಕಾರ! ನಿಮಗೆ ಏನು ಬೇಕು ಹೇಳಿ.", correct="ಇದು ಸರಿಯೇ?",
               not_found="{item} ನಮ್ಮ ಅಂಗಡಿಯಲ್ಲಿ ಇಲ್ಲ.", out_of_stock="{item} ಈಗ ಸ್ಟಾಕ್‌ನಲ್ಲಿ ಇಲ್ಲ.",
               how_much="{item} ಎಷ್ಟು ಬೇಕು?", which="ಯಾವ {item}: {opts}?",
               didnt_hear="ಕ್ಷಮಿಸಿ, ಸರಿಯಾಗಿ ಕೇಳಿಸಲಿಲ್ಲ. ಮತ್ತೆ ಹೇಳಿ ಅಥವಾ ಟೈಪ್ ಮಾಡಿ.",
               confirmed="ಧನ್ಯವಾದಗಳು! ನಿಮ್ಮ ಆರ್ಡರ್ ಅಂಗಡಿಗೆ ಕಳುಹಿಸಲಾಗಿದೆ.",
               what_change="ಸರಿ, ಏನು ಬದಲಾಯಿಸಬೇಕು ಹೇಳಿ.", rest_ok="ಉಳಿದ ಆರ್ಡರ್ ಕಳುಹಿಸಲೇ?",
               or_word="ಅಥವಾ", units=dict(kg="ಕೆಜಿ", g="ಗ್ರಾಂ", litre="ಲೀಟರ್", ml="ಎಂಎಲ್", packet="ಪ್ಯಾಕೆಟ್", piece=""),
               frac={0.25: "ಕಾಲು", 0.5: "ಅರ್ಧ", 1.5: "ಒಂದೂವರೆ", 2.5: "ಎರಡೂವರೆ"}),
}

# Greetings for languages without a full offline phrase set.
EXTRA_GREETINGS = {
    "ml": "നമസ്കാരം! നിങ്ങൾക്ക് എന്താണ് വേണ്ടതെന്ന് പറയൂ.",
    "pa": "ਸਤ ਸ੍ਰੀ ਅਕਾਲ! ਦੱਸੋ, ਤੁਹਾਨੂੰ ਕੀ ਚਾਹੀਦਾ ਹੈ?",
    "ur": "السلام علیکم! بتائیے، آپ کو کیا چاہیے؟",
    "ne": "नमस्ते! भन्नुहोस्, तपाईंलाई के चाहियो?",
    "or": "ନମସ୍କାର! କୁହନ୍ତୁ, ଆପଣଙ୍କୁ କଣ ଦରକାର?",
    "as": "নমস্কাৰ! কওক, আপোনাক কি লাগে?",
}


def phrases(code):
    """Offline phrase set; languages without one fall back to Hindi."""
    return PHRASES.get(code) or PHRASES["hi"]


def greeting(code):
    if code in PHRASES:
        return PHRASES[code]["greet"]
    return EXTRA_GREETINGS.get(code, PHRASES["hi"]["greet"])


def has_offline_phrases(code):
    return code in PHRASES
