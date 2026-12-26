# Jarvis — Personal Desktop Assistant

Jarvis is a Python-based desktop assistant for Windows. It accepts voice commands and can perform useful local tasks such as opening applications and websites, managing a simple reminder list, taking screenshots, checking system usage, reading Wikipedia summaries, and controlling local music playback.

> **Status:** Personal project / active development. Voice recognition and text-to-speech require an internet connection. Microphone, speakers, and Windows desktop permissions are required for the corresponding features.

## Features

- Voice input using SpeechRecognition and Google's speech recognition service.
- Spoken responses using gTTS and pygame.
- Open Windows applications and common websites.
- Play, pause, resume, stop, and skip local music files.
- Save and read simple text reminders.
- Capture screenshots.
- Read CPU, memory, and battery status where supported.
- Look up weather using OpenWeatherMap (optional API key).
- Search Wikipedia and tell a joke.
- Confirm shutdown and restart actions before execution.

## Requirements

- Windows 10 or Windows 11.
- Python 3.12 recommended.
- A working microphone and audio output for voice features.
- Internet connection for speech recognition, gTTS, weather, and Wikipedia.

## Setup (PowerShell)

1. Clone the repository:

   ```powershell
   git clone https://github.com/zakeeer5279/jarvis-main.git
   cd jarvis-main\jarvis-main
   ```

2. Create and activate a virtual environment:

   ```powershell
   py -3.12 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

   If PowerShell blocks activation, use this for the current terminal only:

   ```powershell
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
   .\.venv\Scripts\Activate.ps1
   ```

3. Install dependencies:

   ```powershell
   python -m pip install --upgrade pip
   python -m pip install -r requirements.txt
   ```

4. (Optional) Configure weather:

   Copy the example file and add your own OpenWeatherMap key:

   ```powershell
   Copy-Item .env.example .env
   ```

   Edit `.env`:

   ```env
   OPENWEATHER_API_KEY=put_your_new_key_here
   ```

   Never commit `.env` or publish API keys. If a key was previously committed to a public repository, revoke it with the provider and create a new one.

5. Start Jarvis:

   ```powershell
   python jarvis.py
   ```

Press `Ctrl+C` to stop the assistant.

## Start the local dashboard (Windows)

After installing the requirements and setting up Ollama with a local model, double-click `Start-Jarvis-Dashboard.bat` in this folder. It starts the dashboard server and opens the local interface at:

```text
http://127.0.0.1:8765
```

You can also start it manually from this folder with `python dashboard/server.py`. Keep the launcher window open while using Jarvis; close it with Ctrl+C when finished.

The dashboard asks the browser for microphone permission. Browsers require permission before a site can use the microphone, and some browser versions require a user gesture to start listening or play speech. If automatic microphone startup is blocked, click **Enable Microphone** once. After access is granted, Jarvis keeps listening until you say "stop listening". Use a current Chrome or Edge browser.

Common navigation and Google search commands are handled directly by the local command router. Other AI-planned commands require Ollama to be running with a model installed. Sensitive actions such as publishing, sending, purchases, and deleting should remain approval-gated.

## Project structure

```text
jarvis-main/
├── jarvis.py              # Current assistant entry point
├── requirements.txt       # Runtime dependencies
├── .env.example           # Safe configuration template
├── .gitignore             # Local files and secrets excluded from Git
├── tests/
│   └── test_smoke.py      # Offline smoke tests
├── data/                  # Local reminders (not committed)
├── Music/                 # Add your own .mp3, .wav, or .ogg files
└── Screenshots/           # Captured screenshots (not committed)
```

The application creates its local `Music`, `Screenshots`, and `data` folders automatically on startup.

## Voice command examples

| Say | Action |
|---|---|
| "Open Notepad" | Opens Notepad |
| "Open Calculator" | Opens Calculator |
| "Open YouTube" | Opens YouTube in your browser |
| "Play music" | Plays the first supported file in `Music` |
| "Next song" / "Previous song" | Changes the current track |
| "Pause music" / "Resume music" | Pauses or resumes playback |
| "Stop music" | Stops playback |
| "Remember buy groceries" | Saves a reminder |
| "Read my reminders" | Prints saved reminders |
| "Take screenshot" | Saves a screenshot |
| "System status" | Reports CPU, memory, and battery status |
| "Weather in Hyderabad" | Reports weather (requires API key) |
| "Wikipedia Python programming" | Reads a short Wikipedia summary |
| "Tell me a joke" | Tells a joke |
| "What is the time?" / "What is the date?" | Reports local time or date |
| "Shutdown computer" / "Restart computer" | Requests typed confirmation |

## Configuration and privacy

- Keep secrets in the ignored `.env` file; only commit `.env.example`.
- Music files, screenshots, reminders, virtual environments, caches, and temporary audio are local data and should not be committed.
- Speech recognition and gTTS send audio-derived text to their online service providers. Do not use voice features for confidential information.
- The app uses Windows-specific commands for opening desktop applications and system shutdown/restart.

## Tests

Run the offline smoke tests from this directory:

```powershell
python -m unittest discover -s tests -v
```

These tests check importability and safe local command handling. They do not prove microphone, speaker, third-party API, or hardware integration works; test those features manually on the target PC.

## Roadmap

The repository is kept deliberately modular in preparation for future work:

1. **Core and configuration:** isolate settings, paths, logging, and startup/shutdown lifecycle.
2. **Command architecture:** separate command routing from individual skills.
3. **Skills:** add focused modules for music, reminders, system tools, weather, and web search.
4. **AI provider layer:** add optional local-model support (for example, Ollama) behind a provider interface; keep the assistant usable without an AI service.
5. **Memory and integrations:** add opt-in, user-controlled storage and well-scoped integrations.
6. **Quality and delivery:** expand automated tests, CI checks, and release packaging.

Future modules should avoid hard-coded secrets, use timeouts for network requests, validate inputs, and require explicit confirmation for destructive actions.

## License

No license has been added yet. Unless a license is added, standard copyright applies and reuse is not automatically granted.
