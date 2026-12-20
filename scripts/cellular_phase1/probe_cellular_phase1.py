#!/usr/bin/env python3
"""Privacy-safe read-only probe for Phase 1 cellular kernel counters.

Reads ONLY numeric diagnostic arrays and UI exit count; NEVER reads msgbuf,
serial numbers, cpuid, ICCID, IMSI, IMEI, or phone numbers.
"""
import argparse
import json
import os
import struct
import sys
import time
from pathlib import Path


def read_i32(mem, syms, name, n):
    if name not in syms:
        return None
    return list(struct.unpack(f'<{n}i', mem.read(syms[name], n * 4)))


def read_u32(mem, syms, name, n):
    if name not in syms:
        return None
    return list(struct.unpack(f'<{n}I', mem.read(syms[name], n * 4)))


def nz_i32(mem, syms, name, n):
    arr = read_i32(mem, syms, name, n)
    if arr is None:
        return None
    return {str(i): v for i, v in enumerate(arr) if v}


def nz_u32(mem, syms, name, n):
    arr = read_u32(mem, syms, name, n)
    if arr is None:
        return None
    return {str(i): v for i, v in enumerate(arr) if v}


def main():
    parser = argparse.ArgumentParser(description='Read-only numeric cellular counter probe.')
    parser.add_argument(
        '--kernel',
        default=os.environ.get('MARBLE_KERNEL_MACHO'),
        help='Path to matching kernel Mach-O (or set MARBLE_KERNEL_MACHO).',
    )
    parser.add_argument(
        '--rootstage-dir',
        default=os.environ.get('MARBLE_ROOTSTAGE_DIR'),
        help='Path containing root_control.py, capture_ios18_resident.py, rootstage-deps, and xnu-prelink-reader.',
    )
    parser.add_argument(
        '--out',
        default='probe-cellular-phase1-latest.json',
        help='Output JSON path.',
    )
    args = parser.parse_args()
    if not args.kernel or not args.rootstage_dir:
        parser.error('Both --kernel and --rootstage-dir (or env vars) are required.')

    kernel_path = Path(args.kernel)
    stage_dir = Path(args.rootstage_dir)
    out_path = Path(args.out)

    sys.path[:0] = [
        str(stage_dir / 'rootstage-deps'),
        str(stage_dir),
        str(stage_dir / 'xnu-prelink-reader'),
    ]
    import libusb_package
    import usb.core
    from root_control import RootUsb
    from capture_ios18_resident import RetainedKernel, kernel_symbols

    syms = kernel_symbols(kernel_path, stage_dir / 'xnu-prelink-reader')
    devs = [
        d for d in usb.core.find(find_all=True, idVendor=0x18d1, backend=libusb_package.get_libusb1_backend())
        if d.idProduct in (0xd00d, 0xd00e)
    ]
    assert len(devs) == 1, f'expected 1 RootStage USB device, got {len(devs)}'
    ch = RootUsb(device=devs[0], timeout_ms=6500)
    try:
        phase = str(ch.command('getvar:phase'))
        print('phase:', phase)
        if phase != 'kernel':
            return
        mem = RetainedKernel(ch, syms)
        radio_flat = read_i32(mem, syms, '_native_radio_status', 32)
        nas_routes_flat = read_i32(mem, syms, '_native_xigua_nas_routes', 24)
        nas_del_flat = read_u32(mem, syms, '_native_xigua_nas_delivery', 24)
        sig_routes_flat = read_u32(mem, syms, '_native_xigua_signal_routes', 24)
        report = {
            'phase': phase,
            'modem_stats16': read_i32(mem, syms, '_native_modem_stats', 16),
            'rmtfs10': read_u32(mem, syms, '_native_xigua_rmtfs', 10),
            'ipa_stage7': read_i32(mem, syms, '_native_ipa_stage_stats', 7),
            'ipa_pas12': read_i32(mem, syms, '_native_ipa_pas', 12),
            'ipa_ap14': read_i32(mem, syms, '_native_ipa_ap', 14),
            'ipa_gsi16': read_i32(mem, syms, '_native_ipa_gsi', 16),
            'ipa_clock5': read_i32(mem, syms, '_native_ipa_clock', 5),
            'ipa_smp2p5': read_u32(mem, syms, '_native_ipa_smp2p', 5),
            'ipa_notify12_nz': nz_i32(mem, syms, '_native_ipa_notify', 12),
            'qrtr_resume4': read_i32(mem, syms, '_native_qrtr_resume', 4),
            'uim11': read_i32(mem, syms, '_native_xigua_uim', 11),
            'sim_slots40': read_i32(mem, syms, '_native_xigua_sim_slots', 40),
            'nas16': read_i32(mem, syms, '_native_xigua_nas', 16),
            'nas2_16': read_i32(mem, syms, '_native_xigua_nas2', 16),
            'nas_routes': [nas_routes_flat[0:12], nas_routes_flat[12:24]] if nas_routes_flat else None,
            'nas_delivery': [nas_del_flat[0:12], nas_del_flat[12:24]] if nas_del_flat else None,
            'signal_routes': [sig_routes_flat[0:12], sig_routes_flat[12:24]] if sig_routes_flat else None,
            'signal_ui': read_u32(mem, syms, '_native_xigua_signal_ui', 8),
            'nas_wait': read_u32(mem, syms, '_native_xigua_nas_wait', 5),
            'ct8': read_i32(mem, syms, '_native_xigua_ct', 8),
            'service28': read_i32(mem, syms, '_native_xigua_service', 28),
            'wds32': read_i32(mem, syms, '_native_xigua_wds', 32),
            'link32': read_i32(mem, syms, '_native_xigua_link', 32),
            'data22': read_u32(mem, syms, '_native_xigua_data', 22),
            'radio_online3': read_i32(mem, syms, '_native_radio_online', 3),
            'radio_attempts6': read_i32(mem, syms, '_native_radio_attempts', 6),
            'radio_status32': [radio_flat[i:i + 8] for i in range(0, 32, 8)] if radio_flat else None,
            'tftp32_nz': nz_i32(mem, syms, '_native_xigua_tftp', 32),
            'abp24_nz': nz_u32(mem, syms, '_native_xigua_abp', 24),
            'control20_nz': nz_u32(mem, syms, '_native_xigua_control', 20),
            'wan30_nz': nz_i32(mem, syms, '_native_xigua_wan', 30),
            'dcm16_nz': nz_i32(mem, syms, '_native_xigua_dcm', 16),
            'pref12_nz': nz_i32(mem, syms, '_native_xigua_pref', 12),
            'lte12_nz': nz_i32(mem, syms, '_native_xigua_lte', 12),
            'carrier16_nz': nz_u32(mem, syms, '_native_xigua_carrier', 16),
            'preboot': {
                k: read_i32(mem, syms, k, 1)[0]
                for k in (
                    '_marble_baseband_preboot_stage',
                    '_marble_baseband_preboot_status',
                    '_marble_baseband_preboot_fw_stage',
                    '_marble_baseband_preboot_fw_status',
                )
                if k in syms
            },
            'gpu_addon_stage': read_i32(mem, syms, '_native_gpu_addon_stage', 1),
        }
        c1 = read_u32(mem, syms, '_marble_ui_exit_count', 1)
        time.sleep(5)
        c2 = read_u32(mem, syms, '_marble_ui_exit_count', 1)
        report['ui_exit_count'] = [c1[0] if c1 else None, c2[0] if c2 else None]
        out_path.write_text(json.dumps(report, indent=2) + '\n')
        print(json.dumps(report, indent=2))
    finally:
        ch.close()


if __name__ == '__main__':
    main()
