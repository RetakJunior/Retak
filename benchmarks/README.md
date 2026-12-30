# Retak, C ve Python ölçümleri

Proje kökünden `make bench` çalıştırın. Clang kullanmak için `CC=clang make bench` yazabilirsiniz.

Her program aynı girdiyi alır. Betik her çalıştırmanın çıktısını Python sonucuyla karşılaştırır ve fark bulursa durur. C ile Retak aynı C derleyicisiyle `-O3` düzeyinde önceden derlenir. C örneklerinde denetimsiz `uint64_t` aritmetiği kullanılır. Girdiler bu tipe sığar.

Bir ısınma turundan sonra sıra her turda tersine çevrilir. Beş çalıştırmanın medyanı raporlanır. Sürelere süreç başlatma ve çıktı yazma dâhildir. Derleme süresi hariçtir.

## 0.2.0 örnek yerel sonuçları

Linux x86-64, GCC 15.2.0 ve CPython 3.14.4. Süreler milisaniye cinsindendir.

| İş yükü | Girdi | C | Retak | Python | Ortak sonuç |
| --- | ---: | ---: | ---: | ---: | ---: |
| Öklid algoritmasıyla EBOB toplamı | 1.000.000 | 120,470 | 120,989 | 625,557 | 22200000 |
| Düşük 16 bitin karelerinin toplamı | 10.000.000 | 8,800 | 8,942 | 825,646 | 14280135403480000 |
| Listeyi doldurma ve XOR ile tarama | 2.000.001 | 10,979 | 10,468 | 202,946 | 2004660 |

Bu örnekler üç iş yüküyle sınırlıdır. Küçük farklar makine yüküyle değişebilir. İşlemci, derleyici ve programın yapısı süreleri etkiler.

## Denetimler ve optimizasyon

`-O2` ve `-O3` düzeylerinde iki ek optimizasyon uygulanır.

- Bazı `u32` ve `u64` toplam döngülerinde ara değerlerin üst sınırı hesaplanır. Kalan kapasite, terim sınırı ve tur sayısı toplamın sığacağını kanıtlarsa döngü öncesindeki denetim yeterlidir. Kanıt yoksa her işlemin taşma denetimi korunur.
- Döngü her turda tek bir tam sayı ekliyorsa ve ifade yan etki veya işlem hatası üretemiyorsa, Retak listeye gereken yeri tek seferde ayırabilir. Kapasite ve bayt hesabı denetlenir. C liste örneği kapasiteyi doldukça iki katına çıkarır. İki program aynı veriyi üretir, bellek ayırma zamanları farklıdır.

`-O0` ve `-O1` bu iki dönüşümü kullanmaz. Sınır değerleriyle çalışan karşılaştırmalı testler [test_features.py](https://github.com/RetakJunior/Retak/blob/main/tests/test_features.py) içinde bulunur.
