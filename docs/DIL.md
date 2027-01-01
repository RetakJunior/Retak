# Retak 0.6 dil kılavuzu

Kaynak dosyası UTF-8 biçimindedir. Bloklar `{` ile açılır ve `}` ile kapanır. Yorumlar `#` ile başlar. İsimlerde Türkçe karakterler kullanılabilir.

## Bloklar ve koşullar

0.3’ten itibaren girintili 0.2 blokları derlenmez. Başlığın sonundaki `:` yerine `{` yazın ve bloğun sonuna `}` koyun. `if`, `while` ve `for` başlıklarını parantez içine alın. Tip bildirimlerindeki `:` korunur. Komutları ayrı satırlara yazın veya aynı satırda noktalı virgülle ayırın.

| 0.2 başlığı | 0.3 örneği |
| --- | --- |
| `if n == 1:` | `if (n = 1) { print(n) }` |
| `elif n <= 3:` | `else if (n =< 3) { print(n) }` |
| `else:` | `else { print(0) }` |
| `while n > 0:` | `while (n > 0) { n-- }` |
| `for i in range(3):` | `for (i in range(3)) { print(i) }` |
| `def kare(n: int) -> int:` | `def kare(n: int) -> int { return n * n }` |

`if`, `else if`, `while` ve sayaçlı `for` koşullarında `=` eşitliği, `=<` küçük veya eşit olmayı sınar. Bu koşullarda `==` ve `<=` de çalışır. Diğer ifadelerde, örneğin `assert n == 2` veya `print(n <= 3)` içinde, karşılaştırma için `==` ve `<=` kullanın.

## Sayaçlı döngüler

```retak
adet = 0
for (i = 10, i++, i =< 100) {
    if (i = 10) { print(i) }
    adet++
}
print(adet)  # 91
```

Başlığın yazımı `for (başlangıç, adım, koşul)` şeklindedir.

1. Başlangıçtaki `i = 10` ataması bir kez çalışır.
2. Her turdan önce koşul sınanır. Yanlışsa döngü sona erer.
3. Gövde çalışır. `continue` doğrudan adıma gider. `break` adımı atlayarak döngüden çıkar.
4. Adım çalışır ve koşula geri dönülür. `i++`, `i--`, `i += 2` ve `i -= 2` aynı sayaç üzerinde kullanılabilir.

Yeni sayaç yalnızca döngü içinde geçerlidir. Dışarıda zaten tanımlı bir sayaca atama yaparsanız son değeri döngüden sonra da görülebilir. Sayaç tam sayı olmalıdır. Örneğin `for (i: u8 = 254, i++, i =< 255) {}` son turdan sonra 256 değerine geçmeye çalıştığı için taşma hatası verir.

## Değerler ve tipler

```retak
adet = 3                  # i64
port: u16 = 8080
açık = True               # bool
etiket = "Retak"          # str
sıcaklık: f64 = 23.5
print(etiket, port, açık, sıcaklık)
```

| Tip | Anlamı |
| --- | --- |
| `i8`, `i16`, `i32`, `i64` | İşaretli 8, 16, 32 veya 64 bit tam sayı |
| `u8`, `u16`, `u32`, `u64` | İşaretsiz 8, 16, 32 veya 64 bit tam sayı |
| `int` | `i64` ile aynı |
| `f64`, `float` | Çift duyarlıklı, sonlu kayan noktalı sayı |
| `bool` | `True` veya `False` |
| `str` | Değişmez UTF-8 metin |
| `list[T]` | Uzunluğu çalışma anında değişebilen tipli liste |
| `T[N]` | Aynı tipte, sabit sayıda elemandan oluşan dizi |
| `None` | Değer döndürmeyen fonksiyonun dönüş bildirimi |

İlk atama değişkenin tipini belirler. Daha sonraki atamalarda aynı tip gerekir. Sayı sabitleri beklenen tipe sığmalıdır. İki farklı tipteki değişkeni aynı işlemde kullanmak için dönüşümü açıkça yazın.

```retak
x: u8 = 200
y: u8 = 100
print(u16(x) + u16(y))   # 300
# print(x + y)           # u8 taşması
```

`int("42")` ve `u32("123")` gibi dönüşümler ondalık rakamları ve isteğe bağlı işareti kabul eder. İşaretsiz dönüşümde eksi işaretine izin verilmez. Sayıdan sonra karakter kalması, boş girdi veya sınır aşımı hatadır. Tam sayıdan `f64` dönüşümü −2⁵³ ile 2⁵³ arasındaki değerlerle sınırlıdır. `f64` değerinden tam sayıya dönüşüm desteklenmez.

## Metin oluşturma

0.6.2 ile iki metni `+` ile birleştirebilir, `+=` ile sonucu aynı değişkene atayabilirsin. `str(değer)` sayıları ve doğruluk değerlerini `print` ile aynı biçimde metne çevirir. Metin verirsen içeriği korunur. Dizi, liste ve kayıt için göstermek istediğin alanı seç.

