/* Embedded into each generated translation unit. */
#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <fcntl.h>
#include <sys/stat.h>
#include <unistd.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int64_t rk_argc;
static char **rk_argv;

typedef struct { const char *file; int number; } rk_site;
#define RK_AT(n) ((rk_site){RK_SOURCE, (n)})

/* exit() skips C cleanup attributes. Link live raw allocations so that a
 * fatal check can dispose of them without traversing the value graph. */
typedef union rk_block rk_block;
union rk_block {
    struct { rk_block *prev, *next; } links;
    max_align_t alignment;
};
static rk_block *rk_head;

#ifdef RK_CHECK_LEAKS
/* The intrusive list must be empty after normal scope cleanup, even though
 * a leak scanner would consider its nodes reachable from the global head. */
static __attribute__((destructor)) void rk_verify_cleanup(void) {
    if (rk_head) {
        fputs("Retak: canlı bellek bloğu kaldı\n", stderr);
        abort();
    }
}
#endif

static void rk_release_all(void) {
    while (rk_head) {
        rk_block *p = rk_head;
        rk_head = p->links.next;
        free(p);
    }
}

static _Noreturn __attribute__((cold)) void rk_fail(rk_site line, const char *reason) {
    fprintf(stderr, "%s:%d: Retak: %s\n", line.file, line.number, reason);
    rk_release_all();
    exit(1);
}

static void *rk_resize(void *data, size_t bytes, rk_site line) {
    if (bytes > PTRDIFF_MAX - sizeof(rk_block))
        rk_fail(line, "bellek boyutu aşıldı");
    rk_block *old = data ? (rk_block *)data - 1 : NULL;
    rk_block *prev = old ? old->links.prev : NULL;
    rk_block *next = old ? old->links.next : rk_head;
    rk_block *p = realloc(old, sizeof(rk_block) + bytes);
    if (!p) rk_fail(line, "bellek yetersiz");
    p->links.prev = prev;
    p->links.next = next;
    if (prev) prev->links.next = p;
    else rk_head = p;
    if (next) next->links.prev = p;
    return p + 1;
}

static inline void rk_free(void *data) {
    if (!data) return;
    rk_block *p = (rk_block *)data - 1;
    if (p->links.prev) p->links.prev->links.next = p->links.next;
    else rk_head = p->links.next;
    if (p->links.next) p->links.next->links.prev = p->links.prev;
    free(p);
}

/* String literals and argv are borrowed for the program lifetime. Heap
 * strings share their immutable data and own a reference to its allocation. */
typedef struct { const char *data; size_t *refs; } rk_str;

static inline rk_str rk_str_keep(rk_str s) {
    if (s.refs) ++*s.refs;
    return s;
}

static inline void rk_str_drop(rk_str *s) {
    if (s->refs && --*s->refs == 0) rk_free(s->refs);
}

static inline rk_str rk_join_bytes(const char *a, size_t n, const char *b, size_t m, rk_site line) {
    size_t limit = SIZE_MAX - sizeof(size_t) - 1;
    if (n > limit || m > limit - n) rk_fail(line, "metin boyutu aşıldı");
    size_t *refs = rk_resize(NULL, sizeof(size_t) + n + m + 1, line);
    *refs = 1;
    char *data = (char *)(refs + 1);
    memcpy(data, a, n);
    memcpy(data + n, b, m);
    data[n + m] = 0;
    return (rk_str){data, refs};
}

static inline rk_str rk_concat(rk_str a, rk_str b, rk_site line) {
    if (!*a.data) return rk_str_keep(b);
    if (!*b.data) return rk_str_keep(a);
    return rk_join_bytes(a.data, strlen(a.data), b.data, strlen(b.data), line);
}

static bool rk_utf8(const unsigned char *p, size_t len);

static inline rk_str rk_arg(uint64_t i, rk_site line) {
    if (i >= (uint64_t)rk_argc)
        rk_fail(line, "argüman indeksi sınır dışında");
    if (!rk_utf8((const unsigned char *)rk_argv[i], strlen(rk_argv[i])))
        rk_fail(line, "geçersiz UTF-8 argümanı");
    return (rk_str){rk_argv[i], NULL};
}

static inline int64_t rk_len(const char *s) {
    int64_t n = 0;
    for (; *s; ++s)
        if (((unsigned char)*s & 0xc0) != 0x80)
            ++n;
    return n;
}

/* Accept decimal digits and an optional sign. No partial conversions. */
static inline void rk_decimal(const char *s, bool uns, rk_site line) {
    if (*s == '+' || (!uns && *s == '-'))
        ++s;
    if (!*s)
        rk_fail(line, "boş sayı");
    for (; *s; ++s)
        if (*s < '0' || *s > '9')
            rk_fail(line, "geçersiz ondalık tam sayı");
}

static inline int64_t rk_signed(const char *s, rk_site line) {
    rk_decimal(s, false, line);
    errno = 0;
    long long n = strtoll(s, NULL, 10);
    if (errno == ERANGE || n < INT64_MIN || n > INT64_MAX)
        rk_fail(line, "tam sayı taşması");
    return (int64_t)n;
}

static inline uint64_t rk_unsigned(const char *s, rk_site line) {
    rk_decimal(s, true, line);
    errno = 0;
    unsigned long long n = strtoull(s, NULL, 10);
    if (errno == ERANGE || n > UINT64_MAX)
        rk_fail(line, "tam sayı taşması");
    return (uint64_t)n;
}

