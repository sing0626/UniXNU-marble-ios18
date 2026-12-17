# UniXNU Marble · iOS 18

**English** · [繁體中文](README.zh-Hant.md)

Experimental **iOS 18.7.11 (22H384)** port for **POCO F5 / Redmi Note 12 Turbo** (`marble`, Snapdragon SM7475, Adreno 725). This is a fork of [FoXLinne/UniXNU_marble](https://github.com/FoXLinne/UniXNU_marble). The [iOS 16 port](https://github.com/sing0626/UniXNU-marble) is discontinued.

**The screen displays the iOS desktop, and desktop touch has worked on hardware. The port is not ready for everyday phone use.** The table separates earlier upstream observations from the local v83 experiment. It does not claim that every result was reproduced on v83 or on a clean build of this fork.

## Device status

| Feature | Status | What worked | What is still missing |
| --- | --- | --- | --- |
| Boot and storage | Observed | iOS has reached the desktop on upstream candidates. UFS boot and a 240 GiB APFS Data configuration were recorded on a compatible test device. Local v83 reached userspace. | This is not a capacity guarantee or an upgrade path for all devices. |
| Display and brightness | Works with limitations | The desktop and lock screen render. An upstream baseline recorded 120 Hz. | Some candidates flickered during dimming or wake. Stable refresh and deep-sleep wake are not verified for v83. |
| Touch and buttons | Works with limitations | Upstream recorded working desktop touch; this is not a display-only boot. | Full gesture coverage and wake by touch or buttons have not been rechecked on v83. |
| GPU and UI | Observed | NativeMetal rendered the desktop, Safari and Settings in upstream testing. | Not all apps or games are verified; no v83 smoothness or long-run result. |
| Video | Observed | Prior tests recorded H.264 and HEVC playback, including selected 1080p60 and 4K30 samples. | VP9, continuous switching and app compatibility are not fully verified. |
| Wi-Fi | Observed | Association, DHCP and packet reception after sleep were recorded upstream. | Reconnect behavior depends on the candidate; AirDrop is unverified. |
| Bluetooth | Partial | A Bluetooth mouse paired and reconnected in earlier testing. | AirPods dropped after being taken out of the case. Bluetooth audio, keyboard and BLE compatibility are not established. |
| USB and debugging | Observed | Earlier builds recorded Apple USB, pairing and USB log capture. | Lock-screen and hot-plug recovery still need broader coverage. |
| Speaker and haptics | Partial | Earlier candidates played audio and passed an internal vibration self-test. | Reliable audio after locking and system-wide haptics are unverified on v83. |
| Cellular and SIM | Blocked | Local v83 exposed modem services and CommCenter opened the baseband interface. Firmware transfer was not observed to start. | SIM registration, calls, SMS, VoLTE and mobile data are unverified. |
| Battery, charging and sleep | Partial | Upstream recorded battery and charging data and automatic lock behavior. | Standby drain and reliable deep-sleep wake are not established. |
| Camera, location and other sensors | Unverified | No acceptable result for this fork is documented. | No support claim. |

## What may be published

- **Allowed:** original source and patches with documented provenance and redistribution rights, reviewed build configuration, documentation, synthetic test fixtures and sanitized test summaries. Preserve [license and attribution notices](LICENSE).
- **Prohibited:** iOS system images, IPSWs, boot images, proprietary firmware or binary drivers without redistribution rights, device backups or partition dumps (including EFS/NV/Data), raw hardware logs or captures, credentials and signing keys, hardware identifiers (including IMEI, serial numbers and MAC addresses), personal data and unreviewed build outputs.
- This applies to commits, pull requests, Issues, Actions artifacts, GitHub Releases and external download links. **If the license or privacy status is unclear, do not upload it.** Keep locally supplied inputs out of the repository.

## Build and project records

- [Build setup and local inputs](docs/BUILDING.md) · [Workspace guide](docs/WORKSPACE.md) · [Troubleshooting](docs/DEBUG.md)
- [Detailed iOS 18 status](docs/IOS18-PORT.md) · [Structured UniXNU porting record](porting.toml) · [Current candidate metadata](CURRENT.json)
- [Patch provenance](patches/README.md) · [NativeMetal companion branch](https://github.com/FoXLinne/NativeMetal/tree/port/marble-a725-ios18)

This is a source repository, not a downloadable ROM. Build and test results must identify the exact candidate and source revision.
