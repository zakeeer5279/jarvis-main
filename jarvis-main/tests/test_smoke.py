"""Offline tests for Jarvis command routing and helper functions."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import jarvis


class JarvisTests(unittest.TestCase):
    def test_module_imports(self):
        self.assertTrue(callable(jarvis.main))

    def test_empty_query_is_safe(self):
        self.assertTrue(jarvis.process_command(""))

    def test_exit_phrases_stop_loop(self):
        with patch.object(jarvis, "speak"):
            for phrase in ("exit", "exit jar", "exit jarvis", "deactivate", "goodbye"):
                self.assertFalse(jarvis.process_command(phrase), phrase)

    def test_weather_natural_language_extracts_city(self):
        cases = {
            "what is weather report in Hyderabad": "hyderabad",
            "what is the weather in Hyderabad": "hyderabad",
            "tell me the temperature for Mumbai today": "mumbai",
            "weather in Delhi": "delhi",
        }
        for phrase, expected in cases.items():
            self.assertEqual(jarvis.extract_weather_city(phrase), expected)

    def test_weather_command_routes_city(self):
        with patch.object(jarvis, "get_weather") as weather:
            jarvis.process_command("what is weather report in Hyderabad")
            weather.assert_called_once_with("hyderabad")

    def test_open_chrome_routes_to_application_handler(self):
        with patch.object(jarvis, "open_application") as opener:
            jarvis.process_command("open Chrome")
            opener.assert_called_once_with("chrome")

    def test_open_naukri_profile_routes(self):
        with patch.object(jarvis, "open_application") as opener:
            jarvis.process_command("open my naukri profile")
            opener.assert_called_once_with("my naukri profile")

    def test_dashboard_command_routes(self):
        with patch.object(jarvis, "start_dashboard") as starter:
            jarvis.process_command("open dashboard")
            starter.assert_called_once_with()

    def test_reminders_shortcut_routes(self):
        with patch.object(jarvis, "read_reminders") as reader:
            jarvis.process_command("reminders")
            reader.assert_called_once_with()

    def test_music_phrase_routes(self):
        with patch.object(jarvis, "play_music") as play:
            jarvis.process_command("play the music")
            play.assert_called_once_with()

    def test_music_file_filter_is_case_insensitive(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "track.MP3").touch()
            (root / "voice.txt").touch()
            (root / "sound.ogg").touch()
            with patch.object(jarvis, "MUSIC_DIR", root):
                self.assertEqual([p.name for p in jarvis.get_songs()], ["sound.ogg", "track.MP3"])

    def test_reminder_phrases_route(self):
        with patch.object(jarvis, "add_reminder") as reminder:
            jarvis.process_command("remind me to call the bank")
            reminder.assert_called_once_with("call the bank")

    def test_show_reminders_routes(self):
        with patch.object(jarvis, "read_reminders") as reader:
            jarvis.process_command("show reminders")
            reader.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
