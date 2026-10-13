# ONI / Signal Watch

A small Pygame dashboard for a **Raspberry Pi 4 running 64-bit Raspberry Pi OS
Desktop**: an offline Albuquerque map, three mock aircraft and five Wi-Fi rows.
Fullscreen is the default. The 480 × 800 portrait canvas fits the display with
letterboxing; the circular map is never stretched. Escape exits, `+` / `-` zoom.

## Run on the Pi

Use Python 3.11+ in a graphical desktop session:

```sh
sudo apt install python3-venv binutils fonts-dejavu-core
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py
```

`--windowed` opens a 480 × 800 window. No audio device is required. Rendering is
capped at 30 FPS, the street map is cached, and artwork is resized when loaded.
The mock feed requires no service or Internet. Live Kismet requests run on one
polling thread so an unavailable server does not block drawing.

## Build the fullscreen executable

**Build on the target Pi, using the same OS and architecture as the destination.**
PyInstaller does not turn an x86 Linux build into an ARM executable.

```sh
.venv/bin/python -m pip install -r requirements-build.txt
.venv/bin/python -m PyInstaller --noconfirm cyber_dash.spec
./dist/cyber_dash/cyber_dash
```

Copy the **whole `dist/cyber_dash/` directory**, including `_internal`, when
installing elsewhere. The spec uses a directory bundle to avoid unpacking a large
single-file executable at every startup. It includes the default TOML, mascot
and compressed map, and excludes NumPy and Tkinter. Private local settings and
map-conversion packages are not bundled. Fullscreen behavior is in `main.py`;
the spec packages that same entry point. A desktop session is required.

## Configure

Edit `settings.toml`, or create a gitignored `settings.local.toml` containing only
your overrides. For a packaged build, place either file **next to the executable**:

```toml
[kismet]
mode = "live"  # default: "mock"
host = "http://127.0.0.1:2501"
username = "test"
password = "admin"
```

The checked-in credentials are demonstration values. Settings cover feature
switches, polling, SSID highlights, map center/radius and colors. Replace the oni
art using `appearance.mascot` (PNG/JPG/GIF, or `""` to disable). Relative asset
paths look beside the selected configuration first, then inside the bundle.
Restart after changes; `--settings /path/to/settings.toml` selects another file.

## Mocks, Kismet and map data

`mocks.py` creates stable BSSIDs, plausible security/channel labels, a hidden
SSID, fluctuating dBm signals, increasing packet counts and replayable aircraft
routes. `kismet_interface.py` parses both mock and live records into small typed
containers. The display keeps missing signal/heading/altitude unknown and clears
stale data. Live errors are visible; there is no automatic fallback to mocks.

The read-only HTTP client follows official Kismet
[device views](https://www.kismetwireless.net/docs/devel/webui_rest/device_views/),
[form-encoded commands](https://www.kismetwireless.net/docs/devel/webui_rest/commands/)
and [authentication](https://www.kismetwireless.net/docs/devel/webui_rest/logins/).
It requests the AP and ADS-B views with recent-activity windows. Current/legacy
signal layouts are supported; geographic points are `[longitude, latitude]`.
The `RX` point is configured, not live GPS. SSID highlights are local visual
matches, not Kismet alerts. A real Kismet receiver has not been tested here.

The bundled map contains **38,606 actual Albuquerque/AGIS centerline features**.
It is a **2007–2009 archive**, labeled and attributed on screen. It works offline.
[`assets/maps/README.md`](assets/maps/README.md) records provenance, source
checksums and optional regeneration/current OSM instructions. Map conversion
packages are separate from runtime and build requirements.

## Validate and capture

```sh
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python main.py --headless --frames 45 --screenshot /tmp/oni.png
.venv/bin/python main.py --headless --fullscreen --frames 45 --screenshot /tmp/oni-fullscreen.png
```

Tests cover Kismet-shaped data, HTTP/auth errors, stale fixes, map projection,
masking, artwork and fullscreen proportions. Build products, package caches and
captures stay out of the repository. Pi hardware performance remains unverified;
the cloud's x86 Linux bundle and ARM64 Python 3.11 wheel availability were checked.
