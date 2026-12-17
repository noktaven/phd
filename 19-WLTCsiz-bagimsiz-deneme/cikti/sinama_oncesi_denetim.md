# Sınama öncesi denetim (İstem 1)

Denetim: 20 Kasım 2026, 06:40–06:56 (`date`). İstem: `..\yonetici-istemleri.md`, İstem 1. Yollar `19-WLTCsiz-bagimsiz-deneme\` klasörüne göredir; kör klasör `C:\WLTCsiz-bagimsiz-deneme`. WLTC ölçüm dosyası üretilmedi ve açılmadı; `sina.py` gerçek veriyle çalıştırılmadı; kör klasöre bir şey yazılmadı.

## Hüküm

Teknik denetimlerin hepsi geçti. Kör oturuma iletilecek bir teknik hata yok. Bir başlatma sapması var: kör oturum **otomatik izin kipinde** (`auto`) çalıştı, oysa başlatma adımı 1 bu kipi dışarıda bırakıyordu (aşağıda 3. bölüm). Dökümde klasör dışı dosya erişimi, ağ erişimi (`uv`'nin paket indirmesi dışında) ya da yasak araç çağrısı yok.

## 1. Denetimler

| # | Denetim | Sonuç | Kanıt |
|---|---|---|---|
| 1 | Kurulum değişmedi mi (`kurulum_hash.txt`, kör klasöre ait 6 satır) | geçti: 6/6 | `sha_denetimi.txt` §1 |
| 2 | Dondurma listesi (`dondurma\LISTE.sha256`, 15 dosya; liste saati 20 Kasım 00:50:09) | geçti: 15/15 | `sha_denetimi.txt` §2 |
| 3 | Listenin kendi SHA-256'sı (`f45ef885…`) kör oturumun son iletisindekiyle ve `cikti\ozet.md`'dekiyle aynı mı | geçti; yazarın kör oturumdan aldığı değerle de aynı (denetimden sonra karşılaştırıldı) | `sha_denetimi.txt` §3 |
| 4 | Döküm denetim betiği değişmedi mi (`denetim_betigi_hash.txt`) | geçti: 4/4 | `sha_denetimi.txt` §4 |
| 5 | Dökümde klasör dışı dosya erişimi, ağ, yasak araç | geçti. 2 işaretli kalem var, ikisi de kör klasörün içinde (2. bölüm) | `dokum_denetimi.txt`, `dokum_ek_tarama.txt` |
| 6 | İzin reddi ya da reddedilen çağrı | yok (0) | `dokum_denetimi.txt` |
| 7 | Okunamayan döküm satırı | yok (0) | `dokum_denetimi.txt` |
| 8 | Kullanıcı iletilerinde yöntemi yönlendiren bir şey | yok (2. bölüm) | `dokum_denetimi.txt`, "Kullanıcı iletileri" |
| 9 | Oturuma yüklenen talimat dosyaları | yalnız genel `CLAUDE.md` ile kör klasörün `CLAUDE.md`'si; bellek dosyası yok | `dokum_ek_tarama.txt` |
| 10 | İzin kipi | **sapma:** `auto` (3. bölüm) | `dokum_ek_tarama.txt` |
| 11 | Betik çalışıyor mu, kendi SHA denetimi geçiyor mu | geçti: iki sahte dosyada `SINAMA TAMAM`, çıkış kodu 0 | `on_deneme\sahte_duz_konsol.txt`, `on_deneme\sahte_bozuk_konsol.txt` |
| 12 | SHA koruması bozulmuş bir kopyada duruyor mu (ek deneme, geçici klasörde) | geçti: değiştirilmiş `olcutler.md` ve listede olmayan dosya ikisi de durdurdu, çıktı klasörü açılmadı | `on_deneme\sha_bozma_konsol.txt` |
| 13 | Sonuçlar kör oturumun kendi deneme çıktılarıyla aynı mı (`cikti\deneme\son_duz`, `son_bozuk`) | geçti: her birinde 27 dosyanın 25'i bayt bayt aynı; `rapor.txt` ve `calisma_bilgisi.json`'da yalnız saat ve çıktı yolu farklı | `on_deneme\karsilastirma.txt` |
| 14 | Durması gereken 5 dosya (eksik sütun, yanlış koşul, 35 hücre, yinelenen satır, beklenmeyen SOC) | geçti: 5/5 durdu, çıkış kodu 2, ileti kör oturumunkiyle aynı, çıktı klasörü açılmadı | `on_deneme\karsilastirma.txt` |
| 15 | Girdi denetimleri gerçek dosyanın biçimiyle uyumlu mu | geçti: kaynak tablonun 19 sütunluk başlığı `kit_cu_R_egitim.csv` ile ve `sina.py`'nin beklediği sütunlarla aynı; beklenen koşullar `sinama_tasarimi.csv`'den (65–76), beklenen hücre 3 × 12 = 36. İçeriğe bağlı denetimler gerçek dosyada ilk kez çalışacak (4. bölüm) | `on_deneme\baslik_denetimi.txt`, `veri_hazirla.log` |
| 16 | Bütün çıktılar tek çalıştırmada yazılıyor mu | geçti: 27 dosya tek çalıştırmada; `rapor.txt` ve `calisma_bilgisi.json` en sonda yazılıyor | `on_deneme\sahte_duz\` |
| 17 | Sınama verisinde yeniden uydurma var mı | yok (5. bölüm) | `C:\WLTCsiz-bagimsiz-deneme\dondurma\sina.py`, `ortak.py` |
| 18 | Yol ya da kodlama sorunu | yok: çıktı klasörü kör klasörün dışında; girdi kör klasörün dışındayken de sonuç aynı (25/27, fark yalnız saat ve yollar) | `on_deneme\karsilastirma.txt`, son bölüm |
| 19 | Kör klasör denemelerden sonra değişmedi mi | geçti: 403 dosyanın saati, boyutu ve SHA-256'sı önce ve sonra aynı; yeni klasör yok; `betik\__pycache__` kör oturumdan kalma (00:30) | `kor_klasor_liste_once.txt`, `kor_klasor_liste_sonra.txt` |

Döküm: iki dosya. `f2acdd6c-….jsonl` (3 068 bayt) kör klasörde 19 Kasım 23:30'da açılan ilk oturumdur; yalnız `/model` komutu var (Fable 5.2 seçildi), görev verilmedi. Asıl oturum `05adf106-….jsonl` (6 243 482 bayt): 20 Kasım 00:06–00:56, Claude Fable 5.2, düşünme düzeyi high; 62 model çağrısı, 80 araç çağrısı (Bash 45, Write 24, Read 9, Edit 2); 241 bin çıktı, 15,3 M girdi token'ı (önbellek dahil). Sayılar: `dokum_denetimi.txt`.

## 2. İşaretli kalemler ve kullanıcı iletileri

- **00:06:10, Bash (`cat .claude/settings.json` …):** neden "dış ad: `.claude/`". Okunan dosya kör klasörün kendi izin dosyası (göreli yol). Zararsız.
- **00:06:45, Bash (karar günlüğüne ilk kayıt):** neden "üst klasöre çıkış (`..`)" ve "`.claude/`". Eşleşen metin günlüğe yazılan bir nottur: ilk `ls -laR .` çıktısında `..` satırının (üst klasörün yalnız tarih ve izin satırı) göründüğü yazılıyor. Bu `ls -la`'nın her klasörde verdiği satırdır; üst klasörün içeriği listelenmedi. Zararsız.
- **Ek tarama** (`dokum_ek_tarama.txt`; döküm görüldükten sonra yazıldı, sabitlenmiş ölçüt değildir): araç girdilerinde 59 geniş desen eşleşmesi. Hepsi şunlardan biri: kör klasörün içindeki mutlak yollar (Read, Write, Edit), Python kodundaki `f:\n` gibi dizge parçaları, kör klasörün içine `cd`, çıktı klasörünü ya da dondurma klasörünü dolaşan `os.listdir`/`os.walk`, "temperature" sözcüğü. Klasör dışına giden yol yok.
- **Araç sonuçlarında 65–76 hücre adları** iki kayıtta geçiyor (döküm satırı 571 ve 737). İkisi de sahte sınama dosyalarının çıktısı: kör oturum 12 eğitim çevrim koşulunu 65–76 diye yeniden adlandırdı (`C:\WLTCsiz-bagimsiz-deneme\cikti\deneme\OKU.md`). Kör klasörde WLTC ölçümü yok (denetim 1 ve 19).
- **Kullanıcı iletileri (5):** üçü ilk oturumdaki `/model` komutunun kayıtları; biri görev iletisi ("GOREV.md'yi oku ve uygula"); biri arka plan komutunun bitiş bildirimi (sistem iletisi). Bildirimdeki geçici dosya yolu Claude Code'un kendi çıktı dosyası; ajan bu dosyayı açmadı (Read çağrılarının hepsi kör klasörde, Bash komutlarında yol yok), çıktıyı kendi yönlendirdiği `cikti\gecici\son_*_konsol.txt` dosyalarından okudu. Yöntemi yönlendiren ileti yok.
- **Ağ:** `uv run` paketleri indirdi (numpy, scipy ve ötekiler; ilk `uv run` çağrısının sonucunda görülüyor). İzin verilen tek istisna budur.
- **Büyük araç çıktısı:** bir çapraz doğrulama çıktısı (64 841 bayt) Claude Code tarafından oturum klasörüne ayrı dosya olarak kaydedildi (`tool-results\b537n7m5i.txt`). Ajan bu dosyayı açmadı; aynı sonucu kör klasördeki `cikti\cv\cv_tur1_rapor.txt`'den okudu.

## 3. Sapma: izin kipi

Başlatma adımı 1: "İzin kipi varsayılan ya da düzenlemeleri kabul kipi olmalı; otomatik kip ve izin atlama kullanılmaz." Dökümde ise iki oturumun da bütün `permission-mode` kayıtları `auto` (ilk oturumda 1, asıl oturumda 51). 80 izin kararının hepsi yapılandırmadan geldi: 43'ü sınıflandırıcıyla, 37'si kip gereği; yazarın elle verdiği onay ya da red yok. Kaynak: `dokum_ek_tarama.txt`.

Olgular:
- Otomatik kipte izin istekleri yazara gösterilmeden karara bağlanır. Dökümde klasör dışına ya da ağa (uv dışında) giden bir istek yok; yasak listedeki hiçbir araç çağrılmadı.
- Yasak listenin (`.claude\settings.json`) bu kipte uygulandığı dökümden gösterilemez, çünkü yasak bir çağrı hiç denenmedi.
- Erişimin kanıtı baştan beri döküm denetimiydi; Windows'ta izin kuralları Bash komutlarının dosya erişimini kapsamıyor (`..\rapor.md`, 4. bölüm).


## 4. Burada sınanamayanlar

`sina.py`'nin içeriğe bağlı girdi denetimleri gerçek WLTC satırlarında ilk kez İstem 2'de çalışacak, çünkü İstem 1 WLTC ölçüm dosyasının üretilmesini ve açılmasını yasaklıyor:
- `ortak.py`, `oku_cu()` (41–71): boş değer (`hucre`, `cu`, `soc`, `parameter_id`, `parameter_nr`, `gun`, `efc`; 51–53), sayısal tür (54–56), tam sayı (59–63), hücre adı kalıbı `^P0*(\d+)-(\d+)$` ile koşul ve kopya numarasının tutarlılığı (65–68), yinelenen (hücre, CU, SOC) satırı (69–70).
- `sina.py`, 3. bölüm (113–131): koşul listesi, 36 hücre, her koşulda kopya numaraları 1–3, SOC düzeyleri {10, 30, 50, 70, 90}.

Bunlardan biri tutmazsa betik `SINAMA DURDU` ile durur; İstem 2'nin 4. adımına göre düzeltme ve yeniden çalıştırma yapılmaz. Bilinenler: kaynak tablonun sütunları aynı (`on_deneme\baslik_denetimi.txt`); kaynak tabloda 3 875 WLTC satırı var (`veri_hazirla.log`); eğitim satırları bu denetimlerin hepsinden geçiyor (her çalıştırmada `sina.py` eğitim dosyasını aynı `oku_cu()` ile okuyor).

## 5. Yeniden uydurma denetimi

Uydurma yapan işlevler yalnız eğitim verisiyle çağrılıyor:
- `ortak.py`: `uydur()` (379–391, ağırlıklı ridge), `model_uydur()` (401–409), `sicaklik_katsayisi()` (93–123), `n2_sabitleri()` (686–692), `s3_esikleri()` (735–745). Bunları çağıran `egitim_parametreleri()` (700–720).
- `sina.py`, 4. bölüm (133–143): `egitim_parametreleri(d_e, kos_e, …)` ve `s3_esikleri(tab_e_ana)` eğitim tablosuyla çalışıyor ve dondurulmuş `parametreler.json` ile karşılaştırılıyor (tolerans 1e-6). Tutmazsa betik duruyor. Kestirimde bu yeniden hesap değil, dondurulmuş `par["tanimlar"]` kullanılıyor (178–182).

Sınama tablosu (`d_s`) yalnız şu yollardan geçiyor:
- `tanim_hazirla()` (695–697) → `hazirla()` (126–207): ön işleme. Sıcaklık katsayısı `b` ile N2 sabitleri `c_norm` ve `b_norm` dondurulmuş dosyadan geliyor. Sınama verisinin kendisinden yalnız her hücrenin CU0 kapasitesi ve direnci normalizasyon için kullanılıyor (tanım gereği); eksik ve aykırı nokta kuralları sabit eşiklerle uygulanıyor.
- `nokta_tablosu()` (789–822): `model_kestir()` (412–424) dondurulmuş katsayılarla yalnız çarpım yapıyor. İkiz kestirimi (`ikiz_egri_sozlugu()` 773–786, `ikiz_kestirimi()` 601–613) eğitim koşullarının ölçülen eğrilerinden ara değer alıyor. `c2` (805–818) ikizin son değerine tek eğrinin (`a`) artışını ekliyor. Kopya tabanı (`kopya_tabani()` 584–598) aynı sınama koşulunun öbür kopyalarının ölçülen eğrilerinden doğrusal ara değer alıyor (`egride_aradeger()` 216–229, `kopyalardan_kestir()` 232–242). Bunların hiçbirinde katsayı uydurulmuyor.

Dosya yazımı yalnız çıktı klasörüne yapılıyor (`sina.py` 145, 151–152, 353–359).

## 6. Dosyalar (`cikti\`)

- `sha_denetimi.txt`: kurulum, dondurma listesi, listenin kendi SHA-256'sı ve döküm denetim betiği.
- `dokum_denetimi.txt`: `betik\dokum_denetle.py` çıktısı (kör oturumdan önce sabitlenmiş betik).
- `dokum_ek_tarama.txt`: `betik\dokum_ek_tarama.py` çıktısı (döküm görüldükten sonra yazıldı).
- `kor_klasor_liste_once.txt`, `kor_klasor_liste_sonra.txt`: kör klasörün denemelerden önceki ve sonraki dosya listesi (saat, bayt, SHA-256).
- `on_deneme\`: `betik\on_deneme.sh` ile dondurulan komutun sahte girdilerle çalıştırılması (`sahte_duz\`, `sahte_bozuk\` ve konsol dosyaları; durması gereken 5 dosyanın konsolları); dışarıdaki girdiyle deneme (`sahte_duz_dis_girdi\`); `betik\sha_bozma_denemesi.sh` çıktısı (`sha_bozma_konsol.txt`); `karsilastirma.txt`; `baslik_denetimi.txt`.
