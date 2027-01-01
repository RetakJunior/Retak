# Retak 0.6 ile web

[web.open şablonları ve proje araçları](RETAK06.md)
**Yörünge** örneği bir gökyüzü günlüğüdür. Aynı kaynak kodla çevrimdışı bir sayfa, yerel bir geliştirme sitesi ve sunucuda çalışan ortak bir defter oluşturur.

## Hazır web paketini dene

`Retak-0.8.0-web-linux-x86_64.tar.gz` arşivini çıkar. Klasörlerin içinde şunları bulacaksın.

- **site** klasöründeki `index.html` dosyasına çift tıkla. Temayı değiştir, bir not yaz ve **Notu önizle** düğmesine bas. Bu kipte kayıt yapılmaz. HTML, CSS ve JS dosyalarını aynı klasörde tut.
- **server** klasöründe `python3 app.py --port 8000` çalıştır. Tarayıcıda `http://localhost:8000/` adresini aç. **Gözlemi kaydet** ile eklenen notlar SQLite’a yazılır ve sayfa yenilendiğinde görünür. Sunucuyu Ctrl+C ile durdurabilirsin.
- **src** klasörü düzenlenebilir Retak dosyalarını içerir. Retak kuruluysa bu klasörde `retak web dev index.rtk --open` çalıştır.

Hazır sunucu için uyumlu Linux x86-64, Python 3.11+ ve `libsqlite3.so.0` gerekir. Sistem kitaplıkları uyumsuzsa `src` klasöründe `retak web pack index.rtk -o ../server` ile yeniden derle. Örnek bir ortak defterdir. Kimlik doğrulama ve kullanıcı ayrımı içermez.

## Kendi projen

Retak kurulum paketinin veya kaynak deponun kökünde çalıştırabileceğin komutlar aşağıdadır.

| Komut | Sonuç |
| --- | --- |
| `retak web build examples/web/index.rtk` | `build/site/index.html`, `index.css` ve `index.js` üretir. |
| `retak web dev examples/web/index.rtk --open` | Boş bir port seçer, tarayıcıyı açar. Kaynaklar kaydedildiğinde sayfa otomatik yenilenir. |
| `retak web serve examples/web/index.rtk --port 8000` | Kaynağı bir defa derler. Otomatik yenileme olmadan yerelde çalıştırır. |
| `retak web pack examples/web/index.rtk` | `build/server` içine WSGI uygulaması, yerel `handler` programı, CSS ve JS koyar. |
| `retak check examples/web/index.rtks` | Tema yazımını ve değişkenlerini kontrol eder. Tarayıcının tüm CSS kurallarını doğrulamaz. |
| `retak check examples/web/index.rtkjs` | Tarayıcı olaylarını ve komutlarını derlemeden önce denetler. |

`build` ve `pack` ile `-o klasör` seçebilirsin. Oluşturulan dosyalar aynı adlı eski çıktıları değiştirir. Statik site ve sunucu için ayrı çıktı dizinleri kullan. `dev` ve `serve` yalnızca bu bilgisayarda dinler. İkisinde de `--open`, `--port` ve `--db dosya.sqlite3` seçenekleri çalışır. Varsayılan veritabanı giriş dosyasının yanındadır. Sunucu paketinin veritabanı ayrıdır.

**VS Code** içinde güvendiğin projede `index.rtk`, `index.rtks` veya `index.rtkjs` dosyasını aç. Sağ üstteki dünya simgesine veya komut paletinde **Retak → Web önizlemesini aç** seçeneğine bas. Adres terminalde de görünür. Durdurmak için o terminalde Ctrl+C kullan. Boş bir `.rtk` dosyasında `web` şablonuyla başlayabilirsin.

## Üç dosyalık başlangıç

Bu üç dosyayı aynı klasöre yaz. Giriş dosyasının gövde adı farklıysa diğer ikisinin adını da aynı şekilde değiştir. Üretilen CSS ve JS dosya adları her zaman `index.css` ve `index.js` olur.

**index.rtk**

```retak
import retak.web as web

web.html("""<!doctype html>
<html lang="tr"><head>
<meta charset="utf-8"><title>Merhaba</title>
<link rel="stylesheet" href="index.css">
<script defer src="index.js"></script>
</head><body>
<h1>Merhaba """)
web.text(web.query("ad"))
web.html("""</h1><button id="tema">Temayı değiştir</button>
</body></html>""")
```

**index.rtks**

```css
@theme default { $zemin: #10131f; $yazı: #ffda97; }
@theme light { $zemin: #ffffff; $yazı: #21243c; }
body { background: $zemin; color: $yazı; }
```

**index.rtkjs**

```retak
on("tema", "click") {
    if (theme() = "default") {
        set_theme("light")
    } else {
        set_theme("default")
    }
}
```

`retak web dev index.rtk --port 8000` çalıştırıp `http://localhost:8000/?ad=Retak` aç. Statik sayfada sunucu isteği bulunmadığı için `query` ve `form` boş metin döndürür.

## Stil ve tarayıcı kodu

`.rtks` normal CSS kurallarını korur. `@theme default` kök CSS değişkenlerini, diğer temalar `data-theme` seçicilerini oluşturur. `$zemin` kullanımı `var(--zemin)` olur. Her kullanılan değişkenin varsayılan temada bir değeri olmalıdır. Stil hesaplamasını tarayıcı yapar.

