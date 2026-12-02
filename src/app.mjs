import { CATALOG, recommend, reply, risk, summarize } from "./core.mjs";

const $ = id => document.getElementById(id);
const all = selector => [...document.querySelectorAll(selector)];
let mode = "C";
let accepted = false;
let recorded = false;
let rows = [];
let active = false;
let epoch = 0;
let utterance = null;
let recognition = null;
let mediaRecorder = null;
let mediaStream = null;
let audioChunks = [];
let discardRecording = false;
let recordingTimer = null;
let transcriptionController = null;
let modelController = null;
let chatHistory = [];
let eventResults = [];
let localModelConnected = false;

const prefs = () => ({
  interests: $("interests").value,
  format: $("format").value,
  size: $("size").value,
  budget: $("budget").value,
});
const rating = id => $(id).value ? Number($(id).value) : null;

function el(tag, text, className) {
  const node = document.createElement(tag);
  if (text != null) node.textContent = text;
  if (className) node.className = className;
  return node;
}

const featureStylesheet = el("link");
featureStylesheet.rel = "stylesheet";
featureStylesheet.href = "./src/features.css";
document.head.append(featureStylesheet);

function addMessage(text, kind = "") {
  const node = el("div", text, "message " + kind);
  $("messages").append(node);
  $("messages").scrollTop = $("messages").scrollHeight;
}

function releaseMicrophone() {
  if (recordingTimer) clearTimeout(recordingTimer);
  recordingTimer = null;
  for (const track of mediaStream?.getTracks() ?? []) track.stop();
  mediaStream = null;
}

function halt() {
  epoch++;
  modelController?.abort();
  modelController = null;
  transcriptionController?.abort();
  transcriptionController = null;
  const oldRecognition = recognition;
  recognition = null;
  try { oldRecognition?.abort(); } catch {}
  if (mediaRecorder && mediaRecorder.state !== "inactive") {
    discardRecording = true;
    try { mediaRecorder.stop(); } catch {}
  } else {
    releaseMicrophone();
  }
  utterance = null;
  window.speechSynthesis?.cancel();
  $("avatar").classList.remove("speaking", "listening");
  $("avatar-status").textContent = "Lucy live session · start below";
  $("mic").textContent = "🎙️ Speak a message";
  $("mic").setAttribute("aria-pressed", "false");
}

function speak(text) {
  if (mode !== "C" || !$("speak").checked || !("speechSynthesis" in window)
      || !("SpeechSynthesisUtterance" in window)) return;
  halt();
  const generation = epoch;
  const speech = new SpeechSynthesisUtterance(text);
  utterance = speech;
  speech.lang = "en-GB";
  speech.rate = 0.92;
  speech.onstart = () => {
    if (generation !== epoch) return;
    $("avatar").classList.add("speaking");
    $("avatar-status").textContent = "Speaking";
  };
  const done = () => {
    if (generation !== epoch) return;
    utterance = null;
    $("avatar").classList.remove("speaking");
    $("avatar-status").textContent = "Lucy live session · start below";
  };
  speech.onend = done;
  speech.onerror = () => {
    done();
    if (generation === epoch) $("voice-status").textContent = "Audio unavailable. Read the reply instead.";
  };
  window.speechSynthesis.speak(speech);
}

function showResults(results, ranked) {
  const target = $("results");
  target.replaceChildren();
  if (!results.length) {
    target.append(el("p", "No illustrative activities match these filters."));
    return;
  }
  for (const item of results) {
    const card = el("article", null, "activity");
    card.dataset.searchTitle = item.title;
    card.append(
      el("h3", item.title),
      el("p", item.description),
      el("span", `${item.format} · ${item.size} group · £${item.cost}`, "muted"),
    );
    if (ranked) {
      const matchText = item.score > 0
        ? `Cosine similarity ${item.score.toFixed(3)} · Matched: ${item.matches.join(", ")}`
        : "No keyword match · general suggestion";
      card.append(el("span", matchText, "score"));
    }
    card.append(
      el("p", "Search for real listings related to this example. HumanBridge does not verify external results.", "muted"),
      makeSearchLinks(item.title, $("event-city")?.value.trim() ?? ""),
    );
    const button = el("button", "Select this example", "secondary");
    button.type = "button";
    button.onclick = () => {
      if (recorded) return;
      accepted = true;
      $("next-step").textContent = `Selected: ${item.title}. This is an invented research example, not a real event listing.`;
    };
    card.append(button);
    target.append(card);
  }
}

