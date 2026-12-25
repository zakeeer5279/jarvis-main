"""Offline smoke tests for Jarvis command routing and local helpers."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import jarvis


class JarvisSmokeTests(unittest.TestCase):
    def test_module_imports(self):
        self.assertTrue(callable(jarvis.main))
        self.assertTrue(callable(jarvis.process_command))

    def test_get_songs_filters_extensions_case_insensitively(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            music_dir = Path(temp_dir)
            (music_dir / "track.MP3").touch()
            (music_dir / "voice.txt").touch()
            (music_dir / "sound.ogg").touch()
            with patch.object(jarvis, "MUSIC_DIR", music_dir):
                self.assertEqual(
                    [p.name for p in jarvis.get_songs()],
                    ["sound.ogg", "track.MP3"],
                )

    def test_empty_query_is_safe(self):
        self.assertTrue(jarvis.process_command(""))

    def test_exit_command_stops_loop(self):
        with patch.object(jarvis, "speak"):
            self.assertFalse(jarvis.process_command("exit"))

    def test_weather_command_routes_city(self):
        with patch.object(jarvis, "get_weather") as weather:
            self.assertTrue(jarvis.process_command("weather in Hyderabad"))
            weather.assert_called_once_with("hyderabad")

    def test_open_command_routes_application(self):
        with patch.object(jarvis, "open_application") as opener:
            self.assertTrue(jarvis.process_command("open notepad"))
            opener.assert_called_once_with("notepad")

    def test_reminder_command_routes_text(self):
        with patch.object(jarvis, "add_reminder") as reminder:
            self.assertTrue(jarvis.process_command("remember call the bank"))
            reminder.assert_called_once_with("call the bank")


if __name__ == "__main__":
    unittest.main()
