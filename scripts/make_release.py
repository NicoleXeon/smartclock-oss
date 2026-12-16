"""Build the public release images: no WiFi details, stock-updater-friendly names.

    python scripts/make_release.py

Builds with SMARTCLOCK_RELEASE=1, which makes build_options.py ignore secrets.ini,
then refuses to finish if any image contains the SSID or password from a local
secrets.ini. Writes:
  - release/SDPro_SmartClockOSS_v<version>-esp8266.bin (ESP8266 OTA)
  - release/SDPro_SmartClockOSS_v<version>-sdc2.bin (ESP32-C2 OTA)
  - release/SDC2_SmartClockOSS_v<version>-stage1.bin (ESP32-C2 stock-to-OSS step 1)
  - release/SDC2_SmartClockOSS_v<version>-stage2.bin (ESP32-C2 stock-to-OSS step 2)
  - release/SHA256SUMS.txt
"""
from pathlib import Path
import configparser
import hashlib
import os
import re
import shutil
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
version = re.search(r'#define FW_VERSION "([^"]+)"', (root / "src/main.cpp").read_text(encoding="utf-8")).group(1)
if version.endswith("-dev"):
    sys.exit(f"FW_VERSION is {version}; set a release version before building a release")

targets = [
    ("esp12e", [f"SDPro_SmartClockOSS_v{version}-esp8266.bin"]),
    ("sdc2", [f"SDPro_SmartClockOSS_v{version}-sdc2.bin", f"SDC2_SmartClockOSS_v{version}-stage2.bin"]),
    ("sdc2_stage1", [f"SDC2_SmartClockOSS_v{version}-stage1.bin"]),
]

env = dict(os.environ, SMARTCLOCK_RELEASE="1")
pio = [sys.executable, "-m", "platformio"]
if (root / ".pio-tools" / "platformio").is_dir():
    env["PYTHONPATH"] = str(root / ".pio-tools") + os.pathsep + env.get("PYTHONPATH", "")

secrets_values = []
secrets = root / "secrets.ini"
if secrets.is_file():   # belt and braces: the local values must not be in the image
    cfg = configparser.ConfigParser(interpolation=None)
    cfg.read(secrets, encoding="utf-8")
    for key in ("ssid", "password"):
        value = cfg.get("wifi", key, fallback="").strip()
        if len(value) >= 3:
            secrets_values.append((key, value.encode("utf-8")))

out = root / "release"
out.mkdir(exist_ok=True)
checksum_lines = []

for env_name, names in targets:
    subprocess.run(pio + ["run", "-t", "clean", "-e", env_name], cwd=root, env=env, check=True, stdout=subprocess.DEVNULL)
    subprocess.run(pio + ["run", "-e", env_name], cwd=root, env=env, check=True)

    build_dir = root / ".pio" / "build" / env_name
    image = build_dir / "firmware.bin"
    data = image.read_bytes()
    header_path = build_dir / "generated" / "wifi_secrets.h"
    if header_path.is_file() and "DEFAULT_WIFI" in header_path.read_text(encoding="utf-8"):
        sys.exit(f"{env_name}: build picked up WiFi defaults; release images must not contain them")
    for key, raw in secrets_values:
        if raw in data:
            sys.exit(f"{env_name}: image contains the local WiFi {key}; not releasing")

    digest = hashlib.sha256(data).hexdigest()
    for name in names:
        shutil.copy(image, out / name)
        checksum_lines.append(f"{digest}  {name}")
        print(f"{out / name}: {len(data)} bytes, sha256 {digest}")

(out / "SHA256SUMS.txt").write_bytes(("\n".join(checksum_lines) + "\n").encode())   # LF, or `sha256sum -c` fails
print("No WiFi details in any image.")
