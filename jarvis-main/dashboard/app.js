const $ = (id) => document.getElementById(id);
const response = $("response");
const connection = $("connection");
function setResponse(message) { response.textContent = message; }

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
  addMessage("YOU",message); $("chatInput").value=""; setResponse("Jarvis is thinking...");
  const pending=addMessage("JARVIS","Thinking through your request...");
  try {
    const res=await fetch("/api/chat",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({message})});
    const data=await res.json(); pending.querySelector("p").textContent=data.reply||data.message||"No response.";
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
    setResponse(data.kind==="approval_required"?"Waiting for your permission.":data.reply||data.message||"Ready.");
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
if(!SpeechRecognition){voiceButton.disabled=true;$("voiceLabel").textContent="VOICE NOT SUPPORTED";$("voiceHint").textContent="Use Chrome or Edge for browser voice recognition.";}
else {
 const recognition=new SpeechRecognition(); recognition.lang="en-IN"; recognition.interimResults=false; recognition.maxAlternatives=1;
 recognition.onstart=()=>{$("voiceLabel").textContent="LISTENING...";};
 recognition.onend=()=>{$("voiceLabel").textContent="ACTIVATE VOICE";};
 recognition.onerror=e=>setResponse("Voice input error: "+e.error);
 recognition.onresult=e=>{const command=e.results[0][0].transcript.trim(); $("chatInput").value=command; submitTask(command);};
 voiceButton.addEventListener("click",()=>{try{recognition.start();}catch{setResponse("Voice recognition is already active.");}});
}
function tickClock(){$("clock").textContent=new Date().toLocaleTimeString("en-IN",{hour12:false});}
tickClock();setInterval(tickClock,1000);refreshStatus();setInterval(refreshStatus,3000);
