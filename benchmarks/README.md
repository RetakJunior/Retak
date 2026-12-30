# Retak, C ve Python ölçümleri

Proje kökünden `make bench` veya `python3 benchmarks/run.py` çalıştırın. C derleyicisini seçmek için `CC=clang make bench` kullanabilirsiniz.

Her iş yükü için üç program aynı girdiyi alır. Ölçüm betiği her çalıştırmanın çıktısını Python sonucuyla karşılaştırır. Fark bulursa durur. C ve Retak programları aynı C derleyicisiyle `-O3` düzeyinde önceden derlenir. Retak'ın taşma denetimleri açıktır. C örneklerinde denetimsiz `uint64_t` işlemleri kullanılır. Seçilen girdiler bu tipin sınırlarına sığar.

Önce bir ısınma turu yapılır. Ardından programların sırası her turda tersine çevrilir. Beş çalıştırmanın medyanı raporlanır. Sürelere süreç başlatma ve çıktı yazma dâhildir. Derleme süresi hariçtir.

## Örnek yerel sonuç

Linux x86-64, GCC 15.2.0, CPython 3.14.4, milisaniye cinsinden süreler.

| İş yükü | Girdi | C | Retak | Python | Ortak sonuç |
| --- | ---: | ---: | ---: | ---: | ---: |
| Öklid algoritmasıyla EBOB toplamı | 1.000.000 | 117,198 | 117,552 | 625,580 | 22200000 |
| Düşük 16 bitin karelerinin toplamı | 10.000.000 | 7,559 | 10,539 | 835,797 | 14280135403480000 |

Bu koşuda EBOB süreleri birbirine yakındı. Kareler toplamında Retak, C'den yaklaşık %39 daha uzun sürdü. Bunlar iki sayısal döngü için tek makinedeki sonuçlardır. Başka işlemciler, derleyiciler ve iş yüklerinde oranlar değişir.
