import os
import tempfile
import time
import webbrowser
from datetime import datetime
from pathlib import Path

import psutil
import pyautogui
import pyjokes
import requests
import speech_recognition as sr
import wikipedia
from dotenv import load_dotenv
from gtts import gTTS
from pygame import mixer

# Paths and configuration
BASE_DIR = Path(__file__).resolve().parent
MUSIC_DIR = BASE_DIR / "Music"
SCREENSHOT_DIR = BASE_DIR / "Screenshots"
DATA_DIR = BASE_DIR / "data"
REMINDER_FILE = DATA_DIR / "reminders.txt"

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
except Exception as error:
    print(f"Audio initialization warning: {error}")


def speak(message):
    """Print and speak a message. Uses a temporary MP3 file."""
    print(f"\nJarvis: {message}")
    if not audio_available:
        return

    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False, dir=BASE_DIR) as f:
            temp_path = f.name
        gTTS(text=str(message), lang="en").save(temp_path)
        mixer.music.load(temp_path)
        mixer.music.play()
        while mixer.music.get_busy():
            time.sleep(0.1)
    except Exception as error:
        print(f"Speech output error: {error}")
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


def take_command():
    """Listen once and return recognized speech in lowercase."""
    recognizer = sr.Recognizer()
    try:
        with sr.Microphone() as source:
            print("\nListening...")
            recognizer.adjust_for_ambient_noise(source, duration=0.5)
            audio = recognizer.listen(source, timeout=5, phrase_time_limit=8)
        print("Recognizing...")
        query = recognizer.recognize_google(audio, language="en-IN")
        print(f"You: {query}")
        return query.lower().strip()
    except sr.WaitTimeoutError:
        print("No speech detected.")
    except sr.UnknownValueError:
        print("Sorry, I could not understand.")
    except sr.RequestError as error:
        print(f"Speech recognition service error: {error}")
    except Exception as error:
        print(f"Voice input error: {error}")
    return ""


def get_songs():
    return sorted(
        (p for p in MUSIC_DIR.iterdir()
         if p.is_file() and p.suffix.lower() in MUSIC_FORMATS),
        key=lambda p: p.name.lower()
    )


def play_music(index=0):
    global current_song_index
    if not audio_available:
        speak("The audio player is unavailable.")
        return
    songs = get_songs()
    if not songs:
        speak("Your Music folder is empty. Add music files first.")
        return
    current_song_index = index % len(songs)
    song = songs[current_song_index]
    # Announce before playback: speech and music share pygame's music channel.
    speak(f"Playing {song.stem}")
    try:
        mixer.music.load(str(song))
        mixer.music.play()
    except Exception as error:
        speak("I could not play that song.")
        print(f"Music error: {error}")


def next_song():
    if get_songs():
        play_music(current_song_index + 1)
    else:
        speak("No songs are available.")


def previous_song():
    if get_songs():
        play_music(current_song_index - 1)
    else:
        speak("No songs are available.")


def pause_music():
    if audio_available and mixer.music.get_busy():
        mixer.music.pause()
        print("Jarvis: Music paused.")
    else:
        speak("No music is currently playing.")


def resume_music():
    if audio_available:
        mixer.music.unpause()
        print("Jarvis: Resuming music.")


def stop_music():
    if audio_available:
        mixer.music.stop()
    speak("Music stopped.")


def system_status():
    try:
        cpu = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory().percent
        battery = psutil.sensors_battery()
        message = f"CPU usage is {cpu} percent. Memory usage is {memory} percent."
        message += (f" Battery level is {battery.percent} percent."
                    if battery is not None
                    else " Battery information is not available.")
        speak(message)
    except Exception as error:
        speak("I could not retrieve system information.")
        print(f"System status error: {error}")


def get_weather(city):
    if not WEATHER_API_KEY:
        speak("Weather is not configured. Add your API key to the .env file.")
        return
    try:
        response = requests.get(
            "https://api.openweathermap.org/data/2.5/weather",
            params={"q": city, "appid": WEATHER_API_KEY, "units": "metric"},
            timeout=10
        )
        response.raise_for_status()
        data = response.json()
        temp = data["main"]["temp"]
        description = data["weather"][0]["description"]
        speak(f"The temperature in {city} is {temp} degrees Celsius with {description}.")
    except requests.RequestException as error:
        speak("I could not connect to the weather service.")
        print(f"Weather request error: {error}")
    except (KeyError, IndexError, ValueError) as error:
        speak("The weather service returned unexpected information.")
        print(f"Weather data error: {error}")


