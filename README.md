# Retak

Retak, Python'a benzeyen sözdizimini statik tiplerle birleştiren, yerel makine koduna derlenen bir programlama dilidir. Kaynak dosyaları `.rtk` uzantısını kullanır.

**0.1.0 · Deneysel** · Linux x86-64 üzerinde GCC ve Clang ile test ediliyor.

```python
def kareler_toplamı(sayılar: i32[4]) -> i64:
    toplam = 0
    for sayı in sayılar:
        x = i64(sayı)
        toplam += x * x
    return toplam

print(kareler_toplamı([1, 2, 3, 4]))  # 30
```

## Başlangıç

Python 3.11 veya üstü, GCC ya da Clang ve C standart kitaplığının geliştirme dosyaları gerekir. Depodan doğrudan çalıştırmak için ek Python paketi gerekmez.

```bash
git clone https://github.com/RetakJunior/Retak.git
cd Retak
./retak run examples/merhaba.rtk Dünya
./retak run examples/fibonacci.rtk 93
./retak build -O3 examples/asal.rtk -o build/asal
./build/asal
```

İsterseniz bir sanal ortamda `python3 -m pip install .` komutuyla `retak` komutunu kurabilirsiniz. Clang seçmek için derleme komutunun başına `CC=clang` ekleyin.

| Komut | İşlev |
| --- | --- |
| `./retak dosya.rtk` | Geçici bir dizinde derler ve çalıştırır. |
| `./retak run -O2 dosya.rtk 42` | Programa ilk argüman olarak `42` verir. |
| `./retak check dosya.rtk` | C derleyicisini çalıştırmadan sözdizimini ve tipleri denetler. |
| `./retak build dosya.rtk` | Çalıştırılabilir dosyayı `build/dosya` yoluna yazar. |
| `./retak emit-c dosya.rtk -o build/dosya.c` | Ara C11 kodunu kaydeder. |

## Nasıl çalışır?

Retak derleyicisi Python'da yazılmıştır. Python'ın sözdizimi ayrıştırıcısını kullanır, desteklediği yapıları ve tipleri kendi kurallarına göre denetler. Ardından C11 kodu üretir ve GCC ya da Clang ile derler. Çıktı C standart kitaplığını kullanır. Çalıştırmak için Python veya Retak kurulumu gerekmez.

- Tam sayı taşması, dizi sınırları, sıfıra bölme ve daraltıcı dönüşümler denetlenir. Denetimler `-O3` ile de geçerlidir.
- Diziler ve kayıtlar değer olarak aktarılır. Dil ham işaretçi ve elle bellek serbest bırakma işlemleri sunmaz.
- Örneğin `./retak examples/fibonacci.rtk 94` komutu, sonuç `u64` sınırını aşınca kaynak satırını bildirir ve durur.
- Bu sürümde Python paketleri, dinamik listeler, genel amaçlı dosya işlemleri ve modül içe aktarma desteği yoktur. Retak bir güvenlik sanal alanı sağlamaz.

[Kısa dil kılavuzu](docs/DIL.md) · [Örnekler](examples) · [Hız ölçümü](benchmarks/README.md)

## Test ve ölçüm

```bash
make test
make sanitize
make examples
make bench
```

`make test` için yalnızca Python standart kitaplığı ve C derleyicisi gerekir. `make sanitize` ayrıca AddressSanitizer ve UndefinedBehaviorSanitizer kullanır. `make bench`, aynı algoritmaları Retak, C ve Python ile çalıştırıp sonuçları karşılaştırır. Hız, iş yüküne ve derleyiciye göre değişir.
