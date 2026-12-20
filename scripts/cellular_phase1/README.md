# Phase 1 Dual-SIM 5G Cellular Integration Notes (`MARBLE_VOICE_INPUTS=0`)

Sanitized summary of the eight targeted fixes verified on SM7475 (`marble`, iOS 18.7.11 / 22H384) to bring up dual physical USIM LTE / 5G NSA data and dual carrier display without modifying `persist`, `boot_b`, GPT, or `kernel.macho.adt`.

> Scope: Phase 1 covers SIM detection, signal bars, carrier labels, and IPv4 cellular data only. Voice/VoLTE/SMS (`MARBLE_VOICE_INPUTS=1`) remain unimplemented.

## Files in this directory

- `marble_fat16.c`, `marble_fat16.h` — Read-only FAT16 parser with Long File Name (LFN) support for reading `modem_pr` configuration files from UFS LUN4 (`modem_a`).
- `probe_cellular_phase1.py` — Privacy-safe read-only RootStage probe that reads only numeric kernel diagnostic arrays and UI exit counts (never `msgbuf`, serial numbers, `cpuid`, IMEI, ICCID, IMSI, or phone numbers).

## Summary of Fixes A–H

| Fix | Component | Change |
| --- | --- | --- |
| A | `MarbleAbpOwner.inc` | Accept QMI DMS operating mode `3 (OFFLINE)` alongside `1 (LPM)` during modem startup. |
| B | `marble_fat16.c`, `MarbleModemTftp.inc` | Add LFN FAT16 support and read-only LUN4 `modem_pr` TFTP fallback (`7/7` files served, 0 errors). |
| C | `MarbleNasOwner.inc` | Refresh LTE `lateNames` so operator names update once NAS registration settles. |
| D | `MarbleSimState.inc`, `MarbleCarrierRead.inc` | Wait for `bb_imsi_known[s]` before initial `kProvisioned` state; tighten poll interval to `300 ms`. |
| E | `MarbleWan.inc` | Allow verified Slot 2 (`0x202`) to bring up IPA WAN rings even if Slot 1 is not yet ready. |
| F | `MarbleNasBridge.inc` | Symmetric `mnStarting` gate for both physical slots (`sub < 2 && (sim_slots[10] & (1u << sub))`). |
| G v2 | `MarbleSimState.inc`, `MarbleCarrier.inc` | Bounded one-shot post-boot `0 -> 3` re-edge (`1 s` withdraw) after `mcRegistered() && bb_imsi_known[s] && bb_nas_slot_registered(s) && mnStats(s)[14]` and `20s + 3s*s` settle. |
| H | `MarbleBearerRecovery.h` | Drop `newTray > oldTray &&` so WDS recovers cleanly after a software socket cookie rotation while preserving all other safety gates (`STOP` confirmation, fresh DDS GET, route match, `carrier[3]` bit, `stableMs >= 5000`, `mwdsRestarts < 2`). |

## Usage of `probe_cellular_phase1.py`

```sh
python3 scripts/cellular_phase1/probe_cellular_phase1.py \
  --kernel /path/to/kernel.native.or.fileset.macho \
  --rootstage-dir /path/to/rootstage-tools \
  --out probe-out.json
```

All paths are supplied via CLI flags or environment variables (`MARBLE_KERNEL_MACHO`, `MARBLE_ROOTSTAGE_DIR`); no local workspace paths or device identifiers are hardcoded.
