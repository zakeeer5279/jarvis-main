const $ = (id) => document.getElementById(id);
const connection = $("connection");
const clock = $("clock");
const agentStatus = $("agentStatus");
const chatInput = $("chatInput");
const sendButton = $("sendButton");
const voiceButton = $("voiceButton");
const voiceLabel = $("voiceLabel");
const responseLine = $("response");
const chatLog = $("chatLog");
const agentUrlInput = $("agentUrl");
const agentTokenInput = $("agentToken");
const connectButton = $("connectButton");
const disconnectButton = $("disconnectButton");
const connectionHelp = $("connectionHelp");
const chatForm = document.querySelector(".chat-form");

let agentBase = "";
let agentToken = "";
let recognition = null;
let listening = false;
let busy = false;

function tick() {
  clock.textContent = new Date().toLocaleTimeString("en-IN", { hour12: false });
}
tick();
setInterval(tick, 1000);

function normalizeBase(value) {
  return value.trim().replace(/\/+$/, "");
}
function setConnected(connected, message) {
  chatInput.disabled = !connected;
  sendButton.disabled = !connected;
  voiceButton.disabled = !connected;
  document.querySelectorAll(".module").forEach((button) => { button.disabled = !connected; });
  agentStatus.textContent = connected ? "AGENT CONNECTED" : "NOT CONNECTED";
  $("assistantValue").textContent = connected ? "ONLINE" : "OFFLINE";
  $("assistantStatus").textContent = connected ? "Secure bridge active" : "Secure bridge not configured";
  connection.textContent = connected ? "PRIVATE DESKTOP AGENT CONNECTED" : "PUBLIC DASHBOARD ONLINE • DESKTOP AGENT OFFLINE";
  voiceLabel.textContent = connected ? "START VOICE CONTROL" : "VOICE DISCONNECTED";
  if (message) connectionHelp.textContent = message;
}
function addMessage(who, message, className) {
  const wrapper = document.createElement("div");
  wrapper.className = "chat-message " + (className || "");
  const heading = document.createElement("b");
  heading.textContent = who;
  const paragraph = document.createElement("p");
  paragraph.textContent = message;
  wrapper.append(heading, paragraph);
  chatLog.appendChild(wrapper);
  chatLog.scrollTop = chatLog.scrollHeight;
}
function speak(message) {
  if (!("speechSynthesis" in window)) return;
  window.speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(message);
  utterance.lang = "en-IN";
  window.speechSynthesis.speak(utterance);
}
async function api(path, body) {
  if (!agentBase || !agentToken) throw new Error("Connect your private Windows agent first.");
  const options = {
    method: body ? "POST" : "GET",
    headers: { "Authorization": "Bearer " + agentToken, "Content-Type": "application/json" },
    cache: "no-store"
  };
  if (body) options.body = JSON.stringify(body);
  const result = await fetch(agentBase + path, options);
  const data = await result.json().catch(() => ({}));
  if (!result.ok || data.ok === false) throw new Error(data.message || "Agent request failed (" + result.status + ").");
  return data;
}
function renderMetrics(data) {
  const values = [[ "cpuValue", "cpuMeter", data.cpu ], [ "memoryValue", "memoryMeter", data.memory ], [ "batteryValue", "batteryMeter", data.battery ]];
  for (const [valueId, meterId, raw] of values) {
    const value = raw === null || raw === undefined ? null : Math.max(0, Math.min(100, Number(raw)));
    $(valueId).textContent = value === null || Number.isNaN(value) ? "N/A" : Math.round(value) + "%";
    $(meterId).style.width = value === null || Number.isNaN(value) ? "0%" : value + "%";
  }
}
async function checkAgent() {
  if (!agentBase || !agentToken) return false;
  try {
    const status = await api("/api/status");
    renderMetrics(status);
    setConnected(true, "Secure connection verified. Commands run on your Windows PC.");
    return true;
  } catch (error) {
    setConnected(false, error.message + " Check Tailscale, the Windows agent, and your token.");
    return false;
  }
}
setInterval(() => { if (agentBase && agentToken) checkAgent(); }, 15000);
connectButton.addEventListener("click", async () => {
  agentBase = normalizeBase(agentUrlInput.value);
  agentToken = agentTokenInput.value.trim();
  if (!agentBase.startsWith("https://") || !agentBase.endsWith(".ts.net")) {
    connectionHelp.textContent = "Enter the HTTPS Tailscale address ending in .ts.net.";
    return;
  }
  if (!agentToken) {
    connectionHelp.textContent = "Enter the access token configured on your Windows PC.";
    return;
  }
  connectButton.disabled = true;
  connectionHelp.textContent = "Checking your private agent...";
  const ok = await checkAgent();
  if (ok) {
    sessionStorage.setItem("jarvis_agent_url", agentBase);
    sessionStorage.setItem("jarvis_agent_token", agentToken);
    responseLine.textContent = "Your private Windows agent is connected. What would you like me to do?";
    addMessage("JARVIS", "Secure desktop connection established. How can I help?");
  }
  connectButton.disabled = false;
});
disconnectButton.addEventListener("click", () => {
  stopListening();
  sessionStorage.removeItem("jarvis_agent_url");
  sessionStorage.removeItem("jarvis_agent_token");
  agentBase = "";
  agentToken = "";
  agentUrlInput.value = "";
  agentTokenInput.value = "";
  setConnected(false, "Disconnected. Your access token was cleared from this browser session.");
  responseLine.textContent = "Your Windows agent is disconnected.";
});
function showApproval(data) {
  addMessage("JARVIS", data.reply || "This action needs your approval.");
  const controls = document.createElement("div");
  controls.className = "approval-controls";
  const approve = document.createElement("button");
  approve.textContent = "APPROVE";
  const reject = document.createElement("button");
  reject.textContent = "CANCEL";
  const finish = async (accepted) => {
    approve.disabled = reject.disabled = true;
    try {
      const result = await api("/api/approve", { request_id: data.request_id, approved: accepted });
      addMessage("JARVIS", result.message || (accepted ? "Approved task completed." : "Cancelled."));
      speak(result.message || (accepted ? "Approved task completed." : "Cancelled."));
    } catch (error) {
      addMessage("JARVIS", error.message);
    }
  };
  approve.addEventListener("click", () => finish(true));
  reject.addEventListener("click", () => finish(false));
  controls.append(approve, reject);
  chatLog.appendChild(controls);
}
async function sendMessage(message) {
  const text = (message || "").trim();
  if (!text || busy) return;
  busy = true;
  addMessage("YOU", text, "user-message");
  chatInput.value = "";
  try {
    const result = await api("/api/chat", { message: text });
    const reply = result.reply || result.message || "Request completed.";
    responseLine.textContent = reply;
    if (result.kind === "approval_required") {
      showApproval(result);
    } else {
      addMessage("JARVIS", reply);
      speak(reply);
    }
  } catch (error) {
    addMessage("JARVIS", error.message);
    responseLine.textContent = error.message;
  } finally {
    busy = false;
  }
}
chatForm.addEventListener("submit", (event) => {
  event.preventDefault();
  sendMessage(chatInput.value);
});
document.querySelectorAll(".module").forEach((button) => {
  button.addEventListener("click", async () => {
    const action = button.dataset.action;
    try {
      const result = await api("/api/action", { action });
      addMessage("JARVIS", result.message || "Action sent to your PC.");
      speak(result.message || "Action sent to your PC.");
    } catch (error) {
      addMessage("JARVIS", error.message);
    }
  });
});
function stopListening() {
  listening = false;
  if (recognition) recognition.stop();
  voiceLabel.textContent = "START VOICE CONTROL";
}
function startListening() {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) {
    addMessage("JARVIS", "Voice recognition is not supported in this browser. Try the latest Chrome or Edge.");
    return;
  }
  if (!recognition) {
    recognition = new SpeechRecognition();
    recognition.lang = "en-IN";
    recognition.continuous = true;
    recognition.interimResults = false;
    recognition.onresult = (event) => {
      const latest = event.results[event.results.length - 1];
      if (latest && latest.isFinal) sendMessage(latest[0].transcript);
    };
    recognition.onerror = (event) => {
      if (event.error !== "no-speech" && event.error !== "aborted") addMessage("JARVIS", "Microphone: " + event.error);
    };
    recognition.onend = () => {
      if (listening) {
        try { recognition.start(); } catch (_) {}
      }
    };
  }
  listening = true;
  voiceLabel.textContent = "STOP LISTENING";
  try { recognition.start(); } catch (_) {}
}
voiceButton.addEventListener("click", () => {
  if (listening) stopListening();
  else startListening();
});
const savedUrl = sessionStorage.getItem("jarvis_agent_url");
const savedToken = sessionStorage.getItem("jarvis_agent_token");
if (savedUrl && savedToken) {
  agentUrlInput.value = savedUrl;
  agentTokenInput.value = savedToken;
  agentBase = normalizeBase(savedUrl);
  agentToken = savedToken;
  checkAgent();
} else {
  setConnected(false);
}

