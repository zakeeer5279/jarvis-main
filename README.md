# Jarvis

A Python voice-controlled desktop assistant for Windows.

The application source, setup instructions, dependencies, tests, and local configuration template are in the **[jarvis-main project folder](jarvis-main/README.md)**.

## Quick start

```powershell
cd jarvis-main
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python jarvis.py
```

See the [full README](jarvis-main/README.md) for setup details, voice commands, configuration, privacy notes, testing, and the development roadmap.
