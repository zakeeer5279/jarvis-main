"""Ollama-powered Jarvis agent with an explicit approval gate."""
from __future__ import annotations
import os, subprocess, webbrowser
from pathlib import Path
from urllib.parse import quote_plus
import requests

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
MODEL = os.getenv("JARVIS_MODEL", "").strip()
HOME = Path.home()
SYSTEM_PROMPT = """You are Jarvis, a helpful personal desktop AI agent.
Understand natural-language requests, ask clarifying questions when needed, and use tools only for requested computer actions.
Never claim an action happened before approval and execution. The app requires explicit approval for every proposed action.
Never ask for passwords, OTPs, or secrets. Do not submit forms, send messages, buy items, delete files, or change account settings.
Those actions are unavailable. Explain limitations honestly."""
TOOLS = [
 {"type":"function","function":{"name":"open_app","description":"Open a supported Windows desktop application.","parameters":{"type":"object","properties":{"app":{"type":"string","enum":["chrome","edge","vscode","notepad","calculator","file_explorer"]}},"required":["app"]}}},
 {"type":"function","function":{"name":"open_website","description":"Open a known website or HTTPS URL.","parameters":{"type":"object","properties":{"site":{"type":"string"}},"required":["site"]}}},
 {"type":"function","function":{"name":"search_web","description":"Open a web search in the default browser.","parameters":{"type":"object","properties":{"query":{"type":"string"}},"required":["query"]}}},
 {"type":"function","function":{"name":"open_folder","description":"Open a folder inside the user's home directory.","parameters":{"type":"object","properties":{"folder":{"type":"string"}},"required":["folder"]}}}
]
SITES={"naukri":"https://www.naukri.com/mnjuser/profile","naukri profile":"https://www.naukri.com/mnjuser/profile","linkedin":"https://www.linkedin.com","gmail":"https://mail.google.com","github":"https://github.com","youtube":"https://www.youtube.com","google":"https://www.google.com"}

def _model_name():
 if MODEL: return MODEL
 r=requests.get(f"{OLLAMA_URL}/api/tags",timeout=5); r.raise_for_status()
 models=r.json().get("models",[])
 if not models: raise RuntimeError("No Ollama model installed. Run ollama pull llama3.2.")
 return models[0]["name"]

def plan_task(message, history=None):
 messages=[{"role":"system","content":SYSTEM_PROMPT}]
 messages.extend((history or [])[-12:])
 messages.append({"role":"user","content":message})
 try:
  r=requests.post(f"{OLLAMA_URL}/api/chat",json={"model":_model_name(),"messages":messages,"tools":TOOLS,"stream":False},timeout=120)
  r.raise_for_status(); assistant=r.json().get("message",{}); calls=assistant.get("tool_calls") or []
  if calls:
   import json
   actions=[]
   for call in calls:
    fn=call.get("function",{}); name=fn.get("name",""); args=fn.get("arguments",{})
    if isinstance(args,str): args=json.loads(args)
    if name in {"open_app","open_website","search_web","open_folder"}: actions.append({"name":name,"arguments":args})
   if actions: return {"kind":"approval_required","reply":assistant.get("content") or "I prepared this plan. Review it before I proceed.","actions":actions}
  return {"kind":"message","reply":assistant.get("content") or "Please rephrase your request."}
 except requests.ConnectionError: return {"kind":"error","reply":"I can't reach Ollama. Start Ollama and install a model, for example: ollama pull llama3.2."}
 except requests.Timeout: return {"kind":"error","reply":"The local AI model took too long to respond. Try again or use a smaller model."}
 except Exception as exc: return {"kind":"error","reply":f"Agent error: {exc}"}

def execute_action(action):
 name,args=action["name"],action.get("arguments",{})
 if name=="open_app":
  app=str(args.get("app","")).lower()
  commands={"chrome":["cmd","/c","start","","https://www.google.com"],"edge":["cmd","/c","start","","msedge"],"vscode":["code"],"notepad":["notepad.exe"],"calculator":["calc.exe"],"file_explorer":["explorer.exe"]}
  if app not in commands: raise ValueError("Application is not allowed.")
  subprocess.Popen(commands[app],shell=False); return f"Opened {app.replace('_',' ')}."
 if name=="open_website":
  site=str(args.get("site","")).strip().lower(); url=SITES.get(site)
  if not url and site.startswith("https://") and " " not in site: url=site
  if not url: raise ValueError("Only known sites or HTTPS URLs are allowed.")
  webbrowser.open(url); return f"Opened {site} in your default browser."
 if name=="search_web":
  query=str(args.get("query","")).strip()
  if not query or len(query)>500: raise ValueError("Invalid search query.")
  webbrowser.open("https://www.google.com/search?q="+quote_plus(query)); return f"Opened a web search for: {query}"
 if name=="open_folder":
  target=(HOME/Path(str(args.get("folder","")))).resolve()
  if target!=HOME and HOME not in target.parents: raise ValueError("Folder must be inside your home directory.")
  if not target.exists() or not target.is_dir(): raise ValueError("That folder does not exist.")
  subprocess.Popen(["explorer.exe",str(target)],shell=False); return f"Opened folder {target}."
 raise ValueError("Unsupported action.")
