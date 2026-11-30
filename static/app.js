/* Awaaz Order front end. Plain JavaScript, no build step. */
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const rupees = (n) => "₹" + (Math.round((n || 0) * 100) / 100).toLocaleString("en-IN");

// ---------------- interface labels (Hindi / English) ----------------
const T = {
  en: {
    customer: "Customer", shop: "Shopkeeper", yourName: "Your first name", language: "Language",
    tapToSpeak: "Tap and say your order", tapToStop: "Listening… tap to stop", autoListen: "Listen again after the shop speaks",
    typeHere: "Or type / dictate with Wispr Flow…", send: "Send", upload: "Upload voice note", trySample: "Try a sample",
    yourOrder: "Your order", delivery: "Delivery", total: "Total", yes: "Yes, confirm", no: "No, change",
    doneNote: "The shopkeeper will check and approve it.", newOrder: "New order", orders: "Orders", catalog: "Catalog",
    askPh: "Ask: what is pending today?", ask: "Ask", addItem: "+ Add item", reset: "Reset demo data",
    itemName: "Name", price: "Price ₹", unit: "Unit", inStock: "In stock", aliases: "Aliases (comma separated, any language)",
    delete: "Delete", save: "Save", listening: "Listening… speak now", transcribing: "Writing down what you said…",
    thinking: "Understanding your order…", speaking: "Speaking…", youSaid: "you said", pleaseCheck: "Please check",
    notInCatalog: "Not sold here", outOfStock: "Out of stock", unclearQty: "How much?", ambiguous: "Which one?",
    approve: "Approve", reject: "Reject", packed: "Mark packed", delivered: "Mark delivered", reopen: "Reopen",
    replay: "Replay voice", readAloud: "Read aloud", saveChanges: "Save changes", all: "All",
    New: "New", Confirmed: "Confirmed", Packed: "Packed", Delivered: "Delivered", Rejected: "Rejected",
    checkBanner: "Please check the highlighted items", needName: "Please type your first name first.",
    micBlocked: "Microphone is blocked. Allow it from the lock icon in the address bar, or type your order below.",
    micInsecure: "Voice needs a secure link (https or localhost). You can still type or tap a sample.",
    micUnsupported: "This browser can't listen. Type your order below, or open in Chrome.",
    micNone: "No microphone found. Type your order below.", micOther: "Couldn't use the microphone. Please type instead.",
    uploadNeedsKey: "Saved the voice note. Reading uploaded audio needs the Wispr API key, so please type what it says.",
    wisprFailed: "Wispr Flow didn't answer, so I'm using the browser's listening for now. Please try again.",
    removeItem: "Remove", swap: "Swap item", add: "Add", itemsHint: "Tap a number to change it.",
    engineRules: "Offline understanding (no AI key). Main Indian languages supported.",
    engineLlm: "AI understanding on", sttWispr: "Wispr Flow speech", sttBrowser: "Browser speech",
    sttNone: "Typing only",
    savedOk: "Saved", reseeded: "Demo data reset", confirmDelete: "Delete this item?",
    askChips: ["What is pending today?", "How many orders today?", "Who ordered atta?", "Total sales today?"],
  },
  hi: {
    customer: "ग्राहक", shop: "दुकानदार", yourName: "आपका नाम (सिर्फ़ पहला)", language: "भाषा",
    tapToSpeak: "दबाइए और अपना ऑर्डर बोलिए", tapToStop: "सुन रहे हैं… रोकने के लिए दबाइए", autoListen: "दुकान के बोलने के बाद फिर सुनें",
    typeHere: "या लिखिए / Wispr Flow से बोलकर लिखिए…", send: "भेजें", upload: "वॉइस नोट अपलोड करें", trySample: "नमूना आज़माएँ",
    yourOrder: "आपका ऑर्डर", delivery: "डिलीवरी", total: "कुल", yes: "हाँ, पक्का करें", no: "नहीं, बदलें",
    doneNote: "दुकानदार जाँचकर मंज़ूर करेंगे।", newOrder: "नया ऑर्डर", orders: "ऑर्डर", catalog: "सामान सूची",
    askPh: "पूछिए: आज क्या बाकी है?", ask: "पूछें", addItem: "+ सामान जोड़ें", reset: "डेमो डेटा रीसेट",
    itemName: "नाम", price: "दाम ₹", unit: "इकाई", inStock: "स्टॉक में", aliases: "दूसरे नाम (कॉमा से अलग, किसी भी भाषा में)",
    delete: "हटाएँ", save: "सेव", listening: "सुन रहे हैं… बोलिए", transcribing: "आपकी बात लिख रहे हैं…",
    thinking: "ऑर्डर समझ रहे हैं…", speaking: "बोल रहे हैं…", youSaid: "आपने कहा", pleaseCheck: "कृपया जाँचें",
    notInCatalog: "यहाँ नहीं मिलता", outOfStock: "स्टॉक में नहीं", unclearQty: "कितना?", ambiguous: "कौन सा?",
    approve: "मंज़ूर करें", reject: "रद्द करें", packed: "पैक हो गया", delivered: "पहुँच गया", reopen: "फिर खोलें",
    replay: "आवाज़ सुनें", readAloud: "पढ़कर सुनाएँ", saveChanges: "बदलाव सेव करें", all: "सभी",
    New: "नया", Confirmed: "मंज़ूर", Packed: "पैक", Delivered: "पहुँचा", Rejected: "रद्द",
    checkBanner: "पीले रंग वाले सामान जाँचें", needName: "पहले अपना नाम लिखिए।",
    micBlocked: "माइक बंद है। ऊपर पते वाली पट्टी में ताले के निशान से माइक चालू करें, या नीचे लिखें।",
    micInsecure: "आवाज़ के लिए सुरक्षित लिंक (https या localhost) चाहिए। आप लिख सकते हैं या नमूना दबा सकते हैं।",
    micUnsupported: "यह ब्राउज़र सुन नहीं सकता। नीचे लिखें या Chrome में खोलें।",
    micNone: "माइक नहीं मिला। नीचे लिखें।", micOther: "माइक नहीं चला। कृपया लिखें।",
    uploadNeedsKey: "वॉइस नोट सेव हो गया। अपलोड की आवाज़ पढ़ने के लिए Wispr API key चाहिए, इसलिए उसमें जो कहा है वह लिख दें।",
    wisprFailed: "Wispr Flow से जवाब नहीं आया, अभी ब्राउज़र से सुन रहे हैं। फिर से बोलिए।",
    removeItem: "हटाएँ", swap: "सामान बदलें", add: "जोड़ें", itemsHint: "बदलने के लिए संख्या दबाएँ।",
    engineRules: "ऑफ़लाइन समझ (AI key नहीं)। मुख्य भारतीय भाषाएँ चलती हैं।",
    engineLlm: "AI समझ चालू", sttWispr: "Wispr Flow आवाज़", sttBrowser: "ब्राउज़र आवाज़", sttNone: "सिर्फ़ लिखना",
    savedOk: "सेव हो गया", reseeded: "डेमो डेटा रीसेट हुआ", confirmDelete: "यह सामान हटाएँ?",
    askChips: ["आज क्या बाकी है?", "आज कितने ऑर्डर आए?", "आटा किसने मँगाया?", "आज की कुल बिक्री?"],
  },
};

