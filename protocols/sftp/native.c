#define _GNU_SOURCE
#include <errno.h>
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#ifdef __linux__
#include <unistd.h>
#include <fcntl.h>
#include <sys/stat.h>
#include <stdio.h>
#include <sys/syscall.h>
#include <linux/openat2.h>
#include <linux/fs.h>

static int path_copy(const uint8_t *src, size_t len, char dst[4096]) {
    if (len == 0 || len >= 4096 || memchr(src, 0, len)) {
        errno = EINVAL;
        return -1;
    }
    memcpy(dst, src, len);
    dst[len] = 0;
    return 0;
}

static int confined_open(int root, const char *path, uint64_t flags, unsigned mode) {
    struct open_how how = {
        .flags = flags | O_CLOEXEC,
        .mode = (flags & O_CREAT) ? mode & 07777 : 0,
        .resolve = RESOLVE_IN_ROOT | RESOLVE_NO_MAGICLINKS,
    };
    int fd;
    do { fd = (int)syscall(SYS_openat2, root, path, &how, sizeof(how)); }
    while (fd < 0 && errno == EINTR);
    return fd;
}

int blood_sftp_open(int root, const uint8_t *path, size_t len, unsigned flags, unsigned mode) {
    char name[4096];
    if (path_copy(path, len, name) < 0) return -1;
    uint64_t native;
    if (flags & 1024) native = O_RDONLY | O_DIRECTORY;
    else if (flags & 256) native = O_PATH | ((flags & 512) ? O_NOFOLLOW : 0);
    else {
        native = (flags & 2) ? ((flags & 1) ? O_RDWR : O_WRONLY) : O_RDONLY;
        if (flags & 4) native |= O_APPEND;
        if (flags & 8) native |= O_CREAT;
        if (flags & 32) native |= O_EXCL;
        // Validate the opened object before Blood applies truncation.
        native |= O_NONBLOCK | O_NOCTTY;
    }
    return confined_open(root, name, native, mode);
}

static int parent_open(int root, const uint8_t *path, size_t len, char name[4096], char **leaf) {
    if (path_copy(path, len, name) < 0) return -1;
    if (!strcmp(name, ".")) { errno = EACCES; return -1; }
    char *slash = strrchr(name, '/');
    if (!slash) {
        *leaf = name;
        return confined_open(root, ".", O_PATH | O_DIRECTORY, 0);
    }
    *slash = 0;
    *leaf = slash + 1;
    return confined_open(root, name, O_PATH | O_DIRECTORY, 0);
}

int blood_sftp_mkdir(int root, const uint8_t *path, size_t len, unsigned mode) {
    char name[4096], *leaf;
    int parent = parent_open(root, path, len, name, &leaf);
    if (parent < 0) return -1;
    int result = mkdirat(parent, leaf, mode & 07777);
    int error = errno;
    close(parent);
    errno = error;
    return result;
}

int blood_sftp_remove(int root, const uint8_t *path, size_t len, int directory) {
    char name[4096], *leaf;
    int parent = parent_open(root, path, len, name, &leaf);
    if (parent < 0) return -1;
    int result = unlinkat(parent, leaf, directory ? AT_REMOVEDIR : 0);
    int error = errno;
    close(parent);
    errno = error;
    return result;
}

int blood_sftp_rename(int root, const uint8_t *from, size_t from_len,
                      const uint8_t *to, size_t to_len, int replace) {
    char oldname[4096], newname[4096], *oldleaf, *newleaf;
    int olddir = parent_open(root, from, from_len, oldname, &oldleaf);
    if (olddir < 0) return -1;
    int newdir = parent_open(root, to, to_len, newname, &newleaf);
    int result = -1;
    if (newdir >= 0) {
        do { result = (int)syscall(SYS_renameat2, olddir, oldleaf, newdir, newleaf, replace ? 0 : RENAME_NOREPLACE); }
        while (result < 0 && errno == EINTR);
        if (result < 0 && !replace && errno == EINVAL) errno = ENOTSUP;
    }
    int error = errno;
    if (newdir >= 0) close(newdir);
    close(olddir);
    errno = error;
    return result;
}

int blood_sftp_symlink(int root, const uint8_t *path, size_t path_len,
                       const uint8_t *target, size_t target_len) {
    char name[4096], value[4096], *leaf;
    if (path_copy(target, target_len, value) < 0) return -1;
    int parent = parent_open(root, path, path_len, name, &leaf);
    if (parent < 0) return -1;
    int result = symlinkat(value, parent, leaf);
    int error = errno;
    close(parent);
    errno = error;
    return result;
}

