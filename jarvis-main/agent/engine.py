"""Local Ollama task planner with low-risk automation and approval for sensitive actions."""
from __future__ import annotations
import os, subprocess, webbrowser
from pathlib import Path
from urllib.parse import quote_plus
import requests

OLLAMA_URL=os.getenv("OLLAMA_URL","http://127.0.0.1:11434").rstrip("/")
MODEL=os.getenv("JARVIS_MODEL","").strip()
HOME=Path.home()
SYSTEM_PROMPT="""You are Jarvis, Zakeer's personal desktop AI.
For routine navigation and web searches, call tools immediately without asking permission.
For file operations, account changes, publishing, sending messages, purchases, deletion, shutdown or restart, do not execute; ask for explicit confirmation.
Use search_web for requests to search Google, find information, images, tutorials, animation resources or research.
Use open_website for opening named websites, including LinkedIn and Naukri.
Never claim an action happened unless the tool execution result confirms it.
Do not ask for passwords, OTPs or secrets. If a task needs a user login, open the site and let the user sign in.
For LinkedIn post or poster requests, help draft the content and design brief, but never publish without approval."""
TOOLS=[
 {"type":"function","function":{"name":"open_app","description":"Open a supported Windows desktop application.","parameters":{"type":"object","properties":{"app":{"type":"string","enum":["chrome","edge","vscode","notepad","calculator","file_explorer"]}},"required":["app"]}}},
 {"type":"function","function":{"name":"open_website","description":"Open a known website.","parameters":{"type":"object","properties":{"site":{"type":"string"}},"required":["site"]}}},
 {"type":"function","function":{"name":"search_web","description":"Search Google for a query and open the results immediately.","parameters":{"type":"object","properties":{"query":{"type":"string"}},"required":["query"]}}},
 {"type":"function","function":{"name":"open_folder","description":"Open a folder inside the user's home directory. This requires user confirmation.","parameters":{"type":"object","properties":{"folder":{"type":"string"}},"required":["folder"]}}}
]
SITES={"google":"https://www.google.com","youtube":"https://www.youtube.com","linkedin":"https://www.linkedin.com","linkedin profile":"https://www.linkedin.com/in/shaik-zakeer-bb16b5303/","naukri":"https://www.naukri.com/mnjuser/profile","naukri profile":"https://www.naukri.com/mnjuser/profile","my naukri profile":"https://www.naukri.com/mnjuser/profile","gmail":"https://mail.google.com","github":"https://github.com"}
def _model_name():
 if MODEL:return MODEL
 r=requests.get(f"{OLLAMA_URL}/api/tags",timeout=5);r.raise_for_status()
 models=r.json().get("models",[])
 if not models:raise RuntimeError("No Ollama model installed. Run ollama pull llama3.2.")
 return models[0]["name"]
def plan_task(message,history=None):
 import json, re
 clean=" ".join(message.strip().lower().split())
 # Deterministic routing for common commands: these should not depend on an LLM deciding to call a tool.
 search_match=re.search(r"^(?:open google and )?(?:search(?: google)? for|google search for|find)\\s+(.+)$",clean)
 if search_match:
  query=search_match.group(1).strip()
  if query:return {"kind":"execute","reply":"Searching Google for "+query,"actions":[{"name":"search_web","arguments":{"query":query}}]}
 site_aliases={"google":"google","chrome":"chrome","youtube":"youtube","linkedin":"linkedin","my linkedin profile":"linkedin profile","linkedin profile":"linkedin profile","naukri":"naukri","naukri profile":"naukri","my naukri profile":"naukri","gmail":"gmail","github":"github"}
 for phrase,site in sorted(site_aliases.items(),key=lambda item:len(item[0]),reverse=True):
  if clean in {f"open {phrase}",f"launch {phrase}",f"go to {phrase}"}:
   if site=="chrome":return {"kind":"execute","reply":"Opening Chrome.","actions":[{"name":"open_app","arguments":{"app":"chrome"}}]}
   return {"kind":"execute","reply":"Opening "+site+".","actions":[{"name":"open_website","arguments":{"site":site}}]}
 messages=[{"role":"system","content":SYSTEM_PROMPT},*(history or [])[-12:],{"role":"user","content":message}]
 try:
  r=requests.post(f"{OLLAMA_URL}/api/chat",json={"model":_model_name(),"messages":messages,"tools":TOOLS,"stream":False},timeout=120)
  r.raise_for_status(); assistant=r.json().get("message",{}); calls=assistant.get("tool_calls") or []
  if calls:
   actions=[]
   for call in calls:
    fn=call.get("function",{}); name=fn.get("name",""); args=fn.get("arguments",{})
    if isinstance(args,str):args=json.loads(args)
    if name in {"open_app","open_website","search_web","open_folder"}:actions.append({"name":name,"arguments":args})
   if actions:
    if any(a["name"]=="open_folder" for a in actions):
     return {"kind":"approval_required","reply":"This action accesses local files. Please review before proceeding.","actions":actions}
    return {"kind":"execute","reply":"Executing your request now.","actions":actions}
  return {"kind":"message","reply":assistant.get("content") or "Please rephrase your request."}
 except requests.ConnectionError:return {"kind":"error","reply":"I can't reach Ollama. Start Ollama and install a model, for example: ollama pull llama3.2."}
 except requests.Timeout:return {"kind":"error","reply":"The local AI model took too long to respond. Try again or use a smaller model."}
 except Exception as exc:return {"kind":"error","reply":f"Agent error: {exc}"}
def execute_action(action):
 name,args=action["name"],action.get("arguments",{})
 if name=="open_app":
  app=str(args.get("app","")).lower()
  commands={"chrome":["cmd","/c","start","","https://www.google.com"],"edge":["cmd","/c","start","","msedge"],"vscode":["code"],"notepad":["notepad.exe"],"calculator":["calc.exe"],"file_explorer":["explorer.exe"]}
  if app not in commands:raise ValueError("Application is not allowed.")
  subprocess.Popen(commands[app],shell=False);return f"Opened {app.replace('_',' ')}."
 if name=="open_website":
  site=str(args.get("site","")).strip().lower();url=SITES.get(site)
  if not url:raise ValueError("Website is not on the allowlist.")
  webbrowser.open(url);return f"Opened {site}."
 if name=="search_web":
  query=str(args.get("query","")).strip()
  if not query or len(query)>500:raise ValueError("Invalid search query.")
  webbrowser.open("https://www.google.com/search?q="+quote_plus(query));return f"Google search opened for: {query}"
 if name=="open_folder":
  target=(HOME/Path(str(args.get("folder","")))).resolve()
  if target!=HOME and HOME not in target.parents:raise ValueError("Folder must be inside your home directory.")
  if not target.exists() or not target.is_dir():raise ValueError("That folder does not exist.")
  subprocess.Popen(["explorer.exe",str(target)],shell=False);return f"Opened folder {target}."
 raise ValueError("Unsupported action.")
