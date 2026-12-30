#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

int main(int argc, char **argv) {
    if (argc != 2) return 1;
    uint64_t n = strtoull(argv[1], NULL, 10);
    uint64_t *values = NULL;
    size_t cap = 0;
    for (uint64_t i = 0; i < n; ++i) {
        if (i == cap) {
            if (cap > SIZE_MAX / sizeof *values / 2) { free(values); return 1; }
            cap = cap ? cap * 2 : 4;
            uint64_t *next = realloc(values, cap * sizeof *values);
            if (!next) { free(values); return 1; }
            values = next;
        }
        values[i] = i ^ 0x1234;
    }
    uint64_t result = 0;
    for (uint64_t i = 0; i < n; ++i) result ^= values[i];
    free(values);
    printf("%llu\n", (unsigned long long)result);
    return 0;
}
