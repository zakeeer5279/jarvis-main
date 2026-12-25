const $ = (id) => document.getElementById(id);
const response = $("response");
const connection = $("connection");

function setResponse(message) { response.textContent = message; }

async function refreshStatus() {
  try {
    const res = await fetch("/api/status", { cache: "no-store" });
    if (!res.ok) throw new Error("Bridge unavailable");
    const data = await res.json();
    $("cpu").textContent = Math.round(data.cpu) + "%";
    $("memory").textContent = Math.round(data.memory) + "%";
    $("cpuBar").style.width = data.cpu + "%";
    $("memoryBar").style.width = data.memory + "%";
    $("battery").textContent = data.battery === null ? "N/A" : data.battery + "%";
    $("batteryBar").style.width = (data.battery ?? 0) + "%";
    $("pythonVersion").textContent = "Python " + data.python;
    connection.textContent = "CORE CONNECTED";
  } catch {
    connection.textContent = "CORE DISCONNECTED";
    setResponse("Dashboard bridge is offline. Start dashboard/server.py from your Jarvis project folder.");
  }
}

async function runAction(action) {
  const description = action.replace("open:", "open ");
  if (!window.confirm(`Jarvis is requesting permission to: ${description}. Proceed?`)) {
    setResponse("Permission denied. No action was taken.");
    return;
  }
  setResponse("Processing: " + description);
  try {
    const res = await fetch("/api/action", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action })
    });
    const data = await res.json();
    setResponse(data.message || "Action completed.");
  } catch {
    setResponse("Could not reach the local Jarvis bridge.");
  }
}

document.querySelectorAll("[data-action]").forEach((button) => {
  button.addEventListener("click", () => runAction(button.dataset.action));
});

const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
const voiceButton = $("voiceButton");
if (!SpeechRecognition) {
  voiceButton.disabled = true;
  $("voiceLabel").textContent = "VOICE NOT SUPPORTED";
  $("voiceHint").textContent = "Use Chrome or Edge for browser voice recognition.";
} else {
  const recognition = new SpeechRecognition();
  recognition.lang = "en-IN";
  recognition.interimResults = false;
  recognition.maxAlternatives = 1;
  recognition.onstart = () => { $("voiceLabel").textContent = "LISTENING..."; };
  recognition.onend = () => { $("voiceLabel").textContent = "ACTIVATE VOICE"; };
  recognition.onerror = (event) => setResponse("Voice input error: " + event.error);
  recognition.onresult = (event) => {
    const command = event.results[0][0].transcript.toLowerCase().trim();
    setResponse('You said: "' + command + '"');
    const aliases = [
      ["open chrome", "open:chrome"], ["open vs code", "open:vs code"],
      ["open visual studio code", "open:vs code"], ["open linkedin", "open:linkedin"],
      ["open naukri", "open:naukri"], ["open my naukri profile", "open:naukri"],
      ["open youtube", "open:youtube"], ["open file explorer", "open:file explorer"]
    ];
    if (command.includes("deactivate") || command === "stop jarvis") {
      if (window.confirm("Deactivate Jarvis voice assistant? The dashboard will remain open.")) sendControl("deactivate");
      else setResponse("Deactivation cancelled.");
      return;
    }
    if (command === "exit" || command.includes("exit jarvis") || command.includes("shut down jarvis")) {
      if (window.confirm("Exit Jarvis and close its dashboard server?")) sendControl("exit");
      else setResponse("Exit cancelled.");
      return;
    }
    const match = aliases.find(([phrase]) => command.includes(phrase));
    if (match) runAction(match[1]);
    else setResponse('Command heard, but it is not enabled yet: "' + command + '".');
  };
  voiceButton.addEventListener("click", () => {
    try { recognition.start(); } catch { setResponse("Voice recognition is already active."); }
  });
}

async function sendControl(command) {
  setResponse("Sending " + command + " request...");
  try {
    const res = await fetch("/api/control", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ command }) });
    const data = await res.json();
    setResponse(data.message || "Control request sent.");
  } catch { setResponse("Could not reach Jarvis control bridge."); }
}

function tickClock() {
  $("clock").textContent = new Date().toLocaleTimeString("en-IN", { hour12: false });
}
tickClock();
setInterval(tickClock, 1000);
refreshStatus();
setInterval(refreshStatus, 3000);