`.rtkjs` olayları JavaScript’e çevirir. `on("kimlik", "olay")` bir HTML öğesini kimliğiyle bulur. Öğe o sayfada yoksa bağlama atlanır. Desteklenen olaylar `click`, `input`, `change`, `submit` ve `keydown` olur. Koşullarda `if`, `else if`, `else`, `=`, `!=` ve `not` kullanılabilir.

| İfade ya da komut | İşlev |
| --- | --- |
| `theme()`, `set_theme("light")` | Etkin temayı okur veya değiştirir. |
| `value("alan")`, `text("çıktı", value("alan"))` | Girdiyi alır ve düz metin olarak gösterir. |
| `add("id", "aktif")`, `remove`, `toggle`, `has` | CSS sınıfını ekler, kaldırır, değiştirir veya denetler. |
| `focus("alan")`, `prevent()` | Odağı taşır veya olayın varsayılan davranışını iptal eder. |

Bu sürüm tarayıcıda tanımlı komut kümesini destekler. Genel JavaScript, npm ve WebAssembly çalıştırma desteği henüz yoktur.

## HTTP ve SQLite

`retak.web` ile yanıt üretilen programlarda `print` kullanılamaz. İstekler için `web.method()`, `web.path()`, `web.query("ad")` ve `web.form("note")` kullanılır. HEAD isteği GET gibi işlenir ve gövdesi gönderilmez. `web.is_static()` ile çevrimdışı çıktıyı seçebilirsin.

- `web.html` yalnızca kaynakta yazılmış sabit HTML kabul eder. Kullanıcı metnini HTML etiketleri arasında `web.text(değer)` ile yaz. Özel karakterler kaçış dizilerine dönüştürülür. Bu işlevi URL, CSS veya JavaScript üretmek için kullanma.
- `web.status(kod)` ilk çıktıdan önce bir kez çağrılır. Varsayılan 200’dür. Diğer kodlar 201, 303, 400, 403, 404, 405 ve 422’dir. 303, kayıt sonrasında tarayıcıyı `/` adresine yönlendirir.
- POST istekleri aynı kökenden gelmeli, `Origin` ve `Content-Length` içermeli, `application/x-www-form-urlencoded` kullanmalıdır. Sınırlar sorgu için 8 KiB, form için 32 KiB ve her biri için 64 farklı alandır. Dosya yükleme yoktur.
- `web build` statik sayfayı üretirken güvenilen programı çalıştırır. SQLite çağrılarını `if (not web.is_static()) { ... }` içinde tut. Her HTTP isteği ayrı bir yerel işlem çalıştırır. Zaman sınırı 5 saniye, yanıt sınırı 8 MiB’dir. Bu modelin istek başına işlem başlatma maliyeti vardır.

```retak
import retak.sqlite as db

db.execute("CREATE TABLE IF NOT EXISTS notes (body TEXT NOT NULL)", [])
db.execute("INSERT INTO notes VALUES (?)", ["Ay ve Venüs"])
for (satır in db.query("SELECT body FROM notes WHERE body = ?", ["Ay ve Venüs"])) {
    print(satır)
}
```

SQL ilk argümanda tek bir metin sabiti olmalıdır. Değerler ayrı bir `list[str]` ile bağlanır. `execute` sonuç satırı üretmeyen komutlar içindir. `query` tek sütun döndürür ve sonucu `list[str]` olarak verir. NULL için SQL’de `COALESCE` kullan. Sorgu başına 10.000 satır ve toplam 4 MiB sınırı vardır. Bağımsız programlarda varsayılan dosya `retak.sqlite3` olur. `RETAK_DATABASE` ile başka bir yol seçebilirsin.

## Sunucuya taşıma

`pack` çıktısında `app.py` WSGI giriş noktasıdır. `handler` derlenmiş Retak programıdır. Sunucuda Retak derleyicisi gerekmez. Paketin yerel denemesi için sunucu klasöründe `python3 app.py --port 8000` kullan. Gunicorn yüklü bir Python ortamında aynı klasörden şu komutla çalıştırabilirsin.

```bash
RETAK_DATABASE="$PWD/data.sqlite3" gunicorn --bind 127.0.0.1:8000 app:application
```

Genel erişime açarken yalnızca uygulamanın HTTP yanıtlarını yönlendir. Sunucu klasörünü statik dosya dizini olarak yayımlama. Ters vekil kullanıyorsan dışarıdan görünen alan adı ve bağlantı şeması WSGI ortamında doğru olmalı. Veritabanını güncellemelerde korunacak yazılabilir bir konumda tut. Örnek site kullanıcı hesabı, spam denetimi veya erişim politikası sağlamaz.

## Yeni kitaplık ekleme ve test

Geliştiriciler için `retaklang/stdlib.py` modül adlarını, argümanları ve dönüş tiplerini tanımlar. `expressions.py` çağrı kurallarını uygular. `compiler.py` gereken C yardımcılarını ekler ve `cli.py` bağlantı seçeneklerini belirler. SQLite örneğinde C tarafındaki kaynak ömrü, değer bağlama ve listeye kopyalama `sqlite.h` içindedir. Yeni bir kitaplık eklerken hatalı tipler, sınır değerleri ve kaynak temizliği için test ekle. PHP veya JavaScript kitaplıkları doğrudan içe aktarılamaz.

`make test` derleyici, istekler ve kalıcı kayıtları sınar. `make test-web` Chromium, Playwright ve Gunicorn ile üç kipi kontrol eder. Tarayıcı testleri tema değişiminden hesaplanan stile ve sonraki kareye kadar geçen süreleri ayrı ayrı yazdırır. Bunlar tek koşunun gözlemleridir. `make web` örnek arşivi veritabanı içermeden üretir.
