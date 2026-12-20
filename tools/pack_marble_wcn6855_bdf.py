#!/usr/bin/env python3
"""Extract Xiaomi marble (M16T) stock WCN6855 BDFs and pack ath11k board-2.bin.

Host-only tool: fetches only needed FAT16 byte ranges from upstream marble
firmware repo, packs board-2-marble-gf-{gl,cn}.bin, and verifies them against
ath11k_core_fetch_board_data_api_n() / ath11k_core_parse_bd_ie_board() rules.
"""
import hashlib
import struct
import urllib.request
from pathlib import Path

# shortcut: fixed upstream mirror branch/part size for marble modem.img.
MODEM_PART_BASE = (
    "https://raw.githubusercontent.com/aosp-pablo/"
    "vendor_xiaomi_marble-firmware/17/images/modem.img.part"
)
PART_SIZE = 20_971_520

ROOT = Path(__file__).resolve().parents[1]
ORIG_BOARD2 = ROOT / "private-firmware/marble-ios18/wcn6855-hw21-20261215/board-2.bin"
OUT_DIR = ROOT / "private-firmware/marble-ios18/wcn6855-marble-bdf-20261220"

EXPECTED_MAGIC = b"QCA-ATH11K-BOARD\x00"
MAGIC_FIELD_LEN = 20

ATH11K_BD_IE_BOARD = 0
ATH11K_BD_IE_REGDB = 1
ATH11K_BD_IE_BOARD_NAME = 0
ATH11K_BD_IE_BOARD_DATA = 1

WANTED_FILES = [
    ("bd_m16tgf.elf", 59_872),
    ("bd_m16tgfgl.elf", 59_880),
    ("bd_m16t.elf", 59_868),
    ("bd_m16tgl.elf", 59_872),
    ("regdb.bin", 24_278),
    ("regdb_xiaomi.bin", 24_278),
]

NAME_18_FULL = (
    "bus=pci,vendor=17cb,device=1103,subsystem-vendor=17cb,"
    "subsystem-device=0108,qmi-chip-id=18,qmi-board-id=255"
)
NAME_18_BUS = "bus=pci,qmi-chip-id=18,qmi-board-id=255"
NAME_2_FULL = (
    "bus=pci,vendor=17cb,device=1103,subsystem-vendor=17cb,"
    "subsystem-device=0108,qmi-chip-id=2,qmi-board-id=255"
)
NAME_2_BUS = "bus=pci,qmi-chip-id=2,qmi-board-id=255"


def align4(n: int) -> int:
    return (n + 3) & ~3


def tlv(ie_id: int, payload: bytes) -> bytes:
    pad = align4(len(payload)) - len(payload)
    return struct.pack("<II", ie_id, len(payload)) + payload + (b"\x00" * pad)


