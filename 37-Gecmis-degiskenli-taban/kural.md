# Adım 37: koşul etiketi kullanmayan geçmiş değişkenli taban (kural; hesaptan önce yazıldı)

Etiket: **sonradan** (post hoc). Dondurulmuş modeli, seçim kuralını ve WLTC sınamasını değiştirmez. WLTC hücreleri (koşul 65–76) okunmaz.

## Soru

Aynı kapasite kaybında direncin koşula göre değişmesi, koşul etiketi (sıcaklık, şarj hızı, SOC sınırları) kullanmadan, yalnız hücrenin geçmişini özetleyen iki değişkenle (geçen süre ve geçen yük, EFC) anlatılabilir mi? Anlatılabiliyorsa makalenin "eşleme koşula özgüdür" sonucu "eşleme geçmişe bağlıdır" diye yazılmalıdır.

## Elde olan (bu adımdan önce hesaplanmış, makaleye yazılmamış)

`04-Direnc-modeli\betik\egitim_ek.py` (sınıf d, sonradan) tek eğriye tek bir geçmiş terimi ekleyip koşul dışarıda bırakarak sınamıştı; çıktı `04-Direnc-modeli\cikti\egitim_ek_cv.csv`. Biçim: z = f_ED(x)·exp(γ·v). Puan: dört kayıp diliminin RMSE ortalaması (R'nin yüzdesi).

| Model | LOCO puanı | LOTO | LOChO | Çevrim noktaları, x > %20 (LOCO) |
|---|---|---|---|---|
| Tek eğri (TEK) | 7,76 | 8,02 | 8,23 | 10,24 |
| Tek eğri + ln(gün) | 7,55 | 7,67 | 7,59 | 9,92 |
| Tek eğri + EFC/1000 | 7,82 | 8,18 | 8,34 | 10,32 |
| Stres etkenli model (ANA_B2) | 5,93 | 6,01 | 6,14 | 7,22 |

Bu sayılar bu kural yazılırken biliniyor: tek bir geçmiş terimi tek eğri ile model arasındaki farkın küçük bir kısmını kapatıyor (LOCO'da 1,83 puanın 0,21'i).

## Bu adımda eklenen

Tek terimli biçim dar olabilir. Aynı düzenekle (aynı veri, aynı taban eğrisi f_ED, aynı uydurma ve aynı üç çapraz doğrulama; `egitim_ek.py`'nin `cv`, `uydur`, `tasarim` işlevleri değiştirilmeden içe aktarılır) iki etiketsiz model daha puanlanır. L = ln(gün) − 5,5; E = EFC/1000 − 0,5 (sabit merkezler yalnız sayısal koşullanma içindir).

- **G2:** z = f_ED(x)·exp(γ1·L + γ2·E). 5 parametre.
- **G5:** z = f_ED(x)·exp(γ1·L + γ2·E + γ3·L² + γ4·E² + γ5·L·E). 8 parametre.

Önce `egitim_ek_cv.csv`'deki TEK, TEK+lngun ve ANA_B2 satırları aynı işlevlerle yeniden üretilir; tutmazsa betik durur. Başka biçim denenmez; denenirse ayrıca "bu kuraldan sonra" diye yazılır.

## Okuma (önceden yazılan)

Ölçü: LOCO puanı (birincil), yanında LOTO, LOChO ve çevrim noktalarında x > %20 hatası. Tek eğri ile stres etkenli model arasındaki LOCO farkı Δ = 7,76 − 5,93 = 1,83 puandır. G2 ve G5'ten LOCO puanı küçük olanın kapattığı pay k = (7,76 − puan) / Δ.

- k ≥ 0,5: **"geçmiş değişkenleri koşul bağımlılığının büyük kısmını taşıyor"**; makalenin "koşula özgü" sonucu yeniden yazılmalıdır.
- k < 0,25: **"geçmiş değişkenleri koşul terimlerinin yerini tutmuyor"**.
- arası: **"kısmen"**.

Aralık verilmez; bu, eğitim kümesinde çapraz doğrulama puanlarının betimsel karşılaştırmasıdır ve bir sınama sayılmaz (makale eğitim içi kazançları sınama saymıyor; aynı kayıt burada da geçerli).

## Sınırlar (önceden yazılan)

- "Etiketsiz" tam anlamıyla etiketsiz değildir: gün başına EFC çevrim akımlarını, takvim hücrelerinde EFC ≈ 0 olması test türünü ele verir. G5 gibi esnek bir biçim şarj hızını bu yoldan kısmen geri kurabilir. Bu yüzden k büyük çıkarsa "süre ve yük nedendir" denemez; yalnız "sistem modelinin zaten bildiği iki büyüklük yeter" denebilir. k küçük çıkarsa sonuç daha açıktır.
- Sıcaklık ve SOC penceresi süre ve yükten geri kurulamaz; bu ikisine bağlı fark geçmiş değişkenleriyle kapanmaz.
- Süre ile koşul bu tasarımda ayrı ayrı değiştirilmemiştir (her koşulun kendi süre–kayıp yolu var); nedensel ayrım yapılamaz.
- G5'in 8 parametresi dondurulmuş modelin 7 parametresinden fazladır.

## Hesaptan önce bilinenler

Yukarıdaki tablo; makaledeki bütün sonuçlar; dört kör okurun raporları (öneri yıkıcı okuma, Fable'dan); adım 36'nın çıktısı (ana veri setinde koşul bağımlılığı sıcaklık katmanı içinde de sürüyor). G2 ve G5 hiç uydurulmadı.