```retak
puan = 42
etiket = "Puan " + str(puan)
eski = etiket
etiket += " 🦊"
assert eski == "Puan 42"
print(etiket)
```

Her birleştirme yeni bir metin üretebilir. Uzun çıktılar için döngü içinde parçaları doğrudan yazdırmak daha az kopyalama gerektirir.

## İşlemler

- `+`, `-`, `*` hem tam sayılarda hem de `f64` üzerinde kullanılabilir. `/` işlemi `f64` içindir. Tam sayılarla kesirli sonuç almak için örneğin `f64(x) / f64(y)` yazın.
- Tam sayı bölmesi `//` aşağıya yuvarlar. `-7 // 3` sonucu `-3`, `-7 % 3` sonucu `2` olur.
- `&`, `|`, `^`, `~`, `<<` ve `>>` tam sayılar üzerinde çalışır. Kaydırma miktarı 0 ile bit genişliğinin bir eksiği arasında olmalıdır. Sola kaydırma negatif girdiyi ve taşmayı reddeder.
- Sayılarda `== != < <= > >=`, metin ve doğruluk değerlerinde `== !=` kullanılabilir. Koşullar `bool` olmalıdır. `and` ve `or` yalnızca gerekirse sağ tarafı çalıştırır. `not` sonucu tersine çevirir.
- `assert koşul, "mesaj"` başarısız olursa program durur. Mesaj isteğe bağlıdır.

## Fonksiyonlar ve kapsam

```retak
def mutlak(x: int) -> int {
    if (x < 0) {
        return -x
    }
    return x
}

def main() -> int {
    sayı = int(arg(0)) if argc() > 0 else -10
    print(mutlak(sayı))
    return 0
}
```

Programı üst düzey komutlarla ya da parametresiz `main` ile başlatın. Aynı dosyada bu iki biçim bir arada kullanılamaz. `main` değer döndürmeyebilir veya `int` ya da `i32` tipinde 0–255 arasında bir çıkış kodu verebilir.

Parametre tipleri zorunludur. Değer döndüren fonksiyonun dönüş tipi belirtilmeli ve denetim akışının tüm yolları bir değer döndürmelidir. Fonksiyonlar dosyada daha sonra bildirilen fonksiyonları çağırabilir. Argümanlar soldan sağa değerlendirilir.

Her blok kendi değişkenlerini tanımlar. İç blok dışarıda tanımlı bir değişkeni güncelleyebilir. Fonksiyonlar üst düzey komutların yerel değişkenlerine erişemez. `argc()` program adını saymaz, `arg(0)` ilk kullanıcı argümanını verir. Geçersiz argüman indeksi çalışma zamanı hatasıdır.

## Döngüler, diziler ve kayıtlar

```retak
class Nokta {
    x: i32
    y: i32
}

noktalar: Nokta[3] = [Nokta(0, 0)] * 3
for (i in range(len(noktalar))) {
    noktalar[i].x = i32(i)
}
for (nokta in noktalar) {
    print(nokta.x, nokta.y)
}
```

`class` burada yalnızca alanları olan bir kayıt tanımlar. Kurucu, alanların bildirim sırasına göre değer alır. Alanlarda kullanılan diğer kayıtlar daha önce tanımlanmalıdır. Diziler ve kayıtlar atamada, işlev çağrısında ve dönüşte kopyalanır.

Dizi indisleri sıfırdan başlar. Negatif indisler geçersizdir. Uzunluk pozitif bir tam sayı sabiti olmalıdır. `[değer] * N` ifadeyi bir kez hesaplar. `i32[3][2]` iki satır ve her satırda üç sayı tutar. `len` dizinin eleman sayısını veya geçerli UTF-8 metnin Unicode kod noktası sayısını verir. Metin sabitlerinde NUL karakteri kullanılamaz.

- `range(son)`, `range(ilk, son)` ve `range(ilk, son, adım)` üst sınırı hariç tutar. Adım sıfır olamaz. Negatif adım için işaretli tam sayı gerekir.
- `for (öğe in kaynak)` döngüsü aralık sınırlarını veya dizinin kopyasını girişte bir kez alır. Döngü değişkeni bloğa özeldir.
- `while`, `break`, `continue`, `if`, `else if`, `else`, `pass` ve `a if koşul else b` desteklenir.

## Hatalar ve kaynak sınırları

`retak check` sözdizimi ve tip hatalarını dosya, satır ve sütunla bildirir. Çalışma anında tespit edilen taşma, sıfıra bölme, sonlu olmayan kayan noktalı sonuç, geçersiz indeks ve başarısız doğrulama hataları dosya ve satırla bildirilir. Program 1 koduyla durur.

Derleyici tek bir değerin tahmini boyutunu 64 KiB ile sınırlar. Etkin çağrılar toplam 1 MiB hesaplama bütçesi paylaşır. Bütçeye parametreler, yerel ve geçici değerler ile çağrı başına 1 KiB dâhildir. Bu sınır özyinelemeyi kısıtlar. Gerçek yığın kullanımı C derleyicisine ve platforma bağlıdır. Döngülere süre sınırı uygulanmaz.

