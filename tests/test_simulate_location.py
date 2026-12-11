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
    def test_invalid_coordinates_returns_usage_error(self):
        self.assertEqual(module.main(["999", "120"]), 2)


class GeocodeTest(unittest.TestCase):
    def setUp(self):
        self.orig_nominatim = module._geocode_nominatim
        self.orig_photon = module._geocode_photon

    def tearDown(self):
        module._geocode_nominatim = self.orig_nominatim
        module._geocode_photon = self.orig_photon

    def test_parse_coordinate_pair(self):
        self.assertEqual(module.parse_coordinate_pair("22.98667,120.23367"),
                         (22.98667, 120.23367))
        self.assertEqual(module.parse_coordinate_pair("22.98667 120.23367"),
                         (22.98667, 120.23367))
        self.assertIsNone(module.parse_coordinate_pair("台北101"))

    def test_query_variants_add_taiwan_and_strip_house_number(self):
        variants = module._query_variants("台北市信義區信義路五段7號")
        self.assertEqual(variants[0], ("台北市信義區信義路五段7號", False, True))
        self.assertIn(("台北市信義區信義路五段", True, True), variants)

    def test_geocode_address_found(self):
        module._geocode_nominatim = lambda q, countrycodes=None: (25.0338, 121.5645, "台北101, 臺灣")
        lat, lon, name = module.geocode_address("台北101")
        self.assertEqual((lat, lon), (25.0338, 121.5645))
        self.assertIn("台北101", name)

    def test_geocode_address_not_found(self):
        module._geocode_nominatim = lambda q, countrycodes=None: None
        module._geocode_photon = lambda q, taiwan_only=False: None
        with self.assertRaises(module.GeocodeNotFound):
            module.geocode_address("不存在的地方")

    def test_prompt_reasks_when_not_found(self):
        module._geocode_nominatim = lambda q, countrycodes=None: None
        module._geocode_photon = lambda q, taiwan_only=False: None
        answers = iter(["不存在的地方", "22.98667,120.23367"])
        result = module.prompt_for_location(input_fn=lambda prompt="": next(answers))
        self.assertEqual(result, (22.98667, 120.23367, None))

    def test_prompt_quit(self):
        result = module.prompt_for_location(input_fn=lambda prompt="": "q")
        self.assertIsNone(result)


if __name__ == "__main__":
    unittest.main()