const S = {
  cfg: null, ui: localStorage.getItem("awaaz.ui") || "en", role: localStorage.getItem("awaaz.role") || "customer",
  draft: null, transcript: [], audio: [], history: [], lastWasVoice: false, done: false, forceBrowser: false,
  catalog: [], orders: [], filter: "All", edits: {}, shopTab: "orders",
};
const t = (k) => (T[S.ui] && T[S.ui][k]) || T.en[k] || k;

async function api(path, opts = {}) {
  const r = await fetch(path, { headers: { "Content-Type": "application/json" }, ...opts,
                                body: opts.body && typeof opts.body !== "string" ? JSON.stringify(opts.body) : opts.body });
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw Object.assign(new Error((data.detail && (data.detail.message || data.detail)) || r.statusText), { status: r.status, data });
  return data;
}

function toast(msg, ms = 4500) {
  const el = $("#toast");
  el.textContent = msg;
  el.hidden = false;
  clearTimeout(toast._t);
  toast._t = setTimeout(() => (el.hidden = true), ms);
}

function setStatus(state, extra) {
  const el = $("#status");
  el.className = "status " + state;
  $("#statusText").textContent = state === "idle" ? "" : (extra ? `${t(state)}  “${extra}”` : t(state));
  document.body.dataset.state = state;
  $("#micBtn").classList.toggle("rec", state === "listening");
  $("#askMic").classList.toggle("rec", state === "listening" && S.role === "shop");
  $("#micHint").textContent = state === "listening" ? t("tapToStop") : t("tapToSpeak");
}

