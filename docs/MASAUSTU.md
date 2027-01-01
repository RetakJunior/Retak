# Retak 0.4 ile Linux masaüstü

## Hazır uygulamaları açma

`Retak-0.8.0-masaustu-linux-x86_64.tar.gz` arşivini çıkarın. Açılan klasördeki `liste` veya `yilan` dosyasını çalıştırın. Terminalde aynı klasörden `./liste` ve `./yilan` komutlarını kullanabilirsiniz. Çalıştırılabilir dosyalar Python veya Retak kurulumuna ihtiyaç duymaz. Kaynaklar da arşivde yer alır.

- **Bugün** uygulamasında bir görev yazıp **Ekle** düğmesine veya Enter tuşuna basın. Tamamladığınız satıra tıklayın. Durumu geri almak için tekrar tıklayın. **Bitenleri temizle** tamamlananları kaldırır. En fazla beş görev ve görev başına 27 karakter desteklenir. Liste pencere kapanınca silinir.
- **Filiz** oyununda boşluk tuşuyla başlayın. Ok tuşları veya WASD ile yön değiştirin. Kırmızı meyveleri topladıkça yılan büyür ve hızlanır. Duvara veya gövdeye çarpmadan alanı doldurun. Boşluk tuşu oyunu duraklatır ve sürdürür. R yeni tur başlatır. En yüksek puan aynı oturumda korunur.
- İki pencereden de Escape veya pencerenin kapatma düğmesiyle çıkabilirsiniz.

Hedef Linux x86-64 ve GTK 3 ile Cairo kurulu bir grafik oturumudur. Pencereler X11 altında Xvfb ile sınanır. Farklı bir Linux dağıtımında hazır dosyalar sistem kitaplıklarınızla uyumsuzsa arşivdeki `.rtk` dosyalarını kendi sisteminizde `retak run liste.rtk` veya `retak run yilan.rtk` ile çalıştırabilirsiniz.

## İlk pencere

Aşağıdaki kodu `merhaba.rtk` olarak kaydedip `retak run merhaba.rtk` komutunu verin. VS Code’da boş bir Retak dosyasında `pencere` şablonunu da kullanabilirsiniz.

```retak
import retak.desktop as ui

ui.window("Selam", 480, 240)
alan = ui.input(24, 80, 300, 44, "Adın")
düğme = ui.button(336, 80, 120, 44, "Göster")
ui.primary(düğme)
ui.focus(alan)
ad = ""
while (ui.frame(30)) {
    if (ui.pressed("Escape")) { break }
    if (ui.activated(düğme) or ui.activated(alan)) {
        ad = ui.value(alan)
        ui.set_value(alan, "")
        ui.focus(alan)
    }
    ui.clear(0xF3F6FC)
    ui.text(24, 50, "Merhaba!", 26, 0x17284A)
    ui.text(24, 178, ad, 24, 0x2059D2)
}
ui.close()
```

Bileşenleri döngüden önce bir kez oluşturun. Her `frame` çağrısı çizimi ekrana iletir ve bekleyen olayları işler. Sonraki çizimi döngünün gövdesinde hazırlayın. Uzun süren bir işlem sırasında `frame` çağrılmazsa pencere yanıt veremez.

## Pencere ve girdi

`retak.desktop` yerleşik bir modüldür. Sayısal parametreler ve sonuçlar `int` tipindedir. Diğer tam sayı tiplerini gerekirse `int(değer)` ile dönüştürün. Bileşen numaraları yalnızca onları oluşturan programda geçerlidir.

| Çağrı | Davranış |
| --- | --- |
| `window(başlık, en, boy)` | Başlık metindir. Boyutlar 1–4096 piksel arasındadır. Program başına tek sabit boyutlu pencere açılır. |
| `frame(fps)` | Hedef hız 1–240 kare/sn. Pencere kapandığında `False` döner. İlk çağrı pencereyi gösterir. |
| `time_ms()` | Sistem saatindeki değişimlerden etkilenmeyen milisaniye sayacı. İki okumanın farkını kullanın. |
| `pressed(tuş)`, `down(tuş)` | İlki basıldığı karede, ikincisi basılı kaldığı sürece `True` verir. Örnek GDK adları `"Left"`, `"Up"`, `"space"`, `"Escape"`, `"a"`. |
| `mouse_x()`, `mouse_y()` | Çizim alanındaki son fare konumu. Başlangıç sol üst köşedir. |
| `clicked()`, `mouse_down()` | Sol düğmeye basıldığı kareyi ve basılı olma durumunu bildirir. GTK bileşenleri için `activated` kullanın. |
| `close()` | Pencereyi ve çizim kaynaklarını bırakır. Tekrar çağrılabilir. |

## Çizim

Renkleri `0xRRGGBB` olarak yazın. Örneğin `0xFF0000` kırmızıdır. X sağa, Y aşağıya doğru artar. Koordinatlar −1.000.000 ile 1.000.000 arasındadır. Pencere dışındaki çizimler kırpılır. Bileşenler çizimin üzerinde görünür.

| Çağrı | Davranış |
| --- | --- |
| `clear(renk)` | Çizim alanını doldurur. |
| `rect(x, y, en, boy, köşe, renk)` | Sol üst köşeden dolu dikdörtgen çizer. Köşe yarıçapı sıfır ile kısa kenarın yarısı arasında olmalıdır. |
| `circle(x, y, yarıçap, renk)` | Merkez ve pozitif yarıçap ile dolu daire çizer. |
| `line(x1, y1, x2, y2, kalınlık, renk)` | İki nokta arasına çizgi çizer. |
| `text(x, y, metin, boyut, renk)` | Y yazının taban çizgisidir. Tek satır UTF-8 metin en fazla 16 KiB, boyut 1–512 pikseldir. 20 pikselden itibaren kalın yazılır. |
| `number(x, y, sayı, boyut, renk)` | Tam sayıyı ondalık olarak çizer. |

## Bileşenler

Bir pencerede en fazla 128 bileşen oluşturabilirsiniz. Boyutları ve konumları pencereye sığmalıdır. GTK teması ve yazı boyutu bileşenlerin en küçük boyutunu etkileyebilir.

| Çağrı | Davranış |
| --- | --- |
| `input(x, y, en, boy, ipucu)` | Tek satırlık metin alanı oluşturur ve numarasını döndürür. |
| `button(x, y, en, boy, başlık)` | Düğme oluşturur ve numarasını döndürür. |
| `primary(düğme)` | Düğmeyi temanın ana eylem rengiyle vurgular. |
| `focus(numara)` | Klavye odağını bileşene taşır. |
| `activated(numara)` | Düğme etkinleştirildiğinde veya alanda Enter basıldığında o karede `True` döner. |
| `value(alan)` | Alanın o andaki metnini bağımsız bir `str` olarak döndürür. |
| `set_value(alan, metin)` | Metni günceller. İçerik, ipucu ve düğme başlığı en çok 256 Unicode kod noktası alır. |

Geçersiz kimlikler, renkler ve boyutlar dosya ve satır bilgisiyle hata verir. `retak check` için grafik oturumu gerekmez. Derleme sırasında yalnızca masaüstü çağrısı bulunan programlara GTK 3, GDK 3, GObject ve Cairo bağlanır.
