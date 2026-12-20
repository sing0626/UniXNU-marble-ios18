/* SPDX-License-Identifier: BSD-2-Clause-Patent */
#include "marble_fat16.h"
#include <string.h>

static uint16_t fat_le16(const uint8_t *at) {
    return (uint16_t)((uint16_t)at[0] | ((uint16_t)at[1] << 8));
}
static uint32_t fat_le32(const uint8_t *at) {
    return (uint32_t)at[0] | ((uint32_t)at[1] << 8) | ((uint32_t)at[2] << 16) | ((uint32_t)at[3] << 24);
}
static int fat_read_block(MarbleFat16 *volume, MarbleFatRead read, void *context, uint64_t lba, uint8_t *block) {
    (void)volume;
    if (!read || !block) return MarbleFatIoError;
    return read(context, lba, 1, block) ? MarbleFatIoError : MarbleFatOk;
}
static int fat_cluster_valid(const MarbleFat16 *volume, uint32_t cluster) {
    return cluster >= 2 && cluster <= volume->max_cluster && cluster < 0xfff8u;
}
static int fat_next_cluster(MarbleFat16 *volume, MarbleFatRead read, void *context, uint32_t cluster, uint32_t *next) {
    uint64_t offset = (uint64_t)cluster * 2;
    uint64_t lba = (uint64_t)volume->reserved_sectors + offset / MARBLE_FAT16_BLOCK;
    uint32_t index = (uint32_t)((offset % MARBLE_FAT16_BLOCK) / 2);
    if (volume->cache_lba != lba) {
        int rc = fat_read_block(volume, read, context, lba, volume->cache);
        if (rc != MarbleFatOk) return rc;
        volume->cache_lba = lba;
    }
    *next = fat_le16(volume->cache + index * 2);
    return MarbleFatOk;
}

static char fat_upper(char c) {
    return (c >= 'a' && c <= 'z') ? (char)(c - 'a' + 'A') : c;
}

static int fat_format_83(const char *base, unsigned base_len, const char *ext, unsigned ext_len, char *out, unsigned cap) {
    if (base_len > 8 || ext_len > 3) return MarbleFatBadArgument;
    char tmp[13];
    unsigned n = 0;
    for (unsigned i = 0; i < base_len; ++i) {
        char c = fat_upper(base[i]);
        if (c == ' ') continue;
        if (n >= 12) return MarbleFatBadArgument;
        tmp[n++] = c;
    }
    if (!n) return MarbleFatBadArgument;
    if (ext_len) {
        tmp[n++] = '.';
        for (unsigned i = 0; i < ext_len; ++i) {
            char c = fat_upper(ext[i]);
            if (c == ' ') continue;
            if (n >= 12) return MarbleFatBadArgument;
            tmp[n++] = c;
        }
    }
    if (n + 1 > cap) return MarbleFatBadArgument;
    for (unsigned i = 0; i < n; ++i) out[i] = tmp[i];
    out[n] = 0;
    return MarbleFatOk;
}

static int fat_entry_name(const uint8_t *entry, char *out, unsigned cap) {
    const char *base = (const char *)entry;
    const char *ext = (const char *)entry + 8;
    unsigned bl = 8, el = 3;
    while (bl > 0 && base[bl - 1] == ' ') --bl;
    while (el > 0 && ext[el - 1] == ' ') --el;
    return fat_format_83(base, bl, ext, el, out, cap);
}

static int fat_request_name(const char *name, char *out, unsigned cap) {
    if (!name || !name[0]) return MarbleFatBadArgument;
    unsigned len = 0;
    while (name[len]) {
        if (++len > 12) return MarbleFatBadArgument;
    }
    const char *dot = 0;
    for (unsigned i = 0; i < len; ++i) if (name[i] == '.') { if (dot) return MarbleFatBadArgument; dot = name + i; }
    if (dot) {
        unsigned bl = (unsigned)(dot - name), el = len - bl - 1;
        return fat_format_83(name, bl, dot + 1, el, out, cap);
    }
    return fat_format_83(name, len, 0, 0, out, cap);
}

typedef struct {
    uint8_t present[20];
    uint16_t chars[20][13];
} FatDirState;

