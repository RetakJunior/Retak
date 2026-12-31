# [Retak öğren](https://retakjunior.github.io/Retak/)

12 Türkçe ders, çalıştırılabilir örnekler ve mini sınavlar. Bir soruyu doğru yanıtlayınca o ders tamamlanır. İlerleme ve tema aynı tarayıcıda saklanır. Depolama kapalıyken ilerleme sekme açık kaldığı sürece korunur. GitHub Pages üzerinde ziyaretçi kodu çalıştırılmaz.

## Yerelde dene

Depo kökünde `make learn` çalıştır. `build/learn/index.html` dosyasını tarayıcıda aç. HTTP üzerinden denemek için `python3 -m http.server 8000 --bind 127.0.0.1 --directory build/learn` çalıştır ve [yerel siteyi](http://127.0.0.1:8000/) aç.

- `index.rtk`, Retak kayıtlarından ders listesini, ders sayfalarını ve kurulum rehberini üretir.
- `dersler.rtk` dersleri, kod örneklerini, beklenen çıktıları ve sınavları tanımlar.
- `cizim.rtk` SVG çizimlerini içerir.
- `index.rtks` görünümü, `index.rtkjs` tema ve menü olaylarını tanımlar.
- `make learn` derlemeden sonra `browser.js` yardımcı kodunu ekler. Adres değişimi, yerel kayıt, soru geri bildirimi ve panoya kopyalama bu adımı gerektirir.

## Doğrula ve yayımla

Playwright ve Chromium kurulu bir Python ortamında `make learn` ardından `python3 tests/learn_smoke.py` çalıştır. Test, sayfadan aldığı örnekleri geçici klasörlerde derler ve sonuçları gösterilen çıktılarla karşılaştırır. Mobil görünümü, soruları, tema değişimini ve kayıtlı ilerlemeyi denetler.

`main` dalında siteyi veya derleyiciyi etkileyen değişikliklerde Retak Learn iş akışı bu kontrolleri yapar. Testler geçince yalnızca `build/learn` klasörünü GitHub Pages üzerinde yayımlar.