function applyLabels() {
  document.documentElement.lang = S.ui;
  $$("[data-i18n]").forEach((el) => (el.textContent = t(el.dataset.i18n)));
  $$("[data-i18n-ph]").forEach((el) => (el.placeholder = t(el.dataset.i18nPh)));
  $("#uiLangBtn").textContent = S.ui === "en" ? "हिं" : "EN";
  $("#askChips").innerHTML = t("askChips").map((q) => `<button class="chip">${esc(q)}</button>`).join("");
  $$("#askChips .chip").forEach((b) => (b.onclick = () => { $("#askBox").value = b.textContent; askOwner(b.textContent); }));
  engineNote();
  if (S.draft) renderOrder();
  if (S.role === "shop") renderShop();
}

function engineNote() {
  if (!S.cfg) return;
  const stt = S.cfg.wispr && !S.forceBrowser ? t("sttWispr") : Audio_.hasBrowserSTT ? t("sttBrowser") : t("sttNone");
  const brain = S.cfg.llm ? `${t("engineLlm")} (${S.cfg.model})` : t("engineRules");
  $("#engineNote").textContent = `🎧 ${stt} · 🧠 ${brain}`;
}

const langInfo = (code) => S.cfg.languages.find((l) => l.code === code) || S.cfg.languages[0];
const custLang = () => $("#custLang").value;
const replyLang = () => (S.draft && S.draft.language_detected) || (custLang() === "auto" ? "hi" : custLang());

// ---------------- init ----------------
async function init() {
  S.cfg = await api("/api/config");
  $("#custLang").innerHTML = S.cfg.languages
    .map((l) => `<option value="${l.code}">${esc(l.native)}${l.native !== l.name ? " · " + esc(l.name) : ""}${l.tts ? "" : " (text reply)"}</option>`)
    .join("");
  $("#custLang").value = localStorage.getItem("awaaz.lang") || "auto";
  $("#custName").value = localStorage.getItem("awaaz.name") || "";
  $("#sampleRow").innerHTML = S.cfg.samples.map((s) => `<button class="chip sample" data-id="${s.id}">▶ ${esc(s.label)}</button>`).join("");
  $$("#sampleRow .sample").forEach((b) => (b.onclick = () => runSample(b.dataset.id)));
  $("#statusFilter").innerHTML = "";
  bind();
  setRole(S.role);
  applyLabels();
  setStatus("idle");
  setInterval(() => S.role === "shop" && S.shopTab === "orders" && !isEditingOrders() && loadOrders(), 4000);
}

function bind() {
  $$("#roleSeg button").forEach((b) => (b.onclick = () => setRole(b.dataset.role)));
  $("#uiLangBtn").onclick = () => { S.ui = S.ui === "en" ? "hi" : "en"; localStorage.setItem("awaaz.ui", S.ui); applyLabels(); };
  $("#custName").oninput = (e) => localStorage.setItem("awaaz.name", e.target.value.trim().split(" ")[0]);
  $("#custLang").onchange = (e) => {
    localStorage.setItem("awaaz.lang", e.target.value);
    const code = e.target.value;
    const greet = S.cfg.greetings[code];
    if (!S.draft) say(greet, code === "auto" ? "hi" : code, false);
  };
  $("#micBtn").onclick = onMic;
  $("#sendBtn").onclick = sendTyped;
  $("#typeBox").onkeydown = (e) => e.key === "Enter" && sendTyped();
  $("#uploadInput").onchange = onUpload;
  $("#yesBtn").onclick = confirmOrder;
  $("#noBtn").onclick = () => { S.lastWasVoice = true; say(S.cfg.phrases[replyLang()].what_change, replyLang(), true); };
  $("#newOrderBtn").onclick = resetCustomer;
  $$("#shopTabs button").forEach((b) => (b.onclick = () => setShopTab(b.dataset.tab)));
  $("#askBtn").onclick = () => askOwner($("#askBox").value);
  $("#askBox").onkeydown = (e) => e.key === "Enter" && askOwner($("#askBox").value);
  $("#askMic").onclick = onAskMic;
  $("#addItemBtn").onclick = () => renderCatalog(true);
  $("#resetBtn").onclick = async () => { await api("/api/reset-demo", { method: "POST" }); toast(t("reseeded")); S.edits = {}; loadOrders(); loadCatalog(); };
}

