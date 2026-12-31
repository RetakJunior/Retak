# Retak 0.6

## Proje ve testler

```bash
retak init "İlk proje"
cd "İlk proje"
retak run src/main.rtk
retak test
retak test src/test_hesap.rtk
```

`init` örnek modül, ana program, iki test ve README oluşturur. Aynı adlı dosya varsa durur. `test` proje kökünde ve doğrudan src ile tests içinde test_*.rtk dosyalarını bulur. Her dosya ayrı bir geçici çalışma klasöründe çalışır. Modülleri giriş dosyasının yanında tut. Bir test başarısız olursa diğerleri devam eder ve komut sıfırdan farklı sonuç döndürür. Test başına çalışma süresi 30 saniyedir. Programlar kullanıcı izinleriyle çalışır. Yalnız güvendiğin projeleri çalıştır.

VS Code komut paletinde **Retak → Proje testlerini çalıştır** komutunu kullan. Bir .rtk dosyasında `webopen` şablonunu seçmeden önce `import retak.web as web` satırını ekle.

## Web şablonu

```retak
import retak.web as web

yas = 20
web.open {
    ?ad = "Ada"
    <h1>Merhaba ?ad</h1>
    if (yas >= 18) {
        <p>Giriş başarılı!</p>
    } else {
        <p>Yaşınız yetersiz.</p>
    }
    <ul>
        for (i = 1, i++, i =< 5) {
            <li>Ürün ?i</li>
        }
    </ul>
}
```

`retak web dev examples/sablon/index.rtk --open` ile dene. Aynı kaynak `web build` ve `web pack` ile de çalışır. Her blok başlığını ve kapanışını ayrı satıra koy. İç içe if, else, while ve for kullanılabilir. Retak kodu statik üretim sırasında veya sunucuda her istekte çalışır.

Tek satırdaki `?ad = ifade` atamadır. HTML metnindeki `?ad` veya `?ürün.fiyat` bir metin, sayı veya bool gösterir. Bir soru işaretini metinde olduğu gibi bırakmak için `??` yaz. Karmaşık hesapları önce değişkene ata. HTML metni için özel karakterler kaçırılır. Dinamik değerleri etiket, bağlantı hedefi, CSS ve betik içine yerleştirme. Bu alanlara yalnız güvendiğin sabit içeriği yaz. Tam HTML doğrulaması yapılmaz. Önceki web.html ve web.text çağrıları da desteklenir.

## Ölçüm

Aynı Linux x86-64 ortamında GCC 15.2 ile -O3 kullanıldı. Her satır beş çalıştırmanın ortancasıdır. Süreye işlem başlatma dahildir. Bellek ayrı çalıştırmada GNU time ile ölçüldü. 0.5 arşivden ve 0.6 kaynak ağacından başlatıldığı için derleme süresi paket açma farkını da içerir. C sürümü aynı sonucu üreten elle yazılmış referanstır. Bu sonuçlar tarayıcı yorumlayıcısını kapsamaz.

| İş | Araç | Derleme (ms) | Çalışma (ms) | En yüksek RSS (KiB) |
|---|---|---:|---:|---:|
| gcd | 0.5 | 307.51 | 117.72 | 1832 |
| gcd | 0.6 | 251.10 | 118.77 | 1832 |
| gcd | C | 65.35 | 117.65 | 1832 |
| squares | 0.5 | 303.89 | 7.47 | 1832 |
| squares | 0.6 | 236.26 | 7.45 | 1832 |
| squares | C | 61.14 | 7.56 | 1832 |
| lists | 0.5 | 373.96 | 11.46 | 17448 |
| lists | 0.6 | 292.22 | 12.05 | 17448 |
| lists | C | 77.79 | 12.59 | 17192 |
| text | 0.5 | 341.58 | 69.65 | 1832 |
| text | 0.6 | 259.60 | 2.31 | 1832 |
| text | C | 85.22 | 23.81 | 1832 |

Sabit metin uzunluğu derleme sırasında hesaplanıyor. Bu özel örnekteki hızlanma değişken metinlere genellenemez. Liste örneğinde 0.6, 0.5’ten yaklaşık %5 daha yavaş ölçüldü. GCD ve kareler birbirine yakın. Ek olarak yönetilen alan içermeyen listelerin copy işlemi dolu alanı tek seferde kopyalar. Bu son değişiklik yukarıdaki liste örneğinde kullanılmıyor.

Kaynak depodan `python3 benchmarks/compare.py /yol/0.5/retak.pyz` ile ölçümleri tekrarlayabilirsin.
