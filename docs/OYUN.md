# Retak 0.8 ile oyun geliştirme

İlk örnek oyunda tilki iki platforma zıplayarak anahtarı alır. Q ile avluya geç, sağdaki kapıya doğru yürü ve W ile kapıya yaklaş. Anahtar kapıyı açar. Ormana döndüğünde kapı açık kalır ve anahtar tekrar belirmez. R yeni bir oyun başlatır. Esc oyunu kapatır.

## Kurulum ve çalıştırma

Linux x86-64 için Python 3.11 veya üstü, GCC ya da Clang ve [standart Godot 4.4.1](https://github.com/godotengine/godot-builds/releases/tag/4.4.1-stable) gerekir. Retak paketine Godot ve C derleyicisi dahil değildir. Godot komutu `godot4` veya `godot` olarak bulunmuyorsa `GODOT` ortam değişkenine çalıştırılabilir dosyanın tam yolunu yaz. Çift duyarlıklı motor derlemeleri desteklenmez.

Depo kökünde `python3 retak` kullanabilirsin. Aşağıdaki örneklerdeki `retak` kurulumdan sonra her dizinde kullanılabilir.

```bash
retak game init ilk_oyunum
cd ilk_oyunum
retak check main.rtk
retak game run
```

Başlangıç projesinde sağ ve sol ok tuşlarıyla turuncu kareyi hareket ettir. Duvara dokununca duvarın rengi değişir. `main.rtk` içindeki hızı değiştirip yeniden çalıştır. VS Code’da aynı dosyada Retak çalıştırma komutunu da kullanabilirsin.

`retak game build` sahnenin yanında oluşturulan `.retak` dizinine yerel kitaplığı ve Godot bağlantı dosyalarını yazar. `retak run main.rtk` derler ve Godot’u açar. `.retak` içeriği yeniden üretilebilir. Kaynakları `main.rtk`, `world.gd`, `main.tscn` ve `project.godot` içinde tut. Yalnızca güvendiğin projeleri çalıştır. Oyun kodu yerel makine kodu olarak çalışır.

## Retak Studio

`retak game edit ilk_oyunum` Godot 4.4.1 sahne editörünü Retak paneliyle açar. Komut `addons/retak` eklentisini kurar ve `project.godot` içinde etkinleştirir. Aynı ada sahip başka bir eklentinin üzerine yazmaz. VS Code ile düzenlediğin `main.rtk` dosyasını diske kaydet. **Denetle** kaynak hatalarını gösterir. **Oyunu çalıştır** her seferinde Retak kodunu derler. **Durdur** önizlemeyi kapatır.

1. Yeni projede **Hareketli platform** düğmesine bas. Nesneyi sahnede turuncu karenin yanına taşı.
2. Özelliklerden genişliği (Width), yatay mesafeyi (Travel), gidiş dönüş süresini (Period) ve rengi (Tint) ayarla. Kesikli çizgi hareket yolunu gösterir.
3. Ctrl+Z ile eklemeyi geri al, Ctrl+Shift+Z ile yinele. Sahneyi kaydet ve oynat.
4. **Dosya içe aktar** resim, GLB modeli veya ses dosyalarını `assets` dizinine kopyalar. Aynı adlı dosyaları korur. Godot’un sahne ağacından 2D harita, 3D ışık, malzeme, kamera, animasyon ve arayüz nesnelerini düzenleyebilirsin.

İki Ufuk’taki orman ve avlu çalışma anında oluşturulur. Görsel yerleşim denemeleri için `game init` ile oluşturulan örnek sahneyi kullan.

## Su değirmeni

Kapıyı açınca E veya Y ile ikinci bölgeye geç. Bekçiyi atlatarak sağdaki kolu indir. Hareketli salı kullanabilir veya Q ile avluya geçip karşı kıyıda ormana dönebilirsin. Sol çubuk hareket, A zıplama, X boyut değişimi içindir. Sağ ve sol omuz düğmeleri kaydetme ve yükleme yapar.

F5 elle kayıt yapar. F9 bu kaydı, F8 otomatik kontrol noktasını yükler. R yeni bir oyun başlatır ve elle kayıt dosyasını korur. Kapıyı açma, değirmene giriş ve kolu indirme ayrı kontrol noktalarıdır. Havada veya artık geçersiz bir konumda saklanan karakter güvenli başlangıç noktasına döner.

## Olaylar

```retak
import retak.game as game

def physics(dt: float) {
    oyuncu = game.node("Player")
    hız = game.axis("ui_left", "ui_right") * 260.0
    if (game.move2(oyuncu, game.Vec2(hız, 0))) {
        game.trigger("touch")
    }
}
```

- `def start()` sahne hazır olduğunda bir kez çalışır.
- `def physics(dt: float)` her fizik adımında çağrılır ve zorunludur. `dt` saniye cinsindendir. `move2` ve `move3` saniye başına hız alır. Hızı tekrar `dt` ile çarpma.
- `def contact(other: game.Node)` sahnenin `contact` işlevine ilettiği nesneyi alır. Örneğin `Area2D.body_entered` sinyalinde toplanan nesneyi iletebilirsin. Retak içinden senkron gönderilen bir olayda tekrar Retak çağırman gerekirse `contact.call_deferred(nesne)` kullan.

Üç olay da değer döndürmez. `retak.game` içe aktarıldığında giriş noktası Godot’a geçer. Üst düzey komutlar, `main`, dosya işlemleri, masaüstü, web ve SQLite modülleri bu ilk oyun hedefinde kullanılamaz. Diğer Retak programları kendi hedeflerinde çalışmaya devam eder.

## Sahne arayüzü

| İşlev | Kullanım |
| --- | --- |
| `node(yol)`, `valid(nesne)`, `named(nesne, ad)` | Sahne kökünün altından bir nesne al, geçerliliğini veya adını kontrol et. |
| `Vec2(x,y)`, `Vec3(x,y,z)` | Ondalıklı bileşenleri olan değer oluştur. |
| `position2/3`, `place2/3` | Nesnenin üst düğüme göre konumunu oku veya değiştir. |
| `velocity2/3`, `move2/3`, `grounded` | CharacterBody hızını oku, kayarak hareket et ve yerde olup olmadığını öğren. Hareket işlevleri çarpışma durumunu döndürür. |
| `down(ad)`, `pressed(ad)`, `axis(eksi, artı)` | Godot giriş haritasındaki eylemlerin basılı durumunu, ilk basışını veya eksen değerini oku. |
| `time()`, `camera(nesne)` | Geçen fizik süresini oku veya kamerayı etkinleştir. |
| `flag(ad)`, `set_flag(ad, değer)`, `trigger(ad)` | Sahneye ait mantıksal durumu paylaş veya bir olay gönder. |

`2/3` gösterimi iki ayrı işlevi ifade eder. Örneğin `game.move2` bir `game.Vec2`, `game.move3` bir `game.Vec3` bekler. Sahne nesnesi kimlikleri opaktır. Silinmiş nesneye erişim oyun sürecini durdurur ve Retak dosyası ile satırını bildirir.

## Animasyon, ses ve kayıt

`game.animate(oyuncu, "walk")` bir AnimationPlayer veya AnimatedSprite2D/3D üzerindeki klibi başlatır. `game.sound(hoparlör)` bağlı ses akışını çalar. `game.text(etiket, "Hazır")` Label, Label3D veya Button metnini ayarlar.

`game.save_game("journey")` ve `game.load_game("journey")` başarı durumunu mantıksal değerle döndürür. Her kayıt sahne bayraklarını ve `checkpoint()` tarafından üretilen sözlüğü içerir. Sahne `accepts_checkpoint(state, saved)` ile doğrular ve `restore_checkpoint(state)` ile uygular. Örnek için [world.gd](../examples/iki_ufuk/world.gd) dosyasına bak. Yuvaya dosya yolu verilemez. Ad en çok 48 karakterli bir tanımlayıcı olmalıdır.

Kayıtlar Godot’un bu proje için ayırdığı `user://` dizininde, en fazla 1 MiB boyutlu sürümlü JSON dosyalarındadır. Son geçerli kayıt yedeklenir. Bozuk dosyada yedek denenir. İkisi de okunamazsa oyun durumu değişmez. Testler farklı bir dosya öneki kullanır.

## İki Ufuk ve testler

Oyun davranışları, hareket ve görev durumu [main.rtk](../examples/iki_ufuk/main.rtk) içinde. Godot sahnesi, çizimler, giriş eşlemesi ve geçişin güvenliğini sınayan fizik sorguları [world.gd](../examples/iki_ufuk/world.gd) ile yardımcı betiklerde. Düşey eksen 2D’de aşağıya, 3D’de yukarıya bakar. Örnekte bir metre 64 pikseldir. Uygun iniş yoksa geçiş engellenir. Durum, kontrol noktasında veya elle kayıt sırasında diske yazılır.

```bash
retak game run examples/iki_ufuk --headless --test
make test-game
```

İlk komut örnek oyunu oynar ve başarıda `IKI_UFUK_OK` yazar. İkinci komut depoda derleyici, nesne ömrü, hareket ve temas testlerini de çalıştırır.

## Yerel oyun paketi

Godot editöründe 4.4.1 dışa aktarma şablonlarını kur veya `RETAK_TEMPLATES` değişkenini `linux_release.x86_64` ve/veya `windows_release_x86_64.exe` içeren dizine ayarla. Proje kökünde `retak game export` çalıştır. Paket `dist/linux` veya `dist/windows` altında oluşur. Klasörü tüm dosyalarıyla dağıt. Hedef bilgisayarda Retak, Godot editörü veya C derleyicisi gerekmez. Tekrar dışa aktarmadan önce eski klasörü taşı.

## Deneysel Windows hedefi

`retak game build --target windows` x86-64 için `game.dll` üretir. Linux üzerinden derlemede MinGW-w64 veya `RETAK_CC_WINDOWS="zig cc -target x86_64-windows-gnu"` kullanılabilir. Ters yönde `RETAK_CC_LINUX` ve `--target linux` kullan. Bu komutlar Godot’un yüklediği kitaplığı üretir. Her iki sistemin de kendi yerel paketini üretmesi için `retak game export` komutunu kullan.

Bağlantıda kullanılan `gdextension_interface.h`, Godot 4.4.1’in `--dump-gdextension-interface` çıktısıdır. [Godot lisansı](https://godotengine.org/license/) başlıkta korunur.
