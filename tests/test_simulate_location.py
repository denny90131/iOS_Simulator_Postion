import importlib.util
import pathlib
import types
import unittest
from unittest import mock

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


class LauncherTest(unittest.TestCase):
    def test_bat_files_are_ascii_only(self):
        # 字碼頁 950 下，cmd 會把 UTF-8 中文行解析錯位而無法啟動
        for path in (*ROOT.glob("*.bat"), *ROOT.glob("packaging/*.bat")):
            self.assertTrue(path.read_bytes().isascii(), path.name)

    def test_ps1_files_have_bom(self):
        # Windows PowerShell 5.1 會把沒有 BOM 的 UTF-8 當成 ANSI，導致語法錯誤
        for path in (*ROOT.glob("*.ps1"), *ROOT.glob("packaging/*.ps1")):
            self.assertTrue(path.read_bytes().startswith(b"\xef\xbb\xbf"), path.name)


class IphoneReadyTest(unittest.TestCase):
    def setUp(self):
        for target in ("builtins.print", "time.sleep"):
            patcher = mock.patch(target)
            patcher.start()
            self.addCleanup(patcher.stop)

    def check(self, *, connected=True, statuses=(True,)):
        with mock.patch.object(module, "ensure_usbmuxd", return_value=True), \
             mock.patch.object(module, "is_iphone_connected", return_value=connected), \
             mock.patch.object(module, "developer_mode_status", side_effect=list(statuses)), \
             mock.patch.object(module, "run_pmd3") as run:
            return module.ensure_iphone_ready(timeout=0), run

    def test_ready(self):
        self.assertTrue(self.check()[0])

    def test_not_connected(self):
        self.assertFalse(self.check(connected=False)[0])

    def test_not_trusted(self):
        self.assertFalse(self.check(statuses=(None, None))[0])

    def test_trusted_while_waiting(self):
        self.assertTrue(self.check(statuses=(None, True, True))[0])

    def test_developer_mode_off_reveals_setting(self):
        ready, run = self.check(statuses=(False,))
        self.assertFalse(ready)
        run.assert_called_once_with("amfi", "reveal-developer-mode")

    def test_usbmux_list_parsing(self):
        for stdout, expected in (
            ('[{"ConnectionType": "USB"}]', True),
            ('[{"ConnectionType": "Network"}]', False),
            ("[]", False),
            ("", False),
        ):
            with mock.patch.object(module, "run_pmd3",
                                   return_value=types.SimpleNamespace(stdout=stdout)):
                self.assertEqual(module.is_iphone_connected(), expected)


class RunWithoutTunneldTest(unittest.TestCase):
    def run_flow(self, codes, clear=False):
        with mock.patch("builtins.print"), \
             mock.patch.object(module, "run_simulate_location", side_effect=codes) as sim, \
             mock.patch.object(module, "run_pmd3") as run:
            return module.run_without_tunneld(clear, 25.0, 121.5), sim, run

    def test_success_does_not_mount(self):
        code, sim, run = self.run_flow([0])
        self.assertEqual(code, 0)
        sim.assert_called_once_with("set", None, None, 25.0, 121.5)
        run.assert_not_called()

    def test_mounts_and_retries_once(self):
        code, sim, run = self.run_flow([1, 0], clear=True)
        self.assertEqual((code, sim.call_count, run.call_count), (0, 2, 1))

    def test_reports_failure_after_retry(self):
        self.assertEqual(self.run_flow([1, 1])[0], 1)


if __name__ == "__main__":
    unittest.main()