function setRole(role) {
  S.role = role;
  localStorage.setItem("awaaz.role", role);
  $$("#roleSeg button").forEach((b) => b.classList.toggle("on", b.dataset.role === role));
  $("#customer").hidden = role !== "customer";
  $("#shop").hidden = role !== "shop";
  if (role === "shop") { loadCatalog(); loadOrders(); }
}

// ---------------- customer: listening ----------------
function sttMode() {
  if (S.cfg.wispr && !S.forceBrowser) return "wispr";
  return Audio_.hasBrowserSTT ? "browser" : "none";
}

async function onMic() {
  if (Audio_.isRecording()) return Audio_.stop();
  Audio_.stopSpeaking();
  listen();
}

async function listen() {
  if (S.done) return;
  const code = custLang();
  try {
    setStatus("listening");
    const side = sttMode() === "browser" ? await sideRecorder() : null;
    const res = await Audio_.start({ mode: sttMode(), sttLang: langInfo(code).stt,
      onState: (st, partial) => setStatus(st, partial) });
    const sideBlob = side ? await side.stop() : null;
    let text = res.text, audioId = null;
    if (res.silent) { setStatus("idle"); return say(S.cfg.phrases[replyLang()].didnt_hear, replyLang(), false); }
    if (res.wav) {
      setStatus("transcribing");
      try {
        const r = await api("/api/stt", { method: "POST", body: { audio_b64: await Audio_.blobToBase64(res.wav), language: code } });
        text = r.text; audioId = r.audio_id;
      } catch (e) {
        S.forceBrowser = true; engineNote(); setStatus("idle");
        return toast(t("wisprFailed") + (e.message ? ` (${e.message})` : ""));
      }
    } else if (sideBlob && sideBlob.size > 2000) {
      audioId = (await fetch("/api/audio", { method: "POST", headers: { "Content-Type": sideBlob.type }, body: sideBlob }).then((r) => r.json())).audio_id;
    }
    if (!text || !text.trim()) { setStatus("idle"); return say(S.cfg.phrases[replyLang()].didnt_hear, replyLang(), false); }
    S.lastWasVoice = true;
    await handleUtterance(text.trim(), audioId);
  } catch (e) {
    setStatus("idle");
    const k = (e && e.kind) || "other";
    toast(t({ blocked: "micBlocked", insecure: "micInsecure", unsupported: "micUnsupported", nomic: "micNone" }[k] || "micOther"), 7000);
    if (k !== "other") $("#typeBox").focus();
  }
}

// In browser-speech mode, also keep a copy of the audio (desktop only) so the shop can replay it.
async function sideRecorder() {
  if (/Android|iPhone|iPad/i.test(navigator.userAgent) || !window.MediaRecorder) return null;
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    const mr = new MediaRecorder(stream), chunks = [];
    mr.ondataavailable = (e) => e.data.size && chunks.push(e.data);
    mr.start(250);
    return { stop: () => new Promise((res) => { mr.onstop = () => { stream.getTracks().forEach((x) => x.stop()); res(new Blob(chunks, { type: mr.mimeType })); }; mr.stop(); }) };
  } catch (e) { return null; }
}

function sendTyped() {
  const text = $("#typeBox").value.trim();
  if (!text) return;
  $("#typeBox").value = "";
  S.lastWasVoice = false;
  handleUtterance(text, null);
}

function runSample(id) {
  const s = S.cfg.samples.find((x) => x.id === id);
  resetCustomer();
  S.lastWasVoice = false;
  handleUtterance(s.text, null, s.language);
}