int64_t blood_sftp_readlink(int root, const uint8_t *path, size_t len, uint8_t *out, size_t cap) {
    char name[4096];
    if (path_copy(path, len, name) < 0) return -1;
    int fd = confined_open(root, name, O_PATH | O_NOFOLLOW, 0);
    if (fd < 0) return -1;
    ssize_t result = readlinkat(fd, "", (char *)out, cap);
    int error = errno;
    close(fd);
    errno = error;
    return result;
}

int blood_sftp_metadata(int fd, unsigned flags, unsigned uid, unsigned gid,
                        unsigned mode, unsigned atime, unsigned mtime) {
    if ((flags & 2) && fchownat(fd, "", uid, gid, AT_EMPTY_PATH) < 0) return -1;
    if (flags & 4) {
#ifdef SYS_fchmodat2
        if (syscall(SYS_fchmodat2, fd, "", mode & 07777, AT_EMPTY_PATH) < 0) {
            if (errno == EINVAL) errno = ENOTSUP;
            return -1;
        }
#else
        errno = ENOSYS;
        return -1;
#endif
    }
    if (flags & 8) {
        struct timespec times[2] = {{atime, 0}, {mtime, 0}};
        if (utimensat(fd, "", times, AT_EMPTY_PATH) < 0) {
            if (errno == EINVAL) errno = ENOTSUP;
            return -1;
        }
    }
    return 0;
}

int64_t blood_sftp_realpath(int root, const uint8_t *path, size_t len, uint8_t *out, size_t cap) {
    char name[4096], root_path[4096], file_path[4096], proc[64];
    if (path_copy(path, len, name) < 0) return -1;
    int fd = confined_open(root, name, O_PATH, 0);
    if (fd < 0) return -1;
    snprintf(proc, sizeof(proc), "/proc/self/fd/%d", root);
    ssize_t root_len = readlink(proc, root_path, sizeof(root_path));
    int error = errno;
    snprintf(proc, sizeof(proc), "/proc/self/fd/%d", fd);
    ssize_t file_len = readlink(proc, file_path, sizeof(file_path));
    if (file_len < 0) error = errno;
    close(fd);
    if (root_len < 0 || file_len < 0) { errno = error == ENOENT ? ENOTSUP : error; return -1; }
    if (root_len == 4096 || file_len == 4096) { errno = ENAMETOOLONG; return -1; }
    // Display only: no filesystem operation is authorised using these procfs paths.
    size_t skip = (root_len == 1 && root_path[0] == '/') ? 0 : (size_t)root_len;
    if ((size_t)file_len < skip || memcmp(root_path, file_path, skip) ||
        ((size_t)file_len > skip && file_path[skip] != '/')) { errno = EACCES; return -1; }
    size_t count = (size_t)file_len - skip;
    if (count == 0) {
        if (cap == 0) { errno = ENAMETOOLONG; return -1; }
        out[0] = '/';
        return 1;
    }
    if (count > cap) { errno = ENAMETOOLONG; return -1; }
    memcpy(out, file_path + skip, count);
    return (int64_t)count;
}
#else
// No unsafe path-based fallback on platforms without the confinement primitive.
#define UNSUPPORTED() do { errno = ENOSYS; return -1; } while (0)
int blood_sftp_open(int r, const uint8_t *p, size_t n, unsigned f, unsigned m) { (void)r;(void)p;(void)n;(void)f;(void)m; UNSUPPORTED(); }
int blood_sftp_mkdir(int r, const uint8_t *p, size_t n, unsigned m) { (void)r;(void)p;(void)n;(void)m; UNSUPPORTED(); }
int blood_sftp_remove(int r, const uint8_t *p, size_t n, int d) { (void)r;(void)p;(void)n;(void)d; UNSUPPORTED(); }
int blood_sftp_rename(int r, const uint8_t *a, size_t n, const uint8_t *b, size_t m, int x) { (void)r;(void)a;(void)n;(void)b;(void)m;(void)x; UNSUPPORTED(); }
int blood_sftp_symlink(int r, const uint8_t *a, size_t n, const uint8_t *b, size_t m) { (void)r;(void)a;(void)n;(void)b;(void)m; UNSUPPORTED(); }
int64_t blood_sftp_readlink(int r, const uint8_t *p, size_t n, uint8_t *o, size_t m) { (void)r;(void)p;(void)n;(void)o;(void)m; UNSUPPORTED(); }
int blood_sftp_metadata(int f, unsigned b, unsigned u, unsigned g, unsigned m, unsigned a, unsigned t) { (void)f;(void)b;(void)u;(void)g;(void)m;(void)a;(void)t; UNSUPPORTED(); }
int64_t blood_sftp_realpath(int r, const uint8_t *p, size_t n, uint8_t *o, size_t m) { (void)r;(void)p;(void)n;(void)o;(void)m; UNSUPPORTED(); }
#endif
