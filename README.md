# SmartClock-OSS

> **About this fork:** This repository continues active development of SmartClock-OSS with full
> **ESP32-C2 (ESP8684 / GeekMagic SmallTV Ultra / SDC2)** support. The original implementation
> was submitted upstream in [michaeldale/smartclock-oss#5](https://github.com/michaeldale/smartclock-oss/pull/5),
> which sat unmerged for over a week without response—so ongoing development and prebuilt
> releases live here.

Open replacement firmware for the "Smart Weather Clock" sold as **SD Pro** (ESP8266)
and the **GeekMagic SmallTV Ultra / SDC2** (ESP32-C2 / ESP8684): small desk clocks with a
240×240 IPS screen. It is written
from scratch from a reverse-engineering of the stock firmware; no vendor code is reused.
You install it from the clock's own update page. No cables, soldering or opening the case
are needed.

![The seven clock faces](docs/images/faces.png)

## Features

- **Seven clock faces:** Classic, Dial, Weather, Forecast, Flip (with a fold
  animation), Simple, and Photo. Faces rotate automatically if you want them to, and
  skip any that have nothing to show yet.
- **Weather and a 4-day forecast with no API key**, from
  [Open-Meteo](https://open-meteo.com/). Type a city ("Sydney" or "Sydney, AU").
- **Correct local time all year**: time zones include daylight-saving rules.
- **Your photos**: the settings page crops and resizes them to 240×240 in your browser
  before uploading.
- **A modern settings page** for faces, colours, brightness, night dimming, time zone,
  weather, WiFi, photos and firmware updates. It works on phones and in dark mode, and
  needs no internet connection on the clock's setup network.
- **Password protected:** one password, shown on the clock, protects the settings page
  and the setup network.
- **Hard to brick:** firmware updates are checked before anything is written, the setup
  network is always on, and there is a recovery mode reached by power cycling. See
  [Recovery](#recovery).
- **Integrations (optional, off by default):** design your own faces as JSON with live
  values, show Home Assistant dashboards via
  [geekmagic-hacs](https://github.com/adrienbrault/geekmagic-hacs), and connect to
  Home Assistant over MQTT. See [docs/specifications/integrations-api.md](docs/specifications/integrations-api.md).
- **Private:** no cloud account, no tracking, and WiFi passwords are never exposed by the
  web API (the stock firmware returned them in plain text).

## Settings page

Everything is set from a web page on the clock: faces, colours, night mode, time zone,
weather, WiFi, photos, integrations and firmware updates. It works on a phone, follows
your light or dark mode, and needs no internet connection on the setup network.

![Settings page: overview, faces and night mode](docs/images/settings-overview.png)

| On a phone | System: password, backup and reset |
|---|---|
| ![Settings page on a phone, dark mode](docs/images/settings-phone.png) | ![System card](docs/images/settings-system.png) |

![Integrations: custom faces, Home Assistant dashboards and MQTT](docs/images/settings-integrations.png)

## Supported devices

| Device | Status |
|---|---|
| "Smart Weather Clock" **SD Pro** (ESP8266), stock firmware V1.0.6 | Tested: installed from the stock update page and updated since |
| SD Pro (ESP8266), stock firmware V1.0.4 | Same flash layout as V1.0.6 (checked from the image); not tested on a device |
| GeekMagic **SmallTV Ultra** / **SDC2** (ESP32-C2 / ESP8684) | Tested: non-destructive two-stage OTA from stock firmware |
| GeekMagic SmallTV (ESP8266) and other models | **Not supported.** Different boards and pin-outs |

## Install

> **Read first.** Going back to the original firmware is not possible over WiFi. It needs a
> USB-serial adapter wired to the board. Keep the clock powered during the update. If
> something goes wrong after installing, see [Recovery](#recovery).

### SD Pro (ESP8266)

1. Download **`SDPro_SmartClockOSS_v<version>.bin`** from the
   [latest release](../../releases/latest). Keep the file name: the stock update page only
   accepts files whose names start with `SDP`.
2. Open the clock's web page in a browser (its IP address is shown on the clock when it
   starts), and find **Firmware Update (OTA)**.
3. Choose the downloaded file and press **Start Update**. Confirm, then wait for
   "Update Success". The clock restarts by itself within about 30 seconds.

### SmallTV Ultra / SDC2 (ESP32-C2 / ESP8684)

No opening of the case or soldering is needed. Installation uses a two-stage migration loader
because the stock firmware cannot accept the full firmware image in one shot:

**Why two stages are required:**
Unlike the ESP8266 models, the SDC2 board has neither native USB nor an onboard USB-to-UART
bridge—its USB-C port is wired strictly for power. Over Wi-Fi, the stock firmware ships with
two **768 KB (`0xC0000`)** OTA partitions (`ota_0` at `0x10000` and `ota_1` at `0xD0000`),
which are too small to hold the ~1.25 MB ESP32-C2 SmartClock-OSS image directly.

**How it works under the hood:**
1. **`SDC2_SmartClockOSS_v1.3.3-stage1.bin`** is a compact (<768 KB) migration image that fits cleanly into the
   stock `ota_1` slot via the factory `/update_ota` endpoint.
2. When Stage 1 boots, it brings up an open setup AP (`SmartClock-Stage1` at `192.168.4.1`)
   and stages **`SDC2_SmartClockOSS_v1.3.3-stage2.bin`** at flash offset **`0x206600`**—safely above the running
   `ota_1` partition so it never overwrites itself during XIP execution.
3. Once verified, a `noinline IRAM_ATTR` commit routine disables flash caches and calls the
   ESP32-C2 Mask ROM `esp_rom_spiflash_*` primitives directly from IRAM to copy the staged
   image down to `0x10000`, write a new partition table at `0x8000` (a single **2 MB `app0`**
   partition from `0x10000` to `0x210000` plus LittleFS from `0x210000` to `0x400000`),
   clear `otadata` (`0xe000`), and reboot straight into SmartClock-OSS.

**Installation steps:**
1. Download **`SDC2_SmartClockOSS_v1.3.3-stage1.bin`** and **`SDC2_SmartClockOSS_v1.3.3-stage2.bin`** from the
   [latest release](../../releases/latest).
2. Open the clock's stock web page and upload **`SDC2_SmartClockOSS_v1.3.3-stage1.bin`** via **Firmware Update
   (OTA)**, or push it with `curl`:
   ```bash
   curl -s --max-time 30 -F "update=@SDC2_SmartClockOSS_v1.3.3-stage1.bin;filename=SDC2_Stage1.bin" http://<clock-ip>/update_ota
   ```
   Stage 1 installs into `ota_1` and reboots into the `SmartClock-Stage1` WiFi AP.
3. Connect to `SmartClock-Stage1`, open **[http://192.168.4.1/](http://192.168.4.1/)**, and upload
   **`SDC2_SmartClockOSS_v1.3.3-stage2.bin`** (or via `curl`, using `-H "Expect:"` to avoid `100-continue` stalls):
   ```bash
   curl -v --max-time 90 -H "Expect:" --data-binary @SDC2_SmartClockOSS_v1.3.3-stage2.bin -H "Content-Type: application/octet-stream" http://192.168.4.1/flash
   ```
4. Wait ~20 seconds for the IRAM flash copy and automatic reboot into SmartClock-OSS.

### First-time setup (both models)

4. On your phone or computer, join the WiFi network **Smart Weather Clock** with the
   password shown on the clock, and open **[http://192.168.4.1/](http://192.168.4.1/)**. Sign in with the same
   password.
5. In the **WiFi** card, pick your network, enter its password, and press
   **Connect & restart**.
6. The clock shows its new address when it connects. Open that address in a browser to
   choose faces, set your city and time zone, and add photos.

The clock also announces itself as `smartclock-XXXXXX` (unique per clock) for mDNS
(`http://smartclock-XXXXXX.local/` from the same network) and in your router's list of
devices.

Later updates are installed from the **Firmware update** card on our settings page. It
accepts only SmartClock-OSS images and checks each one before writing.

## Recovery

- The **Smart Weather Clock** setup network turns off once connected to your WiFi, and
  comes back automatically if the connection drops or in recovery mode, so you can still
  reach **http://192.168.4.1/** when your home WiFi is down or wrong.
- **Forgotten the password?** On the sign-in page, press **Show the password on the
  clock**, or use recovery mode below, which shows it on screen.
- **Recovery mode:** power the clock on for less than 10 seconds, twice, then power it on
  and leave it. The screen shows "Recovery". In recovery the setup network is open and
  no sign-in is needed. You can install firmware, and **Restart** returns to normal. The clock also enters recovery by itself if it crashes
  during startup.
- Settings and photos live in the clock's own storage and survive firmware updates.

More detail: [docs/MIGRATION.md](docs/MIGRATION.md).

## Known limitations & reverting to stock

- The web page uses plain HTTP: someone already on your network can watch the traffic.
  The password stops them changing anything without it.
- Recovery mode (power cycling, or a crash during startup) is deliberately open.
- Animated GIFs are not played; the Photo face shows JPEGs.
- **One-way OTA repartitioning:** Because SDC2 installation replaces the stock dual-OTA
  layout with a single 2 MB `app0` slot (and SD Pro overwrites the factory flash layout),
  returning to stock firmware cannot be done over Wi-Fi. You must solder leads to the rear
  PCB debug pads and flash a stock dump via a 3.3V USB-UART adapter (such as a CP2102) using
  `esptool`.
- **SDC2 rear PCB silkscreen quirk (`TX TX`):** On SDC2 boards, the rear debug header is
  misprinted as `G 9 E 3V3 TX TX`. The pad closest to the USB-C connector is actually **RX**
  (wire to your adapter's TX), while the inner `TX` pad is the real **TX** (`9` = GPIO9 boot
  strapping pin, `E` = EN/reset).

## Building from source

Requires [PlatformIO](https://platformio.org/).

```bash
# ESP8266 (SD Pro)
pio run -e esp12e

# ESP32-C2 (SmallTV Ultra / SDC2 two-stage OTA + full image)
pio run -e sdc2_stage1 -e sdc2
```

- ESP8266 image: `.pio/build/esp12e/firmware.bin` (fails if larger than ~504 KB OTA limit).
- ESP32-C2 images: `.pio/build/sdc2_stage1/firmware.bin`, `.pio/build/sdc2/firmware.bin`,
  and `.pio/build/sdc2/firmware.factory.bin` (for `0x0` serial recovery).

Offline tests:

```bash
python tests/run_safety_tests.py
```

```bash
python tests/face_preview/run_face_preview.py
```

The first checks the update validation, recovery logic and flash layout. The second
renders every clock face to PNG on your computer and checks the screen-update logic.

For your own builds you can compile in fallback WiFi details: copy `secrets.example.ini`
to `secrets.ini` (git-ignored). Release images are built with
`python scripts/make_release.py`, which ignores `secrets.ini` and refuses to finish if the
image contains its values.

## Project documents

- [CHANGELOG.md](CHANGELOG.md): release history.
- [docs/STATUS.md](docs/STATUS.md): what has been shown on hardware.
- [docs/specifications/hardware.md](docs/specifications/hardware.md): hardware and pin map.
- [docs/specifications/stock-firmware-analysis.md](docs/specifications/stock-firmware-analysis.md):
  stock firmware analysis.
- [docs/decisions](docs/decisions/README.md), [docs/issues](docs/issues/README.md) and
  [docs/plans](docs/plans/README.md): design records, known issues and plans.

## Licence

SmartClock-OSS is free software under the [GNU General Public License v3.0](LICENSE).
Firmware images also contain third-party components under their own licences: the
ESP8266 Arduino core (LGPL-2.1), TFT_eSPI (FreeBSD/MIT), ArduinoJson (MIT) and ChaN's
TJpgDec (BSD-style). Weather data is provided by [Open-Meteo](https://open-meteo.com/)
under CC BY 4.0.

This project is not affiliated with GeekMagic or the makers of the SD Pro clock.

## Repository layout

```
platformio.ini        build and panel configuration
scripts/              build options (size guard, secrets) and the release script
include/pins.h        pin map
src/main.cpp          boot, recovery, WiFi, web API, updates
src/faces.cpp         the seven clock faces
src/weather.cpp       Open-Meteo geocoding, weather and forecast
src/config.h          settings stored on the clock (/config.json)
web/index.html        settings page (compressed into the firmware at build time)
tests/                offline safety tests and the face preview
docs/                 status, migration, specifications, decisions, issues, plans
```
