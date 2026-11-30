# Awaaz Order 🎙️

Customers speak their order in their own language. The app writes it down, matches it to the shop's catalog, reads it back to them in their own language, and asks if something is unclear. The shopkeeper reviews and approves every order.

Everything runs in the browser, with a small Python server on your laptop.

## Start in 2 minutes

```bash
# Mac / Linux
./run.sh
# Windows: double-click run.bat
```
Open **http://localhost:8000**. Tap **▶ Hinglish** under "Try a sample" to see a full order without a microphone.

Run the acceptance tests with `python -m pytest tests -q` (12 tests, no keys needed).

## Keys (all optional)

Copy `.env.example` to `.env`:

| Key | What it turns on | Without it |
|---|---|---|
| `WISPR_API_KEY` | Speech-to-text through **Wispr Flow** (all languages, also reads uploaded voice notes) | The browser's own speech recognition (Chrome/Edge/Android) |
| `ANTHROPIC_API_KEY` | Claude understands **any** Indian language and mixed speech, and writes replies in that language | Built-in offline engine for Hindi, Hinglish, Marathi, Tamil, Telugu, Bengali, Gujarati, Kannada and English |

**About Wispr Flow Pro:** the Pro plan is for the Flow dictation app. The developer API needs its own key from Wispr's platform (contact Wispr if your dashboard doesn't show one). Until then you can still use Flow Pro: tap the text box on the customer screen and dictate with Flow on your phone or laptop. Flow types the order in and the app handles the rest.

Text-to-speech uses **gTTS**, so the server needs internet. If gTTS can't be reached, the app falls back to the browser's voice, and then to text only.

## Using it on a phone

Browsers only allow the microphone on **https** or **localhost**. To test on a phone:
```bash
cloudflared tunnel --url http://localhost:8000     # or: ngrok http 8000
```
Open the https link it prints on the phone. The customer and the shopkeeper can use two different phones with the same link, because orders are saved on the server.

## How it works

```
voice ─▶ Wispr Flow API (16 kHz WAV made in the browser)  ─┐
      └▶ or browser SpeechRecognition / typed / Flow app  ─┴▶ transcript
transcript ─▶ Claude (if key) or offline rules ─▶ items + quantities + time
          ─▶ orders.finalize(): prices from catalog only, stock check, unit conversion,
             "don't guess" rules, amber flags, one clarification question
          ─▶ reply spoken back with gTTS in the customer's language
customer "haan / हो / ஆமா" or ✔ ─▶ order saved as New ─▶ shopkeeper edits ─▶ Approve ─▶ Confirmed
```

* `server/app.py`: routes · `orders.py`: checks and replies · `parser_rules.py`: offline understanding · `llm.py`: Claude prompt
* `speech.py`: Wispr Flow and gTTS · `owner.py`: owner questions · `lang.py`: 25 languages and phrases · `db.py`: SQLite
* `static/`: plain HTML/CSS/JS, no build step
* Data is saved in `data/awaaz.db` (SQLite), plus `data/audio/` for recordings.

## Languages

Customers can pick all 22 scheduled Indian languages, plus English, Hinglish and Auto-detect.

| | Speech in (Wispr) | Understanding offline | Understanding with Claude | Voice reply (gTTS) |
|---|---|---|---|---|
| Hindi, Marathi, Tamil, Telugu, Bengali, Gujarati, Kannada, Hinglish, English | ✅ | ✅ | ✅ | ✅ |
| Malayalam, Punjabi, Urdu, Nepali | ✅ | items and numbers ✅, replies in Hindi | ✅ | ✅ |
| Odia | ✅ | partial | ✅ | browser voice if the phone has one, otherwise text |
| Assamese, Konkani, Maithili, Sanskrit, Dogri, Sindhi, Kashmiri, Manipuri, Bodo | auto-detect | partial | ✅ | nearest voice (e.g. Assamese→Bengali, Konkani→Marathi), marked approximate |
| Santali (Ol Chiki) | auto-detect | ✗ | ✅ | text only |

To add more words, edit an item's **aliases** on the Catalog tab. Any script works.

## Acceptance tests (all passing)

1. Each sample gives the correct items and total (Hindi ₹245, Marathi ₹180, Hinglish ₹370, Tamil ₹270).
2. The "Unclear ❓" sample asks "which dal?", "how much ghee?", says Maggi is out of stock and pyaaz isn't sold. Nothing is guessed and the total stays ₹0.
3. Voice corrections work: "nahi" → "what should I change?", "atta teen kilo kar do", "chai patti hata do", and "haan" to confirm.
4. The shopkeeper can edit a quantity, swap an item, remove an item, approve, then mark it packed. Approval is refused while flagged problems remain.
5. "What is pending today?" / "आज क्या बाकी है?" returns the right count.
6. Data survives a page refresh and a server restart.

## What I could not build or verify

* **WhatsApp integration** was out of scope. You can still forward a WhatsApp voice note and upload it (.opus works in Chrome and needs the Wispr key to transcribe).
* **Live Wispr and Claude calls weren't tested here** because I had no keys. Both paths were tested with fake responses that match the documented request and response formats. Check the first real call.
* **gTTS couldn't reach Google** from my build machine. The browser-voice fallback was tested.
* In browser-speech mode on phones, the raw audio isn't kept, because Android doesn't allow speech recognition and recording at the same time. Replay then reads the transcript aloud instead. With the Wispr key, audio is always kept.
* The offline engine covers common phrasings. Unusual sentences need the Claude key.
* There's no login or authentication. Anyone with the link can open the Shopkeeper tab. That's fine for a demo, but not for real use.

## Getting proof from real shops (field test kit)

Run it with 2–3 shopkeepers for a few days and note these for each order:
* Was the order right **before** the shopkeeper edited it? (yes / items fixed / quantities fixed)
* How many clarification questions did the customer get, and did they answer by voice?
* Time to handle the order vs. replaying a WhatsApp note and writing it on paper.
* Customer language and how happy the customer was (1–5).

The app doesn't keep an edit history yet, because a shopkeeper's edit replaces the items. For the field test, keep a simple tally per order, or ask me to add an `original_items` column so "approved without edits" is counted automatically.