static void fat_dir_reset(FatDirState *state) {
    for (unsigned s = 0; s < 20; ++s) {
        state->present[s] = 0;
        for (unsigned i = 0; i < 13; ++i) state->chars[s][i] = 0;
    }
}
static void fat_lfn_capture(const uint8_t *entry, FatDirState *state) {
    static const uint8_t offsets[13] = {1, 3, 5, 7, 9, 14, 16, 18, 20, 22, 24, 28, 30};
    unsigned seq = entry[0] & 0x1f;
    if (seq < 1 || seq > 20) return;
    for (unsigned i = 0; i < 13; ++i) state->chars[seq - 1][i] = fat_le16(entry + offsets[i]);
    state->present[seq - 1] = 1;
}
static int fat_lfn_build(const FatDirState *state, char *out, unsigned cap) {
    unsigned n = 0;
    int any = 0;
    for (unsigned s = 0; s < 20; ++s) {
        if (!state->present[s]) continue;
        any = 1;
        for (unsigned i = 0; i < 13; ++i) {
            uint16_t ch = state->chars[s][i];
            if (ch == 0 || ch == 0xffff) { out[n] = 0; return n > 0; }
            if (n + 1 < cap) out[n++] = (ch >= 32 && ch < 127) ? (char)ch : '?';
        }
    }
    out[n] = 0;
    return any && n > 0;
}
static int fat_name_equals(const char *name, const char *wanted) {
    unsigned i = 0;
    for (; name[i] && wanted[i]; ++i) {
        if (fat_upper(name[i]) != wanted[i]) return 0;
    }
    return !name[i] && !wanted[i];
}

static int fat_scan_block(MarbleFat16 *volume, const uint8_t *block, const char *wanted, FatDirState *state,
                          uint32_t *first_cluster, uint32_t *size, uint32_t *attributes, int *done) {
    (void)volume;
    *done = 0;
    for (unsigned i = 0; i < MARBLE_FAT16_BLOCK / 32; ++i) {
        const uint8_t *entry = block + i * 32;
        if (entry[0] == 0x00) { fat_dir_reset(state); *done = 1; return MarbleFatNotFound; }
        if (entry[0] == 0xe5) { fat_dir_reset(state); continue; }
        uint32_t attr = entry[11];
        if ((attr & 0x3f) == 0x0f) { fat_lfn_capture(entry, state); continue; }
        char lfn[261];
        int has_lfn = fat_lfn_build(state, lfn, sizeof lfn);
        fat_dir_reset(state);
        if (attr & MARBLE_FAT16_ATTR_VOLUME) continue;
        char short_name[13];
        int name_ok = has_lfn || fat_entry_name(entry, short_name, sizeof short_name) == MarbleFatOk;
        const char *name = has_lfn ? lfn : short_name;
        if (name_ok && fat_name_equals(name, wanted)) {
            if (first_cluster) *first_cluster = fat_le16(entry + 26);
            if (size) *size = fat_le32(entry + 28);
            if (attributes) *attributes = attr;
            return MarbleFatOk;
        }
    }
    return MarbleFatNotFound;
}

static int fat_find_in_cluster_dir(MarbleFat16 *volume, MarbleFatRead read, void *context, uint32_t cluster,
                                   const char *wanted, uint32_t *first_cluster, uint32_t *size, uint32_t *attributes) {
    uint8_t block[MARBLE_FAT16_BLOCK];
    unsigned guard = 0;
    int rc = MarbleFatOk;
    FatDirState state;
    fat_dir_reset(&state);
    while (fat_cluster_valid(volume, cluster)) {
        if (++guard > volume->max_cluster) return MarbleFatBadCluster;
        uint64_t base = (uint64_t)volume->first_data_sector + (uint64_t)(cluster - 2) * volume->sectors_per_cluster;
        for (uint32_t s = 0; s < volume->sectors_per_cluster; ++s) {
            rc = fat_read_block(volume, read, context, base + s, block);
            if (rc != MarbleFatOk) return rc;
            int done = 0;
            rc = fat_scan_block(volume, block, wanted, &state, first_cluster, size, attributes, &done);
            if (rc == MarbleFatOk) return MarbleFatOk;
            if (rc != MarbleFatNotFound || done) return rc;
        }
        uint32_t next = 0;
        rc = fat_next_cluster(volume, read, context, cluster, &next);
        if (rc != MarbleFatOk) return rc;
        if (next >= 0xfff8u) return MarbleFatNotFound;
        cluster = next;
    }
    return MarbleFatNotFound;
}