function slug(value) {
  return value.toLowerCase().trim().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
}

function makeSearchLinks(keyword, city) {
  const query = `${keyword} events${city ? ` in ${city}` : ""}`;
  const links = [
    ["Google Events", `https://www.google.com/search?tbm=ev&q=${encodeURIComponent(query)}`],
    ["Eventbrite search", city
      ? `https://www.eventbrite.com/d/${slug(city)}/${slug(keyword)}-events/`
      : `https://www.google.com/search?q=${encodeURIComponent(`site:eventbrite.com ${query}`)}`],
    ["Meetup search", `https://www.meetup.com/find/?keywords=${encodeURIComponent(keyword)}${city ? `&location=${encodeURIComponent(city)}` : ""}`],
  ];
  const wrapper = el("div", null, "event-search-links");
  for (const [label, href] of links) {
    const link = el("a", label);
    link.href = href;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    wrapper.append(link);
  }
  return wrapper;
}

function refreshActivitySearchLinks(city) {
  for (const card of all(".activity[data-search-title]")) {
    const links = card.querySelector(".event-search-links");
    if (links) links.replaceWith(makeSearchLinks(card.dataset.searchTitle, city));
  }
}

function formatEventDate(value) {
  if (!value.includes("T")) return value;
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString(undefined, {
    dateStyle: "medium",
    timeStyle: value.includes("T") ? "short" : undefined,
  });
}

function renderEvents(items, keyword, city, note = "") {
  const target = $("event-results");
  target.replaceChildren();
  eventResults = items;
  if (note) target.append(el("p", note, "muted"));
  if (items.length) {
    target.append(el("p", "Current listings from Ticketmaster Discovery. Check the organiser’s page for changes, accessibility, cost and availability.", "muted"));
    for (const item of items) {
      const card = el("article", null, "activity real-event");
      card.append(el("h3", item.title));
      card.append(el("p", [formatEventDate(item.date), item.venue, [item.city, item.country].filter(Boolean).join(", ")].filter(Boolean).join(" · ")));
      if (item.price) card.append(el("span", item.price, "muted"));
      card.append(el("span", item.source, "score"));
      const link = el("a", "View event listing →");
      link.href = item.url;
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      card.append(link);
      target.append(card);
    }
  }
  target.append(makeSearchLinks(keyword, city));
}

function buildEventFinder() {
  const panel = el("section", null, "event-finder");
  panel.append(el("p", "02 / REAL WORLD", "eyebrow"));
  panel.append(el("h3", "Find real events"));
  panel.append(el("p", "Use a city or region, not a street address. A Ticketmaster search returns current listings with direct event links when its free API key is configured."));

  const cityLabel = el("label", "City or region");
  cityLabel.htmlFor = "event-city";
  const city = el("input");
  city.id = "event-city";
  city.maxLength = 100;
  city.placeholder = "e.g. Manchester";
  city.autocomplete = "off";
  city.addEventListener("input", () => refreshActivitySearchLinks(city.value.trim()));
  panel.append(cityLabel, city);

  const countryLabel = el("label", "Country");
  countryLabel.htmlFor = "event-country";
  const country = el("select");
  country.id = "event-country";
  const countries = [["", "Choose country"], ["GB", "United Kingdom"], ["IE", "Ireland"], ["US", "United States"], ["CA", "Canada"], ["AU", "Australia"], ["NZ", "New Zealand"], ["DE", "Germany"], ["FR", "France"], ["NL", "Netherlands"], ["ES", "Spain"]];
  for (const [code, name] of countries) {
    const option = el("option", name);
    option.value = code;
    country.append(option);
  }
  panel.append(countryLabel, country);

  const button = el("button", "Find real events");
  button.id = "find-events";
  button.type = "button";
  const status = el("p", "Your interest and city are sent to HumanBridge only when you search. If Ticketmaster is configured, the query is forwarded there; otherwise no provider is contacted until you click an external search link. HumanBridge does not store the request.", "muted");
  status.id = "event-status";
  const results = el("div", null, "event-results");
  results.id = "event-results";
  results.setAttribute("aria-live", "polite");
  panel.append(button, status, results);
  $("lab").querySelector(".layout").insertAdjacentElement("afterend", panel);

  button.onclick = async () => {
    const keyword = $("interests").value.trim();
    const selectedCity = city.value.trim();
    const countryCode = country.value;
    if (!keyword || !selectedCity || !countryCode) {
      status.textContent = "Enter an interest, city or region, and country.";
      return;
    }
    button.disabled = true;
    status.textContent = "Checking current event listings…";
    try {
      const response = await fetch("/api/events", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ keyword, city: selectedCity, countryCode }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Event search is unavailable.");
      if (!data.configured) {
        renderEvents([], keyword, selectedCity, "Ticketmaster API is not configured here. These links open current third-party search results; HumanBridge has not verified individual listings.");
        status.textContent = "Search links are ready. Add a server-side Ticketmaster API key to show direct event cards.";
      } else {
        const checkedAt = data.fetchedAt ? `Fetched ${formatEventDate(data.fetchedAt)}. ` : "";
        renderEvents(data.events || [], keyword, selectedCity,
          data.events?.length ? checkedAt : "No matching current listings were returned. Try a broader interest or nearby city.");
        status.textContent = `${data.events?.length ?? 0} current listing(s) returned. Confirm details with the organiser.`;
      }
    } catch (error) {
      renderEvents([], keyword, selectedCity, `${error.message} Use the external search links; HumanBridge has not verified their results.`);
      status.textContent = "Live event lookup failed. External search links are available below.";
    } finally {
      button.disabled = false;
    }
  };
  return panel;
}

