# Diğer bilgisayarda devam

## En kısa yol (Windows)

1. `Range-Detector-transfer.zip` dosyasını diğer bilgisayara kopyala ve **klasöre çıkart**. ZIP'in içindeki `Range-Detector` klasörünü aç.
2. Bilgisayarda Python 3.14 yoksa [python.org](https://www.python.org/downloads/windows/) üzerinden kur; kurulumda `py` başlatıcısının kullanılabildiğinden emin ol.
3. `START_WINDOWS.cmd` dosyasını çift tıkla. İlk seferde bağımlılıklar kurulur; sonraki açılışlarda doğrudan tarayıcı başlar. Panel adresi: `http://127.0.0.1:8501`.
4. Bu sohbeti aynı ChatGPT hesabında açıp devam et. Yeni sohbet açman gerekirse şu metni gönder: “`Range-Detector/HANDOFF.md`, `AGENTS.md`, `docs/RANGE_SPEC.md`, `docs/DECISIONS.md`, `PLANS.md` ve `docs/LIVE_TEST.md` dosyalarını oku; mevcut range dedektörü çalışmasına kaldığımız yerden devam et.”

Windows dışındaki bilgisayarda proje klasöründe `python3 -m venv .venv`, ardından sanal ortamı etkinleştirip `python -m pip install -r requirements.txt` ve `python run.py` çalıştır. Python 3.14 bu oturumda test edilen sürümdür.

## Paketin içeriği ve durum

- Kaynak kodu, testler, yapılandırma, 8 referans görsel, iki OKX OHLCV örnek CSV'si, dokümanlar ve `.git` geçmişi bulunur.
- `data/range_detector.sqlite3` canlı tarayıcı çalışırken **SQLite yedekleme API'siyle** alınmış tutarlı anlık kopyadır. Mumlar, tespit ve olay geçmişi, tarama durumu ile varsa kullanıcı geri bildirimleri içindedir. Yeni bilgisayarda tarayıcı açılınca eksik mumları OKX'ten tamamlar. Kaynak bilgisayarda paket oluşturulduktan sonra oluşan kayıtlar pakete dahil değildir.
- `.venv` pakete alınmaz; farklı bilgisayarda yeniden kurulur. `data/scanner.log` tanı amaçlı pakettedir.
- 40 OKX USDT perpetual altcoin `1H` taranır. Kesin liste `config/range.json` dosyasındadır. Swing, sınır, EQ, genişlik ve sona erme kuralları `docs/RANGE_SPEC.md` içindedir. Deviation ve işlem sinyali kapsam dışındadır.
- İlk beş piyasada canlı yeni 1H kapanışı doğrulandı; genişletilen 40 piyasanın tamamında ilk veri taraması `ok` ve panel `40/40` idi. 40 piyasada birlikte yeni bir 1H kapanışı henüz ayrıca gözlenmedi.
- AVAX EX-001 ve AAVE EX-007 çizim/veri uyuşmazlıkları `docs/DECISIONS.md` içinde **AÇIK**. Kullanıcı kararı olmadan kuralları bu görsellere uydurma. Kullanıcının canlı range etiketleri ve nihai kabulü de bekleniyor.

## Sorun giderme

- `.venv` klasörü bilgisayara özgüdür: içindeki `pyvenv.cfg` ve `Scripts\*.exe` dosyaları kurulduğu makinenin Python yolunu gösterir. Klasörü başka bilgisayara kopyalarsanız `.venv\Scripts\python.exe` "did not find executable at C:\Users\<eski kullanıcı>\..." hatası verir.
- `START_WINDOWS.ps1` artık `.venv` içindeki Python'u çalıştırıp `streamlit, plotly, pandas` içe aktarmasını deniyor; başarısız olursa `.venv` klasörünü silip `py` ile bulabildiği en yeni Python (3.14 → 3.13 → 3.12) üzerinden yeniden kuruyor.
- Python 3.14 kurulu değilse 3.12 ile de çalışır (13 test geçti, 40 piyasa taraması `ok`, panel `40/40`).

## Doğrulama

`START_WINDOWS.cmd` açıldıktan sonra panelde “Güncel veri 40/40” görünmesini bekle. İlk çevrim veya eksik mumların tamamlanması birkaç dakika sürebilir. Hata varsa `data/scanner.log` dosyasını incele. Testler: `.venv\Scripts\python.exe -m unittest discover -s tests -q`.

ZIP'i daha sonra yeniden oluşturmak istersen tarayıcı çalışırken SQLite dosyasını doğrudan kopyalama; tutarlı yedek için SQLite backup API'sini kullan.
