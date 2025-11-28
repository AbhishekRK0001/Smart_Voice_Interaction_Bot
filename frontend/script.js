// frontend/script.js
// Minimal dependencies; target Edge browser.
// Config
const BACKEND_BASE = "http://127.0.0.1:8000";
const TRANSCRIPT_PREVIEW_MS = 700; // show transcript for this many ms before sending
const SENSITIVITY_MAP = {
  high: { silenceMs: 600 },
  medium: { silenceMs: 900 },
  low: { silenceMs: 1200 }
};

// UI elements
const micBtn = document.getElementById("micBtn");
const transcriptPreview = document.getElementById("transcriptPreview");
const messages = document.getElementById("messages");
const sensitivitySelect = document.getElementById("sensitivity");
const replayBtn = document.getElementById("replayBtn");
const settingsBtn = document.getElementById("settingsBtn");
const settingsPanel = document.getElementById("settingsPanel");
const closeSettings = document.getElementById("closeSettings");
const ttsToggle = document.getElementById("ttsToggle");
const voiceSelect = document.getElementById("voiceSelect");
const pushToTalkCheckbox = document.getElementById("pushToTalk");

let recognition = null;
let listening = false;
let latestReplyText = "";
let selectedVoice = null;
let silenceTimeoutId = null;
let transcriptTimer = null;
let finalTranscriptBuffer = "";
let useStreaming = false; // you may switch to true to use /stream endpoint
let pushToTalk = false;

// Setup SpeechRecognition
function initRecognition() {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) {
    transcriptPreview.textContent = "SpeechRecognition not supported in this browser.";
    micBtn.disabled = true;
    return;
  }
  recognition = new SpeechRecognition();
  recognition.continuous = false;
  recognition.interimResults = true;
  recognition.lang = 'en-US';

  recognition.onstart = () => {
    listening = true;
    micBtn.classList.add("listening");
    transcriptPreview.textContent = "Listening…";
  };
  recognition.onerror = (e) => {
    console.warn("STT error", e);
    listening = false;
    micBtn.classList.remove("listening");
    transcriptPreview.textContent = "Speech not recognized — try push-to-talk.";
  };
  recognition.onend = () => {
    listening = false;
    micBtn.classList.remove("listening");
    // If we have a final transcript buffer, show preview then send
    if (finalTranscriptBuffer) {
      showPreviewThenSend(finalTranscriptBuffer);
      finalTranscriptBuffer = "";
    } else {
      transcriptPreview.textContent = "Say something…";
    }
  };
  recognition.onresult = (event) => {
    let interim = "";
    let final = "";
    for (let i = event.resultIndex; i < event.results.length; ++i) {
      if (event.results[i].isFinal) final += event.results[i][0].transcript;
      else interim += event.results[i][0].transcript;
    }
    if (final) {
      finalTranscriptBuffer = final;
    }
    transcriptPreview.textContent = final || interim || "Listening…";
    // reset silence timer based on sensitivity
    resetSilenceTimer();
  };
}

// Silence timer handling based on sensitivity
function resetSilenceTimer() {
  clearTimeout(silenceTimeoutId);
  const sens = sensitivitySelect.value || "medium";
  const silenceMs = SENSITIVITY_MAP[sens].silenceMs;
  silenceTimeoutId = setTimeout(() => {
    // force stop recognition; onend will handle sending
    if (recognition && listening) recognition.stop();
  }, silenceMs + 300); // small buffer
}

// Start listening
function startListening() {
  if (!recognition) initRecognition();
  if (!recognition) return;
  finalTranscriptBuffer = "";
  recognition.start();
  // beep sound could be played here if assets exist
}

// Stop listening
function stopListening() {
  if (recognition && listening) recognition.stop();
}

// Show transcript briefly then send to backend
function showPreviewThenSend(text) {
  transcriptPreview.textContent = text;
  clearTimeout(transcriptTimer);
  transcriptTimer = setTimeout(() => {
    sendMessage(text);
    transcriptPreview.textContent = "Waiting for reply…";
  }, TRANSCRIPT_PREVIEW_MS);
}

