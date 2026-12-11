import importlib.util
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "simulate_location", ROOT / "simulate_location.py"
)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class ParseRsdTest(unittest.TestCase):
    def test_tunneld_log_format(self):
        log = "2026-01-01 Created tunnel for device, rsd fd7b:e5b:6f53::1 64337"
        self.assertEqual(module.parse_rsd(log), ("fd7b:e5b:6f53::1", "64337"))

    def test_start_tunnel_format(self):
        log = "Interface: utun6\nRSD Address: fd7b:e5b:6f53::1\nRSD Port: 64337\n"
        self.assertEqual(module.parse_rsd(log), ("fd7b:e5b:6f53::1", "64337"))

    def test_uses_latest_match(self):
        log = "rsd fd00::1 1111\nrsd fd00::2 2222\n"
        self.assertEqual(module.parse_rsd(log), ("fd00::2", "2222"))

    def test_no_match(self):
        self.assertIsNone(module.parse_rsd("waiting for device..."))


class ValidateCoordinatesTest(unittest.TestCase):
    def test_valid(self):
        module.validate_coordinates(22.98667, 120.23367)
        module.validate_coordinates(-90, 180)

    def test_invalid_latitude(self):
        with self.assertRaises(ValueError):
            module.validate_coordinates(91, 120)

    def test_invalid_longitude(self):
        with self.assertRaises(ValueError):
            module.validate_coordinates(22, 181)


class CliTest(unittest.TestCase):
    def test_missing_coordinates_returns_usage_error(self):
        self.assertEqual(module.main([]), 2)

    def test_invalid_coordinates_returns_usage_error(self):
        self.assertEqual(module.main(["999", "120"]), 2)


if __name__ == "__main__":
    unittest.main()
