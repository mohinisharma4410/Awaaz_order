/* Awaaz audio: record → text, and text → voice.
 *
 * Speech-to-text, in order of preference:
 *   1. Wispr Flow API (server has WISPR_API_KEY): record with MediaRecorder, convert to
 *      16 kHz mono WAV in the browser, POST to /api/stt.
 *   2. Browser SpeechRecognition (Chrome/Edge/Android) in the chosen language.
 *   3. Text box (works with the Wispr Flow app's own dictation on phone or laptop).
 * Text-to-speech: /api/tts (gTTS) → browser speechSynthesis → text only.
 */
const Audio_ = (() => {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  const player = new Audio();
  let unlocked = false;

  // iOS/Safari only allow audio after a tap: play a silent clip on the first tap.
  function unlock() {
    if (unlocked) return;
    unlocked = true;
    player.src = "data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQAAAAA=";
    player.play().catch(() => {});
    if (window.speechSynthesis) speechSynthesis.cancel();
  }
  document.addEventListener("pointerdown", unlock, { once: true });

  // ---------- recording ----------
  let rec = null; // current session

  function micError(e) {
    if (e && (e.name === "NotAllowedError" || e.error === "not-allowed" || e.error === "service-not-allowed"))
      return "blocked";
    if (e && (e.name === "NotFoundError" || e.error === "audio-capture")) return "nomic";
    if (!window.isSecureContext) return "insecure";
    return "other";
  }

  /* start({mode:'wispr'|'browser', sttLang, onLevel}) → resolves {text, audioBlob, wav, silent} on stop */
  async function start({ mode, sttLang, onState }) {
    if (rec) return rec.promise;
    if (!window.isSecureContext) throw { kind: "insecure" };
    if (mode === "browser" && !SR) mode = "none";
    if (mode === "none") throw { kind: "unsupported" };

    const session = {};
    session.promise = new Promise((resolve, reject) => { session.resolve = resolve; session.reject = reject; });
    rec = session;

    if (mode === "wispr") {
      let stream;
      try { stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } }); }
      catch (e) { rec = null; throw { kind: micError(e) }; }
      const mr = new MediaRecorder(stream);
      const chunks = [];
      mr.ondataavailable = (ev) => ev.data.size && chunks.push(ev.data);
      mr.onstop = async () => {
        stream.getTracks().forEach((t) => t.stop());
        stopVad();
        const blob = new Blob(chunks, { type: mr.mimeType || "audio/webm" });
        onState && onState("transcribing");
        try {
          const { wav, rms, seconds } = await toWav16k(blob);
          session.resolve({ audioBlob: blob, wav, silent: rms < 0.004 || seconds < 0.4 });
        } catch (e) { session.reject({ kind: "decode" }); }
        rec = null;
      };
      session.stop = () => mr.state !== "inactive" && mr.stop();
      const stopVad = autoStopOnSilence(stream, () => session.stop());
      mr.start(250);
      return session.promise;
    }

    // Browser SpeechRecognition (no audio file is kept in this mode).
    const r = new SR();
    r.lang = sttLang || "hi-IN";
    r.interimResults = true;
    r.continuous = false;
    r.maxAlternatives = 1;
    let finalText = "", lastInterim = "", failed = null;
    r.onresult = (ev) => {
      let interim = "";
      for (let i = ev.resultIndex; i < ev.results.length; i++) {
        if (ev.results[i].isFinal) finalText += ev.results[i][0].transcript + " ";
        else interim += ev.results[i][0].transcript;
      }
      lastInterim = interim;
      onState && onState("listening", (finalText + interim).trim());
    };
    r.onerror = (ev) => { if (ev.error !== "no-speech" && ev.error !== "aborted") failed = ev; };
    r.onend = () => {
      rec = null;
      if (failed) return session.reject({ kind: micError(failed) });
      const text = (finalText || lastInterim).trim();
      session.resolve({ text, silent: !text });
    };
    session.stop = () => { try { r.stop(); } catch (e) {} };
    try { r.start(); } catch (e) { rec = null; throw { kind: micError(e) }; }
    return session.promise;
  }

  function stop() { rec && rec.stop && rec.stop(); }
  function isRecording() { return !!rec; }

  // Stop by itself after ~1.6 s of quiet once the person has spoken (max 25 s).
  function autoStopOnSilence(stream, onSilence) {
    const Ctx = window.AudioContext || window.webkitAudioContext;
    const ctx = new Ctx();
    const src = ctx.createMediaStreamSource(stream);
    const an = ctx.createAnalyser();
    an.fftSize = 1024;
    src.connect(an);
    const buf = new Float32Array(an.fftSize);
    let spoke = false, quietSince = performance.now(), started = performance.now(), timer;
    const tick = () => {
      an.getFloatTimeDomainData(buf);
      let sum = 0;
      for (const v of buf) sum += v * v;
      const rms = Math.sqrt(sum / buf.length);
      const now = performance.now();
      if (rms > 0.02) { spoke = true; quietSince = now; }
      if ((spoke && now - quietSince > 1600) || now - started > 25000 || (!spoke && now - started > 8000)) return onSilence();
      timer = requestAnimationFrame(tick);
    };
    timer = requestAnimationFrame(tick);
    return () => { cancelAnimationFrame(timer); ctx.close().catch(() => {}); };
  }

  // Any browser-decodable audio → 16 kHz mono 16-bit WAV (what Wispr Flow expects).
  async function toWav16k(blob) {
    const Ctx = window.AudioContext || window.webkitAudioContext;
    const ctx = new Ctx();
    const decoded = await ctx.decodeAudioData(await blob.arrayBuffer());
    ctx.close().catch(() => {});
    const length = Math.max(1, Math.ceil(decoded.duration * 16000));
    const off = new OfflineAudioContext(1, length, 16000);
    const src = off.createBufferSource();
    src.buffer = decoded;
    src.connect(off.destination);
    src.start();
    const samples = (await off.startRendering()).getChannelData(0);
    let sum = 0;
    for (const v of samples) sum += v * v;
    const rms = Math.sqrt(sum / samples.length);
    return { wav: encodeWav(samples, 16000), rms, seconds: decoded.duration };
  }

  function encodeWav(samples, rate) {
    const buf = new ArrayBuffer(44 + samples.length * 2);
    const v = new DataView(buf);
    const w = (o, s) => [...s].forEach((c, i) => v.setUint8(o + i, c.charCodeAt(0)));
    w(0, "RIFF"); v.setUint32(4, 36 + samples.length * 2, true); w(8, "WAVE"); w(12, "fmt ");
    v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, 1, true);
    v.setUint32(24, rate, true); v.setUint32(28, rate * 2, true); v.setUint16(32, 2, true);
    v.setUint16(34, 16, true); w(36, "data"); v.setUint32(40, samples.length * 2, true);
    for (let i = 0; i < samples.length; i++) {
      const s = Math.max(-1, Math.min(1, samples[i]));
      v.setInt16(44 + i * 2, s < 0 ? s * 0x8000 : s * 0x7fff, true);
    }
    return new Blob([buf], { type: "audio/wav" });
  }

  function blobToBase64(blob) {
    return new Promise((res) => {
      const fr = new FileReader();
      fr.onload = () => res(fr.result.split(",")[1]);
      fr.readAsDataURL(blob);
    });
  }

  // ---------- speaking ----------
  function speak(text, langCode, sttLang) {
    if (!text) return Promise.resolve();
    return new Promise(async (resolve) => {
      try {
        const r = await fetch(`/api/tts?lang=${encodeURIComponent(langCode)}&text=${encodeURIComponent(text)}`);
        if (!r.ok) throw new Error("tts " + r.status);
        const url = URL.createObjectURL(await r.blob());
        player.src = url;
        player.onended = player.onerror = () => { URL.revokeObjectURL(url); resolve(); };
        await player.play();
        return;
      } catch (e) { /* fall through to the browser voice */ }
      if (!window.speechSynthesis) return resolve();
      const u = new SpeechSynthesisUtterance(text);
      u.lang = sttLang || "hi-IN";
      const v = speechSynthesis.getVoices().find((x) => x.lang && x.lang.toLowerCase().startsWith(u.lang.slice(0, 2).toLowerCase()));
      if (v) u.voice = v;
      u.onend = u.onerror = () => resolve();
      speechSynthesis.speak(u);
      setTimeout(resolve, 15000);
    });
  }

  function stopSpeaking() {
    player.pause();
    if (window.speechSynthesis) speechSynthesis.cancel();
  }

  function playUrl(url) {
    return new Promise((resolve) => {
      player.src = url;
      player.onended = player.onerror = () => resolve();
      player.play().catch(() => resolve());
    });
  }

  return { start, stop, isRecording, speak, stopSpeaking, playUrl, toWav16k, blobToBase64,
           hasBrowserSTT: !!SR };
})();
