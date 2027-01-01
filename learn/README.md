# [Retak Öğren](https://retakjunior.github.io/Retak/)

90 Türkçe ders ve 7 bölüm. Her sınavda konu sorusu, çıktı tahmini, uygulama sorusu ve iki tekrar sorusu var. En az dört doğruyla yeni ders açılır. Deneme sayısı sınırsızdır. Eski 12 dersin kayıtları yeni konulara taşınır. Tamamlanan dersler ve taslaklar aynı tarayıcı profiline aittir. Tarayıcı verilerini temizlemek kayıtları siler. Kilitler öğrencinin takibi içindir, resmî bir sınav sistemi sağlamaz.

## Çalıştırma

Depo kökünde `make learn` çalıştır. İlk derleme Pyodide ve SQLite paketlerini indirir, SHA-256 özetlerini denetler ve sonraki derlemeler için saklar. Tüm çalışma dosyaları `build/learn` içine çıkar. Klasörü kopyalayıp bağlantısız bir bilgisayarda da kullanabilirsin.

```bash
python3 -m http.server 8000 --bind 127.0.0.1 --directory build/learn
```

[Playground](http://127.0.0.1:8000/#editor) için HTTP gerekir. Dersler arşivi çıkardıktan sonra index.html dosyasına çift tıklayarak da okunabilir. Editörde yazarken çıkan önerilerden birini seçmek için Tab, çalıştırmak için Ctrl+Enter kullan. İndir düğmesi seçili dosyayı kaydeder. Çok dosyalı projelerde giriş dosyasını alt menüden seç.

## Tarayıcı ve yerel Retak

Siteyi Retak üretir. `index.rtk` ve `dersler.rtk` sayfaları, `cizim.rtk` çizimleri, `index.rtks` temaları ve `index.rtkjs` menü ile tema olaylarını tanımlar. Tarayıcı depolaması, sınavlar ve editör için yardımcı JavaScript kullanılır.

`worker.js` her çalıştırmada ayrı bir WebAssembly ortamı açar. [Pyodide](https://github.com/pyodide/pyodide/tree/0.27.7) içinde Retak’ın kendi ayrıştırıcısı ve tip denetimi çalışır. `interpreter.py` denetlenmiş komut ağacını yürütür. Kullanıcı kodu sunucuya gönderilmez. Yerel sürüm C11 ve sistem derleyicisi kullandığından iki ortamın hızı ve kaynak sınırları farklıdır.

- Her denemede sanal metin dosyaları ve SQLite belleği sıfırdan açılır. Dosya yolları sanal isimlerdir. Kalıcı veri, GTK pencereleri, HTTP istekleri ve sunucu uygulamaları için yerel Retak kullan.
- Statik HTML ayrı bir önizleme çerçevesinde gösterilir. Harici dosyalar ve betikler çalışmaz. Stil ve olay derslerini yerelde `retak web dev dene.rtk --open` ile tamamla.
- En çok 20 .rtk dosyası, 100.000 karakterlik seri hâle getirilmiş proje, 65.536 karakterlik çıktı bütçesi ve yüklemeden sonra 5 saniye çalışma süresi vardır. Büyük liste, dosya ve sorgular ek sınırlara tabidir. Alt klasörlerde modüller desteklenmez.
- Çalışma alanına kişisel bilgi veya erişim anahtarı yazma. İndirilen kodu yerelde çalıştırmadan önce incele.

## Testler

Playwright ile Chromium kurulu ortamda `python3 tests/learn_smoke.py` tüm konu örneklerini ve çözümlerini derler. Masaüstü örneklerinin pencerelerini de açmak için GTK 3 ve Xvfb bulunan Linux ortamında `RETAK_TEST_XVFB=1 xvfb-run -a python3 tests/learn_smoke.py` kullan. Siteye ait iş akışı testler geçince GitHub Pages’e yükler.

## forAI

[İngilizce başvuru kaynağı](forAI/README.md) hem insanlar hem kod üreten araçlar için tek kaynaktır. Yeni örnekler eklerken her programı ayrı bir `retak`, `rtks` veya `rtkjs` kod bloğunda yaz. `python3 -m unittest discover -s tests -p test_for_ai.py` bu blokları sınar.

`make learn` aynı belgeden `forAI/index.html`, `forAI/README.md` ve `llms-full.txt` üretir. `llms.txt` doğrudan bağlantıları içerir. Kurulum sayfasındaki VSIX ile Linux arşivi de aynı derlemede hazırlanır.
