"""Tests unitarios del control remoto (sin tocar %APPDATA% ni el servidor)."""
from __future__ import annotations

import os
import sys
import unittest
from unittest.mock import MagicMock, patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from PIL import Image

from neon_server import remote


class RemoteTests(unittest.TestCase):
    def test_capture_screenshot_returns_jpeg(self) -> None:
        image = Image.new("RGB", (4, 4), (255, 0, 0))
        with patch.object(remote.ImageGrab, "grab", return_value=image) as grab:
            data = remote.capture_screenshot()
        grab.assert_called_once_with()
        self.assertIsInstance(data, bytes)
        self.assertEqual(data[:2], b"\xff\xd8")
        self.assertEqual(data[-2:], b"\xff\xd9")

    def test_capture_screenshot_quality_is_clamped(self) -> None:
        image = Image.new("RGB", (8, 8), (255, 0, 0))
        with patch.object(remote.ImageGrab, "grab", return_value=image), \
             patch.object(image, "save", wraps=image.save) as save:
            data = remote.capture_screenshot(150)
        self.assertEqual(data[:2], b"\xff\xd8")
        self.assertEqual(save.call_args.kwargs["quality"], 100)

    def test_capture_screenshot_converts_non_rgb(self) -> None:
        image = Image.new("RGBA", (4, 4), (0, 255, 0, 128))
        with patch.object(remote.ImageGrab, "grab", return_value=image):
            data = remote.capture_screenshot()
        self.assertEqual(data[:2], b"\xff\xd8")

    def test_move_mouse_uses_normalized_coordinates(self) -> None:
        u32 = MagicMock()
        u32.GetSystemMetrics.side_effect = [1920, 1080]
        with patch.object(remote, "user32", u32):
            remote.move_mouse(0.5, 0.5)
        self.assertEqual(u32.GetSystemMetrics.call_count, 2)
        u32.SetCursorPos.assert_called_once_with(960, 540)

    def test_move_mouse_rejects_out_of_range(self) -> None:
        u32 = MagicMock()
        with patch.object(remote, "user32", u32):
            with self.assertRaises(ValueError):
                remote.move_mouse(1.5, 0.5)
        u32.SetCursorPos.assert_not_called()

    def test_press_key_unknown_returns_false(self) -> None:
        u32 = MagicMock()
        with patch.object(remote, "user32", u32):
            self.assertFalse(remote.press_key("f13"))
        u32.keybd_event.assert_not_called()

    def test_press_key_known_returns_true(self) -> None:
        u32 = MagicMock()
        with patch.object(remote, "user32", u32):
            self.assertTrue(remote.press_key("enter"))
        self.assertEqual(
            [call.args for call in u32.keybd_event.call_args_list],
            [(0x0D, 0, 0, 0), (0x0D, 0, remote.KEYEVENTF_KEYUP, 0)],
        )

    def test_click_sends_down_and_up_without_exception(self) -> None:
        u32 = MagicMock()
        with patch.object(remote, "user32", u32):
            self.assertTrue(remote.click("left"))
            self.assertTrue(remote.click("right"))
        self.assertEqual(
            [call.args for call in u32.mouse_event.call_args_list],
            [
                (remote.MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0),
                (remote.MOUSEEVENTF_LEFTUP, 0, 0, 0, 0),
                (remote.MOUSEEVENTF_RIGHTDOWN, 0, 0, 0, 0),
                (remote.MOUSEEVENTF_RIGHTUP, 0, 0, 0, 0),
            ],
        )

    def test_click_rejects_invalid_button(self) -> None:
        with self.assertRaises(ValueError):
            remote.click("middle")


if __name__ == "__main__":
    unittest.main()
