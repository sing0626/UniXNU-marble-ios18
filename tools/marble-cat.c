#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

static int copy_fd(int in_fd, int out_fd) {
    uint8_t buf[65536];
    for (;;) {
        ssize_t n = read(in_fd, buf, sizeof(buf));
        if (n == 0) return 0;
        if (n < 0) {
            if (errno == EINTR) continue;
            perror("read");
            return 1;
        }
        ssize_t off = 0;
        while (off < n) {
            ssize_t w = write(out_fd, buf + off, (size_t)(n - off));
            if (w < 0) {
                if (errno == EINTR) continue;
                perror("write");
                return 1;
            }
            off += w;
        }
    }
}

int main(int argc, char **argv) {
    if (argc == 1) return copy_fd(0, 1);
    if (argc == 3 && strcmp(argv[1], "-o") == 0) {
        int fd = open(argv[2], O_WRONLY | O_CREAT | O_TRUNC, 0644);
        if (fd < 0) { perror("open -o"); return 1; }
        int rc = copy_fd(0, fd);
        if (close(fd) != 0 && !rc) { perror("close"); return 1; }
        return rc;
    }
    if (argc == 3 && strcmp(argv[1], "-r") == 0) {
        if (unlink(argv[2]) != 0) { perror("unlink"); return 1; }
        return 0;
    }
    if (argc == 3 && strcmp(argv[1], "-s") == 0) {
        struct stat st;
        if (stat(argv[2], &st) != 0) { perror("stat"); return 1; }
        printf("%lld\n", (long long)st.st_size);
        return 0;
    }
    if (argc == 2 && argv[1][0] != '-') {
        int fd = open(argv[1], O_RDONLY);
        if (fd < 0) { perror("open"); return 1; }
        int rc = copy_fd(fd, 1);
        close(fd);
        return rc;
    }
    fprintf(stderr, "usage: marble-cat [-o path | -r path | -s path | path]\n");
    return 2;
}
