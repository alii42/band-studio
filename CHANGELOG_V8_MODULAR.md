# BAND STUDIO — V8 Modülerleştirme ve Geliştirme Paketi

Bu paket, `alii42/band-studio` deposunun güncel **V8** (`collection-design-v8.yml`) kaynak kodunu esas alarak hazırlanmıştır. Mevcut `Mi-Create` derleyicisi (`d7aa9e682d43a2454363dbaaba809125901f7b06`), düzeltilmiş `UnpackMiColorFace` RLE3 çözümleyicisi, dokuz haneli gömülü kimlikler (`167210100–167210106`), mevcut renk paletleri ve `scripts/audit_binary.py` kontratı eksiksiz korunmuştur.

## Değişiklik Matrisi

| Dosya Yolu | İşlem | Açıklama ve Test |
| :--- | :--- | :--- |
| `collection/designs.json` | Güncelleme | Gerçek şema, renk paletleri ve V8 koordinat/kimlik/analog tanımları tek kaynakta birleştirildi. |
| `band_studio/config.py` | Oluşturma | Tek kaynaklı yapılandırma, 9 haneli kimlik hesabı ve Windows/Linux/Termux çapraz platform font yükleyici. |
| `band_studio/generator.py` | Oluşturma | V8 `generate.py` modülerleştirildi; Chronograph'ta gereksiz `Hour_*.png`/`Minute_*.png` üretip silme hatası giderildi. |
| `band_studio/patch_decoder.py` | Oluşturma | PowerShell regex yerine idempotent Python RLE3 ve `Console.IsInputRedirected` yaması. |
| `band_studio/verifier.py` | Oluşturma | V8 `verify.py` (analog ibre referansları, `audit_binary.py`, roundtrip, `PREVIEW_RGB_MAE <= 8`, sınır denetimi) modülerleştirildi. |
| `scripts/audit_binary.py` | Koruma/Temizlik | Mevcut başlık (`5aa53412`), 9 haneli ID, `122x310` önizleme ve çoklu dosya çakışma denetimi korundu. |
| `.github/workflows/band-studio-v8-modular.yml` | Oluşturma | `unit-tests` (Ubuntu) + 7 kadran `build-and-verify` (Windows) + 7 `.face` dosyasını topluca denetleyen `collection-audit` (Ubuntu). |
| `editor/` (`index.html`, `styles.css`, `app.js`, `designs_data.js`) | Oluşturma | Gerçek `collection/designs.json` şemasına, gerçek paletlere ve `.fprj` XML çıktısına %100 uyumlu çevrimdışı editör. |
| `simulator/` (`index.html`, `styles.css`, `simulator.js`, `designs_data.js`) | Oluşturma | Gerçek V8 arka plan çizimleri, Chronograph `Shape="27"` analog ibreleri, `0841/0821/0822` verileri, AOD OPR % ve V8 sınır kontrolü. |
| `tests/test_v8_modular.py` | Oluşturma | 7 kadran üretim, V8 kaynak/sınır doğrulama, `audit_binary.py` ve `patch_decoder.py` otomatik regresyon testleri. |

## Teknik Riskler
* Tüm çevrimdışı testler ve roundtrip doğrulaması `installation_approved: false` ile çalışır; fiziksel cihaz (M2239B1, FW 2.3.14) uyumluluğu ayrı bir doğrulama kapısıdır.
* `UnpackMiColorFace` deposu V8'deki gibi güncel `HEAD` üzerinden klonlanır; derleme sırasında `git rev-parse HEAD` günlüğe yazılır.