/* Grow geometrically. Retak exposes length as i64 even on 64-bit hosts. */
static inline void *rk_reserve(void *old, size_t *capacity, uint64_t needed,
                               size_t width, rk_site line) {
    size_t limit = (PTRDIFF_MAX - sizeof(rk_block)) / width;
    if (needed > limit || needed > INT64_MAX)
        rk_fail(line, "liste kapasitesi aşıldı");
    if (needed <= *capacity) return old;
    size_t n = *capacity ? *capacity : 4;
    while (n < needed) {
        if (n > limit / 2) { n = (size_t)needed; break; }
        n *= 2;
    }
    void *next = rk_resize(old, n * width, line);
    *capacity = n;
    return next;
}

/* Reject NULs, overlong sequences, surrogate code points and broken UTF-8. */
static bool rk_utf8(const unsigned char *p, size_t len) {
    for (size_t i = 0; i < len;) {
        unsigned c = p[i++];
        if (c == 0) return false;
        if (c < 128) continue;
        if (c < 0xc2 || c > 0xf4) return false;
        unsigned rest = c < 0xe0 ? 1 : c < 0xf0 ? 2 : 3;
        if (len - i < rest) return false;
        if ((c == 0xe0 && p[i] < 0xa0) || (c == 0xed && p[i] >= 0xa0) ||
            (c == 0xf0 && p[i] < 0x90) || (c == 0xf4 && p[i] >= 0x90)) return false;
        while (rest--) if ((p[i++] & 0xc0) != 0x80) return false;
    }
    return true;
}

#ifndef RK_GAME
static _Noreturn __attribute__((cold)) void rk_io_error(const char *path, rk_site line) {
    int err = errno;
    fprintf(stderr, "%s:%d: Retak: %s: %s\n", line.file, line.number, path, strerror(err));
    rk_release_all();
    exit(1);
}

static bool rk_file_exists(rk_str path, rk_site line) {
    struct stat st;
    if (lstat(path.data, &st) == 0) {
        if (!S_ISREG(st.st_mode)) rk_fail(line, "normal dosya bekleniyor");
        return true;
    }
    if (errno == ENOENT) return false;
    rk_io_error(path.data, line);
}

static int rk_open(const char *path, int flags, rk_site line) {
    int fd = open(path, flags | O_CLOEXEC | O_NOFOLLOW | O_NONBLOCK, 0600);
    if (fd < 0) rk_io_error(path, line);
    struct stat st;
    if (fstat(fd, &st)) rk_io_error(path, line);
    if (!S_ISREG(st.st_mode)) rk_fail(line, "normal dosya bekleniyor");
    return fd;
}

static rk_str rk_read_text(rk_str path, rk_site line) {
    int fd = rk_open(path.data, O_RDONLY, line);
    size_t len = 0, capacity = 4096;
    size_t *refs = NULL;
    char *data;
    for (;;) {
        if (capacity > SIZE_MAX - sizeof(size_t) - 1)
            rk_fail(line, "dosya çok büyük");
        refs = rk_resize(refs, sizeof(size_t) + capacity + 1, line);
        data = (char *)(refs + 1);
        while (len < capacity) {
            ssize_t n = read(fd, data + len, capacity - len);
            if (n < 0 && errno == EINTR) continue;
            if (n < 0) rk_io_error(path.data, line);
            if (!n) break;
            len += (size_t)n;
        }
        if (len < capacity) break;
        if (capacity > SIZE_MAX / 2) rk_fail(line, "dosya çok büyük");
        capacity *= 2;
    }
    if (close(fd)) rk_io_error(path.data, line);
    if (!rk_utf8((unsigned char *)data, len)) {
        rk_free(refs);
        rk_fail(line, "NUL veya geçersiz UTF-8 içeren dosya");
    }
    *refs = 1;
    data[len] = 0;
    return (rk_str){data, refs};
}

static void rk_write_text(rk_str path, rk_str text, bool append, rk_site line) {
    size_t left = strlen(text.data);
    if (!rk_utf8((const unsigned char *)text.data, left))
        rk_fail(line, "geçersiz UTF-8 metni");
    int fd;
    char *tmp = NULL;
    if (append) {
        fd = rk_open(path.data, O_WRONLY | O_APPEND | O_CREAT, line);
    } else {
        /* Commit by rename only after every byte has been written and closed. */
        rk_file_exists(path, line);
        const char *slash = strrchr(path.data, '/');
        size_t prefix = slash ? (size_t)(slash - path.data + 1) : 0;
        const char suffix[] = ".retak-XXXXXX";
        if (prefix > SIZE_MAX - sizeof suffix || !(tmp = malloc(prefix + sizeof suffix)))
            rk_fail(line, "geçici dosya için bellek yetersiz");
        memcpy(tmp, path.data, prefix);
        memcpy(tmp + prefix, suffix, sizeof suffix);
        fd = mkstemp(tmp);
        if (fd < 0) { free(tmp); rk_io_error(path.data, line); }
    }
    const char *p = text.data;
    int error = 0;
    while (left) {
        ssize_t n = write(fd, p, left);
        if (n < 0 && errno == EINTR) continue;
        if (n <= 0) { error = n < 0 ? errno : EIO; break; }
        p += n;
        left -= (size_t)n;
    }
    if (close(fd) && !error) error = errno;
    if (tmp && !error && rename(tmp, path.data)) error = errno;
    if (tmp && error) unlink(tmp);
    free(tmp);
    if (error) { errno = error; rk_io_error(path.data, line); }
}
#endif
