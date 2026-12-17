# Canlı test günlüğü

## 2026-12-17 — İlk gerçek veri taraması

- Kaynak: OKX herkese açık `1H` swap mumları; hesap veya anahtar kullanılmadı.
- `15:01–15:02 TSİ` sırasında AVAX, AAVE, XRP, ADA ve SOL için 60 günlük geçmiş tamamlandı; her piyasada `1.439` kapanmış mum saklandı.
- İlk tarama sonunda aktif aday sayısı sırasıyla `2, 9, 1, 0, 0`. En son kapanmış mum zamanı beş piyasa için `12:00 UTC` idi. Bunlar **canlı uç noktadan alınan tarihsel verinin ilk değerlendirmesidir**; yeni bir saatlik mumun sonradan güncellenmesi testi ayrıca kaydedilecek.
- EX-001 ve EX-007 OHLCV karşılaştırmalarında [açık uyuşmazlıklar](DECISIONS.md) bulundu. Motorun kuralları bu örneklere uydurmak için değiştirilmedi.

## Bekleyen kabul kontrolü

- Program açıkken bir sonraki kapanmış 1H mumun her beş piyasanın verisine eklenmesi, son veri zamanının ilerlemesi ve panelin güncellenmesi gözlenecek.
- Kullanıcı gerçek tespitleri doğru/yanlış olarak işaretleyecek; sonuçlara göre kural veya örnek uyuşmazlıkları ayrı kararla çözülecek.
