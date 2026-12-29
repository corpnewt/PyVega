"""Run with python3 -m unittest discover -s tests on a Tk display."""
import unittest
from unittest.mock import patch

import PyVega


class ManualInputTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(PyVega.tk.Tk, "mainloop"):
            cls.app = PyVega.PyVega()
        cls.window = cls.app.window
        cls.window.update()

    @classmethod
    def tearDownClass(cls):
        cls.window.destroy()

    def setUp(self):
        self.app.select_vega("Vega 64")
        self.app.select_value("Core Clock (MHz)")
        self.window.update()

    def enter(self, scale, value, event="<Return>", **coords):
        scale.focus_force()
        self.window.update()
        with patch.object(PyVega.sd, "askstring", return_value=value) as ask:
            scale.event_generate(event, **coords)
            self.window.update()
        ask.assert_called_once()
        return ask.call_args[1]["initialvalue"]

    def test_all_setting_groups(self):
        for group, count in zip(self.app.setting_list, (8, 8, 4, 1)):
            self.app.select_value(group)
            self.window.update()
            self.assertEqual(len(self.app.sliders), count)
            for item in self.app.sliders:
                name = item["value"]["name"]
                scale = item["slider"]
                self.enter(scale, "1237")
                self.assertEqual(scale.get(), 1237)
                self.assertEqual(self.app.settings["defaults"][name], 1237)

    def test_fixed_controls_and_reset(self):
        app = self.app
        for scale, name in ((app.fs1, "minFan"), (app.fs2, "freeFan"),
                            (app.fs3, "downFan"), (app.fs4, "maxFan"),
                            (app.fs5, "senFan"), (app.temp_target, "tempLine"),
                            (app.power_target, "power")):
            for bound in ("from", "to"):
                value = int(scale[bound])
                self.enter(scale, str(value), "<KP_Enter>")
                self.assertEqual(int(app.settings["defaults"][name]), value)
        app.defaults()
        self.window.update()
        self.assertEqual(app.fs5.get(), 4836)
        self.assertEqual(app.temp_target.get(), 70)

    def test_click_value_and_cancel(self):
        scale = self.app.fs5
        x, y = scale.coords()
        current = self.enter(scale, None, "<Button-1>", x=x, y=y//2)
        self.assertEqual(int(current), 4836)
        self.assertEqual(scale.get(), 4836)
        self.enter(scale, "03456", "<Button-1>", x=x, y=y//2)
        self.assertEqual(scale.get(), 3456)

    def test_track_still_drags(self):
        scale = self.app.fs5
        x, y = scale.coords()
        with patch.object(PyVega.sd, "askstring") as ask:
            scale.event_generate("<Button-1>", x=x, y=y)
            scale.event_generate("<B1-Motion>", x=x-10, y=y)
            scale.event_generate("<ButtonRelease-1>", x=x-10, y=y)
            self.window.update()
        ask.assert_not_called()
        self.assertLess(scale.get(), 4836)
        self.assertEqual(int(self.app.settings["defaults"]["senFan"]), scale.get())

    def test_invalid_input_can_be_corrected_or_cancelled(self):
        scale = self.app.temp_target
        scale.focus_force()
        self.window.update()
        with patch.object(PyVega.sd, "askstring", side_effect=["", "abc", "7_0", "70.1", "9", "101", None, "73"]), \
             patch.object(PyVega.mb, "showwarning") as warning:
            scale.event_generate("<Return>")
            self.window.update()
            self.assertEqual(warning.call_count, 6)
            self.assertEqual(scale.get(), 70)
            scale.event_generate("<Return>")
            self.window.update()
            self.assertEqual(scale.get(), 73)
