# Retak 0.7 ile oyun geliştirme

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

## İki Ufuk ve testler

Oyun davranışları, hareket ve görev durumu [main.rtk](../examples/iki_ufuk/main.rtk) içinde. Godot sahnesi, çizimler, giriş eşlemesi ve geçişin güvenliğini sınayan fizik sorguları [world.gd](../examples/iki_ufuk/world.gd) ile yardımcı betiklerde. Düşey eksen 2D’de aşağıya, 3D’de yukarıya bakar. Örnekte bir metre 64 pikseldir. Uygun iniş yoksa geçiş engellenir. Anahtar ve kapı durumu yalnızca açık oyun oturumunda saklanır.

```bash
retak game run examples/iki_ufuk --headless --test
make test-game
```

İlk komut örnek oyunu oynar ve başarıda `IKI_UFUK_OK` yazar. İkinci komut depoda derleyici, nesne ömrü, hareket ve temas testlerini de çalıştırır.

## Deneysel Windows hedefi

`retak game build --target windows` x86-64 için `game.dll` üretir. Linux üzerinden derlemede MinGW-w64 veya `RETAK_CC_WINDOWS="zig cc -target x86_64-windows-gnu"` kullanılabilir. Ters yönde `RETAK_CC_LINUX` ve `--target linux` kullan. Bu komutlar Godot’un yüklediği kitaplığı üretir. Tek başına dağıtılabilir oyun paketi ve görsel editör sonraki sürümlerin kapsamındadır.

Bağlantıda kullanılan `gdextension_interface.h`, Godot 4.4.1’in `--dump-gdextension-interface` çıktısıdır. [Godot lisansı](https://godotengine.org/license/) başlıkta korunur.
