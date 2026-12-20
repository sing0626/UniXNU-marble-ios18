/* SPDX-License-Identifier: BSD-2-Clause-Patent */
/* Read-only FAT16 access for the marble modem firmware partition (LUN 4 modem_a).
 * Reads through a 4096-byte block callback so the same code runs on the host and
 * over MarbleUfs hostRead4k in the kernel. */
#ifndef MARBLE_FAT16_H
#define MARBLE_FAT16_H
#include <stddef.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif

#define MARBLE_FAT16_BLOCK 4096u
#define MARBLE_FAT16_ATTR_DIRECTORY 0x10u
#define MARBLE_FAT16_ATTR_LFN 0x0fu
#define MARBLE_FAT16_ATTR_VOLUME 0x08u

/* Read count 4096-byte blocks at 4096-byte LBA lba into to; return 0 on success. */
typedef int (*MarbleFatRead)(void *context, uint64_t lba, uint32_t count, void *to);
/* Receives length bytes of a file at byte offset; return 0 on success. */
typedef int (*MarbleFatSink)(void *context, uint64_t offset, const uint8_t *data, uint32_t length);

typedef struct {
    uint32_t bytes_per_sector;
    uint32_t sectors_per_cluster;
    uint32_t reserved_sectors;
    uint32_t fat_count;
    uint32_t root_entries;
    uint32_t sectors_per_fat;
    uint32_t total_sectors;
    uint32_t root_dir_start;
    uint32_t root_dir_sectors;
    uint32_t first_data_sector;
    uint32_t cluster_bytes;
    uint32_t max_cluster;
    uint64_t cache_lba;
    uint8_t cache[MARBLE_FAT16_BLOCK];
} MarbleFat16;

enum {
    MarbleFatOk = 0,
    MarbleFatBadArgument = -1,
    MarbleFatReadError = -2,
    MarbleFatBadBpb = -3,
    MarbleFatNotFound = -4,
    MarbleFatNotDirectory = -5,
    MarbleFatBadCluster = -6,
    MarbleFatTooLarge = -7,
    MarbleFatIoError = -8,
};

int marble_fat16_open(MarbleFat16 *volume, MarbleFatRead read, void *context);
int marble_fat16_find(MarbleFat16 *volume, MarbleFatRead read, void *context, uint32_t directory_cluster,
                      const char *name, uint32_t *first_cluster, uint32_t *size, uint32_t *attributes);
int marble_fat16_find_in_root_dir(MarbleFat16 *volume, MarbleFatRead read, void *context, const char *directory_name,
                                  const char *name, uint32_t *first_cluster, uint32_t *size, uint32_t *attributes);
int marble_fat16_read_file(MarbleFat16 *volume, MarbleFatRead read, void *context, uint32_t first_cluster,
                           uint32_t size, MarbleFatSink sink, void *sink_context);
/* Reads length bytes at byte offset from the file without streaming the prefix. */
int marble_fat16_read_range(MarbleFat16 *volume, MarbleFatRead read, void *context, uint32_t first_cluster,
                            uint32_t file_size, uint64_t offset, void *to, uint32_t length);

#ifdef __cplusplus
}
#endif
#endif