## Web ve veritabanı

`retak.web` HTTP isteklerini okur ve HTML yanıtı üretir. `retak.sqlite` hem terminal hem web programlarında parametreli SQL komutları çalıştırır. [Web kılavuzu](WEB.md) ayrıca `.rtks` temalarını, `.rtkjs` olaylarını ve VS Code önizlemesini açıklar.

## Masaüstü ve oyun

Linux üzerinde `import retak.desktop as ui` ile yerleşik masaüstü modülünü kullanın. [Masaüstü kılavuzu](MASAUSTU.md) ilk pencereyi, klavye ve fare olaylarını, 2B çizimleri ve bileşenleri gösterir.

## Modüller

Programla aynı klasördeki `hesap.rtk` dosyasında bir fonksiyon tanımlayın.

```retak
def iki_katı(n: int) -> int {
    return n * 2
}
```

`main.rtk` içinde modülün tümüne veya belirli bir tanıma ad verebilirsiniz.

```retak
import hesap as h
from hesap import iki_katı as kat
print(h.iki_katı(4), kat(5))
```

`import geometri.alan` ana dosyaya göre `geometri/alan.rtk` yoluna bakar. Her modülde aynı kök kullanılır. Örneğin `retak run /tmp/proje/main.rtk` komutu başka bir dizinde de aynı modülleri bulur. Alt modüller için `import geometri.alan as alan` yazabilirsiniz.

- Modülün üst düzeyinde yalnızca içe aktarmalar, fonksiyonlar ve kayıt tipleri yer alabilir. Başlatma kodu ana dosyada çalışır.
- Aynı dosya yalnızca bir kez çözümlenir. Başka bir modülden alınan isimler yeniden dışarı açılmaz.
- Döngüsel bağımlılıklar, kök dizin dışına çıkan modül yolları ve çakışan isimler reddedilir. Python modülleri yüklenmez.

## Dinamik listeler

```retak
notlar: list[u8] = [80, 95]
notlar.reserve(100)
notlar.append(90)
kopya = notlar.copy()
ortak = notlar
ortak[0] = 85
print(notlar[0], kopya[0])   # 85 80
print(notlar.pop())           # 90
for (puan in notlar) {
    print(puan)
}
notlar.clear()
print(len(ortak))             # 0
```

`a: list[int] = []` ve `a = list[int]()` boş liste oluşturur. `a: list[int] = [0] * n` çalışma anında belirlenen sayıda eleman oluşturur. `a = [1, 2]` tip açıklaması olmadığında sabit dizidir.

Bir liste başka bir değişkene atanınca veya bir fonksiyona verilince aynı liste paylaşılır. `copy()` ayrı bir dış liste oluşturur. İç içe listeler ve kayıtların liste alanları paylaşılmaya devam eder. Metinler değişmezdir. Derleyici yönetilen değerlerin başvurularını izler ve son başvuru kalktığında belleği serbest bırakır.

`reserve(n)` uzunluğu değiştirmeden en az n elemanlık kapasite hazırlar. `clear()` elemanları bırakır ve kapasiteyi korur. `pop()` son elemanı çıkarıp verir. Geçersiz indeks, boş listeden çıkarma, negatif kapasite ve sığmayan boyutlar hatadır. `for` yeni elemanı okumadan önce uzunluğun başlangıçtaki değerini koruduğunu denetler. Gezerken listeye ekleme veya çıkarma yapmak için bir kopya üzerinde dolaşın.

## Metin dosyaları

```retak
yol = arg(0)
if (not file_exists(yol)) {
    write_text(yol, "İlk satır\n")
    append_text(yol, "İkinci satır\n")
}
print(read_text(yol))
```

| İşlem | Davranış |
| --- | --- |
| `file_exists(yol)` | Normal dosya için `True`, yol bulunamazsa `False` verir. |
| `read_text(yol)` | Dosyanın tamamını belleğe okur ve `str` döndürür. Bozuk UTF-8 ve NUL karakterleri hata verir. |
| `write_text(yol, metin)` | Yeni dosya oluşturur veya mevcut içeriği değiştirir. Aynı klasördeki geçici dosya sorunsuz yazılıp kapandıktan sonra hedefin yerine taşınır. Yeni dosyanın izinleri en çok `0600` olur. |
| `append_text(yol, metin)` | Dosya yoksa oluşturur, metni sonuna ekler. Kendiliğinden satır sonu koymaz. Yazma hatasında kısmi ekleme kalabilir. |

Yollar programın çalışma dizinine göredir. Terminalde bu, komutu verdiğiniz dizindir. VS Code uzantısında etkin dosyanın klasörüdür. Son yol bileşeni sembolik bağ olan dosyalar, dizinler ve özel dosyalar reddedilir. Üst dizinler ve mutlak yollar kullanılabilir. Dosya erişimi bir proje diziniyle sınırlandırılmaz. Erişim hataları programı 1 koduyla durdurur. `file_exists` ile kontrol ve ardından yazma iki ayrı işlemdir.
