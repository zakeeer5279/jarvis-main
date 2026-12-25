"""Jarvis: a practical Windows desktop voice assistant.

Voice recognition and gTTS use online services. Local commands work offline.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import webbrowser
from datetime import datetime
from pathlib import Path
from urllib.parse import quote_plus

import psutil
import pyautogui
import pyjokes
import requests
import speech_recognition as sr
import wikipedia
from dotenv import load_dotenv
from gtts import gTTS
from pygame import mixer

BASE_DIR = Path(__file__).resolve().parent
MUSIC_DIR = BASE_DIR / "Music"
SCREENSHOT_DIR = BASE_DIR / "Screenshots"
DATA_DIR = BASE_DIR / "data"
REMINDER_FILE = DATA_DIR / "reminders.txt"
DASHBOARD_CONTROL_FILE = DATA_DIR / "dashboard_control.txt"
for folder in (MUSIC_DIR, SCREENSHOT_DIR, DATA_DIR):
    folder.mkdir(parents=True, exist_ok=True)

load_dotenv(BASE_DIR / ".env")
WEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY")
MUSIC_FORMATS = {".mp3", ".wav", ".ogg"}
audio_available = False
current_song_index = 0

try:
    mixer.init()
    audio_available = True
except Exception as exc:
    print(f"Audio initialization warning: {exc}")


def speak(message: str) -> None:
    """Print a response and speak it when audio output is available."""
    print(f"\nJarvis: {message}")
    if not audio_available:
        return
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False, dir=BASE_DIR) as handle:
            temp_path = handle.name
        gTTS(text=str(message), lang="en").save(temp_path)
        mixer.music.load(temp_path)
        mixer.music.play()
        while mixer.music.get_busy():
            time.sleep(0.1)
    except Exception as exc:
        print(f"Speech output error: {exc}")
    finally:
        try:
            mixer.music.unload()
        except Exception:
            pass
        if temp_path:
            try:
                os.remove(temp_path)
            except OSError:
                pass


def take_command() -> str:
    """Capture one voice command; return empty text when no usable speech is heard."""
    recognizer = sr.Recognizer()
    try:
        with sr.Microphone() as source:
            print("\nListening...")
            recognizer.adjust_for_ambient_noise(source, duration=0.4)
            audio = recognizer.listen(source, timeout=5, phrase_time_limit=8)
        print("Recognizing...")
        query = recognizer.recognize_google(audio, language="en-IN").lower().strip()
        print(f"You: {query}")
        return query
    except sr.WaitTimeoutError:
        print("No speech detected.")
    except sr.UnknownValueError:
        print("Sorry, I could not understand.")
    except sr.RequestError as exc:
        print(f"Speech recognition service error: {exc}")
    except Exception as exc:
        print(f"Voice input error: {exc}")
    return ""


def get_songs() -> list[Path]:
    return sorted(
        (item for item in MUSIC_DIR.iterdir()
         if item.is_file() and item.suffix.lower() in MUSIC_FORMATS),
        key=lambda item: item.name.lower(),
    )


def play_music(index: int = 0) -> None:
    global current_song_index
    if not audio_available:
        speak("Audio playback is unavailable on this computer.")
        return
    songs = get_songs()
    if not songs:
        speak("Your Music folder is empty. Add MP3, WAV, or OGG files and try again.")
        return
    current_song_index = index % len(songs)
    song = songs[current_song_index]
    try:
        mixer.music.load(str(song))
        mixer.music.play()
        speak(f"Now playing {song.stem}.")
    except Exception as exc:
        speak("I could not play that audio file.")
        print(f"Music error: {exc}")


def next_song() -> None:
    play_music(current_song_index + 1)


def previous_song() -> None:
    play_music(current_song_index - 1)


def pause_music() -> None:
    if audio_available and mixer.music.get_busy():
        mixer.music.pause()
        speak("Music paused.")
    else:
        speak("No music is currently playing.")


def resume_music() -> None:
    if audio_available:
        mixer.music.unpause()
        speak("Resuming music.")


def stop_music() -> None:
    if audio_available:
        mixer.music.stop()
    speak("Music stopped.")


def open_application(name: str) -> None:
    """Open a supported Windows app or website; browser fallback uses default browser."""
    aliases = {
        "chrome": "chrome", "google chrome": "chrome", "browser": "browser",
        "edge": "msedge", "microsoft edge": "msedge",
        "notepad": "notepad.exe", "calculator": "calc.exe",
        "calc": "calc.exe", "file explorer": "explorer.exe", "explorer": "explorer.exe",
        "vscode": "code", "vs code": "code", "visual studio code": "code",
    }
    sites = {
        "google": "https://www.google.com",
        "youtube": "https://www.youtube.com",
        "github": "https://github.com",
        "linkedin": "https://www.linkedin.com",
        "gmail": "https://mail.google.com",
        "naukri": "https://www.naukri.com/mnjuser/profile",
        "naukri profile": "https://www.naukri.com/mnjuser/profile",
        "my naukri profile": "https://www.naukri.com/mnjuser/profile",
    }
    key = name.lower().strip()
    try:
        if key in sites:
            webbrowser.open(sites[key])
        elif key in {"chrome", "google chrome"}:
            candidates = [
                os.path.expandvars(r"%ProgramFiles%\Google\Chrome\Application\chrome.exe"),
                os.path.expandvars(r"%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"),
                os.path.expandvars(r"%LocalAppData%\Google\Chrome\Application\chrome.exe"),
            ]
            chrome_path = next((p for p in candidates if p and Path(p).is_file()), None)
            if chrome_path:
                subprocess.Popen([chrome_path])
            else:
                # On Windows, the registered default browser is a safe fallback.
                webbrowser.open("https://www.google.com")
                speak("Chrome was not found. I opened your default browser instead.")
                return
        elif key in {"browser", "edge", "microsoft edge"}:
            webbrowser.open("https://www.google.com")
        elif key in aliases:
            executable = aliases[key]
            if executable == "code" and shutil.which("code") is None:
                speak("Visual Studio Code command line is not available.")
                return
            subprocess.Popen([executable], shell=False)
        else:
            speak(f"I do not have {name} configured. Try Chrome, Edge, Notepad, Calculator, or File Explorer.")
            return
        speak(f"Opening {name}.")
    except (OSError, subprocess.SubprocessError) as exc:
        speak(f"I could not open {name}.")
        print(f"Application launch error: {exc}")


def start_dashboard() -> None:
    """Start the local holographic dashboard in a separate process."""
    script = BASE_DIR / "dashboard" / "server.py"
    if not script.is_file():
        speak("The Jarvis dashboard files were not found. Pull the latest GitHub updates.")
        return
    try:
        subprocess.Popen([sys.executable, str(script)], cwd=str(BASE_DIR), shell=False)
        speak("Starting your Jarvis dashboard. It will open in your browser.")
    except OSError as exc:
        speak("I could not start the Jarvis dashboard.")
        print(f"Dashboard launch error: {exc}")


def get_weather(city: str) -> None:
    if not WEATHER_API_KEY:
        speak("Weather is not configured. Add your OpenWeatherMap key to the .env file.")
        return
    try:
        response = requests.get(
            "https://api.openweathermap.org/data/2.5/weather",
            params={"q": city, "appid": WEATHER_API_KEY, "units": "metric"},
            timeout=10,
        )
        response.raise_for_status()
        result = response.json()
        temperature = result["main"]["temp"]
        description = result["weather"][0]["description"]
        speak(f"The weather in {city} is {temperature} degrees Celsius with {description}.")
    except requests.RequestException as exc:
        speak("I could not retrieve weather. Check your internet connection and API key.")
        print(f"Weather request error: {exc}")
    except (KeyError, IndexError, ValueError) as exc:
        speak("The weather service returned an unexpected response.")
        print(f"Weather data error: {exc}")


def extract_weather_city(query: str) -> str:
    """Extract a city from common natural-language weather requests."""
    cleaned = query.lower().strip()
    cleaned = re.sub(r"^(what is|what's|tell me|give me|show me)\s+", "", cleaned)
    cleaned = re.sub(r"^(the\s+)?(weather report|weather|temperature|forecast)\s*(in|for|of)?\s*", "", cleaned)
    cleaned = re.sub(r"^(in|for|of)\s+", "", cleaned)
    cleaned = re.sub(r"\s*(today|right now|currently)$", "", cleaned)
    return cleaned.strip(" ?.,") 


def add_reminder(reminder: str) -> None:
    if not reminder.strip():
        speak("Please tell me what reminder to save.")
        return
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    try:
        with REMINDER_FILE.open("a", encoding="utf-8") as file:
            file.write(f"{stamp} | {reminder.strip()}\n")
        speak("Your reminder has been saved.")
    except OSError as exc:
        speak("I could not save that reminder.")
        print(f"Reminder error: {exc}")


def read_reminders() -> None:
    try:
        content = REMINDER_FILE.read_text(encoding="utf-8").strip() if REMINDER_FILE.exists() else ""
        if not content:
            speak("You do not have any saved reminders.")
        else:
            speak("Here are your saved reminders.")
            print(content)
    except OSError as exc:
        speak("I could not read your reminders.")
        print(f"Reminder error: {exc}")


def take_screenshot() -> None:
    try:
        path = SCREENSHOT_DIR / datetime.now().strftime("screenshot_%Y%m%d_%H%M%S.png")
        pyautogui.screenshot().save(path)
        speak("Screenshot saved successfully.")
        print(f"Saved to: {path}")
    except Exception as exc:
        speak("I could not take a screenshot.")
        print(f"Screenshot error: {exc}")


def system_status() -> None:
    try:
        cpu = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory().percent
        battery = psutil.sensors_battery()
        message = f"CPU usage is {cpu} percent and memory usage is {memory} percent."
        message += f" Battery is {battery.percent} percent." if battery else " Battery status is unavailable."
        speak(message)
    except Exception as exc:
        speak("I could not read system status.")
        print(f"System status error: {exc}")


def search_wikipedia(topic: str) -> None:
    try:
        summary = wikipedia.summary(topic, sentences=2, auto_suggest=True)
        speak(summary)
    except wikipedia.exceptions.DisambiguationError:
        speak("That topic has multiple meanings. Please be more specific.")
    except wikipedia.exceptions.PageError:
        speak("I could not find that topic on Wikipedia.")
    except Exception as exc:
        speak("Wikipedia search failed. Check your internet connection.")
        print(f"Wikipedia error: {exc}")


def confirm_system_action(action: str) -> None:
    speak(f"To confirm {action}, type YES in the terminal.")
    if input("Type YES to confirm: ").strip() != "YES":
        speak("Action cancelled.")
        return
    command = "shutdown /s /t 10" if action == "shutdown" else "shutdown /r /t 10"
    subprocess.run(command, shell=True, check=False)
    speak(f"{action.capitalize()} has been scheduled.")


def process_command(query: str) -> bool:
    """Process one recognized utterance. Return False to stop the assistant."""
    query = re.sub(r"\s+", " ", (query or "").lower()).strip(" .,!?")
    if not query:
        return True

    exit_phrases = {"bye", "goodbye", "exit", "exit jar", "quit", "offline", "stop jarvis", "exit jarvis", "deactivate"}
    if query in exit_phrases or query in {"close jarvis", "shut down jarvis"}:
        speak("Going offline. Goodbye.")
        return False

    if "weather" in query or "temperature" in query or "forecast" in query:
        city = extract_weather_city(query)
        if city:
            get_weather(city)
        else:
            speak("Please say the city, for example: weather in Hyderabad.")
    elif query in {"open dashboard", "start dashboard", "launch dashboard", "open jarvis dashboard", "start jarvis dashboard"}:
        start_dashboard()
    elif query.startswith(("open ", "launch ", "start ")):
        target = re.sub(r"^(open|launch|start)\s+", "", query).strip()
        open_application(target)
    elif any(phrase in query for phrase in ("play music", "play the music", "play song", "play a song", "start music")):
        play_music()
    elif "next song" in query or query == "next":
        next_song()
    elif "previous song" in query or query == "previous":
        previous_song()
    elif "pause" in query and ("music" in query or "song" in query):
        pause_music()
    elif ("resume" in query or "continue" in query) and ("music" in query or "song" in query):
        resume_music()
    elif "stop" in query and ("music" in query or "song" in query):
        stop_music()
    elif query.startswith(("remember ", "set a reminder ", "remind me to ", "add reminder ")):
        reminder = re.sub(r"^(remember|set a reminder|remind me to|add reminder)\s*", "", query)
        add_reminder(reminder)
    elif query in {"reminders", "my reminders", "show my reminders"} or "read my reminders" in query or "show reminders" in query or "list reminders" in query:
        read_reminders()
    elif "screenshot" in query or "screen shot" in query:
        take_screenshot()
    elif "system status" in query or "system information" in query or "cpu usage" in query:
        system_status()
    elif query.startswith("wikipedia "):
        search_wikipedia(query.removeprefix("wikipedia ").strip())
    elif "joke" in query:
        speak(pyjokes.get_joke())
    elif "who are you" in query or "introduce yourself" in query:
        speak("I am Jarvis, your personal Windows desktop assistant.")
    elif "shutdown computer" in query or "shut down computer" in query:
        confirm_system_action("shutdown")
    elif "restart computer" in query:
        confirm_system_action("restart")
    elif "time" in query:
        speak(f"The time is {datetime.now().strftime('%I:%M %p')}.")
    elif "date" in query or "today's day" in query:
        speak(f"Today is {datetime.now().strftime('%d %B %Y')}.")
    else:
        speak("I did not understand that command. Try saying open Chrome, weather in Hyderabad, or play music.")
    return True


def main() -> None:
    speak("Jarvis is ready. How can I help you?")
    try:
        while True:
            try:
                if DASHBOARD_CONTROL_FILE.exists():
                    control = DASHBOARD_CONTROL_FILE.read_text(encoding="utf-8").strip().lower()
                    DASHBOARD_CONTROL_FILE.unlink(missing_ok=True)
                    if control in {"deactivate", "exit"}:
                        speak("Jarvis assistant deactivated from the dashboard. Goodbye.")
                        break
                if not process_command(take_command()):
                    break
            except KeyboardInterrupt:
                print("\nKeyboard interrupt received.")
                break
            except Exception as exc:
                print(f"Command processing error: {exc}")
                speak("Something went wrong. I am still running.")
    finally:
        if audio_available:
            try:
                mixer.quit()
            except Exception:
                pass
        print("\nJarvis stopped.")


if __name__ == "__main__":
    main()