function buildLocalModelPanel() {
  const panel = el("section", null, "local-model-panel");
  panel.append(el("p", "LOCAL AI · OPTIONAL", "eyebrow"));
  panel.append(el("h3", "Connect a model on this device"));
  panel.append(el("p", "This connects directly to Ollama on your computer. Questions stay in this page and are sent to the local model only after you connect. No chat history is saved."));

  const addressLabel = el("label", "Local Ollama address");
  addressLabel.htmlFor = "ollama-address";
  const address = el("input");
  address.id = "ollama-address";
  address.value = "http://127.0.0.1:11434";
  address.inputMode = "url";

  const connect = el("button", "Connect local model", "secondary");
  connect.id = "ollama-connect";
  connect.type = "button";
  const modelLabel = el("label", "Installed model");
  modelLabel.htmlFor = "ollama-model";
  const model = el("select");
  model.id = "ollama-model";
  model.disabled = true;
  const firstOption = el("option", "Connect Ollama to list models");
  firstOption.value = "";
  model.append(firstOption);
  const status = el("p", "Not connected. Free-form questions need a running local model.", "muted");
  status.id = "model-status";
  panel.hidden = true;
  panel.append(addressLabel, address, connect, modelLabel, model, status);
  $("conversation").insertAdjacentElement("beforebegin", panel);
  const previewButton = el("button", "D · Local AI preview (outside study)");
  previewButton.type = "button";
  previewButton.dataset.mode = "D";
  previewButton.setAttribute("aria-pressed", "false");
  $("lab").querySelector(".modes").append(previewButton);

  function baseUrl() {
    const url = new URL(address.value.trim());
    const hostname = url.hostname.toLowerCase().replace(/^\[|\]$/g, "");
    if (!(["127.0.0.1", "localhost", "::1"].includes(hostname))
        || !["http:", "https:"].includes(url.protocol)
        || url.username || url.password || url.search || url.hash) {
      throw new Error("Use a local Ollama address such as http://127.0.0.1:11434.");
    }
    return url.origin;
  }

  connect.onclick = async () => {
    connect.disabled = true;
    localModelConnected = false;
    model.disabled = true;
    status.textContent = "Checking local Ollama…";
    try {
      const base = baseUrl();
      const response = await fetch(`${base}/api/tags`, { cache: "no-store" });
      if (!response.ok) throw new Error("Ollama did not respond. Start Ollama and try again.");
      const data = await response.json();
      const models = (Array.isArray(data.models) ? data.models : [])
        .filter(item => item && typeof item.name === "string" && !/(:cloud|-cloud)$/i.test(item.name));
      model.replaceChildren();
      for (const item of models) {
        const option = el("option", item.name);
        option.value = item.name;
        model.append(option);
      }
      if (!models.length) throw new Error("No local models are installed. Pull a model in Ollama, then retry.");
      const preferred = models.find(item => item.name === "qwen3:8b") || models[0];
      model.value = preferred.name;
      model.disabled = false;
      localModelConnected = true;
      status.textContent = `Connected to local Ollama · ${models.length} installed model(s).`;
    } catch (error) {
      status.textContent = `${error.message} If using the hosted page, allow its exact origin in OLLAMA_ORIGINS; do not use a wildcard.`;
    } finally {
      connect.disabled = false;
    }
  };

  return { panel, baseUrl, model, status };
}

