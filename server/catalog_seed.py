"""20 common kirana items with sample prices and aliases in many languages/scripts.

An alias that appears on two items (like "dal") is ambiguous on purpose: the
app will ask the customer which one they mean instead of guessing.
Prices are per unit: per kg, per litre, per packet or per piece.
"""

SEED_CATALOG = [
    dict(name="Atta (Wheat Flour)", unit="kg", price=45, in_stock=True, aliases=[
        "atta", "aata", "wheat flour", "gehu ka atta", "आटा", "गेहूं का आटा", "पीठ", "कणीक", "गव्हाचे पीठ",
        "கோதுமை மாவு", "ஆட்டா", "గోధుమ పిండి", "ఆటా", "আটা", "લોટ", "ಗೋಧಿ ಹಿಟ್ಟು", "ಆಟಾ",
        "ആട്ട", "ਆਟਾ", "آٹا"]),
    dict(name="Rice", unit="kg", price=60, in_stock=True, aliases=[
        "rice", "chawal", "chaawal", "chaval", "चावल", "तांदूळ", "तांदुळ", "அரிசி", "బియ్యం", "চাল",
        "ચોખા", "ಅಕ್ಕಿ", "അരി", "ਚੌਲ", "چاول", "ଚାଉଳ"]),
    dict(name="Toor Dal", unit="kg", price=140, in_stock=True, aliases=[
        "toor dal", "tur dal", "arhar dal", "toor daal", "toor", "tur", "arhar", "तूर", "अरहर", "तूर दाल", "अरहर दाल", "अरहर की दाल", "तूरडाळ",
        "तूर डाळ", "துவரம் பருப்பு", "కంది పప్పు", "অড়হর ডাল", "তুর ডাল", "તુવેર દાળ", "ತೊಗರಿ ಬೇಳೆ",
        "തുവര പരിപ്പ്", "ਅਰਹਰ ਦਾਲ",
        # generic words, shared with Moong Dal -> app asks "which dal?"
        "dal", "daal", "दाल", "डाळ", "பருப்பு", "పప్పు", "ডাল", "દાળ", "ಬೇಳೆ", "പരിപ്പ്", "ਦਾਲ"]),
    dict(name="Moong Dal", unit="kg", price=120, in_stock=True, aliases=[
        "moong dal", "moong daal", "mung dal", "moong", "mung", "मूंग", "मूग", "मूंग दाल", "मूँग दाल", "मूग डाळ", "मुगाची डाळ",
        "பாசிப் பருப்பு", "பாசி பருப்பு", "పెసర పప్పు", "মুগ ডাল", "મગની દાળ", "મગ દાળ", "ಹೆಸರು ಬೇಳೆ",
        "ചെറുപയർ പരിപ്പ്", "ਮੂੰਗ ਦਾਲ",
        "dal", "daal", "दाल", "डाळ", "பருப்பு", "పప్పు", "ডাল", "દાળ", "ಬೇಳೆ", "പരിപ്പ്", "ਦਾਲ"]),
    dict(name="Sugar", unit="kg", price=45, in_stock=True, aliases=[
        "sugar", "cheeni", "chini", "shakkar", "चीनी", "शक्कर", "साखर", "சர்க்கரை", "சீனி", "చక్కెర",
        "పంచదార", "চিনি", "ખાંડ", "ಸಕ್ಕರೆ", "പഞ്ചസാര", "ਖੰਡ", "چینی", "ଚିନି"]),
    dict(name="Salt", unit="packet", price=25, in_stock=True, aliases=[
        "salt", "namak", "नमक", "मीठ", "உப்பு", "ఉప్పు", "লবণ", "নুন", "મીઠું", "ಉಪ್ಪು", "ഉപ്പ്",
        "ਲੂਣ", "نمک", "ଲୁଣ"]),
    dict(name="Tea (Chai Patti)", unit="packet", price=130, in_stock=True, aliases=[
        "tea", "chai patti", "chaipatti", "chai", "chai ki patti", "चाय पत्ती", "चायपत्ती", "चाय", "चहा पावडर",
        "चहा पूड", "चहा", "தேயிலை", "டீ தூள்", "டீ", "టీ పొడి", "టీ", "চা পাতা", "চা", "ચા", "ચાની ભૂકી",
        "ಟೀ ಪುಡಿ", "ಚಹಾ", "ചായപ്പൊടി", "ਚਾਹ ਪੱਤੀ", "چائے پتی"]),
    dict(name="Sunflower Oil", unit="litre", price=150, in_stock=True, aliases=[
        "oil", "tel", "sunflower oil", "sunflower", "refined", "refined oil", "तेल", "रिफाइंड", "सूरजमुखी तेल",
        "सूर्यफूल तेल", "எண்ணெய்", "சூரியகாந்தி எண்ணெய்", "నూనె", "సన్‌ఫ్లవర్ నూనె", "তেল", "সূর্যমুখী তেল",
        "તેલ", "ಎಣ್ಣೆ", "ಸೂರ್ಯಕಾಂತಿ ಎಣ್ಣೆ", "എണ്ണ", "ਤੇਲ", "تیل", "ତେଲ"]),
    dict(name="Mustard Oil", unit="litre", price=170, in_stock=True, aliases=[
        "mustard oil", "sarson tel", "sarson ka tel", "sarso tel", "सरसों तेल", "सरसों का तेल", "मोहरीचे तेल",
        "கடுகு எண்ணெய்", "ఆవ నూనె", "সরিষার তেল", "সর্ষের তেল", "રાઈનું તેલ", "ಸಾಸಿವೆ ಎಣ್ಣೆ",
        "ਸਰ੍ਹੋਂ ਦਾ ਤੇਲ", "ସୋରିଷ ତେଲ"]),
    dict(name="Milk", unit="litre", price=60, in_stock=True, aliases=[
        "milk", "doodh", "dudh", "दूध", "दुध", "பால்", "పాలు", "দুধ", "દૂધ", "ಹಾಲು", "പാൽ", "ਦੁੱਧ",
        "دودھ", "ଦୁଧ"]),
    dict(name="Bath Soap", unit="piece", price=40, in_stock=True, aliases=[
        "soap", "sabun", "saabun", "साबुन", "साबण", "சோப்பு", "சோப்", "సబ్బు", "সাবান", "સાબુ",
        "ಸಾಬೂನು", "ಸೋಪು", "സോപ്പ്", "ਸਾਬਣ", "صابن", "ସାବୁନ"]),
    dict(name="Detergent Powder", unit="packet", price=110, in_stock=True, aliases=[
        "detergent", "surf", "washing powder", "kapde dhone ka powder", "सर्फ", "डिटर्जेंट", "कपड़े धोने का पाउडर",
        "डिटर्जंट", "சலவைத் தூள்", "சர்ஃப்", "సర్ఫ్", "డిటర్జెంట్", "সার্ফ", "ডিটারজেন্ট", "સર્ફ",
        "ಸರ್ಫ್", "ಡಿಟರ್ಜೆಂಟ್", "ਸਰਫ"]),
    dict(name="Biscuits", unit="packet", price=20, in_stock=True, aliases=[
        "biscuit", "biscuits", "biskut", "biskit", "बिस्कुट", "बिस्किट", "बिस्किटे", "பிஸ்கட்", "బిస్కెట్",
        "বিস্কুট", "બિસ્કિટ", "ಬಿಸ್ಕತ್ತು", "ബിസ്കറ്റ്", "ਬਿਸਕੁਟ"]),
    dict(name="Eggs", unit="piece", price=7, in_stock=True, aliases=[
        "egg", "eggs", "anda", "ande", "anday", "अंडा", "अंडे", "अंडी", "முட்டை", "గుడ్డు", "గుడ్లు", "ডিম",
        "ઈંડા", "ಮೊಟ್ಟೆ", "മുട്ട", "ਆਂਡੇ", "انڈے", "ଅଣ୍ଡା"]),
    dict(name="Bread", unit="packet", price=45, in_stock=True, aliases=[
        "bread", "double roti", "ब्रेड", "डबल रोटी", "ப்ரெட்", "ரொட்டி", "బ్రెడ్", "পাউরুটি", "ব্রেড",
        "બ્રેડ", "ಬ್ರೆಡ್", "ബ്രെഡ്", "ਬ੍ਰੈਡ"]),
    dict(name="Ghee", unit="litre", price=650, in_stock=True, aliases=[
        "ghee", "ghi", "घी", "तूप", "நெய்", "నెయ్యి", "ঘি", "ઘી", "ತುಪ್ಪ", "നെയ്യ്", "ਘਿਓ", "گھی", "ଘିଅ"]),
    dict(name="Turmeric Powder", unit="packet", price=30, in_stock=True, aliases=[
        "haldi", "turmeric", "हल्दी", "हळद", "மஞ்சள் தூள்", "மஞ்சள்", "పసుపు", "হলুদ", "હળદર", "ಅರಿಶಿನ",
        "മഞ്ഞൾ", "ਹਲਦੀ", "ہلدی"]),
    dict(name="Red Chilli Powder", unit="packet", price=45, in_stock=True, aliases=[
        "mirchi", "lal mirch", "chilli powder", "mirchi powder", "मिर्च", "लाल मिर्च", "मिर्ची", "तिखट",
        "மிளகாய் தூள்", "మిరపకారం", "కారం", "লঙ্কা গুঁড়ো", "মরিচ গুঁড়া", "મરચું", "ಖಾರದ ಪುಡಿ",
        "മുളകുപൊടി", "ਲਾਲ ਮਿਰਚ"]),
    dict(name="Maggi Noodles", unit="packet", price=14, in_stock=False, aliases=[
        "maggi", "maggie", "noodles", "मैगी", "मॅगी", "नूडल्स", "மேகி", "நூடுல்ஸ்", "మ్యాగీ", "ম্যাগি",
        "મેગી", "ಮ್ಯಾಗಿ", "മാഗി", "ਮੈਗੀ"]),
    dict(name="Poha", unit="kg", price=60, in_stock=True, aliases=[
        "poha", "pohe", "chivda", "पोहा", "पोहे", "அவல்", "అటుకులు", "চিঁড়ে", "চিড়া", "પૌંઆ",
        "ಅವಲಕ್ಕಿ", "അവൽ", "ਪੋਹਾ"]),
]
