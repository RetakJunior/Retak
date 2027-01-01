# Retak

Retak, statik tiplerle çalışan ve yerel makine koduna derlenen bir programlama dilidir. Kaynak dosyaları `.rtk` uzantısını kullanır.

**0.8.0 · Deneysel** · Linux x86-64 · GCC ve Clang

[Retak öğren](https://retakjunior.github.io/Retak/) · 90 Türkçe ders, kod örnekleri ve mini alıştırmalar · [Site kaynakları](learn/)

[forAI · English language reference](learn/forAI/README.md) · [Sitede oku](https://retakjunior.github.io/Retak/forAI/)

```retak
def kareler(n: int) -> list[int] {
    sonuç: list[int] = []
    for (i = 0, i++, i < n) {
        sonuç.append(i * i)
    }
    return sonuç
}

sayılar = kareler(6)
print(sayılar.pop(), len(sayılar))  # 25 5
```

**0.2’den geçiş** için girintili blokları `{ ... }` içine alın. `if`, `while` ve `for` başlıklarında parantez zorunludur. Eski bloklar derlenmez. [Yeni yazım ve geçiş örnekleri](docs/DIL.md#bloklar-ve-koşullar)

## Retak 0.8 ile oyun

[İki Ufuk](examples/iki_ufuk/main.rtk) içinde tilkiyi yönet, ormanda anahtarı al ve avludaki kapıyı aç. [Godot 4.4.1](https://github.com/godotengine/godot-builds/releases/tag/4.4.1-stable) standart x86-64 sürümünü kur. Godot komutu PATH dışındaysa `GODOT` değişkenine çalıştırılabilir dosyanın yolunu ver.

```bash
python3 retak game run examples/iki_ufuk
python3 retak game init ilk_oyunum
python3 retak game edit ilk_oyunum
```

`make studio` ilk açılışta `build/studio` altında düzenlenebilir bir proje oluşturur. Retak panelinden hareketli platform ekle, sahneyi kaydet ve oynat. `make play` İki Ufuk’u açar. Kapıyı açınca E ile su değirmenine geç. F5 kaydeder, F9 yükler ve F8 son kontrol noktasına döner.

Hareket için WASD veya ok tuşlarını, zıplamak için boşluk tuşunu, boyut değiştirmek için Q ve yeniden başlamak için R tuşunu kullan. [Oyun kılavuzu](docs/OYUN.md) olayları, tipleri ve testleri açıklar.

## Retak 0.6 ile web

[0.6 kılavuzu](docs/RETAK06.md) · [Tarayıcıda kod yaz](https://retakjunior.github.io/Retak/#editor)

`retak init uygulama` ile proje oluşturun, `retak test uygulama` ile sınayın. HTML içinde if ve for kullanmak için [web.open örneğini](examples/sablon/index.rtk) açın.

[Yörünge](examples/web/index.rtk) örneğinde aynı `.rtk` programından statik bir sayfa veya SQLite kullanan bir sunucu uygulaması üretebilirsiniz. [Stil dosyası](examples/web/index.rtks) CSS’e, [tarayıcı olayları](examples/web/index.rtkjs) JavaScript’e çevrilir.

```bash
retak web dev examples/web/index.rtk --open
retak web build examples/web/index.rtk
retak web pack examples/web/index.rtk
```

İlk komut tarayıcıda localhost önizlemesini açar. Ctrl+C ile durdurabilirsiniz. İkinci komutun ürettiği `build/site/index.html` çift tıklamayla açılır. Üçüncü komutun çıktısını `python3 build/server/app.py` ile deneyebilirsiniz. SQLite’lı programları derlemek ve çalıştırmak için `libsqlite3.so.0` gerekir.

VS Code’da web giriş dosyasını açıp dünya simgesine basabilirsiniz. [Web kılavuzu](docs/WEB.md) kurulum, sunucuya taşıma ve tüm örnekleri içerir.

## Kurulum

Python 3.11 veya üstü, GCC ya da Clang ve C standart kitaplığının geliştirme dosyaları gerekir. Derleyici için ek Python paketi veya yönetici izni gerekmez.

**Hazır paketle** `Retak-0.8.0-linux.zip` arşivini açın. İçindeki klasörde aşağıdaki komutları çalıştırın. Yalnızca terminal kurulumu için `--vscode` seçeneğini çıkarın.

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
python3 -m zipfile -e dist/Retak-0.8.0-linux.zip build/kurulum
python3 build/kurulum/Retak-0.8.0-linux/install.py --vscode
```

Kurucu önce küçük bir programı derleyip çalıştırır. Ardından tek dosyalık derleyiciyi `~/.local/bin/retak` konumuna koyar. Bu dizin `PATH` içinde yoksa kabuk profilinize `export PATH="$HOME/.local/bin:$PATH"` ekleyin ve yeni bir terminal açın. Kurulumdan sonra kaynak klasörünü taşıyabilirsiniz. Kurulumsuz kullanım için depodaki `./retak` veya paketteki `python3 retak.pyz` yeterlidir.

### VS Code

[VSIX indir](https://retakjunior.github.io/Retak/retak.vsix) · [Linux kurulum paketini indir](https://retakjunior.github.io/Retak/Retak-0.8.0-linux.zip)

[İngilizce uzantı rehberi](vscode/README.md) · Dosya simgeleri, komutlar ve üç dosyalı web örneği

1. `--vscode` seçeneği `code` komutuyla yerel uzantıyı kurar. Ayrıca **Extensions → Install from VSIX…** menüsünden `retak.vsix` dosyasını seçebilirsiniz.
2. Güvendiğiniz bir klasörde `merhaba.rtk` açıp `print("Merhaba Retak!")` yazın.
3. Sağ üstteki **▶** çalıştırır, **✓** tipleri ve sözdizimini denetler. Çıktı entegre terminalde görünür. Komut paletinde `Retak` araması da yapabilirsiniz.

`for`, `forin`, `if`, `while`, `def`, `pencere` ve `web` yazıp önerilerden ilgili kod şablonunu seçebilirsiniz. Uzantı etkin dosyayı kaydeder ve o dosyanın klasöründe çalıştırır. Güvenilmeyen çalışma alanlarında program başlatmaz. Argüman vermek için terminali kullanın.

## Komutlar

| Komut | İşlev |
| --- | --- |
| `retak dosya.rtk` | Geçici bir dizinde derler ve çalıştırır. |
| `retak run -O2 dosya.rtk 42` | Programa ilk argüman olarak `42` verir. |
| `retak check dosya.rtk` | Modülleri, sözdizimini ve tipleri çalıştırmadan denetler. |
| `retak build -O3 dosya.rtk -o uygulama` | Çalıştırılabilir bir dosya üretir. Varsayılan yol `build/dosya` olur. |
| `retak emit-c dosya.rtk -o build/dosya.c` | Ara C11 kodunu kaydeder. |

## Retak 0.4 ile masaüstü ve oyun

`retak.desktop` modülü Linux’ta pencere, klavye, fare, 2B çizim, düğme ve metin alanı sağlar. Bu modülü kullanan programlar için GTK 3 ve Cairo gerekir. VS Code’da `pencere` şablonuyla başlayabilirsiniz.

```bash
retak run examples/masaustu/liste.rtk
retak run examples/masaustu/yilan.rtk
```

[Bugün](examples/masaustu/liste.rtk) tek oturumluk görev listesidir. [Filiz](examples/masaustu/yilan.rtk) bir Yılan oyunudur. Boşlukla başlayın, oklar veya WASD ile yön değiştirin. [Masaüstü kılavuzu](docs/MASAUSTU.md) pencere örneğini ve tüm çağrıları içerir.

Kaynak depoda `make desktop` iki programı derleyip `dist/Retak-0.8.0-masaustu-linux-x86_64.tar.gz` arşivine koyar. Arşivi açtıktan sonra `./liste` veya `./yilan` çalıştırın. Bu dosyalar Retak kurulmadan da açılır.

## Bloklar ve döngüler

```retak
for (i = 10, i++, i =< 100) {
    if (i = 10) {
        print(i)
    }
}
```

Başlığa sırasıyla başlangıç, adım ve koşul yazılır. `i = 10` ilk bölümde atama, `if` koşulunda eşitlik kontrolüdür. `=<` küçük veya eşit anlamına gelir. Döngü 91 tur çalışır ve yalnızca ilk turda `10` yazdırır. [Çalışan sayaç örneği](examples/sayac.rtk)

## Diğer özellikler

- **Yerel modüller** için `import hesap` veya `from hesap import kareler` kullanın. [İki dosyalık örnek](examples/moduller/main.rtk)
- **Dinamik listeler** için `list[T]`, `append`, `pop`, `copy`, `clear`, `reserve` ve `len` kullanılabilir. Sabit boyutlu diziler önceki davranışını korur.
- **UTF-8 dosyaları** için `read_text`, `write_text`, `append_text` ve `file_exists` eklendi. [Metin örneği](examples/metin.rtk)
- **Döngüler** için güvenli aralık kanıtı ve toplu bellek ayırma eklendi. [Ölçümler](benchmarks/README.md)

## Derleme ve sınırlar

Retak blokları ve döngü başlıklarını kendi ayrıştırıcısıyla okur. İfadeleri ve tekil komutları çözümlemek için Python’ın `ast` modülünü kullanır. Desteklenen yapıları ve tipleri kendi kurallarına göre denetler. C11 kodunu GCC veya Clang ile derler. Çıktı C standart kitaplığını kullanır ve Python olmadan çalışır. Clang seçmek için komutun başına `CC=clang` ekleyebilirsiniz.

Tam sayı taşmaları, indeksler, sıfıra bölme ve daraltıcı dönüşümler `-O3` ile de denetlenir. Retak ham işaretçi sunmaz. Python paketleri, ikili dosya akışları ve eşzamanlı programlama henüz desteklenmiyor. Derlenen programlar kullanıcı hesabınızın izinleriyle dosyalara erişebilir. Yalnızca güvendiğiniz programları çalıştırın.

[Dil kılavuzu](docs/DIL.md) · [Örnekler](examples) · [Hız ölçümü](benchmarks/README.md)

## Geliştirme

`make test` testleri çalıştırır. `make sanitize` AddressSanitizer ve UndefinedBehaviorSanitizer kullanır. `make examples` örnekleri derler. `make bench` aynı işleri Retak, C ve Python ile çalıştırıp çıktıları doğrular. Sanal ortamda geliştirme için `python3 -m pip install .` da kullanılabilir.

`make test-desktop` uygulamaları arşivden çıkarıp sanal ekranda çalıştırır. Test için Xvfb, xauth, xdotool ve Python Xlib gerekir.
