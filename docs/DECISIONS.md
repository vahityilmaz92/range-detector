# Kararlar ve açık konular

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
