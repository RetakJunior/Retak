#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

static uint64_t gcd(uint64_t a, uint64_t b) {
    while (b != 0) {
        uint64_t r = a % b;
        a = b;
        b = r;
    }
    return a;
}

int main(int argc, char **argv) {
    if (argc != 2) return 1;
    uint64_t n = strtoull(argv[1], NULL, 10), total = 0;
    for (uint64_t i = 1; i < n; ++i)
        total += gcd(n, i);
    printf("%llu\n", (unsigned long long)total);
    return 0;
}
