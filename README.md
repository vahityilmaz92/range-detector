# Range dedektörü — OKX 1H pilotu

40 OKX USDT sürekli vadeli altcoin piyasasında kapanmış 1 saatlik mumlarla yatay range tespit eder. Piyasa listesi `config/range.json` içindedir. Yerel panelde geçerli range listesi, mum grafiği, RH/RL/EQ, kurucu temaslar, tespit zamanı, veri durumu ve geri bildirim bulunur. İşlem sinyali veya emir işlevi yoktur.

## Kurulum ve çalıştırma (Windows PowerShell)

En kolayı `START_WINDOWS.cmd` dosyasını çift tıklamaktır: bozuk veya başka bilgisayardan kopyalanmış `.venv` klasörünü silip yeniden kurar, sonra paneli açar. Python 3.12 veya üstü yeterlidir (3.14 ile test edildi; `.venv` klasörünü asla başka bilgisayardan kopyalamayın).

Geliştirme kopyasında `START_DEV.cmd` paneli 8502 portunda açar; orijinal panel 8501'i kullanır. Port `RANGE_DETECTOR_PORT` ortam değişkeniyle değişir. Git akışı, geri alma ve kurallar için `DEV_NOTES.md` dosyasına bakın.

Elle kurulum:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run.py
```

Paneli tarayıcıda `http://127.0.0.1:8501` adresinden açın. Komut açık kaldığı sürece tarayıcı yaklaşık dakikada bir OKX verisini kontrol eder. Kapatmak için terminalde `Ctrl+C` kullanın. İlk açılışta 60 günlük 1H mum geçmişi indirilir; ilk tarama biraz sürebilir. Hesap veya API anahtarı gerekmez.

Tek tarama ve testler:

```powershell
.\.venv\Scripts\python.exe -m range_detector.scanner --once
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Kullanım

- Listede yalnızca kural sürümünün **güncel ve doğrulanmış** range’leri görünür. Veri gecikirse durum ayrıca uyarılır.
- Panel koyu temayla açılır. Geçerli range’ler sekmesinde tabloyu coin adına göre arayabilir, sıralayabilir, durum filtresiyle (Tümü/Güncel/Gecikmiş) daraltabilir ve `CSV indir` ile dışa aktarabilirsiniz. Coin adının üzerine gelince mini grafik belirir; tıklamak yeni sekmede grafik ve kanıt görünümünü açar. `Grafik ve kanıt` sekmesi piyasa/range seçimi ile grafik, kanıt kartları ve geri bildirim formunu; `Geçmiş ve tarama` sekmesi sona eren range’leri ve tarama durumunu gösterir.
- Piyasa ve range seçerek çizgileri, temas zamanlarını ve ilk bilinebildiği anı inceleyin. AVAX ve AAVE için kabul edilen referans çizimleri panelde açılabilir.
- Seçilen tespiti “Doğru”, “Yanlış” veya “Emin değilim” diye etiketleyin; notunuz yerel veritabanına kaydedilir.
- Listede olmayan bir range’i “Kaçırılan range bildir” bölümünde tarih, RH/RL ve gerekçeyle kaydedin.
- Kurallar ve piyasalar `config/range.json` dosyasından düzenlenebilir. Kural değerleri değişirse algılama sürümü içerik özetiyle otomatik ayrılır; `rule_version` alanını da artırın. Değişiklikten sonra programı yeniden başlatın.

Veriler ve olay geçmişi `data/range_detector.sqlite3`, tarayıcı çıktısı `data/scanner.log` içindedir. Kurallar [şartnamede](docs/RANGE_SPEC.md), örnekler [örnek kaydında](docs/EXAMPLES.md), test durumu [canlı test günlüğünde](docs/LIVE_TEST.md) tutulur.

## Sınırlar

İlk tarama 60 günlük geçmişi kapsar; daha önce başlamış ve hâlâ geçerli olabilecek bir range görünmeyebilir. Bu süre **range’in geçerlilik süresi değildir**. Swing için sağda iki kapanmış 1H mum gerektiğinden tespit, son kurucu swing mumunun zamanından en az iki saat sonra bilinebilir. Açık mumdan geçici tespit gösterilmez. OHLCV kesintisi veya değişen borsa verisi varsa tarayıcı hata durumunu gösterir; kayıtlı tespitler yeniymiş gibi sunulmaz.

## Bulut sayfası (salt okunur)

- Adres: `https://<OWNER>.github.io/range-detector/` (`<OWNER>` GitHub kullanıcı adıyla değiştirilir).
- Veri GitHub Actions ile 15 dakikada bir OKX’ten taranır ve statik sayfaya işlenir; bu bilgisayar kapalıyken de sayfa açılır ve “Son tarama” damgasını günceller. Sayfa, `scripts/build_site.py --out site` ile yerelde de üretilebilir (`site/` git dışıdır).
- Sayfa **salt okunurdur**: yalnızca geçerli range tablosu, RH/RL/EQ çizgileri ve mum grafiği bulunur. Geri bildirim ve kaçırılan range formları yalnızca yerel paneldedir.
- Depo public’tir (GitHub Pages ücretsiz planı için); kodda gizli bilgi, API anahtarı veya hesap erişimi yoktur, `data/`, `.venv/` ve secrets git dışında tutulur.
