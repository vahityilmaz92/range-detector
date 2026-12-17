# Geliştirme notları — ev çalışma alanı

- **Geliştirme kopyası:** `C:\Users\vahit\dev\range-detector` (OneDrive dışında; orijinal klasöre dokunulmaz).
- **Orijinal (salt okunur kaynak):** `C:\Users\vahit\OneDrive\Desktop\Range-Detector\Range-Detector` → `upstream` remote; itme kapalıdır.
- **Yedek aynası (bare repo):** `C:\Users\vahit\dev\_backups\Range-Detector.git` → `backup` remote.
- **Temel çizgi etiketi:** `v0.1-baseline` (commit `03427be`, işyeri sürümü + ev onarımı).
- **Ortam:** `.venv` Python 3.12.10, `requirements.txt` sabit sürümleriyle kurulu (orijinalden kopyalanmadı, burada üretildi).
- **Veri:** `data/range_detector.sqlite3` orijinalden SQLite backup API ile kopyalandı (60.683 mum, 4.136 range kaydı). `data/` git dışıdır; tarayıcı eksik mumları OKX'ten tamamlar.

## Dallar

- `main` — orijinalin aynası. Doğrudan geliştirme yapılmaz; yalnız `git fetch upstream && git merge upstream/main` ile eşitlenir.
- `dev` — çalışma dalı. Her iş için `feature/<kısa-ad>` dalı aç, bitince `dev`e birleştir.

## Günlük akış

```bash
git switch dev
git switch -c feature/<kisa-ad>
# ... düzenle ...
check.cmd                      # veya: .venv\Scripts\python.exe -m unittest discover -s tests -q
git add -A && git commit       # pre-commit kancası testleri koşar
git switch dev && git merge --no-ff feature/<kisa-ad>
git tag -a v0.2-<kisa-ad> -m "<özet>"   # kabul edilen her sürüm için
git push backup --all
git push backup --tags              # --all ile --tags aynı komutta kullanılamaz (git hata verir)
```

- Commit mesajı: ilk satır kısa özet (Türkçe, 72 karaktere kadar), gövdede **ne** ve **neden** değişti.
- Kanca ayarı (bir kez, depo yerelden): `git config core.hooksPath .githooks`.
- Acil durumda test atlama: `git commit --no-verify`.

## Geri alma

| İhtiyaç | Komut |
|---|---|
| Tek dosyayı geri döndür | `git restore <dosya>` |
| Yayımlanmış commit'i zararsız geri al | `git revert <hash>` |
| Son commit'i geri al, dosyalar kalsın | `git reset --soft HEAD~1` |
| Temel çizgiye dön | `git switch dev && git reset --hard v0.1-baseline` |
| Herhangi bir geçmiş durumu incele | `git switch -c deneme-<ad> <hash>` |
| Yedek aynasından kurtarma (bozulursa) | `git clone C:/Users/vahit/dev/_backups/Range-Detector.git yeni-klasor` |

## Değişmez kurallar

- Orijinal klasörde çalışılmaz, `upstream`e itilmez.
- Range kuralı değişirse aynı commit'te: `config/range.json` (`rule_version` artır) + `docs/RANGE_SPEC.md` + `docs/DECISIONS.md` + testler.
- `docs/DECISIONS.md` içindeki **AÇIK** konular (EX-001, EX-007) kullanıcı kararı olmadan kurala dönüştürülmez.
- Kapsam dışı: emir verme, işlem sinyali, hesap/API anahtarı. Yalnız range tespiti.
- `.venv/` ve `data/` commit edilmez; `.venv` bir makineden diğerine kopyalanmaz.
- Panel portu: orijinal `8501`, geliştirme `8502` (`START_DEV.cmd`, `RANGE_DETECTOR_PORT` ortam değişkeni).

## Günlük (ilerleme kaydı)

| Tarih | Commit / dal | Ne yapıldı |
|---|---|---|
| 17 Ara 2026 | kurulum (`dev`) | Çalışma alanı, git dalları, yedek aynası, kanca, 8502 portu ayrımı |
| 17 Ara 2026 | `feature/panel-tek-satir-hover-onizleme` | Geçerli range listesi coin başına tek satır; coin adı üzerine gelince sağda mini SVG grafik (base64 `<img>`; `st.html` inline SVG'yi siliyor); pencereye tıkla → yeni sekmede `?symbol&view=coin` coin görünümü; grafik üstü "OpenMarket'te gör" (`chartSymbol` JSON, OKEX_SWAP, 1h). 28 test; canlı hover/tıklama/yeni sekme CDP ile doğrulandı |
| 18 Ara 2026 | `feature/panel-profesyonel-arayuz` | Profesyonel arayüz: `.streamlit/config.toml` koyu tema; `panel_style.py` (palet + tek CSS bloğu); `chart.py` (bant dolgusu, temas üçgenleri, sağ eksen); `panel.py` biçim/`fmt_price`/filtre/CSV/HTML bileşenleri; `store.load_feedback`. `app.py`: üst şerit, 4 KPI kartı, 3 sekme, aranabilir-sıralanabilir-filtreli tablo + CSV, range çipleri, kanıt kartları, geri bildirim geçmişi. İlk çizimde `st.context.theme.type` "light" döndüğünden tema koyu başlatılır (`_theme_ready`). 60 test; 8502'de canlı DOM (9 satır, hover `block`/`none`, AAVE 27→29 şekil, 12 kanıt kartı) ve ekran görüntüsü doğrulandı |
