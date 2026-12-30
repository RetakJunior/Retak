# Retak 0.1 dil kılavuzu

Kaynak dosyası UTF-8 biçimindedir. Bloklar girintilerle belirlenir. Yorumlar `#` ile başlar. İsimlerde Türkçe karakterler kullanılabilir.

## Değerler ve tipler

```python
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
| `str` | Değişmez UTF-8 metin sabiti veya komut satırı argümanı |
| `T[N]` | Aynı tipte, sabit sayıda elemandan oluşan dizi |
| `None` | Değer döndürmeyen fonksiyonun dönüş bildirimi |

İlk atama değişkenin tipini belirler. Daha sonraki atamalarda aynı tip gerekir. Sayı sabitleri beklenen tipe sığmalıdır. İki farklı tipteki değişkeni aynı işlemde kullanmak için dönüşümü açıkça yazın.

```python
x: u8 = 200
y: u8 = 100
print(u16(x) + u16(y))   # 300
# print(x + y)           # u8 taşması
```

`int("42")` ve `u32("123")` gibi dönüşümler ondalık rakamları ve isteğe bağlı işareti kabul eder. İşaretsiz dönüşümde eksi işaretine izin verilmez. Sayıdan sonra karakter kalması, boş girdi veya sınır aşımı hatadır. Tam sayıdan `f64` dönüşümü −2⁵³ ile 2⁵³ arasındaki değerlerle sınırlıdır. `f64` değerinden tam sayıya dönüşüm desteklenmez.

## İşlemler

- `+`, `-`, `*` hem tam sayılarda hem de `f64` üzerinde kullanılabilir. `/` işlemi `f64` içindir. Tam sayılarla kesirli sonuç almak için örneğin `f64(x) / f64(y)` yazın.
- Tam sayı bölmesi `//` aşağıya yuvarlar. `-7 // 3` sonucu `-3`, `-7 % 3` sonucu `2` olur.
- `&`, `|`, `^`, `~`, `<<` ve `>>` tam sayılar üzerinde çalışır. Kaydırma miktarı 0 ile bit genişliğinin bir eksiği arasında olmalıdır. Sola kaydırma negatif girdiyi ve taşmayı reddeder.
- Sayılarda `== != < <= > >=`, metin ve doğruluk değerlerinde `== !=` kullanılabilir. Koşullar `bool` olmalıdır. `and` ve `or` yalnızca gerekirse sağ tarafı çalıştırır. `not` sonucu tersine çevirir.
- `assert koşul, "mesaj"` başarısız olursa program durur. Mesaj isteğe bağlıdır.

## Fonksiyonlar ve kapsam

```python
def mutlak(x: int) -> int:
    if x < 0:
        return -x
    return x

def main() -> int:
    sayı = int(arg(0)) if argc() > 0 else -10
    print(mutlak(sayı))
    return 0
```

Programı üst düzey komutlarla ya da parametresiz `main` ile başlatın. Aynı dosyada bu iki biçim bir arada kullanılamaz. `main` değer döndürmeyebilir veya `int` ya da `i32` tipinde 0–255 arasında bir çıkış kodu verebilir.

Parametre tipleri zorunludur. Değer döndüren fonksiyonun dönüş tipi belirtilmeli ve denetim akışının tüm yolları bir değer döndürmelidir. Fonksiyonlar dosyada daha sonra bildirilen fonksiyonları çağırabilir. Argümanlar soldan sağa değerlendirilir.

Her blok kendi değişkenlerini tanımlar. İç blok dışarıda tanımlı bir değişkeni güncelleyebilir. Fonksiyonlar üst düzey komutların yerel değişkenlerine erişemez. `argc()` program adını saymaz, `arg(0)` ilk kullanıcı argümanını verir. Geçersiz argüman indeksi çalışma zamanı hatasıdır.

## Döngüler, diziler ve kayıtlar

```python
class Nokta:
    x: i32
    y: i32

noktalar: Nokta[3] = [Nokta(0, 0)] * 3
for i in range(len(noktalar)):
    noktalar[i].x = i32(i)
for nokta in noktalar:
    print(nokta.x, nokta.y)
```

`class` burada yalnızca alanları olan bir kayıt tanımlar. Kurucu, alanların bildirim sırasına göre değer alır. Alanlarda kullanılan diğer kayıtlar daha önce tanımlanmalıdır. Diziler ve kayıtlar atamada, işlev çağrısında ve dönüşte kopyalanır.

Dizi indisleri sıfırdan başlar. Negatif indisler geçersizdir. Uzunluk pozitif bir tam sayı sabiti olmalıdır. `[değer] * N` ifadeyi bir kez hesaplar. `i32[3][2]` iki satır ve her satırda üç sayı tutar. `len` dizinin eleman sayısını veya geçerli UTF-8 metnin Unicode kod noktası sayısını verir. Metin sabitlerinde NUL karakteri kullanılamaz.

- `range(son)`, `range(ilk, son)` ve `range(ilk, son, adım)` üst sınırı hariç tutar. Adım sıfır olamaz. Negatif adım için işaretli tam sayı gerekir.
- `for` döngüsü aralık sınırlarını veya dizinin kopyasını girişte bir kez alır. Döngü değişkeni bloğa özeldir.
- `while`, `break`, `continue`, `if`, `elif`, `else`, `pass` ve `a if koşul else b` desteklenir.

## Hatalar ve kaynak sınırları

`retak check` sözdizimi ve tip hatalarını dosya, satır ve sütunla bildirir. Çalışma anında tespit edilen taşma, sıfıra bölme, sonlu olmayan kayan noktalı sonuç, geçersiz indeks ve başarısız doğrulama hataları dosya ve satırla bildirilir. Program 1 koduyla durur.

Derleyici tek bir değerin tahmini boyutunu 64 KiB ile sınırlar. Etkin çağrılar toplam 1 MiB hesaplama bütçesi paylaşır. Bütçeye parametreler, yerel ve geçici değerler ile çağrı başına 1 KiB dâhildir. Bu sınır özyinelemeyi kısıtlar. Gerçek yığın kullanımı C derleyicisine ve platforma bağlıdır. Döngülere süre sınırı uygulanmaz.
