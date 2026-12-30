#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

int main(int argc, char **argv) {
    if (argc != 2) return 1;
    uint64_t n = strtoull(argv[1], NULL, 10), total = 0;
    for (uint64_t i = 0; i < n; ++i) {
        uint64_t x = i & 65535;
        total += x * x;
    }
    printf("%llu\n", (unsigned long long)total);
    return 0;
}