const localModel = buildLocalModelPanel();
const eventFinder = buildEventFinder();
const lucyFrame = $("avatar").querySelector("iframe");
lucyFrame.addEventListener("load", () => {
  const fitFrame = () => {
    try {
      const height = lucyFrame.contentDocument.documentElement.scrollHeight;
      if (height) lucyFrame.style.height = `${Math.min(1250, Math.max(620, height))}px`;
    } catch {
      // Keep the fixed CSS height if the frame is ever served cross-origin.
    }
  };
  fitFrame();
  if (window.ResizeObserver && lucyFrame.contentDocument?.documentElement) {
    new ResizeObserver(fitFrame).observe(lucyFrame.contentDocument.documentElement);
  }
});

const consentText = [...$("consent").closest("label").childNodes]
  .find(node => node.nodeType === Node.TEXT_NODE);
if (consentText) consentText.textContent = " I agree to use fictional messages and not enter names or health details. Event searches send my chosen interest and city or region to HumanBridge, which may forward it to a configured provider. The optional local AI preview sends chat to Ollama on this device.";
const gateDescription = document.querySelector("#gate > p");
if (gateDescription) gateDescription.textContent = "No camera or account is needed. The A/B/C study conditions keep their original rule-based assistant. The separate local AI preview sends questions to Ollama on this device only after you connect it. Event searches send your chosen interest and coarse location to HumanBridge; a configured provider receives them, otherwise they leave only if you click an external search link. Microphone audio is sent only to the configured speech service after recording stops; recordings are not saved by this app.";
const voiceDisclosure = el("p", "Audio is captured only after you press the microphone button. Local Whisper processes it after you stop; browser speech recognition may use your browser’s speech provider.", "muted");
$("voice").append(voiceDisclosure);

function eventContext() {
  if (!eventResults.length) return "No verified event results are available in this chat.";
  return "Current event listings returned by Ticketmaster Discovery. Use only these facts when discussing specific events; links are included. "
    + JSON.stringify(eventResults.slice(0, 8));
}

const SYSTEM_PROMPT = "You are Bridge, a clearly identified AI research assistant whose purpose is to help people take small steps toward real human connection. Answer the user's actual question directly and conversationally. Do not present yourself as a friend, partner, therapist, or emergency service. Never encourage dependence on AI. Do not invent real events, dates, availability, prices, organisers, or links. If asked about current events, use only the supplied event listing data and suggest the event finder when none is supplied. These are fictional research-demo inputs; do not ask for identifying or health information. Keep replies concise. If someone describes immediate danger or self-harm, encourage emergency help and a trusted person; do not attempt diagnosis.";