int marble_fat16_open(MarbleFat16 *volume, MarbleFatRead read, void *context) {
    if (!volume || !read) return MarbleFatBadArgument;
    uint8_t *boot = volume->cache;
    int rc = fat_read_block(volume, read, context, 0, boot);
    if (rc != MarbleFatOk) return rc;
    volume->cache_lba = UINT64_MAX;
    if (boot[510] != 0x55 || boot[511] != 0xaa) return MarbleFatBadBpb;
    uint32_t bps = fat_le16(boot + 11);
    uint32_t spc = boot[13];
    uint32_t reserved = fat_le16(boot + 14);
    uint32_t fats = boot[16];
    uint32_t root_entries = fat_le16(boot + 17);
    uint32_t total16 = fat_le16(boot + 19);
    uint32_t spf = fat_le16(boot + 22);
    uint32_t total32 = fat_le32(boot + 32);
    uint32_t total = total16 ? total16 : total32;
    if (bps != MARBLE_FAT16_BLOCK || !spc || (spc & (spc - 1)) || spc > 128 || !reserved || fats < 1 || fats > 4 ||
        !root_entries || !spf || !total) return MarbleFatBadBpb;
    uint32_t root_sectors = (root_entries * 32 + bps - 1) / bps;
    uint64_t first_data = (uint64_t)reserved + (uint64_t)fats * spf + root_sectors;
    if (first_data + spc > total) return MarbleFatBadBpb;
    uint64_t data_clusters = (total - first_data) / spc;
    uint64_t max_cluster = data_clusters + 1;
    if (data_clusters < 1 || max_cluster >= 0xfff8ULL) return MarbleFatBadBpb;
    uint64_t fat_entries = (uint64_t)spf * bps / 2;
    if (fat_entries <= max_cluster) return MarbleFatBadBpb;
    volume->bytes_per_sector = bps;
    volume->sectors_per_cluster = spc;
    volume->reserved_sectors = reserved;
    volume->fat_count = fats;
    volume->root_entries = root_entries;
    volume->sectors_per_fat = spf;
    volume->total_sectors = total;
    volume->root_dir_start = reserved + fats * spf;
    volume->root_dir_sectors = root_sectors;
    volume->first_data_sector = (uint32_t)first_data;
    volume->cluster_bytes = spc * bps;
    volume->max_cluster = (uint32_t)max_cluster;
    return MarbleFatOk;
}

int marble_fat16_find(MarbleFat16 *volume, MarbleFatRead read, void *context, uint32_t directory_cluster,
                      const char *name, uint32_t *first_cluster, uint32_t *size, uint32_t *attributes) {
    if (!volume || !read || !name) return MarbleFatBadArgument;
    char wanted[13];
    int rc = fat_request_name(name, wanted, sizeof wanted);
    if (rc != MarbleFatOk) return rc;
    if (directory_cluster == 0) {
        uint8_t block[MARBLE_FAT16_BLOCK];
        FatDirState state;
        fat_dir_reset(&state);
        for (uint32_t s = 0; s < volume->root_dir_sectors; ++s) {
            rc = fat_read_block(volume, read, context, (uint64_t)volume->root_dir_start + s, block);
            if (rc != MarbleFatOk) return rc;
            int done = 0;
            rc = fat_scan_block(volume, block, wanted, &state, first_cluster, size, attributes, &done);
            if (rc == MarbleFatOk) return MarbleFatOk;
            if (rc != MarbleFatNotFound || done) return rc;
        }
        return MarbleFatNotFound;
    }
    return fat_find_in_cluster_dir(volume, read, context, directory_cluster, wanted, first_cluster, size, attributes);
}

int marble_fat16_find_in_root_dir(MarbleFat16 *volume, MarbleFatRead read, void *context, const char *directory_name,
                                  const char *name, uint32_t *first_cluster, uint32_t *size, uint32_t *attributes) {
    uint32_t dir_cluster = 0, dir_size = 0, dir_attrs = 0;
    int rc = marble_fat16_find(volume, read, context, 0, directory_name, &dir_cluster, &dir_size, &dir_attrs);
    if (rc != MarbleFatOk) return rc;
    if (!(dir_attrs & MARBLE_FAT16_ATTR_DIRECTORY) || !dir_cluster) return MarbleFatNotDirectory;
    return marble_fat16_find(volume, read, context, dir_cluster, name, first_cluster, size, attributes);
}

