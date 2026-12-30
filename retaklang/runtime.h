/* Embedded into each generated translation unit. */
#include <errno.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int64_t rk_argc;
static char **rk_argv;

static _Noreturn void rk_fail(int line, const char *reason) {
    fprintf(stderr, "%s:%d: Retak: %s\n", RK_SOURCE, line, reason);
    exit(1);
}

static inline const char *rk_arg(uint64_t i, int line) {
    if (i >= (uint64_t)rk_argc)
        rk_fail(line, "argüman indeksi sınır dışında");
    return rk_argv[i];
}

static inline int64_t rk_len(const char *s) {
    int64_t n = 0;
    for (; *s; ++s)
        if (((unsigned char)*s & 0xc0) != 0x80)
            ++n;
    return n;
}

/* Accept decimal digits and an optional sign. No partial conversions. */
static inline void rk_decimal(const char *s, bool uns, int line) {
    if (*s == '+' || (!uns && *s == '-'))
        ++s;
    if (!*s)
        rk_fail(line, "boş sayı");
    for (; *s; ++s)
        if (*s < '0' || *s > '9')
            rk_fail(line, "geçersiz ondalık tam sayı");
}

static inline int64_t rk_signed(const char *s, int line) {
    rk_decimal(s, false, line);
    errno = 0;
    long long n = strtoll(s, NULL, 10);
    if (errno == ERANGE || n < INT64_MIN || n > INT64_MAX)
        rk_fail(line, "tam sayı taşması");
    return (int64_t)n;
}

static inline uint64_t rk_unsigned(const char *s, int line) {
    rk_decimal(s, true, line);
    errno = 0;
    unsigned long long n = strtoull(s, NULL, 10);
    if (errno == ERANGE || n > UINT64_MAX)
        rk_fail(line, "tam sayı taşması");
    return (uint64_t)n;
}
