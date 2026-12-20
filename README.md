# UniXNU Marble · iOS 18

**English** · [繁體中文](README.zh-Hant.md)

Experimental **iOS 18.7.11 (22H384)** port for **POCO F5 / Redmi Note 12 Turbo** (`marble`, Snapdragon SM7475, Adreno 725). This is a fork of [FoXLinne/UniXNU_marble](https://github.com/FoXLinne/UniXNU_marble). The [iOS 16 port](https://github.com/sing0626/UniXNU-marble) is discontinued.

**The local test device runs iOS 18.7.11 with dual-SIM 5G NSA cellular data, 2.4 GHz & recovered 5 GHz Wi-Fi scans (`NTM_TW220` BDF), 6.5-hour overnight sleep/wake stability, and on-device unsigned open-source IPA installs via AppSync 22H384. It is not yet ready for everyday phone use (voice/VoLTE and 5 GHz association/throughput soak remain pending).** Every result below comes from our own December 16–20 hardware tests on local candidate images (`v83` through `run13`). FoXLinne is credited as the source upstream, not as the source of these results. Results from local candidates are not claims about a fresh build of the public fork alone.

## Device status

| Feature | Status | What worked | What is still missing |
| --- | --- | --- | --- |
| Boot and storage | Observed | v83 mounted SystemOS and started SpringBoard and backboardd. | No Data capacity, partition migration or repeated cold-boot result is claimed. |
| Display | Observed; 20:9 modes added | Round 6 displayed the Lock Screen and Home Screen (`1080 × 2400`). The maintainer’s TestUFO browser test reported 120 Hz. `MarbleScanout.cpp` adds 20:9 direct-scale modes (`1125 × 2500`, `960 × 2133`), and `run12` passed a 6.5-hour overnight wake check. | The TestUFO reading is browser-reported, not an independent panel measurement or proof of sustained 120 Hz. Full brightness range remains unverified. |
| Touch, keyboard and buttons | Basic touch and keyboard working | Control Center responded to taps; keyboard input verified, with dictation availability throttling added in `MarblePhoneUI.m` (`dfbf2c95`). | Full gesture and hardware-button coverage is not documented. |
| GPU and UI | Partial; render-fix patches included | Lock Screen, Home Screen, Safari, and UI apps render on-device. `patches/nativemetal/` stores the 3 NativeMetal render-fix backport patches (IOSurface presentation/program identity, indirect texture heaps, scheme-less metallib paths) and `MarbleMetal.c` adds optional overlay `ENOENT` fallback. | Sustained gaming and long-run rendering benchmarks remain unverified on a clean build of this fork. |
| Video | Unverified | No local playback result was confirmed for this table. | Codecs, resolution and dropped frames are unverified. |
| Wi-Fi and AirDrop | 2.4 GHz working; 5 GHz scan recovered (`run13`) | 2.4 GHz connects cleanly and loads HTTPS sites; Wi-Fi-only public-key SSH verified. `run13` switched `board-2.bin` to upstream `LITE`-native `NTM_TW220` (`qmi-chip-id=18`), recovering 5 GHz from 1 AP (`-83 dBm`) to 55–61 APs (12–13 channels including DFS, `-39` to `-41 dBm` max), skipped 6 GHz wildcard scans (`nw_cfg80211_control.c`), switched `MarbleWifiNet.cpp` to dynamic 2.4/5 GHz channels (adding DFS 52–144), and disabled `org.unixnu.marblediag` (30 s jetsam churn). | Real 5 GHz client association, throughput, and stability soak remain pending; `NTM_TW220` reads ~17 dB lower than `orig18` on 2.4 GHz (`-27` to `-28 dBm` nearby). Stock Android `bd_m16tgfgl.elf` triggers `MHI_CB_EE_RDDM` on `LITE` `amss.bin`. AirDrop is not verified. |
| Bluetooth | Partial; radio/power-off fixes included | Round 6 confirmed Bluetooth could be enabled/disabled and discover a nearby host; `dfbf2c95` adds `MarbleBluetoothRadio` IOService publication and non-blocking power-off. | Pairing with that host failed; audio and accessory compatibility are not verified. |
| USB and debugging | Diagnostic access observed | The local test workflow captured diagnostic logs from the device. | Ordinary iOS USB pairing, hot-plug recovery and locked-screen behavior are not claimed. |
| Speakers and haptics | Both speakers audible; low volume | The maintainer heard sound from both the top and bottom speakers, but reported low volume. | Playback after locking and physical haptics are not verified. |
| Cellular and SIM | Phase 1 dual-SIM 5G data working | `run12` (`MARBLE_VOICE_INPUTS=0`, Fixes A–H) registered both physical USIMs on LTE/5G NSA (`-90 dBm`), displayed both carrier names, and verified live 5G NSA web browsing with Wi-Fi disabled. | Phase 2 voice calls, SMS, and VoLTE remain unimplemented. |
| Battery, charging and sleep | 6.5-hour overnight wake verified | A 6.5-hour overnight soak recorded `391/391` samples with zero cellular drops and clean screen wake; read-only checks report level, voltage, current, temperature and USB power. | Full charging curve, fast charging and hot-plug behavior remain unverified. |
| App installation (AppSync 22H384) | Unsigned open-source IPA working | On-device `unixnu-appinst` install and launch verified with an unencrypted open-source IPA (`SimpMusic 2.8.0`) after the `application-identifier` repair in `AppSync.m`. | Encrypted App Store / FairPlay IPAs and Apple ID sign-in are unsupported and out of scope; apps require `MinimumOSVersion <= 18.7.11`. |
| Camera, location and other sensors | Unverified | No local functional result was confirmed for this table. | No support claim. |

## What may be published

- **Allowed:** original source and patches with documented provenance and redistribution rights, reviewed build configuration, documentation, synthetic test fixtures and sanitized test summaries. Preserve [license and attribution notices](LICENSE).
- **Prohibited:** iOS system images, IPSWs, boot images, proprietary firmware or binary drivers without redistribution rights, device backups or partition dumps (including EFS/NV/Data), raw hardware logs or captures, credentials and signing keys, hardware identifiers (including IMEI, serial numbers and MAC addresses), personal data and unreviewed build outputs.
- This applies to commits, pull requests, Issues, Actions artifacts, GitHub Releases and external download links. **If the license or privacy status is unclear, do not upload it.** Keep locally supplied inputs out of the repository.

## Build and project records

- [Build setup and local inputs](docs/BUILDING.md) · [Workspace guide](docs/WORKSPACE.md) · [Troubleshooting](docs/DEBUG.md)
- [Historical upstream notes and the separate local cellular addendum](docs/IOS18-PORT.md) · [Structured UniXNU porting record](porting.toml) · [Inherited workspace metadata (not our test result)](CURRENT.json)
- [Patch provenance](patches/README.md) · [NativeMetal render-fix patches](patches/nativemetal/README.md) · [Phase 1 cellular fixes A–H](scripts/cellular_phase1/README.md) · [AppSync 22H384 toolchain](scripts/appsync/README.md) · [NativeMetal companion branch](https://github.com/FoXLinne/NativeMetal/tree/port/marble-a725-ios18)

This is a source repository, not a downloadable ROM. Build and test results must identify the exact candidate and source revision.