/* Unified mode selector and frontend-only task preview. */
(function initUnifiedJarvisUI(){
  const modeButtons=[...document.querySelectorAll("[data-mode]")];
  const personalPanel=document.getElementById("personalPanel");
  const enterprisePanel=document.getElementById("enterprisePanel");
  const personalCapabilities=document.getElementById("personalCapabilities");
  const enterpriseCapabilities=document.getElementById("enterpriseCapabilities");
  const enterpriseUpload=document.getElementById("enterpriseUpload");
  const modeNotice=document.getElementById("modeNotice");
  const workspaceTitle=document.getElementById("workspaceTitle");
  const workspaceTag=document.getElementById("workspaceTag");
  const activeModeValue=document.getElementById("activeModeValue");
  const taskList=document.getElementById("taskList");
  const taskCount=document.getElementById("taskCount");
  let selectedMode="personal";
  let previewTasks=[];
  function setMode(mode){
    selectedMode=mode;
    const enterprise=mode==="enterprise";
    modeButtons.forEach(button=>{
      const active=button.dataset.mode===mode;
      button.classList.toggle("active",active);
      button.setAttribute("aria-pressed",String(active));
    });
    personalPanel.classList.toggle("hidden",enterprise);
    enterprisePanel.classList.toggle("hidden",!enterprise);
    personalCapabilities.classList.toggle("hidden",enterprise);
    enterpriseCapabilities.classList.toggle("hidden",!enterprise);
    enterpriseUpload.classList.toggle("hidden",!enterprise);
    workspaceTitle.textContent=enterprise?"Enterprise Analyst":"Personal Agent";
    workspaceTag.textContent=enterprise?"ENTERPRISE MODE":"PERSONAL MODE";
    activeModeValue.textContent=enterprise?"ENTERPRISE":"PERSONAL";
    modeNotice.textContent=enterprise
      ?"Enterprise mode selected. Company data tools will require organization login, approved storage and policy enforcement."
      :"Personal mode selected. Browser and personal integrations will be available after backend setup and authorization.";
  }
  modeButtons.forEach(button=>button.addEventListener("click",()=>setMode(button.dataset.mode)));
  document.querySelectorAll("[data-preview-action]").forEach(button=>button.addEventListener("click",()=>{
    const label=button.dataset.previewAction;
    addPreviewTask(label);
  }));
  function addPreviewTask(label){
    const task={label,mode:selectedMode,state:"PREVIEW — NOT RUN"};
    previewTasks.unshift(task);
    taskCount.textContent=String(previewTasks.length).padStart(2,"0");
    const row=document.createElement("div");
    row.className="task-row";
    const details=document.createElement("div");
    const name=document.createElement("b");name.textContent=task.label;
    const sub=document.createElement("small");sub.textContent=(task.mode==="enterprise"?"Enterprise Analyst":"Personal Agent")+" · Local UI preview";
    details.append(name,sub);
    const state=document.createElement("span");state.className="task-state";state.textContent=task.state;
    row.append(details,state);
    if(taskList.querySelector(".empty-state"))taskList.innerHTML="";
    taskList.prepend(row);
  }
  const previewForm=document.getElementById("previewChatForm");
  const previewInput=document.getElementById("previewChatInput");
  previewForm.addEventListener("submit",event=>{
    event.preventDefault();
    const value=previewInput.value.trim();
    if(!value)return;
    addPreviewTask(value);
    previewInput.value="";
    const note=document.createElement("p");
    note.className="preview-disclaimer";
    note.textContent="Task saved as a local preview only. Backend execution is not connected yet.";
    previewForm.insertAdjacentElement("afterend",note);
    window.setTimeout(()=>note.remove(),5000);
  });
  setMode("personal");
})();