async function onUpload(e) {
  const file = e.target.files[0];
  e.target.value = "";
  if (!file) return;
  try {
    if (S.cfg.wispr) {
      setStatus("transcribing");
      const { wav } = await Audio_.toWav16k(file);
      const r = await api("/api/stt", { method: "POST", body: { audio_b64: await Audio_.blobToBase64(wav), language: custLang() } });
      return handleUtterance(r.text, r.audio_id);
    }
    const r = await fetch("/api/audio", { method: "POST", headers: { "Content-Type": file.type || "audio/wav" }, body: file }).then((x) => x.json());
    S.audio.push(r.audio_id);
    toast(t("uploadNeedsKey"), 8000);
    $("#typeBox").focus();
  } catch (err) { toast(err.message || "Upload failed"); }
  setStatus("idle");
}

// ---------------- customer: conversation ----------------
function bubble(who, text) {
  const div = document.createElement("div");
  div.className = "bubble " + who;
  div.textContent = text;
  $("#chat").appendChild(div);
  div.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

async function say(text, lang, thenListen) {
  if (!text) return;
  bubble("shopv", text);
  S.history.push({ role: "assistant", content: text });
  setStatus("speaking");
  await Audio_.speak(text, lang, langInfo(lang).stt);
  setStatus("idle");
  if (thenListen && S.lastWasVoice && $("#autoListen").checked && S.role === "customer" && !S.done) listen();
}

async function handleUtterance(text, audioId, langOverride) {
  if (S.done) resetCustomer();
  bubble("me", text);
  S.transcript.push(text);
  S.history.push({ role: "user", content: text });
  if (audioId) S.audio.push(audioId);
  setStatus("thinking");
  let r;
  try {
    r = await api("/api/understand", { method: "POST",
      body: { text, language: langOverride || custLang(), draft: S.draft, history: S.history } });
  } catch (e) { setStatus("idle"); return toast(e.message); }
  setStatus("idle");
  if (r.intent === "confirm") {
    if (S.draft && S.draft.can_confirm) return confirmOrder();
    return say(S.draft ? S.draft.reply : S.cfg.phrases[replyLang()].didnt_hear, replyLang(), true);
  }
  if (r.intent === "change") return say(r.reply, replyLang(), true);
  if (r.intent === "cancel") { const msg = r.reply; resetCustomer(); return say(msg, replyLang(), false); }
  S.draft = r.draft;
  renderOrder();
  await say(S.draft.reply, S.draft.language_detected, true);
}

const ISSUE_LABEL = { not_in_catalog: "notInCatalog", out_of_stock: "outOfStock", unclear_quantity: "unclearQty", ambiguous: "ambiguous" };

function qtyText(i) {
  if (i.quantity == null) return "?";
  const q = +i.quantity;
  if (i.unit === "kg" && q < 1) return `${Math.round(q * 1000)} g`;
  if (i.unit === "litre" && q < 1) return `${Math.round(q * 1000)} ml`;
  return `${q} ${i.unit === "piece" ? "pc" : i.unit || ""}`.trim();
}

function renderOrder() {
  const d = S.draft;
  $("#orderCard").hidden = !d;
  if (!d) return;
  $("#orderItems").innerHTML = d.items.map((i, idx) => `
    <li class="${i.check ? "check" : ""} ${i.issue ? "issue" : ""}">
      <div class="nm"><b>${esc(i.name)}</b>${i.spoken && i.spoken !== i.name ? `<small>${t("youSaid")}: “${esc(i.spoken)}”</small>` : ""}
        ${i.issue ? `<span class="tag">${t(ISSUE_LABEL[i.issue])}</span>` : i.check ? `<span class="tag">${t("pleaseCheck")}</span>` : ""}</div>
      <div class="q">${esc(qtyText(i))}</div>
      <div class="p">${i.line_total != null ? rupees(i.line_total) : "—"}</div>
      <button class="x" data-idx="${idx}" aria-label="${t("removeItem")}">✕</button>
    </li>`).join("");
  $$("#orderItems .x").forEach((b) => (b.onclick = () => removeDraftItem(+b.dataset.idx)));
  $("#orderDelivery").textContent = d.delivery_time ? `${d.delivery_time}${d.delivery_phrase ? " · " + d.delivery_phrase : ""}` : "—";
  $("#orderTotal").textContent = rupees(d.total);
  $("#orderQuestion").hidden = !d.needs_clarification;
  $("#orderQuestion").textContent = d.clarification_question || "";
  $("#yesBtn").disabled = !d.can_confirm;
}

async function removeDraftItem(idx) {
  S.draft.items.splice(idx, 1);
  S.draft = await api("/api/recheck", { method: "POST", body: { draft: S.draft } });
  renderOrder();
  say(S.draft.reply, S.draft.language_detected, true);
}

async function confirmOrder() {
  if (!S.draft || !S.draft.can_confirm) return;
  const name = $("#custName").value.trim().split(" ")[0];
  if (!name) { toast(t("needName")); $("#custName").focus(); return; }
  try {
    const r = await api("/api/orders", { method: "POST", body: {
      customer_name: name, language: S.draft.language_detected, transcript: S.transcript.join("  →  "),
      audio_reference: S.audio.join(",") || null, draft: S.draft } });
    S.done = true;
    $("#orderCard").hidden = true;
    $("#doneCard").hidden = false;
    $("#doneText").textContent = r.say;
    setStatus("speaking");
    bubble("shopv", r.say);
    await Audio_.speak(r.say, S.draft.language_detected, langInfo(S.draft.language_detected).stt);
    setStatus("idle");
  } catch (e) { toast(e.message); }
}

function resetCustomer() {
  Object.assign(S, { draft: null, transcript: [], audio: [], history: [], done: false });
  $("#chat").innerHTML = "";
  $("#orderCard").hidden = true;
  $("#doneCard").hidden = true;
}

// ---------------- shopkeeper ----------------
function setShopTab(tab) {
  S.shopTab = tab;
  $$("#shopTabs button").forEach((b) => b.classList.toggle("on", b.dataset.tab === tab));
  $("#ordersTab").hidden = tab !== "orders";
  $("#catalogTab").hidden = tab !== "catalog";
  tab === "orders" ? loadOrders() : loadCatalog();
}

const isEditingOrders = () => Object.keys(S.edits).length > 0 || ($("#orderList").contains(document.activeElement) && document.activeElement.tagName !== "BUTTON");

async function loadOrders() { S.orders = await api("/api/orders"); renderShop(); }
async function loadCatalog() { S.catalog = await api("/api/catalog"); if (S.shopTab === "catalog") renderCatalog(); }

function renderShop() {
  if (S.shopTab !== "orders") return;
  const statuses = ["All", "New", "Confirmed", "Packed", "Delivered", "Rejected"];
  const count = (s) => (s === "All" ? S.orders.length : S.orders.filter((o) => o.status === s).length);
  $("#statusFilter").innerHTML = statuses.map((s) =>
    `<button class="chip ${S.filter === s ? "on" : ""}" data-s="${s}">${t(s === "All" ? "all" : s)} ${count(s)}</button>`).join("");
  $$("#statusFilter .chip").forEach((b) => (b.onclick = () => { S.filter = b.dataset.s; renderShop(); }));
  const list = S.orders.filter((o) => S.filter === "All" || o.status === S.filter);
  $("#orderList").innerHTML = list.map(orderCardHtml).join("");
  list.forEach(bindOrderCard);
}

function orderCardHtml(o) {
  const items = S.edits[o.id] || o.items;
  const editable = o.status === "New";
  const time = new Date(o.created_at * 1000).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  const lang = S.cfg.languages.find((l) => l.code === o.language);
  const opts = (sel) => S.catalog.map((c) => `<option value="${c.id}" ${c.id === sel ? "selected" : ""}>${esc(c.name)}${c.in_stock ? "" : " ✗"}</option>`).join("");
  const rows = items.map((i, idx) => `
    <li class="${i.check || i.issue ? "check" : ""} ${editable ? "edit" : ""}">
      <div class="nm">${editable
        ? `<select class="swap" data-idx="${idx}" aria-label="${t("swap")}"><option value="">— ${esc(i.spoken || "?")} —</option>${opts(i.matched_catalog_item)}</select>`
        : `<b>${esc(i.name)}</b>`}
        ${i.spoken && i.spoken !== i.name ? `<small>“${esc(i.spoken)}”</small>` : ""}
        ${i.check || i.issue ? `<span class="tag">⚠ ${t("pleaseCheck")}${i.issue ? " · " + t(ISSUE_LABEL[i.issue]) : ""}</span>` : ""}</div>
      <div class="q">${editable
        ? `<input class="qty" type="number" inputmode="decimal" min="0" step="0.25" value="${i.quantity ?? ""}" data-idx="${idx}"><small>${esc(i.unit || "")}</small>`
        : esc(qtyText(i))}</div>
      <div class="p">${i.line_total != null ? rupees(i.line_total) : "—"}</div>
      ${editable ? `<button class="x" data-idx="${idx}" aria-label="${t("removeItem")}">✕</button>` : ""}
    </li>`).join("");
  const actions = {
    New: `<button class="btn green act" data-s="Confirmed">✔ ${t("approve")}</button><button class="btn red act" data-s="Rejected">${t("reject")}</button>`,
    Confirmed: `<button class="btn dark act" data-s="Packed">📦 ${t("packed")}</button><button class="btn ghost act" data-s="Rejected">${t("reject")}</button>`,
    Packed: `<button class="btn dark act" data-s="Delivered">🛵 ${t("delivered")}</button>`,
    Rejected: `<button class="btn ghost act" data-s="New">${t("reopen")}</button>`, Delivered: "",
  }[o.status];
  const total = S.edits[o.id] ? items.reduce((s, i) => s + (i.line_total || 0), 0) : o.total;
  return `<article class="card order ${o.needs_check ? "needs" : ""}" data-id="${o.id}">
    <header><b class="cust">${esc(o.customer_name)}</b><span class="muted">${time} · ${esc(lang ? lang.native : o.language || "")}</span>
      <span class="badge s-${o.status}">${t(o.status)}</span></header>
    ${o.needs_check && o.status === "New" ? `<p class="banner">⚠ ${t("checkBanner")}</p>` : ""}
    <ul class="items">${rows}</ul>
    ${editable ? `<button class="btn ghost small addrow">+ ${t("add")}</button>` : ""}
    <div class="meta"><div>${t("delivery")}: <b>${esc(o.delivery_time || "—")}</b></div><div class="total">${t("total")} <b>${rupees(total)}</b></div></div>
    <blockquote>“${esc(o.transcript)}”</blockquote>
    <div class="row actions">
      <button class="btn ghost replay">▶ ${o.audio_reference ? t("replay") : t("readAloud")}</button>
      ${S.edits[o.id] ? `<button class="btn dark saveedit">${t("saveChanges")}</button>` : ""}
      ${actions}
    </div></article>`;
}

function bindOrderCard(o) {
  const card = $(`.order[data-id="${o.id}"]`);
  const edit = () => (S.edits[o.id] = S.edits[o.id] || o.items.map((i) => ({ ...i })));
  const cat = (id) => S.catalog.find((c) => c.id === id);
  const recalc = (i) => {
    const c = cat(i.matched_catalog_item);
    i.unit = c ? c.unit : i.unit;
    i.name = c ? c.name : i.spoken;
    i.line_total = c && i.quantity ? Math.round(i.quantity * c.price * 100) / 100 : null;
  };
  $$(".qty", card).forEach((inp) => (inp.onchange = () => { const i = edit()[inp.dataset.idx]; i.quantity = inp.value === "" ? null : +inp.value; recalc(i); renderShop(); }));
  $$(".swap", card).forEach((sel) => (sel.onchange = () => { const i = edit()[sel.dataset.idx]; i.matched_catalog_item = sel.value || null; i.issue = null; recalc(i); renderShop(); }));
  $$(".x", card).forEach((b) => (b.onclick = () => { edit().splice(+b.dataset.idx, 1); renderShop(); }));
  const add = $(".addrow", card);
  if (add) add.onclick = () => { edit().push({ spoken: "", matched_catalog_item: null, quantity: 1, unit: null, check: true }); renderShop(); };
  $(".replay", card).onclick = () => replay(o);
  const save = $(".saveedit", card);
  if (save) save.onclick = () => patchOrder(o, {});
  $$(".act", card).forEach((b) => (b.onclick = () => patchOrder(o, { status: b.dataset.s })));
}

async function patchOrder(o, extra) {
  const body = { ...extra };
  if (S.edits[o.id]) body.items = S.edits[o.id].map((i) => ({ matched_catalog_item: i.matched_catalog_item, quantity: i.quantity, spoken: i.spoken }));
  try {
    await api(`/api/orders/${o.id}`, { method: "PATCH", body });
    delete S.edits[o.id];
    if (extra.status) toast(`${o.customer_name}: ${t(extra.status)}`);
  } catch (e) {
    if (body.items && extra.status) {  // save the edits even if approval was refused
      try { await api(`/api/orders/${o.id}`, { method: "PATCH", body: { items: body.items } }); delete S.edits[o.id]; } catch (_) {}
    }
    toast(e.message);
  }
  loadOrders();
}

async function replay(o) {
  if (o.audio_reference) {
    for (const id of o.audio_reference.split(",")) await Audio_.playUrl(`/audio/${id}`);
  } else {
    const lang = o.language || "hi";
    await Audio_.speak(o.transcript.split("  →  ").join(". "), lang, langInfo(lang).stt);
  }
}

// ---------------- owner questions ----------------
async function askOwner(text) {
  text = (text || "").trim();
  if (!text) return;
  setStatus("thinking");
  try {
    const r = await api("/api/ask", { method: "POST", body: { text, ui_lang: S.ui } });
    $("#askAnswer").hidden = false;
    $("#askAnswer").textContent = r.answer;
    setStatus("speaking");
    await Audio_.speak(r.answer, r.lang, langInfo(r.lang).stt);
  } catch (e) { toast(e.message); }
  setStatus("idle");
}

async function onAskMic() {
  if (Audio_.isRecording()) return Audio_.stop();
  try {
    setStatus("listening");
    const mode = sttMode();
    const res = await Audio_.start({ mode, sttLang: S.ui === "hi" ? "hi-IN" : "en-IN", onState: (st, p) => setStatus(st, p) });
    let text = res.text;
    if (res.wav && !res.silent) {
      setStatus("transcribing");
      text = (await api("/api/stt", { method: "POST", body: { audio_b64: await Audio_.blobToBase64(res.wav), language: "hinglish" } })).text;
    }
    setStatus("idle");
    if (!text) return toast(S.cfg.phrases[S.ui].didnt_hear);
    $("#askBox").value = text;
    askOwner(text);
  } catch (e) {
    setStatus("idle");
    toast(t({ blocked: "micBlocked", insecure: "micInsecure", unsupported: "micUnsupported", nomic: "micNone" }[e.kind] || "micOther"));
  }
}

// ---------------- catalog ----------------
function renderCatalog(addNew) {
  const list = $("#catalogList");
  if (!addNew) list.innerHTML = "";
  const items = addNew ? [{ id: null, name: "", unit: "kg", price: 0, in_stock: true, aliases: [] }] : S.catalog;
  items.forEach((it) => {
    const node = $("#itemEditTpl").content.firstElementChild.cloneNode(true);
    $$("[data-i18n]", node).forEach((el) => (el.textContent = t(el.dataset.i18n)));
    $(".f-name", node).value = it.name;
    $(".f-price", node).value = it.price;
    $(".f-unit", node).value = it.unit;
    $(".f-stock", node).checked = it.in_stock;
    $(".f-aliases", node).value = it.aliases.join(", ");
    if (!it.in_stock) node.classList.add("oos");
    $(".f-save", node).onclick = async () => {
      const body = { name: $(".f-name", node).value, unit: $(".f-unit", node).value, price: +$(".f-price", node).value,
        in_stock: $(".f-stock", node).checked, aliases: $(".f-aliases", node).value.split(",").map((s) => s.trim()).filter(Boolean) };
      if (!body.name) return toast(t("itemName") + "?");
      try {
        if (it.id) await api(`/api/catalog/${it.id}`, { method: "PUT", body });
        else await api("/api/catalog", { method: "POST", body });
        toast(t("savedOk"));
        loadCatalog();
      } catch (e) { toast(e.message); }
    };
    $(".f-del", node).onclick = async () => {
      if (!it.id) return node.remove();
      if (!window.confirm(t("confirmDelete"))) return;
      await api(`/api/catalog/${it.id}`, { method: "DELETE" });
      loadCatalog();
    };
    addNew ? list.prepend(node) : list.appendChild(node);
    if (addNew) $(".f-name", node).focus();
  });
}

init().catch((e) => toast("Could not start: " + e.message, 10000));
