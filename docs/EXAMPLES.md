# Örnek havuzu

Grafik çizgileri **kullanıcının işaretleridir**; motor çıktısı ile aynı kabul edilmez. Görselden kesin mum zamanı çıkarılmıyorsa borsa OHLCV ile doğrulanır. Saatler görsellerde gösterildiği yerel saat düzenindedir.

| ID | Görsel | Piyasa / TF | Çizilen RH / RL / EQ | Etiket |
|---|---|---|---|---|
| EX-001 | `HWxnOp6WkAE4D-W.jpg` | OKX AVAXUSDT perpetual / 1H, Ekim–Kasım 2026 | 9,166 / 8,113 / 8,640 | Kabul; RL uyuşmazlığı AÇIK |
| EX-002 | `HXPdCgfXgAAwKG-.jpg` | OKX XRPUSDT perpetual / 15m | 0,9775 / 0,9430 / 0,9603 | Yapısal anlatım; 1H kabul testi değil |
| EX-003 | `HY2Fi3rXEAAA4LC.jpg` | Binance ETHUSDT perpetual / 3m | 1403,95 / 1379,41 / 1391,68 | Yapısal anlatım; 1H kabul testi değil |
| EX-004 | `HZg3T_UX0AAufh8.jpg` | OKX ADAUSDT perpetual / 30m | 0,1266 / 0,1223 / 0,1245 | Yapısal anlatım; 1H kabul testi değil |
| EX-005 | `HZIDVCjXQAAJpd5.jpg` | Binance SOLUSDT perpetual / 30m | 62,93 / 58,55 / 60,74 | Yapısal anlatım; 1H kabul testi değil |
| EX-006 | `HZIFP4BWgAA3Xbl.jpg` | Binance AVAXUSDT perpetual / 30m | 5,845 / 5,566 / 5,706 | Yapısal anlatım; 1H kabul testi değil |
| EX-007 | `HZlMy5wXoAAXLb6.jpg` | OKX AAVEUSDT perpetual / 1H, Aralık 2026 | 94,44 / 86,46 / 90,45 | Kabul; RL uyuşmazlığı AÇIK |
| EX-008 | `HZQHys9WgAAfwyd.jpg` | Binance AVAXUSDT perpetual / 1H | 5,845 / 5,566 / 5,706 | Kullanıcıya göre yanlış örnek; doğrulama dışında |

EX-001 ve EX-007 için indirilen kapanmış OKX mumları sırasıyla [`examples/EX-001_OKX_1H.csv`](../examples/EX-001_OKX_1H.csv) ve [`examples/EX-007_OKX_1H.csv`](../examples/EX-007_OKX_1H.csv) dosyalarındadır. Çizilen RH/RL değerleri tabloda ayrı tutulur.

Kullanıcının eklediği el çizimi sınırların farklı zamanlarda başlayıp bitebileceğini görselleştiriyor; ölçülebilir fiyat/zaman etiketi yok. EX-001 ve EX-007 için tam çözüm kararı [karar kaydında](DECISIONS.md) AÇIK tutulur.