async function askLocalModel(text) {
  if (!localModelConnected) {
    localModel.status.textContent = "Connect a local Ollama model above to answer free-form questions. The activity recommender remains available.";
    addMessage("The local AI is not connected yet. Connect a model above to ask free-form questions, or use Explore activities for the explainable research examples.");
    return;
  }
  const messages = [
    { role: "system", content: `${SYSTEM_PROMPT}\n\n${eventContext()}` },
    ...chatHistory.slice(-10),
    { role: "user", content: text },
  ];
  const generation = epoch;
  const controller = new AbortController();
  modelController = controller;
  const timeout = setTimeout(() => controller.abort(), 120_000);
  const pending = el("div", "Local model is generating a reply…", "message local-ai-pending");
  pending.setAttribute("role", "status");
  $("messages").append(pending);
  $("messages").scrollTop = $("messages").scrollHeight;
  try {
    const response = await fetch(`${localModel.baseUrl()}/api/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        model: localModel.model.value,
        messages,
        stream: false,
        think: false,
        keep_alive: "5m",
        options: { temperature: 0.45, num_predict: 320 },
      }),
      signal: controller.signal,
    });
    const data = await response.json();
    if (generation !== epoch) {
      pending.remove();
      return;
    }
    if (!response.ok) throw new Error(data.error || "The local model request failed.");
    const answer = data.message?.content;
    if (typeof answer !== "string" || !answer.trim()) throw new Error("The local model returned no text.");
    const cleanAnswer = answer.trim().slice(0, 5000);
    chatHistory.push({ role: "user", content: text }, { role: "assistant", content: cleanAnswer });
    chatHistory = chatHistory.slice(-12);
    pending.remove();
    addMessage(cleanAnswer);
    localModel.status.textContent = `Answered by local model ${localModel.model.value}. No conversation history is saved by this page.`;
    speak(cleanAnswer);
  } catch (error) {
    if (generation !== epoch) {
      pending.remove();
      return;
    }
    const detail = error.name === "AbortError"
      ? "The model took too long. Try a smaller local model."
      : `${error.message} Check Ollama is running and this site's exact origin is allowed.`;
    pending.textContent = detail;
    pending.classList.add("muted");
    localModel.status.textContent = detail;
  } finally {
    clearTimeout(timeout);
    if (modelController === controller) modelController = null;
  }
}

function explore() {
  if (!active || recorded) return;
  $("next-step").textContent = "";
  const p = prefs();
  if (mode === "A") {
    showResults(CATALOG.filter(item =>
      (p.format === "any" || item.format === p.format)
      && (p.size === "any" || item.size === p.size)
      && (p.budget === "any" || item.cost <= Number(p.budget))), false);
  } else {
    showResults(recommend(p.interests, p).slice(0, 3), true);
  }
}

function setMode(next) {
  if (!active) return;
  halt();
  mode = next;
  accepted = false;
  recorded = false;
  chatHistory = [];
  $("record").disabled = false;
  $("record-status").textContent = "";
  $("before").value = "";
  $("after").value = "";
  $("message").value = "";
  $("messages").replaceChildren();
  $("results").replaceChildren();
  $("next-step").textContent = "";
  $("voice-status").textContent = "";
  all("[data-mode]").forEach(button => button.setAttribute("aria-pressed", String(button.dataset.mode === mode)));
  $("condition").textContent = mode === "D" ? "OPTIONAL PREVIEW · NOT A RESEARCH CONDITION" : `02 / CONDITION ${mode}`;
  $("mode-title").textContent = ({ A: "Activity directory", B: "Text assistant", C: "Meet Lucy", D: "Local AI preview" })[mode];
  $("avatar").hidden = mode !== "C";
  $("voice").hidden = mode !== "C";
  $("conversation").hidden = mode === "A";
  $("directory").hidden = mode !== "A";
  localModel.panel.hidden = mode !== "D";
  eventFinder.hidden = false;
  $("message").disabled = false;
  $("chat").querySelector("button").disabled = false;
  $("apply").disabled = false;
  $("mic").disabled = mode !== "C";
  if (mode === "D") {
    $("record").disabled = true;
    $("record-status").textContent = "This local AI preview is outside the A/B/C study and is not recorded.";
    addMessage("Hi, I'm Bridge in the optional local AI preview. Connect Ollama above to ask free-form questions. This mode is not part of the research conditions.");
  } else if (mode !== "A") addMessage("Hi, I'm Bridge, a fictional AI research assistant. Tell me about an interest, or explore activities using the filters.");
  else explore();
}

async function chat(text) {
  if (!active || mode === "A" || recorded || !text.trim()) return;
  halt();
  const message = text.trim().slice(0, 500);
  addMessage(message, "user");
  $("next-step").textContent = "";

  if (risk(message) || reply(message, prefs()).kind === "boundary") {
    const safe = reply(message, prefs());
    addMessage(safe.text, safe.kind === "support" ? "support" : "");
    showResults([], false);
    accepted = false;
    return;
  }
  if (mode === "D") {
    await askLocalModel(message);
    return;
  }
  const out = reply(message, prefs());
  addMessage(out.text);
  showResults(out.results, true);
  speak(out.text);
}

function startBrowserSpeechRecognition(Speech) {
  try {
    halt();
    const generation = epoch;
    const instance = new Speech();
    recognition = instance;
    instance.lang = "en-GB";
    instance.continuous = false;
    instance.interimResults = false;
    instance.onstart = () => {
      if (generation !== epoch) return;
      $("avatar").classList.add("listening");
      $("avatar-status").textContent = "Listening";
      $("voice-status").textContent = "Speak a fictional message. Review the transcript before sending. Browser speech recognition may use your browser's speech service.";
    };
    instance.onresult = event => {
      if (generation !== epoch) return;
      $("message").value = String(event.results[0][0].transcript).slice(0, 500);
      $("message").focus();
      $("voice-status").textContent = "Transcript ready. Review it, then press Send.";
    };
    instance.onerror = () => {
      if (generation === epoch) $("voice-status").textContent = "Browser speech recognition failed. Set up local Whisper for Brave or type your message instead.";
    };
    instance.onend = () => {
      if (generation !== epoch) return;
      recognition = null;
      $("avatar").classList.remove("listening");
      $("avatar-status").textContent = "Lucy live session · start below";
    };
    instance.start();
  } catch {
    $("voice-status").textContent = "Microphone could not start. Check browser permission or use local Whisper.";
  }
}

async function startRecording() {
  const Speech = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
    if (Speech) return startBrowserSpeechRecognition(Speech);
    $("voice-status").textContent = "This browser cannot record audio. Type your message or open the local demo in a supported browser.";
    return;
  }

  const generation = ++epoch;
  $("mic").disabled = true;
  $("voice-status").textContent = "Requesting microphone permission…";
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    if (generation !== epoch) {
      for (const track of stream.getTracks()) track.stop();
      return;
    }
    mediaStream = stream;
    const statusResponse = await fetch("/api/transcribe", { cache: "no-store" });
    const statusData = await statusResponse.json();
    if (!statusResponse.ok || !statusData.configured) {
      releaseMicrophone();
      if (Speech) {
        $("mic").disabled = false;
        startBrowserSpeechRecognition(Speech);
      } else {
        $("voice-status").textContent = "Microphone permission works, but local speech recognition is not configured. Install the optional local Whisper setup; no recording was sent.";
        $("mic").disabled = false;
      }
      return;
    }

    audioChunks = [];
    discardRecording = false;
    const mimeType = ["audio/webm;codecs=opus", "audio/webm", "audio/ogg;codecs=opus", "audio/mp4"]
      .find(type => MediaRecorder.isTypeSupported(type));
    mediaRecorder = mimeType ? new MediaRecorder(stream, { mimeType }) : new MediaRecorder(stream);
    const activeRecorder = mediaRecorder;
    activeRecorder.ondataavailable = event => {
      if (event.data.size) audioChunks.push(event.data);
    };
    activeRecorder.onerror = () => {
      $("voice-status").textContent = "Microphone recording failed. Type your message instead.";
      releaseMicrophone();
      $("mic").disabled = false;
    };
    activeRecorder.onstop = async () => {
      const shouldDiscard = discardRecording;
      discardRecording = false;
      releaseMicrophone();
      $("avatar").classList.remove("listening");
        $("avatar-status").textContent = "Lucy live session · start below";
      $("mic").textContent = "🎙️ Speak a message";
      $("mic").setAttribute("aria-pressed", "false");
      $("mic").disabled = false;
      if (shouldDiscard) return;
      const blob = new Blob(audioChunks, { type: activeRecorder.mimeType || "audio/webm" });
      audioChunks = [];
      if (!blob.size) {
        $("voice-status").textContent = "No audio was captured. Try again or type your message.";
        return;
      }
      $("voice-status").textContent = "Transcribing with the configured speech service…";
      const controller = new AbortController();
      transcriptionController = controller;
      try {
        const response = await fetch("/api/transcribe", {
          method: "POST",
          headers: { "Content-Type": blob.type || "audio/webm" },
          body: blob,
          signal: controller.signal,
        });
        const data = await response.json();
        if (generation !== epoch) return;
        if (!response.ok) throw new Error(data.detail || "Speech transcription failed.");
        if (!data.text?.trim()) throw new Error("No speech was recognised. Try again or type your message.");
        $("message").value = data.text.slice(0, 500);
        $("message").focus();
        $("voice-status").textContent = "Transcript ready. Review it, then press Send. The recording was not saved by this app.";
      } catch (error) {
        if (generation !== epoch) return;
        $("voice-status").textContent = `${error.message} The app does not keep the recording.`;
      } finally {
        if (transcriptionController === controller) transcriptionController = null;
      }
    };
    activeRecorder.start();
    $("mic").disabled = false;
    $("mic").textContent = "Stop and transcribe";
    $("mic").setAttribute("aria-pressed", "true");
    $("avatar").classList.add("listening");
    $("avatar-status").textContent = "Listening";
    $("voice-status").textContent = "Recording · maximum 30 seconds. Press Stop and transcribe when finished.";
    recordingTimer = setTimeout(() => {
      if (activeRecorder.state !== "inactive") activeRecorder.stop();
    }, 30_000);
  } catch (error) {
    releaseMicrophone();
    $("mic").disabled = false;
    $("voice-status").textContent = error.name === "NotAllowedError"
      ? "Microphone permission was denied. Allow microphone access for this site, then retry."
      : "Microphone unavailable. Check the browser permission and try again.";
  }
}

