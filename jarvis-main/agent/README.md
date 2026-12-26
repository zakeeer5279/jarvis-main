# Jarvis AI Agent (local-first)

The dashboard includes a chat interface powered by a local Ollama model. It can understand natural-language requests, propose a limited set of Windows/browser actions, and execute them only after explicit approval.

## Windows setup

1. Install Ollama from https://ollama.com/download.
2. In PowerShell run: `ollama pull llama3.2`.
3. Keep Ollama running and check with `ollama list`.
4. In the Jarvis project folder, activate the existing virtual environment and run `python -m pip install -r requirements.txt`.
5. Optional: copy `.env.example` to `.env` to configure OLLAMA_URL or JARVIS_MODEL.
6. Start ` .\Start-Jarvis-Dashboard.bat`.
7. In Chrome or Edge, type a request in Talk to Jarvis or click Activate Voice to dictate.
8. Review each proposed action and choose APPROVE & RUN or CANCEL.

## Current tools

- Open Chrome, Edge, VS Code, Notepad, Calculator, or File Explorer.
- Open allowlisted websites: Naukri, LinkedIn, Gmail, GitHub, YouTube, Google.
- Open a Google search.
- Open a folder within the current Windows user's home directory.

## Safety and limitations

- Every task proposal requires fresh explicit approval.
- The API binds to 127.0.0.1 and is not exposed to the public internet.
- The model cannot run arbitrary shell commands or Python code.
- This is an initial agent foundation, not yet a general-purpose computer-use agent. It does not inspect webpage contents, fill forms, send messages, submit job applications, or control arbitrary desktop applications.
- Voice capture starts after clicking Activate Voice. A persistent wake-word listener/background service is not included yet.
- Ollama model tool-call support varies. If llama3.2 does not return actions reliably, try a recent tool-capable model.