// Append bubble helper
function appendBubble(text, who="assistant") {
  const el = document.createElement("div");
  el.className = "bubble " + (who === "user" ? "user" : "assistant");
  el.textContent = text;
  messages.appendChild(el);
  // auto-scroll to bottom
  messages.scrollTop = messages.scrollHeight;
  return el;
}

// Send message via POST /ask and play TTS
async function sendMessage(text) {
  appendBubble(text, "user");
  try {
    // play thinking ping if present
    // Use fetch
    const res = await fetch(BACKEND_BASE + "/ask", {
      method: "POST",
      headers: {"Content-Type":"application/json"},
      body: JSON.stringify({message: text})
    });
    if (!res.ok) {
      const err = await res.json().catch(()=>({detail:"Unknown error"}));
      appendBubble("Error: " + (err.detail || "Server error"));
      return;
    }
    const data = await res.json();
    const reply = data.reply || "(no reply)";
    latestReplyText = reply;
    appendBubble(reply, "assistant");
    // TTS
    if (ttsToggle.checked) speakText(reply);
  } catch (e) {
    appendBubble("Network error: " + e.message);
  }
}

// TTS helper
function speakText(text) {
  if (!window.speechSynthesis) return;
  const utter = new SpeechSynthesisUtterance(text);
  if (selectedVoice) utter.voice = selectedVoice;
  utter.rate = 1.0;
  utter.pitch = 1.0;
  window.speechSynthesis.cancel();
  window.speechSynthesis.speak(utter);
}

// Populate voices
function populateVoices() {
  const voices = window.speechSynthesis.getVoices();
  voiceSelect.innerHTML = "";
  voices.forEach((v, idx) => {
    const opt = document.createElement("option");
    opt.value = idx;
    opt.textContent = `${v.name} (${v.lang})${v.default ? " — default" : ""}`;
    voiceSelect.appendChild(opt);
  });
  if (voices.length > 0) {
    selectedVoice = voices[0];
  }
}

// Event listeners
micBtn.addEventListener("click", () => {
  if (pushToTalk) {
    // push-to-talk mode: toggle start/stop
    if (listening) stopListening(); else startListening();
    return;
  }
  if (!listening) startListening(); else stopListening();
});

sensitivitySelect.addEventListener("change", () => {
  resetSilenceTimer();
});

replayBtn.addEventListener("click", () => {
  if (latestReplyText) speakText(latestReplyText);
});

// Keyboard shortcuts: Space -> toggle mic, R -> replay, Esc -> cancel listening
document.addEventListener("keydown", (e) => {
  if (e.code === "Space") {
    e.preventDefault();
    if (pushToTalk) {
      // in pushToTalk, we treat keydown as hold
      startListening();
    } else {
      if (!listening) startListening(); else stopListening();
    }
  } else if (e.key.toLowerCase() === "r") {
    if (latestReplyText) speakText(latestReplyText);
  } else if (e.key === "Escape") {
    if (listening) stopListening();
  }
});

document.addEventListener("keyup", (e) => {
  if (e.code === "Space" && pushToTalk) {
    stopListening();
  }
});

// Settings UI
settingsBtn.addEventListener("click", () => {
  settingsPanel.classList.toggle("hidden");
});
closeSettings?.addEventListener("click", () => settingsPanel.classList.add("hidden"));
ttsToggle.addEventListener("change", () => { /* nothing else needed */ });
voiceSelect.addEventListener("change", () => {
  const voices = window.speechSynthesis.getVoices();
  const idx = parseInt(voiceSelect.value, 10);
  selectedVoice = voices[idx];
});
pushToTalkCheckbox.addEventListener("change", () => {
  pushToTalk = pushToTalkCheckbox.checked;
});

// Init voices (Edge may populate asynchronously)
window.speechSynthesis.onvoiceschanged = populateVoices;
populateVoices();
initRecognition();

