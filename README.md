# UniXNU Marble · iOS 18

**English** · [繁體中文](README.zh-Hant.md)

Experimental **iOS 18.7.11 (22H384)** port for **POCO F5 / Redmi Note 12 Turbo** (`marble`, Snapdragon SM7475, Adreno 725). This is a fork of [FoXLinne/UniXNU_marble](https://github.com/FoXLinne/UniXNU_marble). The [iOS 16 port](https://github.com/sing0626/UniXNU-marble) is discontinued.

**The local test device runs iOS 18.7.11 with dual-SIM 5G NSA cellular data + VoLTE incoming call audio (`phase2_voice`, full-duplex `Forte` DSP + `IOAudio2Device`), 2.4 GHz & 5 GHz Wi-Fi (`NTM_TW220` BDF), 6.5-hour overnight sleep/wake stability (measured on `run10`), and on-device unsigned open-source IPA installs via AppSync 22H384. Far-end microphone clarity, outgoing calls, SMS exchange, and long-run 5 GHz/Phase 2 sleep soak remain pending.** Every result below comes from our own December 16–20 hardware tests on local candidate images (`v83` through `phase2_voice`). FoXLinne is credited as the source upstream, not as the source of these results. Results from local candidates are not claims about a fresh build of the public fork alone.

## Device status

| Feature | Status | What worked | What is still missing |
| --- | --- | --- | --- |
| Boot and storage | Observed | v83 mounted SystemOS and started SpringBoard and backboardd. | No Data capacity, partition migration or repeated cold-boot result is claimed. |
| Display | Observed; 20:9 modes added | Round 6 displayed the Lock Screen and Home Screen (`1080 × 2400`). The maintainer’s TestUFO browser test reported 120 Hz. `MarbleScanout.cpp` adds 20:9 direct-scale modes (`1125 × 2500`, `960 × 2133`), and `run12` passed a 6.5-hour overnight wake check. | The TestUFO reading is browser-reported, not an independent panel measurement or proof of sustained 120 Hz. Full brightness range remains unverified. |
| Touch, keyboard and buttons | Basic touch and keyboard working | Control Center responded to taps; keyboard input verified, with dictation availability throttling added in `MarblePhoneUI.m` (`dfbf2c95`). | Full gesture and hardware-button coverage is not documented. |
| GPU and UI | Partial; render-fix patches included | Lock Screen, Home Screen, Safari, and UI apps render on-device. `patches/nativemetal/` stores the 3 NativeMetal render-fix backport patches (IOSurface presentation/program identity, indirect texture heaps, scheme-less metallib paths) and `MarbleMetal.c` adds optional overlay `ENOENT` fallback. | Sustained gaming and long-run rendering benchmarks remain unverified on a clean build of this fork. |
| Video | Unverified | No local playback result was confirmed for this table. | Codecs, resolution and dropped frames are unverified. |
| Wi-Fi and AirDrop | 2.4 GHz & 5 GHz working (`run13` / `phase2`) | 2.4 GHz and 5 GHz Wi-Fi both verified on-device (maintainer confirmed 5 GHz live connectivity after `NTM_TW220` BDF switch; 55–61 APs scanned across 12–13 channels including DFS, `-39` to `-41 dBm` max). Skips 6 GHz wildcard scans (`nw_cfg80211_control.c`), uses dynamic 2.4/5 GHz + DFS 52–144 channels (`MarbleWifiNet.cpp`), disables `org.unixnu.marblediag` (30 s jetsam churn), and provides Wi-Fi-only public-key SSH. | Sustained 5 GHz throughput/stability soak remains pending; `NTM_TW220` reads ~17 dB lower than `orig18` on 2.4 GHz (`-27` to `-28 dBm` nearby). Stock Android `bd_m16tgfgl.elf` triggers `MHI_CB_EE_RDDM` on `LITE` `amss.bin`. AirDrop is not verified. |
| Bluetooth | Partial; radio/power-off fixes included | Round 6 confirmed Bluetooth could be enabled/disabled and discover a nearby host; `dfbf2c95` adds `MarbleBluetoothRadio` IOService publication and non-blocking power-off. | Pairing with that host failed; audio and accessory compatibility are not verified. |
| USB and debugging | Diagnostic access observed | The local test workflow captured diagnostic logs from the device. | Ordinary iOS USB pairing, hot-plug recovery and locked-screen behavior are not claimed. |
| Speakers and haptics | Both speakers audible; low volume | The maintainer heard sound from both the top and bottom speakers, but reported low volume. | Playback after locking and physical haptics are not verified. |
| Cellular and SIM | 5G data + VoLTE incoming audio working (`phase2_voice`) | `run12`–`phase2_voice` registered both physical USIMs on LTE/5G NSA (`-90 dBm`), showed both carrier names, and passed live 5G browsing with Wi-Fi off. `phase2_voice` cold-booted with dual IMS PDNs (`reg=2, ready=1, mtu=1500`), VoLTE/WMS readiness (`voice1/voice2`: `reg=2, svc=2, cell=1, volte=1, sms=1, sub=1`), `MarbleCodecDevice` (`IOAudio2Device` 22H384 197/197 vtable match, `ioa2=6`), all 4 voice power rails, `LPASS`, `Forte` DSP (`MVOICE01` packs), and mic input (`input=1`). Maintainer confirmed audible VoLTE call audio on-device (full-duplex counters active on SIM 2 with clean call teardown). | Far-end microphone audibility, outgoing call test, speakerphone/earpiece switching, SMS send/receive, and Phase 2 overnight sleep soak remain pending maintainer testing. |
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
