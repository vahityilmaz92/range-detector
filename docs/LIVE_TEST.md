# Canlı test günlüğü

## 2026-12-17 — Tarama evreni 40 altcoine genişletildi

- OKX canlı sözleşme ve ticker verisiyle seçilen 40 USDT perpetual altcoin `config/range.json` içine alındı; seçim gerekçesi `docs/DECISIONS.md` içinde.
- Çalışan tarayıcı, yeni sembollerin 60 günlük kapanmış 1H mumlarını indirdi. Son listedeki 40 piyasanın tamamında tarama durumu `ok`, panelde `40/40` güncel veri ve ilk genişletilmiş taramada `50` geçerli range görüldü. Bu sayı algoritmanın ürettiği aday sayısıdır, kullanıcının doğru kabul ettiği range sayısı değildir.
- İlk taslakta aşırı tek saatlik fitil görülen IMX ve STRK, ENA ve BAT ile değiştirildi. Son listedeki 60 günlük veride en büyük tek saatlik fitil aralığı yaklaşık `%20,8` idi.
- İlk 40 piyasalık doğrulama sırasında son kapanmış mum `13:00 UTC` idi; yeni bir saatlik kapanışın 40 piyasada birlikte güncellenmesi bu genişletme için ayrıca gözlenmedi.

## 2026-12-17 — İlk gerçek veri taraması

- Kaynak: OKX herkese açık `1H` swap mumları; hesap veya anahtar kullanılmadı.
- `15:01–15:02 TSİ` sırasında AVAX, AAVE, XRP, ADA ve SOL için 60 günlük geçmiş tamamlandı; her piyasada `1.439` kapanmış mum saklandı.
- İlk tarama sonunda aktif aday sayısı sırasıyla `2, 9, 1, 0, 0`. En son kapanmış mum zamanı beş piyasa için `12:00 UTC` idi. Bunlar **canlı uç noktadan alınan tarihsel verinin ilk değerlendirmesidir**; yeni bir saatlik mumun sonradan güncellenmesi testi ayrıca kaydedilecek.
- EX-001 ve EX-007 OHLCV karşılaştırmalarında [açık uyuşmazlıklar](DECISIONS.md) bulundu. Motorun kuralları bu örneklere uydurmak için değiştirilmedi.

## 2026-12-17 — Yeni 1H kapanışının canlı gözlemi

- Tarayıcı 12:01 UTC civarında başlatıldı ve 13:00 UTC kapanışı boyunca açık kaldı. 12:59 UTC taramasında her piyasada `1.439` kapanmış mum ve son kapanış `12:00 UTC` idi.
- 13:00 UTC kapanışı OKX tarafından onaylandıktan sonra, 13:00:19–13:00:22 UTC arasında AVAX, AAVE, XRP, ADA ve SOL'un her birinde **yeni bir kapanmış 1H mum** eklendi. Her piyasada sayı `1.440`, son kapanış `13:00 UTC`, tarama durumu `ok` oldu. Veritabanındaki ilk alım gecikmeleri sırasıyla yaklaşık `19,5`, `20,1`, `20,7`, `21,2`, `21,8` saniyeydi.
- Aktif range sayıları sırasıyla `2, 9, 1, 0, 0` olarak kaldı; bu mumda yeni tespit veya sona erme olayı yoktu. Yerel panel yeniden yüklendiğinde `5/5` güncel veri, `12` geçerli range ve veri kapsamının `17.12.2026 16:00 TSİ`ye ilerlediği görüldü. Grafik ve range seçimi ilk taramada ayrıca görsel olarak kontrol edilmişti.
- Panel açıkken sonraki dakikalık taramada “Son kontrol” alanları `16:01`den `16:02 TSİ`ye **elle yenileme olmadan** ilerledi; panelin otomatik yenilenmesi de doğrulandı.
- Bu gözlem canlı veri güncellemesidir; tespit doğruluğunun kullanıcı tarafından kabul edildiği anlamına gelmez.

## Bekleyen kullanıcı değerlendirmesi

- Kullanıcı gerçek tespitleri doğru/yanlış olarak işaretleyecek; EX-001 ve EX-007 uyuşmazlıkları karara bağlanacak. Sonuçlara göre kural veya örnek yorumları birlikte güncellenecek.
