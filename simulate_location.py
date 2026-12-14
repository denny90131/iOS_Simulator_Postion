#!/usr/bin/env python3
"""iOS 17+ GPS 模擬位置一鍵工具（Windows / macOS / Linux）。

透過 pymobiledevice3 建立 USB tunnel，取得 RSD 位址後設定模擬位置。

用法:
    Windows:  py simulate_location.py <緯度> <經度>
              simulate_location.bat <緯度> <經度>
    macOS:    python3 simulate_location.py <緯度> <經度>

    也可以直接輸入地址 / 地點名稱，程式會自動轉成經緯度後修改定位:
              py simulate_location.py "台北101"
              py simulate_location.py --address "台南市中西區中正路1號"
              py simulate_location.py            （互動模式，查無地點會請你重新輸入）

清除模擬位置:
    py simulate_location.py --clear

注意: Windows 以一般權限執行即可（iOS 17.4 以上）；iOS 17.0 ~ 17.3 需以
系統管理員身分執行，改由 tunneld 建立通道。macOS / Linux 會自動透過 sudo 啟動。
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request

__version__ = "1.3.0"

_RSD_PATTERNS = (
    # tunneld log: "... Created tunnel ... rsd fd7b:e5b:6f53::1 64337 ..."
    re.compile(r"rsd\s+([0-9a-fA-F:]+)\s+(\d+)", re.IGNORECASE),
    # start-tunnel style output
    re.compile(
        r"RSD Address:\s*([0-9a-fA-F:]+).*?RSD Port:\s*(\d+)",
        re.IGNORECASE | re.DOTALL,
    ),
)


def parse_rsd(text: str) -> tuple[str, str] | None:
    """從 tunneld log 文字擷取 (RSD 位址, Port)，找不到回傳 None。"""
    for pattern in _RSD_PATTERNS:
        matches = pattern.findall(text)
        if matches:
            addr, port = matches[-1]
            return addr, port
    return None


def validate_coordinates(lat: float, lon: float) -> None:
    if not -90.0 <= lat <= 90.0:
        raise ValueError(f"緯度必須介於 -90 與 90 之間，收到: {lat}")
    if not -180.0 <= lon <= 180.0:
        raise ValueError(f"經度必須介於 -180 與 180 之間，收到: {lon}")


# --- 地址轉經緯度（geocoding）---
# 使用 OpenStreetMap Nominatim（免 API key），查不到時改用 Photon 備援。
# 先查台灣範圍，避免同名地點被國外結果搶先；台灣查不到才查全球。
# 依 Nominatim 使用政策：每次查詢間隔至少 1 秒，並附上可辨識的 User-Agent。

_USER_AGENT = f"iOS-Simulator-Position/{__version__} (github.com/denny90131/iOS_Simulator_Postion)"
_last_geocode_at = 0.0


class GeocodeNotFound(Exception):
    """查無此地點。"""


def _geocode_request(url: str) -> object:
    global _last_geocode_at
    wait = 1.0 - (time.monotonic() - _last_geocode_at)
    if wait > 0:
        time.sleep(wait)
    request = urllib.request.Request(url, headers={"User-Agent": _USER_AGENT})
    try:
        for attempt in (1, 2):
            try:
                with urllib.request.urlopen(request, timeout=15) as response:
                    return json.loads(response.read().decode("utf-8"))
            except (TimeoutError, OSError):
                if attempt == 2:
                    raise
                time.sleep(2)
    finally:
        _last_geocode_at = time.monotonic()


def _normalize_name(text: str) -> str:
    text = text.replace("臺", "台").lower()
    return re.sub(r"[\s,，、·・\-()（）]", "", text)


def _is_relevant(query: str, candidate: str) -> bool:
    """避免模糊搜尋把同名 / 近音地點找錯（例如二結車站找到二水、葫洲站找到湖州站）。"""
    core = _normalize_name(re.sub(r"[(（].*?[)）]", "", query))
    cand = _normalize_name(candidate)
    if not core or not cand:
        return False
    variants = {core}
    for suffix in ("車站", "捷運站", "站"):
        if core.endswith(suffix) and len(core) > len(suffix):
            variants.add(core[: -len(suffix)])
    # 只比對候選地點名稱本身，避免地址欄位裡的路名造成誤判
    # （例如吉安車站誤判成吉安路上的干城車站）
    cand_name = _normalize_name(re.split(r"[,，]", candidate)[0])
    if any(v in cand_name for v in variants):
        return True
    if len(cand_name) >= 3 and cand_name in core:
        return True
    # 地址查詢：候選結果包含同一條路 / 街即可（門牌可能查不到精確位置）
    road = re.search(r"([\u4e00-\u9fff]{2}(?:路|街|大道)(?:[一二三四五六七八九十]+段)?)", query)
    if road and _normalize_name(road.group(1)) in cand:
        return True
    return False


def _geocode_nominatim(query: str, countrycodes: str | None = None) -> tuple[float, float, str] | None:
    params_dict = {
        "q": query,
        "format": "jsonv2",
        "limit": 5,
        "accept-language": "zh-TW",
    }
    if countrycodes:
        params_dict["countrycodes"] = countrycodes
    params = urllib.parse.urlencode(params_dict)
    data = _geocode_request(f"https://nominatim.openstreetmap.org/search?{params}")
    for hit in data or []:
        display_name = hit.get("display_name", query)
        if _is_relevant(query, display_name):
            return float(hit["lat"]), float(hit["lon"]), display_name
    return None


def _geocode_photon(query: str, taiwan_only: bool = False) -> tuple[float, float, str] | None:
    params_dict = {"q": query, "limit": 5, "lang": "default"}
    if taiwan_only:
        params_dict["bbox"] = "118.0,21.5,122.5,26.5"
    params = urllib.parse.urlencode(params_dict)
    data = _geocode_request(f"https://photon.komoot.io/api/?{params}")
    for feature in (data or {}).get("features") or []:
        props = feature.get("properties", {})
        if taiwan_only and props.get("countrycode") not in (None, "TW"):
            continue
        name = ", ".join(
            str(props[k])
            for k in ("name", "street", "district", "city", "county", "state", "country")
            if props.get(k)
        )
        if not _is_relevant(query, name):
            continue
        lon, lat = feature["geometry"]["coordinates"]
        return float(lat), float(lon), name or query
    return None


def _query_variants(address: str) -> list[tuple[str, bool, bool]]:
    """產生查詢變體 [(查詢字串, 是否為近似地址, 是否只查台灣)]，由精確到模糊。

    台灣門牌地址在 OpenStreetMap 覆蓋率不高，查不到精確門牌時，
    退而查到路 / 街區層級（近似位置），並在結果標示。
    """
    query = address.strip()
    variants: list[tuple[str, bool, bool]] = []
    has_taiwan = any(k in query for k in ("台灣", "臺灣", "Taiwan"))
    has_cjk = bool(re.search(r"[\u4e00-\u9fff]", query))
    if has_cjk and not has_taiwan:
        # countrycodes=tw 限制只查台灣，避免同名地點跑到中國 / 香港
        variants.append((query, False, True))
    variants.append((query, False, False))
    # 去掉門牌號碼: 台北市信義區信義路五段7號 -> 台北市信義區信義路五段
    stripped = re.sub(r"(\d+巷)?(\d+弄)?\d+(之\d+)?號.*$", "", query).strip(" ,，")
    if stripped and stripped != query:
        if has_cjk and not has_taiwan:
            variants.append((stripped, True, True))
        variants.append((stripped, True, False))
    seen: set[tuple[str, bool]] = set()
    unique = []
    for text, approx, taiwan_only in variants:
        key = (text, taiwan_only)
        if key not in seen:
            seen.add(key)
            unique.append((text, approx, taiwan_only))
    return unique


def geocode_address(address: str) -> tuple[float, float, str]:
    """把地址 / 地點名稱轉成 (緯度, 經度, 完整地點名稱)。

    查無此地點時 raise GeocodeNotFound。
    """
    query = address.strip()
    if not query:
        raise GeocodeNotFound("地址是空的")
    variants = _query_variants(query)

    def try_nominatim(text: str, approx: bool, taiwan_only: bool):
        try:
            result = _geocode_nominatim(
                text, countrycodes="tw" if taiwan_only else None
            )
        except (OSError, ValueError, KeyError, IndexError):
            return None
        if result is None:
            return None
        lat, lon, display_name = result
        validate_coordinates(lat, lon)
        if approx:
            display_name += "（近似位置：查無精確門牌，以路段位置估計）"
        return lat, lon, display_name

    def try_photon(taiwan_only: bool):
        try:
            result = _geocode_photon(query, taiwan_only=taiwan_only)
        except (OSError, ValueError, KeyError, IndexError):
            return None
        if result is None:
            return None
        lat, lon, display_name = result
        validate_coordinates(lat, lon)
        return lat, lon, display_name

    # 先查台灣（Nominatim + Photon），避免同名地點被國外結果搶先；
    # 台灣查不到才查全球（例如輸入國外地點）。
    for taiwan_only in (True, False):
        for text, approx, variant_taiwan_only in variants:
            if variant_taiwan_only != taiwan_only:
                continue
            result = try_nominatim(text, approx, taiwan_only)
            if result is not None:
                return result
        result = try_photon(taiwan_only)
        if result is not None:
            return result
    raise GeocodeNotFound(f"查無此地點: {query}")


_COORD_PAIR = re.compile(
    r"^\s*(-?\d+(?:\.\d+)?)\s*[,，\s]\s*(-?\d+(?:\.\d+)?)\s*$"
)


def parse_coordinate_pair(text: str) -> tuple[float, float] | None:
    """解析 '緯度,經度' 或 '緯度 經度'，不是座標格式回傳 None。"""
    match = _COORD_PAIR.match(text)
    if not match:
        return None
    lat, lon = float(match.group(1)), float(match.group(2))
    validate_coordinates(lat, lon)
    return lat, lon


def resolve_location(text: str) -> tuple[float, float, str | None]:
    """輸入文字 -> (緯度, 經度, 地點名稱或 None)。座標直接用，地址自動轉換。"""
    pair = parse_coordinate_pair(text)
    if pair is not None:
        return pair[0], pair[1], None
    lat, lon, display_name = geocode_address(text)
    return lat, lon, display_name


def prompt_for_location(input_fn=input) -> tuple[float, float, str | None] | None:
    """互動輸入地址 / 座標；查無地點就請使用者重新輸入，輸入 q 取消。"""
    while True:
        try:
            text = input_fn("請輸入地址 / 地點名稱（或緯度,經度），輸入 q 取消: ").strip()
        except (EOFError, KeyboardInterrupt):
            return None
        if not text:
            continue
        if text.lower() in ("q", "quit", "exit"):
            return None
        try:
            return resolve_location(text)
        except GeocodeNotFound:
            print(f"❌ 查無此地點「{text}」，請確認地址後重新輸入。")
            print("   小提示: 加上縣市會比較好找，例如「台南市中西區中正路1號」。")
        except ValueError as exc:
            print(f"❌ {exc}，請重新輸入。")


def is_windows() -> bool:
    return sys.platform.startswith("win")


def is_admin() -> bool:
    if is_windows():
        try:
            import ctypes

            return bool(ctypes.windll.shell32.IsUserAnAdmin())
        except Exception:
            return False
    return hasattr(os, "geteuid") and os.geteuid() == 0


def ensure_pymobiledevice3(auto_install: bool = True) -> bool:
    if importlib.util.find_spec("pymobiledevice3") is not None:
        print("✅ 已安裝 pymobiledevice3")
        return True
    if not auto_install:
        print("❌ 找不到 pymobiledevice3，請先執行: pip install pymobiledevice3")
        return False
    print("⚠️ 未偵測到 pymobiledevice3，正在安裝（首次安裝可能需要幾分鐘）...")
    try:
        result = subprocess.run(
            [sys.executable, "-m", "pip", "install", "--user", "pymobiledevice3"],
            timeout=600,
        )
    except subprocess.TimeoutExpired:
        print("❌ pymobiledevice3 安裝逾時，請確認網路後手動執行: pip install pymobiledevice3")
        return False
    if result.returncode != 0 or importlib.util.find_spec("pymobiledevice3") is None:
        print("❌ pymobiledevice3 安裝失敗，請手動執行: pip install pymobiledevice3")
        return False
    print("✅ pymobiledevice3 安裝完成")
    return True


# --- Windows 連線前檢查 ---
# 依序確認 Apple 連線服務、手機連線、信任與開發者模式，缺哪一項就提示哪一項並等待，
# 避免使用者只看到「無法取得 RSD 位址」而不知道卡在哪裡。

_APPLE_DEVICES_STORE_ID = "9NP83LWLPZ9K"
_USBMUXD_ADDRESS = ("127.0.0.1", 27015)
_POLL_SECONDS = 2


def run_pmd3(*args: str, timeout: int = 60) -> subprocess.CompletedProcess:
    """執行 pymobiledevice3 子指令並擷取輸出；逾時視為失敗。"""
    cmd = [sys.executable, "-m", "pymobiledevice3", *args]
    env = {**os.environ, "PYTHONUTF8": "1"}
    try:
        return subprocess.run(cmd, capture_output=True, encoding="utf-8",
                              errors="replace", timeout=timeout, env=env,
                              stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(cmd, 1, "", "逾時")


def wait_until(check, timeout: int) -> bool:
    """重複執行 check 直到成立或逾時，至少檢查一次。"""
    deadline = time.monotonic() + timeout
    while True:
        if check():
            return True
        if time.monotonic() >= deadline:
            return False
        time.sleep(_POLL_SECONDS)


def is_usbmuxd_running() -> bool:
    try:
        with socket.create_connection(_USBMUXD_ADDRESS, timeout=1):
            return True
    except OSError:
        return False


def find_apple_devices() -> str | None:
    """回傳 Apple Devices 的套件系列名稱，未安裝回傳 None。"""
    result = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "(Get-AppxPackage AppleInc.AppleDevices).PackageFamilyName"],
        capture_output=True, encoding="utf-8", errors="replace",
    )
    return result.stdout.strip() or None


def install_apple_devices() -> None:
    """經使用者同意後安裝 Apple Devices；winget 無法使用時改開啟 Microsoft Store。"""
    print("⚠️ 尚未安裝 Apple Devices（Apple 官方程式，電腦需要它才能連接 iPhone）。")
    try:
        answer = input("要現在安裝嗎？[Y/n]: ").strip().lower()
    except EOFError:
        answer = "n"
    if answer not in ("", "y", "yes"):
        return
    try:
        code = subprocess.run(["winget", "install", "--id", _APPLE_DEVICES_STORE_ID,
                               "--source", "msstore"]).returncode
    except OSError:
        code = 1
    if code != 0:
        print("   無法自動安裝，已為你開啟 Microsoft Store，請按「取得」安裝 Apple Devices。")
        os.startfile(f"ms-windows-store://pdp/?productid={_APPLE_DEVICES_STORE_ID}")
        print("   安裝期間請勿關閉本視窗，安裝完成後會自動繼續。")
        wait_until(lambda: find_apple_devices() is not None, 600)


def ensure_usbmuxd() -> bool:
    if is_usbmuxd_running():
        return True
    family = find_apple_devices()
    if family is None:
        install_apple_devices()
        family = find_apple_devices()
        if family is None:
            print("❌ 找不到 Apple Devices，請從 Microsoft Store 安裝後再執行一次。")
            return False
    print("📱 正在開啟 Apple Devices（使用期間請勿結束它）...")
    os.startfile(f"shell:AppsFolder\\{family}!App")
    if wait_until(is_usbmuxd_running, 60):
        return True
    print("❌ Apple Devices 沒有正常啟動，請手動開啟它，或重新啟動電腦後再試。")
    return False


def is_iphone_connected() -> bool:
    try:
        devices = json.loads(run_pmd3("usbmux", "list").stdout)
    except ValueError:
        return False
    return any(d.get("ConnectionType") == "USB" for d in devices)


def developer_mode_status() -> bool | None:
    """True / False 為開發者模式狀態；None 表示讀不到（通常是尚未信任或螢幕鎖定）。"""
    return {"true": True, "false": False}.get(
        run_pmd3("amfi", "developer-mode-status").stdout.strip().lower()
    )


def ensure_iphone_ready(timeout: int = 180) -> bool:
    if not ensure_usbmuxd():
        return False
    print("✅ Apple 連線服務正常")

    if not is_iphone_connected():
        print("👉 請用 USB 線接上 iPhone 並解鎖螢幕。")
        print("   已經接上的話，請拔掉重新接一次（第一次使用通常需要）。等待中...")
        if not wait_until(is_iphone_connected, timeout):
            print("❌ 還是找不到 iPhone。請改接電腦本身的 USB 孔、換一條傳輸線，")
            print("   或重新啟動電腦後再試一次。")
            return False
    print("✅ 已連接 iPhone")

    status = developer_mode_status()
    if status is None:
        print("👉 請解鎖 iPhone，在「信任這部電腦？」點選「信任」並輸入密碼。等待中...")
        if not wait_until(lambda: developer_mode_status() is not None, timeout):
            print("❌ iPhone 尚未信任這部電腦。請拔掉重新接上，點選「信任」後再試一次。")
            return False
        status = developer_mode_status()
    print("✅ iPhone 已信任這部電腦")

    if not status:
        run_pmd3("amfi", "reveal-developer-mode")
        print("❌ iPhone 尚未開啟開發者模式，請在 iPhone 上操作：")
        print("   1. 設定 → 隱私權與安全性 → 最下方「開發者模式」→ 開啟")
        print("   2. 依畫面重新開機，開機解鎖後點選「開啟」並輸入密碼")
        print("   完成後再執行一次本程式。")
        return False
    print("✅ 開發者模式已開啟")
    return True


def tunneld_command() -> list[str]:
    cmd = [sys.executable, "-m", "pymobiledevice3", "remote", "tunneld"]
    if not is_windows() and not is_admin():
        cmd = ["sudo", *cmd]
    return cmd


def start_tunneld(log_path: str) -> subprocess.Popen:
    log = open(log_path, "w", encoding="utf-8", errors="replace")
    kwargs: dict = {"stdout": log, "stderr": subprocess.STDOUT}
    if is_windows():
        # 讓 tunneld 在自己的 process group，結束時可整組關閉。
        kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
    return subprocess.Popen(tunneld_command(), **kwargs)


def stop_tunneld(proc: subprocess.Popen | None) -> None:
    if proc is None or proc.poll() is not None:
        return
    print("\n🛑 關閉 tunneld...")
    try:
        proc.terminate()
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=10)


def wait_for_rsd(log_path: str, proc: subprocess.Popen, timeout: int) -> tuple[str, str] | None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            break
        try:
            with open(log_path, encoding="utf-8", errors="replace") as f:
                found = parse_rsd(f.read())
        except FileNotFoundError:
            found = None
        if found:
            return found
        time.sleep(1)
    return None


def run_simulate_location(action: str, addr: str | None, port: str | None,
                          lat: float | None = None, lon: float | None = None) -> int:
    cmd = [
        sys.executable, "-m", "pymobiledevice3",
        "developer", "dvt", "simulate-location", action,
    ]
    if addr is not None:
        cmd += ["--rsd", addr, port]
    if action == "set":
        cmd += ["--", str(lat), str(lon)]
    return subprocess.run(cmd).returncode


def run_without_tunneld(clear: bool, lat: float | None, lon: float | None) -> int:
    """Windows 一般權限流程：由 pymobiledevice3 自行建立通道，不需要 tunneld。"""
    action = "clear" if clear else "set"
    if clear:
        print("📍 清除模擬位置...")
    else:
        print("📍 設定模擬位置...")
        print("   出現「Press ENTER to exit>」代表定位已生效，請到 iPhone 地圖確認。")
        print("   ⚠️ 使用期間請保持 USB 連接並開著本視窗；要結束模擬時才按 Enter。")
        print()
    code = run_simulate_location(action, None, None, lat, lon)
    if code != 0:
        # 手機重新開機後需要重新掛載開發者映像檔，掛載後重試一次。
        print("\n⚠️ 執行失敗，正在準備 iPhone 的開發者元件後重試（需要網路）...")
        run_pmd3("mounter", "auto-mount", timeout=300)
        code = run_simulate_location(action, None, None, lat, lon)
    if code != 0:
        print("❌ 操作失敗。請保持 iPhone 解鎖，重新開機 iPhone 後再試一次。")
        print("   iOS 17.0 ~ 17.3 請改以系統管理員身分執行。")
    elif clear:
        print("✅ 模擬位置已清除")
    else:
        print("\n✅ 已結束模擬。若 iPhone 仍停在模擬位置，請執行清除（--clear）。")
    return code


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="iOS 17+ 模擬 GPS 位置（Windows / macOS / Linux）"
    )
    parser.add_argument("target", nargs="*",
                        help="緯度 經度，或地址 / 地點名稱（例如 台北101）；不填進入互動模式")
    parser.add_argument("--address", help="地址 / 地點名稱，自動轉成經緯度")
    parser.add_argument("--clear", action="store_true", help="清除模擬位置")
    parser.add_argument("--timeout", type=int, default=30,
                        help="等待 USB tunnel 建立的秒數（預設 30）")
    parser.add_argument("--no-install", action="store_true",
                        help="不要自動安裝 pymobiledevice3")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    latitude: float | None = None
    longitude: float | None = None
    if not args.clear:
        target = args.address or " ".join(args.target).strip()
        if target:
            try:
                latitude, longitude, display_name = resolve_location(target)
            except GeocodeNotFound:
                print(f"❌ 查無此地點「{target}」。")
                if not sys.stdin.isatty():
                    return 2
                resolved = prompt_for_location()
                if resolved is None:
                    print("已取消")
                    return 130
                latitude, longitude, display_name = resolved
            except ValueError as exc:
                print(f"❌ {exc}")
                return 2
            if display_name:
                print(f"🔎 地址解析: {display_name}")
                print(f"   -> 緯度 {latitude}, 經度 {longitude}")
        else:
            resolved = prompt_for_location()
            if resolved is None:
                print("已取消")
                return 130
            latitude, longitude, display_name = resolved
            if display_name:
                print(f"🔎 地址解析: {display_name}")
                print(f"   -> 緯度 {latitude}, 經度 {longitude}")

    print("🔍 正在檢查環境...")
    print(f"✅ Python {sys.version.split()[0]}（{sys.platform}）")

    if not ensure_pymobiledevice3(auto_install=not args.no_install):
        return 1
    if is_windows():
        try:
            if not ensure_iphone_ready():
                return 1
        except KeyboardInterrupt:
            print("\n已取消")
            return 130
    print()

    if not args.clear:
        print("🚀 準備將設備位置修改為：")
        print(f"   Latitude : {latitude}")
        print(f"   Longitude: {longitude}")
        print()

    if is_windows() and not is_admin():
        try:
            return run_without_tunneld(args.clear, latitude, longitude)
        except KeyboardInterrupt:
            print("\n已取消")
            return 130

    log_fd, log_path = tempfile.mkstemp(prefix="tunneld_log_", suffix=".txt")
    os.close(log_fd)
    proc: subprocess.Popen | None = None
    try:
        print("📡 啟動 tunneld...")
        proc = start_tunneld(log_path)
        print("⏳ 等待 USB Tunnel 建立...")
        found = wait_for_rsd(log_path, proc, args.timeout)
        if not found:
            print("\n❌ 無法取得 RSD 位址")
            print("請確認：")
            print("1. iPhone 已 USB 連接")
            print("2. 已按下『信任此電腦』")
            print("3. 開發者模式已啟用")
            if is_windows():
                print("4. Apple Devices 已開啟，且看得到你的 iPhone")
            print("\n===== tunneld log =====")
            try:
                with open(log_path, encoding="utf-8", errors="replace") as f:
                    print(f.read())
            except FileNotFoundError:
                pass
            return 1

        addr, port = found
        print("\n✅ Tunnel 建立成功")
        print(f"RSD Address : {addr}")
        print(f"RSD Port    : {port}")
        print()

        if args.clear:
            print("📍 清除模擬位置...")
            code = run_simulate_location("clear", addr, port)
            if code == 0:
                print("✅ 模擬位置已清除")
            return code

        print("📍 設定模擬位置...")
        if is_windows():
            print("   出現「Press ENTER to exit>」代表定位已生效，要結束模擬時才按 Enter。")
        code = run_simulate_location("set", addr, port, latitude, longitude)
        if code != 0:
            print("❌ 模擬位置設定失敗")
            return code

        print("\n✅ 模擬位置設定完成")
        print(f"📍 Latitude : {latitude}")
        print(f"📍 Longitude: {longitude}")
        print("\n若要清除模擬位置：")
        print(f"{sys.executable} -m pymobiledevice3 developer dvt "
              f"simulate-location clear --rsd {addr} {port}")
        print("或重新執行: simulate_location.py --clear")
        print("\n按 Enter 結束...")
        try:
            input()
        except (EOFError, KeyboardInterrupt):
            pass
        return 0
    except KeyboardInterrupt:
        print("\n已取消")
        return 130
    finally:
        stop_tunneld(proc)
        try:
            os.unlink(log_path)
        except OSError:
            pass


if __name__ == "__main__":
    raise SystemExit(main())
