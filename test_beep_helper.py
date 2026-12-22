import os
import tempfile
import unittest
import wave
from unittest import mock

from beep_helper import BeepHelperApp, write_tone


class WriteToneTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = os.path.join(folder.name, "tone.wav")

    def read_samples(self):
        with wave.open(self.path, "rb") as wav:
            frames = wav.readframes(wav.getnframes())
        return memoryview(frames).cast("h")

    def test_each_profile_is_a_short_mono_16_bit_wav(self):
        for profile_id, seconds in [(1, 0.32), (2, 0.41), (3, 0.35)]:
            with self.subTest(profile=profile_id):
                write_tone(self.path, profile_id, 35)
                with wave.open(self.path, "rb") as wav:
                    self.assertEqual(wav.getnchannels(), 1)
                    self.assertEqual(wav.getsampwidth(), 2)
                    self.assertEqual(wav.getnframes(), int(wav.getframerate() * seconds))

    def test_lower_volume_gives_a_quieter_tone(self):
        write_tone(self.path, 1, 1)
        quiet = max(map(abs, self.read_samples()))
        write_tone(self.path, 1, 100)
        loud = max(map(abs, self.read_samples()))
        self.assertLess(quiet, loud)


class ScheduleBeepTest(unittest.TestCase):
    def next_delay(self, now):
        """Milliseconds to the next beep, for a 1 second beep due at 100 and handled at now."""
        app = mock.Mock(is_running=True)
        with mock.patch("time.monotonic", return_value=now):
            BeepHelperApp.schedule_beep(app, 1, 100)
        return app.root.after.call_args.args[0]

    def test_a_late_beep_does_not_delay_the_next_one(self):
        self.assertEqual(self.next_delay(now=100.25), 750)

    def test_missed_beeps_are_skipped(self):
        self.assertEqual(self.next_delay(now=500), 1000)


class IntervalInputTest(unittest.TestCase):
    def start(self, text):
        app = mock.Mock(is_running=False)
        app.interval_var.get.return_value = text
        with mock.patch("beep_helper.messagebox.showerror"):
            BeepHelperApp.toggle_beeper(app)
        return app

    def test_decimal_comma_is_accepted(self):
        app = self.start("2,5")
        app.schedule_beep.assert_called_once_with(2.5, mock.ANY)

    def test_shortest_interval_is_half_a_second(self):
        self.start("0.5").schedule_beep.assert_called_once()
        self.start("0.49").schedule_beep.assert_not_called()


if __name__ == "__main__":
    unittest.main()
