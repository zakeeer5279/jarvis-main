const $ = (id) => document.getElementById(id);
const response = $("response");
const connection = $("connection");
let recognition = null;
let listening = false;
let voiceEnabled = false;
let speaking = false;
let restartTimer = null;

function setResponse(message) {
  response.textContent = message;
  if (voiceEnabled && "speechSynthesis" in window && message) {
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(message);
    utterance.lang = "en-IN";
    speaking = true;
    utterance.onend = () => { speaking = false; };
    utterance.onerror = () => { speaking = false; };
    window.speechSynthesis.speak(utterance);
  }
}
async function refreshStatus() {
  try {
    const res = await fetch("/api/status", {cache:"no-store"});
    if (!res.ok) throw new Error();
    const data = await res.json();
    $("cpu").textContent=Math.round(data.cpu)+"%"; $("memory").textContent=Math.round(data.memory)+"%";
    $("cpuBar").style.width=data.cpu+"%"; $("memoryBar").style.width=data.memory+"%";
    $("battery").textContent=data.battery===null?"N/A":data.battery+"%";
    $("batteryBar").style.width=(data.battery??0)+"%";
    $("pythonVersion").textContent="Python "+data.python; connection.textContent="CORE CONNECTED";
  } catch { connection.textContent="CORE DISCONNECTED"; }
}
function addMessage(who,text) {
  const node=document.createElement("div"); node.className="chat-message "+(who==="YOU"?"user-message":"jarvis-message");
  const title=document.createElement("b"); title.textContent=who;
  const p=document.createElement("p"); p.textContent=text;
  node.append(title,p); $("chatLog").append(node); node.scrollIntoView({behavior:"smooth",block:"end"});
  return node;
}
async function submitTask(message) {
  if(!message.trim()) return;
  addMessage("YOU",message); $("chatInput").value=""; response.textContent="Jarvis is working...";
  const pending=addMessage("JARVIS","Understanding your request...");
  try {
    const res=await fetch("/api/chat",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({message})});
    const data=await res.json();
    pending.querySelector("p").textContent=data.reply||data.message||"No response.";
    if(data.kind==="approval_required") {
      const list=document.createElement("ul");
      for(const action of data.actions||[]) { const li=document.createElement("li"); li.textContent=action.name.replaceAll("_"," ")+": "+JSON.stringify(action.arguments); list.append(li); }
      pending.append(list);
      const controls=document.createElement("div"); controls.className="approval-controls";
      const yes=document.createElement("button"); yes.type="button"; yes.textContent="APPROVE & RUN";
      const no=document.createElement("button"); no.type="button"; no.textContent="CANCEL";
      yes.addEventListener("click",()=>approve(data.request_id,true,controls));
      no.addEventListener("click",()=>approve(data.request_id,false,controls));
      controls.append(yes,no); pending.append(controls);
    }
    setResponse(data.reply||data.message||"Task finished.");
  } catch { pending.querySelector("p").textContent="Could not reach the local Jarvis agent."; setResponse("Agent connection failed."); }
}
async function approve(requestId,approved,controls) {
  controls.querySelectorAll("button").forEach(b=>b.disabled=true);
  const status=document.createElement("p"); status.textContent=approved?"Executing approved task...":"Cancelling task..."; controls.append(status);
  try {
    const res=await fetch("/api/approve",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({request_id:requestId,approved})});
    const data=await res.json(); status.textContent=data.message||"Request completed."; setResponse(status.textContent);
  } catch { status.textContent="Could not reach the agent."; }
}
$("chatForm").addEventListener("submit",e=>{e.preventDefault();submitTask($("chatInput").value);});
document.querySelectorAll("[data-action]").forEach(button=>button.addEventListener("click",()=>submitTask(button.dataset.action.replace("open:","Open "))));

const SpeechRecognition=window.SpeechRecognition||window.webkitSpeechRecognition;
const voiceButton=$("voiceButton");
function updateVoiceUI(active) {
  listening=active;
  $("voiceLabel").textContent=active?"JARVIS IS LISTENING":"VOICE PAUSED";
  $("voiceHint").textContent=active?"Speak naturally. Say “stop listening” to pause.":"Allow microphone access or use the voice control to resume.";
  voiceButton.classList.toggle("listening",active);
}
function startListening() {
  if(!recognition || !voiceEnabled || listening) return;
  try { recognition.start(); } catch { /* recognition may already be starting */ }
}
if(!SpeechRecognition) {
  voiceButton.disabled=true; $("voiceLabel").textContent="VOICE NOT SUPPORTED";
  $("voiceHint").textContent="Use a current Chrome or Edge browser. You can still type commands.";
} else {
  recognition=new SpeechRecognition();
  recognition.lang="en-IN"; recognition.interimResults=false; recognition.maxAlternatives=1; recognition.continuous=true;
  recognition.onstart=()=>updateVoiceUI(true);
  recognition.onend=()=>{updateVoiceUI(false); if(voiceEnabled) restartTimer=setTimeout(startListening,900);};
  recognition.onerror=e=>{
    if(e.error==="not-allowed" || e.error==="service-not-allowed") {
      voiceEnabled=false; updateVoiceUI(false);
      $("voiceHint").textContent="Microphone permission is blocked. Allow it in the browser address-bar settings, then tap Resume voice.";
    }
  };
  recognition.onresult=e=>{
    const result=e.results[e.results.length-1];
    if(!result.isFinal) return;
    const command=result[0].transcript.trim();
    if(!command) return;
    if(/^(stop listening|pause listening|sleep jarvis)$/i.test(command)) {
      voiceEnabled=false; recognition.stop(); setResponse("Voice listening paused."); return;
    }
    if(/^(resume listening|wake up jarvis|jarvis listen)$/i.test(command)) { voiceEnabled=true; startListening(); setResponse("I'm listening."); return; }
    submitTask(command);
  };
  async function enableVoice() {
    try {
      const stream=await navigator.mediaDevices.getUserMedia({audio:true});
      stream.getTracks().forEach(track=>track.stop());
      voiceEnabled=true; startListening();
      voiceButton.hidden=true;
      $("voiceHint").textContent="Microphone connected. Jarvis is listening continuously. Say “stop listening” to pause.";
      setResponse("Hello Zakeer. What can I do for you?");
    } catch {
      voiceEnabled=false;
      voiceButton.hidden=false;
      $("voiceLabel").textContent="ENABLE MICROPHONE";
      $("voiceHint").textContent="Your browser needs one permission click. Select Enable Microphone once; Jarvis will then listen automatically.";
    }
  }
  voiceButton.addEventListener("click",()=>{ if(!voiceEnabled) enableVoice(); });
  // Browsers may require a permission prompt or a user gesture before microphone activation.
  enableVoice();
}
function tickClock(){$("clock").textContent=new Date().toLocaleTimeString("en-IN",{hour12:false});}
tickClock();setInterval(tickClock,1000);refreshStatus();setInterval(refreshStatus,3000);