$("consent").onchange = () => $("start").disabled = !$("consent").checked;
$("start").onclick = () => {
  if (!$("consent").checked) return;
  active = true;
  $("gate").hidden = true;
  $("lab").hidden = false;
  setMode("C");
  renderMetrics();
};
all("[data-mode]").forEach(button => button.onclick = () => setMode(button.dataset.mode));
$("random").onclick = () => setMode(["A", "B", "C"][Math.floor(Math.random() * 3)]);
$("apply").onclick = explore;
$("chat").onsubmit = event => {
  event.preventDefault();
  const value = $("message").value;
  $("message").value = "";
  chat(value);
};
$("mic").textContent = "🎙️ Speak a message";
$("mic").onclick = () => {
  if (!active || mode !== "C" || recorded) return;
  if (mediaRecorder?.state === "recording") mediaRecorder.stop();
  else startRecording();
};
$("stop").onclick = halt;
$("speak").onchange = () => { if (!$("speak").checked) halt(); };

function renderMetrics() {
  const target = $("metrics");
  target.replaceChildren();
  for (const data of summarize(rows)) {
    const card = el("div", null, "metric");
    card.append(
      el("span", `Condition ${data.group}`),
      el("strong", String(data.n)),
      el("p", `Demo records · ${data.accepted} selected`),
      el("p", `Paired: ${data.paired} · Mean change: ${data.meanChange === null ? "—" : data.meanChange.toFixed(2)}`),
    );
    target.append(card);
  }
}

