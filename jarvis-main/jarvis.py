import datetime
import os
import webbrowser as wb
import pyautogui
import psutil
import pyjokes
import requests
import wikipedia
import speech_recognition as sr
from gtts import gTTS
from pygame import mixer  # For playing the MP3
import time as t

# --- ENGINE CONFIGURATION ---
mixer.init()

def speak(audio):
    print(f"Jarvis: {audio}")
    # Generate the speech file
    tts = gTTS(text=audio, lang='en')
    filename = "temp_voice.mp3"
    
    try:
        tts.save(filename)
        mixer.music.load(filename)
        mixer.music.play()
        
        # Wait for audio to finish playing
        while mixer.music.get_busy():
            t.sleep(0.1)
            
        mixer.music.unload()
        os.remove(filename) # Keep your folder clean
    except Exception as e:
        print(f"Audio Error: {e}")

# --- MUSIC & FILE FUNCTIONS ---

# Setup
music_dir = "D:\\Projects\\Jarvis\\Jarvis\\Music"  # Change this to your music folder path
# Get list of songs once at the start
songs = [f for f in os.listdir(music_dir) if f.endswith(('.mp3', '.wav'))]
current_song_index = 0

def play_song():
    global current_song_index
    song_path = os.path.join(music_dir, songs[current_song_index])
    speak(f"Playing {songs[current_song_index]}")
    os.startfile(song_path)

def play_next():
    global current_song_index
    current_song_index = (current_song_index + 1) % len(songs) # Moves to next, loops to start
    play_song()

def play_previous():
    global current_song_index
    current_song_index = (current_song_index - 1) % len(songs) # Moves back, loops to end
    play_song()

def stop_music():
    speak("Stopping music")
    # This task kills the most common Windows players. 
    # Change "Microsoft.Media.Player.exe" if you use VLC (vlc.exe) or Chrome.
    os.system("taskkill /f /im Microsoft.Media.Player.exe") 

def personal():
    speak(
        "I am Jarvis, version 1.0, I am an AI assistent, I am developed by Anmol on 03 March 2025 in INDIA"
    )
    speak("Now i hope you know me")

def takeCommand():
    r = sr.Recognizer()
    with sr.Microphone() as source:
        print("Listening...")
        r.pause_threshold = 1
        r.adjust_for_ambient_noise(source)
        audio = r.listen(source)
    try:
        print("Recognizing...")
        query = r.recognize_google(audio, language='en-in')
        print(f"User: {query}\n")
    except:
        return "None"
    return query.lower()

def read_reminders():
    """Reads the reminder list created earlier."""
    if os.path.exists("data.txt"):
        with open("data.txt", "r") as f:
            lines = f.readlines()
            if not lines:
                speak("The reminder list is empty, sir.")
            else:
                speak("Here are your reminders:")
                for line in lines:
                    speak(line.strip())
    else:
        speak("I couldn't find a reminder file.")

def take_screenshot():
    # 1. Define the folder path (Change this to your desired folder)
    folder_path = "D:\\Projects\\Jarvis\\Jarvis\\Music\\Screenshots"
    
    # 2. Create the folder if it doesn't exist
    if not os.path.exists(folder_path):
        os.makedirs(folder_path)
    
    # 3. Create a timestamp (Format: Year-Month-Day_Hour-Minute-Second)
    # We use hyphens/underscores because filenames can't have colons (:)
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    filename = f"screenshot_{timestamp}.png"
    
    # 4. Join the folder path and filename
    full_path = os.path.join(folder_path, filename)
    
    # 5. Take and save the shot
    img = pyautogui.screenshot()
    img.save(full_path)
    
    print(f"Saved to: {full_path}")
    speak(f"Done! Screenshot saved as screenshot {timestamp}")

def open_app(query):
    """Opens local applications based on path."""
    # Replace these paths with the actual paths on your computer
    apps = {
        "chrome": "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",  
        "notepad": "notepad.exe",
        "outlook": "C:\\Program Files\\Microsoft Office\\Office16\\OUTLOOK.EXE",
        "ms word": "C:\\Program Files\\Microsoft Office\\Office16\\WINWORD.EXE",
        "excel": "C:\\Program Files\\Microsoft Office\\Office16\\EXCEL.EXE",
        "powerpoint": "C:\\Program Files\\Microsoft Office\\Office16\\POWERPNT.EXE",  
    }
    
    for app_name in apps:
        if app_name in query:
            speak(f"Opening {app_name}")
            os.startfile(apps[app_name])
            return
    speak("Application path not found in my database.")