def fetch_range(offset: int, length: int) -> bytes:
    out = bytearray()
    while length > 0:
        part_idx = offset // PART_SIZE
        part_off = offset % PART_SIZE
        take = min(length, PART_SIZE - part_off)
        url = f"{MODEM_PART_BASE}{part_idx:02d}"
        req = urllib.request.Request(
            url,
            headers={
                "Range": f"bytes={part_off}-{part_off + take - 1}",
                "User-Agent": "portrom-bdf-pack",
            },
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            chunk = resp.read()
        if len(chunk) != take:
            raise RuntimeError(f"Short read from {url}: got {len(chunk)}, expected {take}")
        out.extend(chunk)
        offset += take
        length -= take
    return bytes(out)


class Fat16Remote:
    def __init__(self) -> None:
        hdr = fetch_range(0, 128 * 1024)
        self.bps, self.spc, self.rsv, self.nfats, self.rde = struct.unpack_from(
            "<HBHBH", hdr, 11
        )
        self.spf = struct.unpack_from("<H", hdr, 22)[0]
        self.cluster_size = self.spc * self.bps
        fat_off = self.rsv * self.bps
        fat_len = self.spf * self.bps
        self.fat = fetch_range(fat_off, fat_len)
        self.data_off = (self.rsv + self.nfats * self.spf) * self.bps + self.rde * 32

    def next_cluster(self, c: int) -> int:
        return struct.unpack_from("<H", self.fat, c * 2)[0]

    def read_chain(self, start: int, max_size: int | None = None) -> bytes:
        raw = bytearray()
        c = start
        seen = set()
        while 2 <= c < 0xFFF8:
            if c in seen:
                raise RuntimeError(f"FAT loop at cluster {c}")
            seen.add(c)
            off = self.data_off + (c - 2) * self.cluster_size
            raw.extend(fetch_range(off, self.cluster_size))
            if max_size is not None and len(raw) >= max_size:
                break
            c = self.next_cluster(c)
        return bytes(raw[:max_size] if max_size is not None else raw)

    def list_dir(self, start_cluster: int) -> dict[str, tuple[int, int, int]]:
        raw = self.read_chain(start_cluster)
        entries: dict[str, tuple[int, int, int]] = {}
        lfn: list[str] = []
        for off in range(0, len(raw), 32):
            e = raw[off : off + 32]
            if len(e) < 32 or e[0] == 0:
                break
            if e[0] == 0xE5:
                lfn = []
                continue
            attr = e[11]
            if attr == 0x0F:
                chars = e[1:11] + e[14:26] + e[28:32]
                lfn.insert(0, chars.decode("utf-16le", "ignore").split("\x00")[0])
                continue
            short = e[0:8].decode("ascii", "ignore").strip()
            ext = e[8:11].decode("ascii", "ignore").strip()
            name = "".join(lfn) if lfn else (short + (f".{ext}" if ext else ""))
            lfn = []
            clus = struct.unpack_from("<H", e, 26)[0]
            size = struct.unpack_from("<I", e, 28)[0]
            entries[name.lower()] = (attr, clus, size)
        return entries


def extract_regdb_tlvs(board2: bytes) -> list[bytes]:
    if len(board2) < MAGIC_FIELD_LEN or not board2.startswith(EXPECTED_MAGIC):
        raise RuntimeError("Original board-2.bin has invalid QCA-ATH11K-BOARD magic")
    pos = MAGIC_FIELD_LEN
    regdbs: list[bytes] = []
    seen_types: dict[int, int] = {}
    while pos < len(board2):
        if len(board2) - pos < 8:
            raise RuntimeError("Truncated outer TLV header in original board-2.bin")
        ie_id, ie_len = struct.unpack_from("<II", board2, pos)
        padded = align4(ie_len)
        end = pos + 8 + padded
        if end > len(board2):
            raise RuntimeError("Truncated outer TLV body in original board-2.bin")
        seen_types[ie_id] = seen_types.get(ie_id, 0) + 1
        if ie_id == ATH11K_BD_IE_REGDB:
            regdbs.append(board2[pos:end])
        elif ie_id != ATH11K_BD_IE_BOARD:
            raise RuntimeError(f"Unexpected outer ie_id={ie_id} in original board-2.bin")
        pos = end
    if len(regdbs) != 3:
        raise RuntimeError(f"Expected 3 REGDB outer TLVs, found {len(regdbs)} ({seen_types})")
    return regdbs


def build_board2(entries: list[tuple[str, bytes]], regdb_tlvs: list[bytes]) -> bytes:
    header = EXPECTED_MAGIC + b"\x00" * (MAGIC_FIELD_LEN - len(EXPECTED_MAGIC))
    assert len(header) == MAGIC_FIELD_LEN
    chunks = [header]
    for name, elf_bytes in entries:
        name_bytes = name.encode("ascii")
        inner = tlv(ATH11K_BD_IE_BOARD_NAME, name_bytes) + tlv(
            ATH11K_BD_IE_BOARD_DATA, elf_bytes
        )
        chunks.append(tlv(ATH11K_BD_IE_BOARD, inner))
    chunks.extend(regdb_tlvs)
    return b"".join(chunks)


def largest_progbits(elf: bytes) -> bytes:
    if elf[:4] != b"\x7fELF":
        raise RuntimeError("BDF payload is not an ELF32 binary")
    e_shoff = struct.unpack_from("<I", elf, 32)[0]
    e_shentsize, e_shnum = struct.unpack_from("<HH", elf, 46)
    best = b""
    for i in range(e_shnum):
        off = e_shoff + i * e_shentsize
        _name, sh_type, _flags, _addr, sh_offset, sh_size = struct.unpack_from(
            "<IIIIII", elf, off
        )
        if sh_type == 1 and sh_size > len(best):
            best = elf[sh_offset : sh_offset + sh_size]
    return best


def ath11k_fetch_api_n(
    blob: bytes, boardname: str, ie_id_match: int, name_id: int, data_id: int
) -> bytes | None:
    """Mirror ath11k_core_fetch_board_data_api_n + ath11k_core_parse_bd_ie_board."""
    if len(blob) < len(EXPECTED_MAGIC) or blob[: len(EXPECTED_MAGIC)] != EXPECTED_MAGIC:
        raise RuntimeError("Invalid magic")
    pos = align4(len(EXPECTED_MAGIC))
    if len(blob) < pos:
        raise RuntimeError("Too short after magic alignment")
    want = boardname.encode("ascii")
    while pos < len(blob):
        if len(blob) - pos < 8:
            raise RuntimeError("Truncated outer header")
        ie_id, ie_len = struct.unpack_from("<II", blob, pos)
        pos += 8
        padded = align4(ie_len)
        if len(blob) - pos < padded:
            raise RuntimeError(f"Invalid outer length: {len(blob) - pos} < {padded}")
        body = blob[pos : pos + ie_len]
        pos += padded
        if ie_id != ie_id_match:
            continue
        ip = 0
        matched = False
        while ip < len(body):
            if len(body) - ip < 8:
                raise RuntimeError("Truncated inner header")
            bid, blen = struct.unpack_from("<II", body, ip)
            ip += 8
            bpad = align4(blen)
            if len(body) - ip < bpad:
                raise RuntimeError(f"Invalid inner length: {len(body) - ip} < {bpad}")
            bdata = body[ip : ip + blen]
            ip += bpad
            if bid == name_id:
                if blen == len(want) and bdata == want:
                    matched = True
            elif bid == data_id:
                if matched:
                    return bdata
            else:
                raise RuntimeError(f"Unknown inner id={bid}")
    return None


def verify_board2(label: str, blob: bytes) -> None:
    # Validate strict full walk + exact REGDB count.
    regdb_count = 0
    board_count = 0
    pos = MAGIC_FIELD_LEN
    while pos < len(blob):
        if len(blob) - pos < 8:
            raise RuntimeError(f"{label}: truncated outer header")
        ie_id, ie_len = struct.unpack_from("<II", blob, pos)
        pos += 8
        padded = align4(ie_len)
        if len(blob) - pos < padded:
            raise RuntimeError(f"{label}: truncated outer body")
        body = blob[pos : pos + ie_len]
        pos += padded
        ip = 0
        while ip < len(body):
            if len(body) - ip < 8:
                raise RuntimeError(f"{label}: truncated inner header")
            bid, blen = struct.unpack_from("<II", body, ip)
            ip += 8
            bpad = align4(blen)
            if len(body) - ip < bpad:
                raise RuntimeError(f"{label}: truncated inner body")
            if bid not in (0, 1):
                raise RuntimeError(f"{label}: unexpected inner id={bid}")
            ip += bpad
        if ie_id == ATH11K_BD_IE_BOARD:
            board_count += 1
        elif ie_id == ATH11K_BD_IE_REGDB:
            regdb_count += 1
        else:
            raise RuntimeError(f"{label}: unexpected outer id={ie_id}")
    if pos != len(blob) or regdb_count != 3 or board_count != 4:
        raise RuntimeError(
            f"{label}: bad counts board={board_count} regdb={regdb_count} pos={pos}/{len(blob)}"
        )

    for nm in (NAME_18_FULL, NAME_18_BUS, NAME_2_FULL, NAME_2_BUS):
        found = ath11k_fetch_api_n(
            blob, nm, ATH11K_BD_IE_BOARD, ATH11K_BD_IE_BOARD_NAME, ATH11K_BD_IE_BOARD_DATA
        )
        if found is None:
            raise RuntimeError(f"{label}: lookup failed for {nm}")
        prog = largest_progbits(found)
        if len(prog) != 58_180 or prog[:10] != bytes.fromhex("0100040400000000386e"):
            raise RuntimeError(
                f"{label}: unexpected PROGBITS for {nm}: len={len(prog)} head={prog[:10].hex()}"
            )
    print(f"VERIFIED {label}: bytes={len(blob)} board={board_count} regdb={regdb_count}")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    print("Reading remote FAT16 /image/qca6490/ ...")
    fat = Fat16Remote()
    # FAT16 root entry in marble modem.img is the /image directory at cluster 2.
    root_dir = fat.list_dir(2)
    if "qca6490" not in root_dir:
        raise RuntimeError("Directory /image/qca6490 not found in modem.img")
    qca_attr, qca_clus, _ = root_dir["qca6490"]
    if not (qca_attr & 0x10):
        raise RuntimeError("/image/qca6490 is not a directory")
    qca_dir = fat.list_dir(qca_clus)

    fetched: dict[str, bytes] = {}
    for fname, expected_size in WANTED_FILES:
        key = fname.lower()
        if key not in qca_dir:
            raise RuntimeError(f"Missing {fname} in /image/qca6490/")
        _attr, clus, size = qca_dir[key]
        if size != expected_size:
            raise RuntimeError(f"{fname}: size {size} != expected {expected_size}")
        data = fat.read_chain(clus, size)
        if fname.endswith(".elf"):
            prog = largest_progbits(data)
            if len(prog) != 58_180:
                raise RuntimeError(f"{fname}: PROGBITS len {len(prog)} != 58180")
        (OUT_DIR / fname).write_bytes(data)
        fetched[fname] = data
        print(f"EXTRACTED {fname}: {len(data)} B sha256={sha256_hex(data)[:16]}")

    orig_board2 = ORIG_BOARD2.read_bytes()
    if len(orig_board2) != 7_237_392:
        raise RuntimeError(f"Unexpected original board-2.bin size: {len(orig_board2)}")
    regdb_tlvs = extract_regdb_tlvs(orig_board2)
    print(f"Extracted {len(regdb_tlvs)} verbatim REGDB outer TLVs from {ORIG_BOARD2.name}")

    variants = {
        "board-2-marble-gf-gl.bin": [
            (NAME_18_FULL, fetched["bd_m16tgfgl.elf"]),
            (NAME_18_BUS, fetched["bd_m16tgfgl.elf"]),
            (NAME_2_FULL, fetched["bd_m16tgl.elf"]),
            (NAME_2_BUS, fetched["bd_m16tgl.elf"]),
        ],
        "board-2-marble-gf-cn.bin": [
            (NAME_18_FULL, fetched["bd_m16tgf.elf"]),
            (NAME_18_BUS, fetched["bd_m16tgf.elf"]),
            (NAME_2_FULL, fetched["bd_m16t.elf"]),
            (NAME_2_BUS, fetched["bd_m16t.elf"]),
        ],
    }

    outputs: dict[str, bytes] = dict(fetched)
    for out_name, entries in variants.items():
        blob = build_board2(entries, regdb_tlvs)
        verify_board2(out_name, blob)
        (OUT_DIR / out_name).write_bytes(blob)
        outputs[out_name] = blob

    sums = [f"{sha256_hex(outputs[name])}  {name}" for name in sorted(outputs)]
    (OUT_DIR / "SHA256SUMS.txt").write_text("\n".join(sums) + "\n", encoding="ascii")
    print(f"Wrote SHA256SUMS.txt ({len(sums)} files) to {OUT_DIR}")


if __name__ == "__main__":
    main()
