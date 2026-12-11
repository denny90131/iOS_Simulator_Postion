#!/usr/bin/env python3
"""iOS 17+ GPS 模擬位置一鍵工具（Windows / macOS / Linux）。

透過 pymobiledevice3 建立 USB tunnel，取得 RSD 位址後設定模擬位置。

用法:
    Windows:  py simulate_location.py <緯度> <經度>
              simulate_location.bat <緯度> <經度>
    macOS:    python3 simulate_location.py <緯度> <經度>

清除模擬位置:
    py simulate_location.py --clear

注意: tunneld 需要建立 TUN 裝置，Windows 請以系統管理員身分執行
PowerShell / 命令提示字元；macOS / Linux 會自動透過 sudo 啟動。
"""

from __future__ import annotations

import argparse
import importlib.util
import os
import re
import subprocess
import sys
import tempfile
import time

__version__ = "1.1.0"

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


def run_simulate_location(action: str, addr: str, port: str,
                          lat: float | None = None, lon: float | None = None) -> int:
    cmd = [
        sys.executable, "-m", "pymobiledevice3",
        "developer", "dvt", "simulate-location", action,
        "--rsd", addr, port,
    ]
    if action == "set":
        cmd += ["--", str(lat), str(lon)]
    return subprocess.run(cmd).returncode


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="iOS 17+ 模擬 GPS 位置（Windows / macOS / Linux）"
    )
    parser.add_argument("latitude", nargs="?", type=float, help="緯度，例如 22.98667")
    parser.add_argument("longitude", nargs="?", type=float, help="經度，例如 120.23367")
    parser.add_argument("--clear", action="store_true", help="清除模擬位置")
    parser.add_argument("--timeout", type=int, default=30,
                        help="等待 USB tunnel 建立的秒數（預設 30）")
    parser.add_argument("--no-install", action="store_true",
                        help="不要自動安裝 pymobiledevice3")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if not args.clear:
        if args.latitude is None or args.longitude is None:
            print("用法: simulate_location.py <緯度> <經度>")
            print("範例: simulate_location.py 22.98667112038 120.233674915616")
            print("清除: simulate_location.py --clear")
            return 2
        try:
            validate_coordinates(args.latitude, args.longitude)
        except ValueError as exc:
            print(f"❌ {exc}")
            return 2

    print("🔍 正在檢查環境...")
    print(f"✅ Python {sys.version.split()[0]}（{sys.platform}）")

    if is_windows() and not is_admin():
        print("❌ Windows 需要系統管理員權限才能建立 tunnel。")
        print("   請以系統管理員身分重新開啟 PowerShell / 命令提示字元後再執行。")
        return 1

    if not ensure_pymobiledevice3(auto_install=not args.no_install):
        return 1
    print()

    if not args.clear:
        print("🚀 準備將設備位置修改為：")
        print(f"   Latitude : {args.latitude}")
        print(f"   Longitude: {args.longitude}")
        print()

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
                print("4. 已安裝 Apple Devices / iTunes（USB 驅動程式）")
                print("5. 目前是以系統管理員身分執行")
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
        code = run_simulate_location("set", addr, port, args.latitude, args.longitude)
        if code != 0:
            print("❌ 模擬位置設定失敗")
            return code

        print("\n✅ 模擬位置設定完成")
        print(f"📍 Latitude : {args.latitude}")
        print(f"📍 Longitude: {args.longitude}")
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
