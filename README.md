# Retak

Retak, Python'a benzeyen sözdizimini statik tiplerle birleştiren, yerel makine koduna derlenen bir programlama dilidir. Kaynak dosyaları `.rtk` uzantısını kullanır.

**0.2.0 · Deneysel** · Linux x86-64 · GCC ve Clang

```python
def kareler(n: int) -> list[int]:
    sonuç: list[int] = []
    for i in range(n):
        sonuç.append(i * i)
    return sonuç

sayılar = kareler(6)
print(sayılar.pop(), len(sayılar))  # 25 5
```

## Kurulum

Python 3.11 veya üstü, GCC ya da Clang ve C standart kitaplığının geliştirme dosyaları gerekir. Derleyici için ek Python paketi veya yönetici izni gerekmez.

**Hazır paketle** `Retak-0.2.0-linux.zip` arşivini açın. İçindeki klasörde aşağıdaki komutları çalıştırın. Yalnızca terminal kurulumu için `--vscode` seçeneğini çıkarın.

```bash
python3 install.py --vscode
retak --version
retak run examples/moduller/main.rtk
```

**Kaynak koddan** aynı paketi üretebilirsiniz.

```bash
git clone https://github.com/RetakJunior/Retak.git
cd Retak
make package
python3 -m zipfile -e dist/Retak-0.2.0-linux.zip build/kurulum
python3 build/kurulum/Retak-0.2.0-linux/install.py --vscode
```

Kurucu önce küçük bir programı derleyip çalıştırır. Ardından tek dosyalık derleyiciyi `~/.local/bin/retak` konumuna koyar. Bu dizin `PATH` içinde yoksa kabuk profilinize `export PATH="$HOME/.local/bin:$PATH"` ekleyin ve yeni bir terminal açın. Kurulumdan sonra kaynak klasörünü taşıyabilirsiniz. Kurulumsuz kullanım için depodaki `./retak` veya paketteki `python3 retak.pyz` yeterlidir.

### VS Code

1. `--vscode` seçeneği `code` komutuyla yerel uzantıyı kurar. Ayrıca **Extensions → Install from VSIX…** menüsünden `retak.vsix` dosyasını seçebilirsiniz.
2. Güvendiğiniz bir klasörde `merhaba.rtk` açıp `print("Merhaba Retak!")` yazın.
3. Sağ üstteki **▶** çalıştırır, **✓** tipleri ve sözdizimini denetler. Çıktı entegre terminalde görünür. Komut paletinde `Retak` araması da yapabilirsiniz.

Uzantı etkin dosyayı kaydeder ve o dosyanın klasöründe çalıştırır. Güvenilmeyen çalışma alanlarında program başlatmaz. Argüman vermek için terminali kullanın.

## Komutlar

| Komut | İşlev |
| --- | --- |
| `retak dosya.rtk` | Geçici bir dizinde derler ve çalıştırır. |
| `retak run -O2 dosya.rtk 42` | Programa ilk argüman olarak `42` verir. |
| `retak check dosya.rtk` | Modülleri, sözdizimini ve tipleri çalıştırmadan denetler. |
| `retak build -O3 dosya.rtk -o uygulama` | Çalıştırılabilir bir dosya üretir. Varsayılan yol `build/dosya` olur. |
| `retak emit-c dosya.rtk -o build/dosya.c` | Ara C11 kodunu kaydeder. |

## 0.2 ile gelenler

- **Yerel modüller** için `import hesap` veya `from hesap import kareler` kullanın. [İki dosyalık örnek](examples/moduller/main.rtk)
- **Dinamik listeler** için `list[T]`, `append`, `pop`, `copy`, `clear`, `reserve` ve `len` kullanılabilir. Sabit boyutlu diziler önceki davranışını korur.
- **UTF-8 dosyaları** için `read_text`, `write_text`, `append_text` ve `file_exists` eklendi. [Metin örneği](examples/metin.rtk)
- **Döngüler** için güvenli aralık kanıtı ve toplu bellek ayırma eklendi. [Ölçümler](benchmarks/README.md)

## Derleme ve sınırlar

Retak derleyicisi Python'ın sözdizimi ayrıştırıcısını kullanır. Desteklenen yapıları ve tipleri kendi kurallarına göre denetler. C11 kodunu GCC veya Clang ile derler. Çıktı C standart kitaplığını kullanır ve Python olmadan çalışır. Clang seçmek için komutun başına `CC=clang` ekleyebilirsiniz.

Tam sayı taşmaları, indeksler, sıfıra bölme ve daraltıcı dönüşümler `-O3` ile de denetlenir. Retak ham işaretçi sunmaz. Python paketleri, ikili dosya akışları ve eşzamanlı programlama henüz desteklenmiyor. Derlenen programlar kullanıcı hesabınızın izinleriyle dosyalara erişebilir. Yalnızca güvendiğiniz programları çalıştırın.

[Dil kılavuzu](docs/DIL.md) · [Örnekler](examples) · [Hız ölçümü](benchmarks/README.md)

## Geliştirme

`make test` testleri çalıştırır. `make sanitize` AddressSanitizer ve UndefinedBehaviorSanitizer kullanır. `make examples` örnekleri derler. `make bench` aynı işleri Retak, C ve Python ile çalıştırıp çıktıları doğrular. Sanal ortamda geliştirme için `python3 -m pip install .` da kullanılabilir.