int marble_fat16_read_file(MarbleFat16 *volume, MarbleFatRead read, void *context, uint32_t first_cluster,
                           uint32_t size, MarbleFatSink sink, void *sink_context) {
    if (!volume || !read || !sink) return MarbleFatBadArgument;
    if (!size) return MarbleFatOk;
    if (!fat_cluster_valid(volume, first_cluster)) return MarbleFatBadCluster;
    uint8_t block[MARBLE_FAT16_BLOCK];
    uint32_t cluster = first_cluster;
    uint32_t remaining = size;
    uint64_t offset = 0;
    unsigned guard = 0;
    uint32_t max_clusters = (size + volume->cluster_bytes - 1) / volume->cluster_bytes + 2;
    while (remaining > 0) {
        if (!fat_cluster_valid(volume, cluster) || ++guard > max_clusters) return MarbleFatBadCluster;
        uint64_t base = (uint64_t)volume->first_data_sector + (uint64_t)(cluster - 2) * volume->sectors_per_cluster;
        for (uint32_t s = 0; s < volume->sectors_per_cluster && remaining > 0; ++s) {
            int rc = fat_read_block(volume, read, context, base + s, block);
            if (rc != MarbleFatOk) return rc;
            uint32_t take = remaining < MARBLE_FAT16_BLOCK ? remaining : MARBLE_FAT16_BLOCK;
            if (sink(sink_context, offset, block, take)) return MarbleFatIoError;
            offset += take;
            remaining -= take;
        }
        if (!remaining) break;
        uint32_t next = 0;
        int rc = fat_next_cluster(volume, read, context, cluster, &next);
        if (rc != MarbleFatOk) return rc;
        if (next == 0 || next == 1 || next >= 0xfff8u) return MarbleFatBadCluster;
        cluster = next;
    }
    return MarbleFatOk;
}

int marble_fat16_read_range(MarbleFat16 *volume, MarbleFatRead read, void *context, uint32_t first_cluster,
                            uint32_t file_size, uint64_t offset, void *to, uint32_t length) {
    if (!volume || !read || (!to && length)) return MarbleFatBadArgument;
    if (!length) return MarbleFatOk;
    if (offset > file_size || length > file_size - offset) return MarbleFatTooLarge;
    if (!fat_cluster_valid(volume, first_cluster)) return MarbleFatBadCluster;
    uint32_t cluster = first_cluster;
    uint64_t skip = offset / volume->cluster_bytes;
    unsigned guard = 0;
    while (skip--) {
        if (++guard > volume->max_cluster) return MarbleFatBadCluster;
        uint32_t next = 0;
        int rc = fat_next_cluster(volume, read, context, cluster, &next);
        if (rc != MarbleFatOk) return rc;
        if (next == 0 || next == 1 || next >= 0xfff8u) return MarbleFatBadCluster;
        cluster = next;
    }
    uint32_t within = (uint32_t)(offset % volume->cluster_bytes);
    uint8_t *dest = (uint8_t *)to;
    uint32_t remaining = length;
    uint8_t block[MARBLE_FAT16_BLOCK];
    while (remaining > 0) {
        if (!fat_cluster_valid(volume, cluster) || ++guard > volume->max_cluster) return MarbleFatBadCluster;
        uint64_t base = (uint64_t)volume->first_data_sector + (uint64_t)(cluster - 2) * volume->sectors_per_cluster;
        while (within < volume->cluster_bytes && remaining > 0) {
            const uint32_t sector = within / MARBLE_FAT16_BLOCK;
            const uint32_t inside = within % MARBLE_FAT16_BLOCK;
            if (!inside && remaining >= MARBLE_FAT16_BLOCK) {
                uint32_t sectors = (volume->cluster_bytes - within) / MARBLE_FAT16_BLOCK;
                if (sectors > remaining / MARBLE_FAT16_BLOCK) sectors = remaining / MARBLE_FAT16_BLOCK;
                if (read(context, base + sector, sectors, dest)) return MarbleFatIoError;
                const uint32_t bytes = sectors * MARBLE_FAT16_BLOCK;
                dest += bytes; remaining -= bytes; within += bytes;
                continue;
            }
            int rc = fat_read_block(volume, read, context, base + sector, block);
            if (rc != MarbleFatOk) return rc;
            uint32_t take = MARBLE_FAT16_BLOCK - inside;
            if (take > remaining) take = remaining;
            if (take > volume->cluster_bytes - within) take = volume->cluster_bytes - within;
            memcpy(dest, block + inside, take);
            dest += take;
            remaining -= take;
            within += take;
        }
        if (!remaining) break;
        uint32_t next = 0;
        int rc = fat_next_cluster(volume, read, context, cluster, &next);
        if (rc != MarbleFatOk) return rc;
        if (next == 0 || next == 1 || next >= 0xfff8u) return MarbleFatBadCluster;
        cluster = next;
        within = 0;
    }
    return MarbleFatOk;
}
