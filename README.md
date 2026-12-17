# UniXNU Marble · iOS 18

**English** · [繁體中文](README.zh-Hant.md)

Experimental **iOS 18.7.11 (22H384)** port for **POCO F5 / Redmi Note 12 Turbo** (`marble`, Snapdragon SM7475, Adreno 725). This is a fork of [FoXLinne/UniXNU_marble](https://github.com/FoXLinne/UniXNU_marble). The [iOS 16 port](https://github.com/sing0626/UniXNU-marble) is discontinued.

**The local test device displayed the iOS Home Screen, and basic touch input responded. It is not ready for everyday phone use.** Every result below comes from our own December 16–18 hardware tests, including the maintainer’s December 18 hands-on confirmation. FoXLinne is credited as the source upstream, not as the source of these results. Results from earlier local candidates are not claims about v83 or a fresh build of the public fork.

## Device status

| Feature | Status | What worked | What is still missing |
| --- | --- | --- | --- |
| Boot and storage | Observed | v83 mounted SystemOS and started SpringBoard and backboardd. | No Data capacity, partition migration or repeated cold-boot result is claimed. |
| Display | Observed | Round 6 displayed the Lock Screen and Home Screen; a probe reported 1080 × 2400 output. The maintainer’s TestUFO browser test reported 120 Hz. | The TestUFO reading is browser-reported, not an independent panel measurement or proof of sustained 120 Hz. Deep-sleep wake and the full brightness range remain unverified. |
| Touch, keyboard and buttons | Basic touch and keyboard working | Control Center responded to taps on December 16. The maintainer confirmed on December 18 that keyboard input still worked normally. | Full gesture and hardware-button coverage is not documented. |
| GPU and UI | Partial | The local device displayed the Lock Screen and Home Screen; v83 logs show the UI processes running. | GPU acceleration, Safari, games and long-run rendering are not verified by these observations. |
| Video | Unverified | No local playback result was confirmed for this table. | Codecs, resolution and dropped frames are unverified. |
| Wi-Fi and AirDrop | Wi-Fi and one HTTPS site tested | The maintainer loaded `https://google.com` over Wi-Fi on the device. A read-only v83 check also observed bidirectional Wi-Fi packets. | The single-site test does not establish throughput or reconnect behavior. AirDrop is not verified. |
| Bluetooth | Partial | Round 6 confirmed Bluetooth could be enabled and disabled and could discover a nearby host. | Pairing with that host failed; audio and accessory compatibility are not verified. |
| USB and debugging | Diagnostic access observed | The local test workflow captured diagnostic logs from the device. | Ordinary iOS USB pairing, hot-plug recovery and locked-screen behavior are not claimed. |
| Speakers and haptics | Both speakers audible; low volume | The maintainer heard sound from both the top and bottom speakers, but reported low volume. | Playback after locking and physical haptics are not verified. |
| Cellular and SIM | Blocked | v83 exposed modem services and CommCenter opened the baseband interface. No firmware transfer start was observed. | The updater returned no completion. SIM registration, calls, SMS, VoLTE and mobile data are unverified. |
| Battery, charging and sleep | Telemetry observed | A read-only v83 check reported battery level, voltage, current and temperature, and detected USB input power. | A single reading does not establish a charging curve, fast charging, hot-plug behavior, standby drain or reliable wake. |
| Camera, location and other sensors | Unverified | No local functional result was confirmed for this table. | No support claim. |

## What may be published

- **Allowed:** original source and patches with documented provenance and redistribution rights, reviewed build configuration, documentation, synthetic test fixtures and sanitized test summaries. Preserve [license and attribution notices](LICENSE).
- **Prohibited:** iOS system images, IPSWs, boot images, proprietary firmware or binary drivers without redistribution rights, device backups or partition dumps (including EFS/NV/Data), raw hardware logs or captures, credentials and signing keys, hardware identifiers (including IMEI, serial numbers and MAC addresses), personal data and unreviewed build outputs.
- This applies to commits, pull requests, Issues, Actions artifacts, GitHub Releases and external download links. **If the license or privacy status is unclear, do not upload it.** Keep locally supplied inputs out of the repository.

## Build and project records

- [Build setup and local inputs](docs/BUILDING.md) · [Workspace guide](docs/WORKSPACE.md) · [Troubleshooting](docs/DEBUG.md)
- [Historical upstream notes and the separate local cellular addendum](docs/IOS18-PORT.md) · [Structured UniXNU porting record](porting.toml) · [Inherited workspace metadata (not our test result)](CURRENT.json)
- [Patch provenance](patches/README.md) · [NativeMetal companion branch](https://github.com/FoXLinne/NativeMetal/tree/port/marble-a725-ios18)

This is a source repository, not a downloadable ROM. Build and test results must identify the exact candidate and source revision.