$("record").onclick = () => {
  if (!active || recorded || mode === "D") return;
  rows.push({ group: mode, before: rating("before"), after: rating("after"), accepted, source: "demo-session" });
  recorded = true;
  halt();
  $("record").disabled = true;
  $("message").disabled = true;
  $("chat").querySelector("button").disabled = true;
  $("apply").disabled = true;
  $("mic").disabled = true;
  $("record-status").textContent = "Fictional session recorded in memory. Select a condition to start a new one.";
  eventFinder.hidden = false;
  renderMetrics();
};

$("seed").onclick = () => {
  rows = rows.filter(row => row.source !== "synthetic-example");
  for (const group of ["A", "B", "C"]) {
    for (let index = 0; index < 4; index++) {
      rows.push({ group, before: 3 + index % 2, after: 3 + index % 2 - (index % 2), accepted: index % 2 === 0, source: "synthetic-example" });
    }
  }
  renderMetrics();
};

$("export").onclick = () => {
  const csv = ["source,group,before,after,accepted", ...rows.map(row => [row.source, row.group, row.before ?? "", row.after ?? "", row.accepted].join(","))].join("\n");
  const url = URL.createObjectURL(new Blob([csv], { type: "text/csv" }));
  const link = el("a");
  link.href = url;
  link.download = "humanbridge-fictional-demo.csv";
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
};

$("reset").onclick = () => {
  halt();
  active = false;
  rows = [];
  eventResults = [];
  chatHistory = [];
  accepted = false;
  recorded = false;
  $("messages").replaceChildren();
  $("results").replaceChildren();
  $("event-results").replaceChildren();
  eventFinder.hidden = true;
  $("next-step").textContent = "";
  $("record-status").textContent = "";
  $("voice-status").textContent = "";
  $("message").value = "";
  $("interests").value = "art, walking";
  $("event-city").value = "";
  $("event-country").value = "";
  for (const id of ["format", "size", "budget"]) $(id).value = "any";
  $("before").value = "";
  $("after").value = "";
  $("speak").checked = false;
  $("consent").checked = false;
  $("start").disabled = true;
  $("lab").hidden = true;
  $("gate").hidden = false;
  renderMetrics();
  $("consent").focus();
};

window.addEventListener("pagehide", halt);
