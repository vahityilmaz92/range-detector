# Kararlar ve açık konular

## 2026-12-17 — Tarama evreni 40 altcoine genişletildi

- Kullanıcı taranan parite sayısını **toplam 40** istedi; seçimde güvenilir ve işlem yapılabilir altcoinleri, düzensiz fiyat hareketlerinden kaçınmayı vurguladı. İlk beş piyasa korundu; 35 piyasa eklendi. Kesin liste `config/range.json` içinde.
- Seçimde OKX'in canlı USDT perpetual sözleşmeleri, en az 60 günlük listeleme geçmişi, 24 saatlik işlem hacmi, anlık alış-satış farkı ve 60 günlük 1H mumlardaki aşırı fitiller kontrol edildi. 17 Aralık 2026 anlık görüntüsünde seçilen 40 piyasanın en düşük yaklaşık işlem değeri `1,09 milyon USDT/24s` (BAT), en yüksek alış-satış farkı `9,8 baz puan` (RENDER), en kısa sözleşme listeleme yaşı `406 gün` (DASH) idi. Türev işlem hacmi yaklaşık değeri `volCcy24h × last` ile hesaplandı; OKX bu hacim alanını türevlerde baz para birimiyle tanımlar.
- İlk taslakta bulunan IMX ve STRK'nin geçmiş 60 günde tek saatlik fitil aralıkları sırasıyla yaklaşık `%38` ve `%32` çıktı. Kullanıcının düzensiz hareketlerden kaçınma isteği nedeniyle bunlar ENA ve BAT ile değiştirildi. Son listede gözlenen en geniş 1H fitil aralığı yaklaşık `%20,8` (ALGO). Bu geçmiş gözlemi ileride benzer hareket olmayacağını garanti etmez.
- BTC/ETH, hisse/emtia endeksli sözleşmeler ve meme ağırlıklı pariteler bu altcoin taramasına alınmadı. Bunlar **piyasa seçimi ölçütleridir**; range tespitinin yeni strateji kuralları değildir. Hacim ve spread zamanla değişir; tek anlık ölçüm gelecekteki işlem kalitesini garanti etmez. Mevcut liste kullanıcı kararı olmadan otomatik yeniden dengelenmez.
- Kaynak: [OKX herkese açık enstrüman ve ticker API belgeleri](https://www.okx.com/docs-v5/en/).

## 2026-12-17 — İlk pilot

- Range tespiti **1H**; pilot **OKX USDT sürekli vadeli AVAX, AAVE, XRP, ADA, SOL**. Yerel web paneli kullanılacak.
- Swing önceki/sonraki iki mumla; aynı banttaki kurucu temaslar en az altı mum aralıkla; üst/alt temasların sırası serbest.
- Genişlik `(RH−RL)/RL ≥ %5`. Eşit tepe/dip farkı ilk swing fitil fiyatının en fazla %2’si. Her aynı bant temas çifti arasında EQ’ya en az fitil teması gerekli.
- Oluşum sırasında ve oluştuktan sonra sınır dışı **kapanış** belirleyici; yalnız fitil taşması değil. Açık mumdan aday gösterilmez. Birden fazla farklı geçerli range listelenir.
- İlk canlı teslimde iki kabul edilmiş 1H görseli OHLCV ile karşılaştırılacak ve en az bir yeni 1H kapanışı izlenecek. Kullanıcı canlı sonuçları değerlendirmeden range aşaması tamamlanmış sayılmaz.
- 8. görsel kullanıcı tarafından **yanlış örnek** olarak belirtildi; doğrulamada kullanılmayacak. Konu işlem stratejisine genişletilmeyecek.

## AÇIK — Çizim ve 1H OHLCV uyuşmazlıkları

- **EX-001 / RNG-001, RNG-003:** Kullanıcının çizdiği AVAX RL `8,113`, OKX 1H verisinde 30 Ekim 2026 01:00 UTC mumunun low değeridir. Önceki mumun low değeri `7,986` olduğundan `8,113` iki önceki mumla tanımlanan swing low değildir. Motorun en yakın adayında RL `8,127`. Bunun çizim yorumu, eksik istisna veya farklı veri olup olmadığı kullanıcıyla çözülecek; kod sessizce değiştirilmedi.
- **EX-007 / RNG-003:** AAVE çiziminde RL `86,46`; indirilen OKX 1H mumlarında aynı fitil fiyatı bulunmadı. Yakın seviyelerde `86,40`, `86,41` ve `86,52` low değerleri var. Grafik çizgisinin manuel yaklaşık seviyesi, farklı veri veya farklı temas yorumu olup olmadığı açık. Motorun RH `94,44` ile eşleşen en yakın tamamlanmış adayı RL `87,17` üretiyor; bu da ayrı inceleme gerektiriyor.

## 2026-12-18 — Uzaktan erişim: GitHub Pages’te salt okunur statik sayfa

- Uzaktan erişim: PC kapalıyken de okuma için GitHub Pages’te salt okunur statik sayfa (Actions cron 15 dk, public repo, `heartbeat` dalı 60 gün kuralına karşı); Tailscale/Funnel ve yerel tünel yaklaşımları bu ihtiyaç için reddedildi (18.12.2026).
- Sayfa `range_detector/site.py` ve `scripts/build_site.py` ile tek dosyalık HTML + `data.json` üretir; yalnızca geçerli (sona ermemiş) range’ler ve son 240 mum listelenir. Geri bildirim ve kaçırılan range formları bulut sayfasında yoktur, yalnızca yerel panelde kalır.
- Kapsam sınırı değişmedi: sayfa yalnızca range tespiti gösterir; emir, sinyal veya hesap erişimi yoktur.