def open_application(name):
    apps = {
        "notepad": "notepad.exe",
        "calculator": "calc.exe",
        "file explorer": "explorer.exe"
    }
    sites = {
        "google": "https://www.google.com",
        "youtube": "https://www.youtube.com",
        "github": "https://github.com",
        "linkedin": "https://www.linkedin.com"
    }
    try:
        if name in sites:
            webbrowser.open(sites[name])
        elif name in apps:
            os.startfile(apps[name])
        else:
            speak(f"I do not have {name} configured yet.")
            return
        speak(f"Opening {name}.")
    except Exception as error:
        speak(f"I could not open {name}.")
        print(f"Application error: {error}")


def add_reminder(reminder):
    if not reminder:
        speak("I did not hear the reminder.")
        return
    try:
        stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
        with REMINDER_FILE.open("a", encoding="utf-8") as file:
            file.write(f"{stamp} | {reminder}\n")
        speak("Your reminder has been saved.")
    except OSError as error:
        speak("I could not save your reminder.")
        print(f"Reminder error: {error}")


def read_reminders():
    try:
        if not REMINDER_FILE.exists() or not REMINDER_FILE.read_text(encoding="utf-8").strip():
            speak("You do not have any saved reminders.")
            return
        speak("Here are your saved reminders.")
        print(REMINDER_FILE.read_text(encoding="utf-8"))
    except OSError as error:
        speak("I could not read your reminders.")
        print(f"Reminder error: {error}")


def take_screenshot():
    try:
        path = SCREENSHOT_DIR / datetime.now().strftime("screenshot_%Y%m%d_%H%M%S.png")
        pyautogui.screenshot().save(path)
        speak("Screenshot saved successfully.")
        print(f"Saved to: {path}")
    except Exception as error:
        speak("I could not take a screenshot.")
        print(f"Screenshot error: {error}")


def search_wikipedia(topic):
    try:
        result = wikipedia.summary(topic, sentences=2, auto_suggest=True)
        speak("According to Wikipedia.")
        speak(result)
    except wikipedia.exceptions.DisambiguationError:
        speak("That topic has multiple meanings. Please be more specific.")
    except wikipedia.exceptions.PageError:
        speak("I could not find that topic on Wikipedia.")
    except Exception as error:
        speak("Wikipedia search failed.")
        print(f"Wikipedia error: {error}")


def confirm_system_action(action):
    speak(f"To confirm {action}, type YES in the terminal.")
    if input("Type YES to confirm: ").strip() != "YES":
        speak("Action cancelled.")
        return
    command = "shutdown /s /t 10" if action == "shutdown" else "shutdown /r /t 10"
    os.system(command)
    speak(f"{action.capitalize()} has been scheduled.")


def process_command(query):
    """Handle one command. Return False when Jarvis should exit."""
    if not query:
        return True
    query = query.lower().strip()

    if query in {"bye", "exit", "quit", "offline", "stop jarvis"}:
        speak("Going offline. Goodbye.")
        return False
    elif query.startswith("weather in "):
        get_weather(query.removeprefix("weather in ").strip())
    elif "weather" in query or "temperature" in query:
        speak("Please say weather in followed by the city name.")
    elif query.startswith("wikipedia "):
        search_wikipedia(query.removeprefix("wikipedia ").strip())
    elif "system status" in query or "system information" in query:
        system_status()
    elif "screenshot" in query:
        take_screenshot()
    elif query.startswith("remember "):
        add_reminder(query.removeprefix("remember ").strip())
    elif "read my reminders" in query or "show reminders" in query:
        read_reminders()
    elif query in {"play music", "play song"}:
        play_music()
    elif query in {"next", "next song"}:
        next_song()
    elif query in {"previous", "previous song"}:
        previous_song()
    elif "pause music" in query:
        pause_music()
    elif "resume music" in query:
        resume_music()
    elif "stop music" in query:
        stop_music()
    elif "joke" in query:
        speak(pyjokes.get_joke())
    elif query.startswith("open "):
        open_application(query.removeprefix("open ").strip())
    elif "who are you" in query or "introduce yourself" in query:
        speak("I am Jarvis, your personal desktop assistant.")
    elif "shutdown computer" in query:
        confirm_system_action("shutdown")
    elif "restart computer" in query:
        confirm_system_action("restart")
    elif "time" in query:
        speak(f"The time is {datetime.now().strftime('%I:%M %p')}.")
    elif "date" in query:
        speak(f"Today is {datetime.now().strftime('%d %B %Y')}.")
    else:
        speak("I do not recognize that command yet.")
    return True


def main():
    speak("Initializing Jarvis. How can I help you?")
    try:
        while True:
            try:
                if not process_command(take_command()):
                    break
            except KeyboardInterrupt:
                print("\nKeyboard interrupt received.")
                break
            except Exception as error:
                print(f"Command processing error: {error}")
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
