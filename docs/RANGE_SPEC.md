# Range şartnamesi — v1.0

**Durum:** İlk canlı pilot için onaylanan kurallar. Kapsam OKX USDT sürekli vadeli piyasalarında 1H range tespitidir. Formasyonun oluştuğu zaman ile ilk bilinebildiği zaman farklıdır. Parametre özeti, kayıtlarda `1.0+<içerik özeti>` biçimindedir.

| Kimlik | Kural | Ölçülebilir karşılık | Bilinebildiği an | Durum |
|---|---|---|---|---|
| RNG-001 | Swing high/low | Bir mumun high/low fitil ucu önceki ikisine göre daha uçta, sonraki ikisine göre en az onlar kadar uçta olmalı. Eşit fitillerde ilk mum seçilir. | Sağındaki iki 1H mum kapanınca | ONAYLANDI; eşit fitil seçimi teknik varsayım |
| RNG-002 | Üst bant | İki swing high arasında en az altı **tam ara mum** bulunmalı. `0 ≤ high₁ − high₂ ≤ 0,02 × high₁`; RH=`high₁`. | İkinci swing kesinleşince | ONAYLANDI |
| RNG-003 | Alt bant | İki swing low arasında en az altı tam ara mum bulunmalı. `0 ≤ low₂ − low₁ ≤ 0,02 × low₁`; RL=`low₁`. | İkinci swing kesinleşince | ONAYLANDI |
| RNG-004 | Bant sırası | Üst ve alt bantların ilk/ikinci temasları herhangi bir sırada oluşabilir. Range başlangıcı dört kurucu swing mumunun en erkenidir. | Dört swing kesinleşince | ONAYLANDI |
| RNG-005 | Genişlik | `(RH − RL) / RL ≥ 0,05`; azami genişlik yok. | Her iki sınır bilindiğinde | ONAYLANDI |
| RNG-006 | EQ geçişi | `EQ=(RH+RL)/2`. İki üst temasın **arasındaki** mumlardan en az birinin low değeri `≤ EQ`; iki alt temasın arasındakilerden en az birinin high değeri `≥ EQ`. Temas mumları kendi geçişine sayılmaz. | Dört swing ve EQ bilindiğinde | ONAYLANDI; uçların hariç tutulması teknik yorum |
| RNG-007 | Oluşum sırasında sınır dışı kapanış | İlk kurucu swing’den son kurucu swing’in ikinci sağ mumuna kadar herhangi bir 1H kapanışı `>RH` veya `<RL` ise o dört temas reddedilir. Fitil tek başına reddetmez. | Son kurucu swing kesinleşince | ONAYLANDI |
| RNG-008 | Range sonu | Oluştuktan sonraki ilk `close>RH` veya `close<RL` olan kapanmış 1H mumunda sona erer. Zaman aşımı yoktur. | İlgili mum kapanınca | ONAYLANDI |
| RNG-009 | Çoklu range | Ayrı sınırları olan iç içe/örtüşen range’ler birlikte tutulur. Aynı RH/RL ile örtüşen tekrar temaslar aynı range bölümünde birleştirilir. | Tespit sırasında | ONAYLANDI; tekrarları birleştirme teknik karar |
| RNG-010 | Açık mum | Açık mumdan geçici range yayımlanmaz; yalnızca OKX’in kapanmış olarak işaretlediği mumlar kullanılır. | Veri alımında | ONAYLANDI |

İlk tespit zamanı, son gerekli swing mumunun sağındaki **ikinci mumun kapanışıdır**. Tarihsel yeniden oynatma aynı zamanı vermelidir; tarayıcının o tespiti veritabanına ilk yazdığı an ayrıca kaydedilir. RH/RL ilk kurucu temasların fiyatlarıdır; grafikte RH çizgisi ilk üst temastan, RL çizgisi ilk alt temastan başlar. Sonraki temaslar sınırları sessizce değiştirmez. Kural veya veri uyuşmazlığı belgelendirilir, kullanıcı kararı olmadan strateji revize edilmez.
