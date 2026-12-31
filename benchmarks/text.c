#include <stdio.h>
#include <stdlib.h>
#include <string.h>
int main(int argc, char **argv) {
    if (argc != 2) return 1;
    long long n = atoll(argv[1]), sum = 0;
    const char *text = "Güneş doğarken İstanbul ve İzmir • Retak ile metin işlemleri";
    for (long long i=0; i<n; ++i)
        for (const unsigned char *s=(const unsigned char *)text; *s; ++s)
            sum += (*s & 192) != 128;
    printf("%lld\n",sum);
}