# --- JARVIS LOGIC ---
def wishme():
    hour = datetime.datetime.now().hour
    if 6 <= hour < 12:
        speak("Good Morning sir!")
    elif 12 <= hour < 18:
        speak("Good Afternoon sir!")
    else:
        speak("Good Evening sir!")
    speak("Jarvis is at your service. Tell me, how can I help you today?")

if __name__ == "__main__":
    wishme()
    
    while True:
        query = takeCommand()

        # 1. TIME & DATE
        if 'time' in query:
            speak(f"The current time is {datetime.datetime.now().strftime('%H:%M')}")

        elif 'date' in query:
            speak(f"Today is {datetime.datetime.now().strftime('%B %d, %Y')}")

        # 2. WIKIPEDIA
        elif 'wikipedia' in query:
            speak("Searching Wikipedia...")
            query = query.replace("wikipedia", "")
            try:
                results = wikipedia.summary(query, sentences=2)
                speak("According to Wikipedia...")
                speak(results)
            except:
                speak("I couldn't find anything on that topic.")

        # 3. WEATHER
        elif 'weather' in query or 'temperature' in query:
            speak("Which city, sir?")
            city = takeCommand()
            api_key = "a45620dd6fb6be0b9d5edbad0893f2a7" # Replace with your OpenWeatherMap API key
            url = f"http://api.openweathermap.org/data/2.5/weather?q={city}&appid={api_key}&units=metric"
            data = requests.get(url).json()
            if data["cod"] != "404":
                temp = data["main"]["temp"]
                desc = data["weather"][0]["description"]
                speak(f"The temperature in {city} is {temp} degrees Celsius with {desc}.")

        # 4. SYSTEM STATUS
        elif 'system status' in query or 'cpu' in query or 'battery' in query:
            usage = str(psutil.cpu_percent())
            battery = psutil.sensors_battery()
            speak(f"CPU is at {usage} percent and battery is at {battery.percent} percent.")

        # 5. REMINDERS
        elif 'reminder' in query:
            speak("What should I remember?")
            data = takeCommand()
            with open("data.txt", "a") as f:  # Create the file if it doesn't exist, and append to it
                f.write(f"\n{data}")
            speak(f"Noted. I'll remember that you said: {data}")

        # 6. SCREENSHOT
        elif 'screenshot' in query:
            take_screenshot()
        
        # 7. OPEN WEBSITES
        elif 'open google' in query:
            wb.open("google.com")
            speak("Opening Google.")

        # 8. JOKES
        elif 'joke' in query:
            speak(pyjokes.get_joke())

        # 9. SYSTEM CONTROLS
        elif 'restart' in query:
            speak("Restarting the system in 10 seconds.")
            os.system("shutdown /r /t 10")

        elif 'sleep' in query:
            speak("Putting the system to sleep.")
            # For Windows: runs the power shell command for sleep
            os.system("rundll32.exe powrprof.dll,SetSuspendState 0,1,0")

        elif 'shut down' in query:
            speak("Powering down.")
            os.system("shutdown /s /t 5")

        # 10. OFFLINE
        elif 'bye' in query or 'offline' in query:
            speak("Going offline. Goodbye sir!")
            break
        # 11. OPEN LOCAL APPS
        if 'open' in query and ('.exe' not in query): # Trigger for local apps
            open_app(query)

        # 12. READ REMINDERS
        elif 'read my reminders' in query or 'what are my reminders' in query:
            read_reminders()

        
        # 13. MUSIC CONTROLS
        elif 'play song' in query or 'play music' in query:
            current_song_index = 0 # Always start with the first song
            play_song()

        elif 'next' in query:
            play_next()

        elif 'previous' in query:
            play_previous()

        elif 'stop' in query and 'music' in query:
            stop_music()

        # 14. PERSONAL INFO
        elif ("tell me about yourself" in query):
            personal()