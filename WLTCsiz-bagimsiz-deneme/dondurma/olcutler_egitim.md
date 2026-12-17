# Ölçütler — eğitim kısmı (S1 ve S3'ün eğitim kısmı)

Bu dosya S1 ve S3 (eğitim) hesaplarından **önce** yazıldı; yazıldıktan sonra değiştirilmez. Değişiklik gerekirse yeni adla yeni sürüm yazılır.
Bu dosya yazılırken görülmüş olanlar: yalnız keşif çıktıları `cikti/kesif/k01`–`k05` (veri özeti, ham eğriler, sıcaklık duyarlılığı, gürültü, ara değer hatası, kopya-dışarıda hata). Sabit kayıp düzeylerinde koşullar arası / kopyalar arası saçılım ve ömür sonu sıralamaları henüz hesaplanmadı.

## 0. Ortak tanımlar

- **Ön işleme:** `betik/lib_v1.py` içindeki `hazirla` (dondurmada `ortak.py`). Birincil ölçü: `R_1s`, `soc == 50`.
  - Sıcaklık düzeltmesi: `R25 = R · exp(−b·(t_pls − 25))`; `b`, `sicaklik_katsayisi` işleviyle eğitimden kestirilir (R_1s, SOC 50 için b ≈ −0,0187 1/°C; kesin değer dondurulan parametre dosyasında).
  - Geçersiz ölçüm: direnç ya da sıcaklık eksik/sonlu değil, direnç ≤ 0, ya da |t − 25| > 4 °C.
  - Aykırı ölçüm (yalıtılmış sıçrama): hücrenin geçerli noktalar dizisinde iç nokta i için |y_i − ort(y_{i−1}, y_{i+1})| > 0,15 ve |y_{i+1} − y_{i−1}| < 0,15 ve q_{i+1} − q_{i−1} < 0,05. Birincil çözümlemelerde dışarıda kalır.
  - Normalizasyon (N1): hücrenin `cu == 0` ölçümü. `q = 1 − cap/cap(CU0)`, `y = ln(R25/R25(CU0))`. CU0 noktası tanım gereği y = 0 verir; saçılım, uydurma ve hata hesaplarına girmez, yalnız ara değerde uç nokta olarak kullanılır.
- **Birim koşuldur.** Bütün güven aralıkları koşullar yeniden örneklenerek (koşulun hücreleri birlikte) hesaplanır. Yüzdelik (percentile) aralık, %95.
- **Tohum:** 20261120 (numpy `default_rng`). Her çözümleme kendi üretecini bu tohumla başlatır.

## 1. S1 — aynı kapasite kaybında direnç artışı koşula bağlı mı?

### 1.1 Birincil çözümleme: eşit kayıp düzeyleri

Aynı karşılaştırmanın iki yolu var (CU noktaları ya da eşit kayıp düzeyleri). **Birincil olan eşit kayıp düzeyleridir**, çünkü CU noktaları kayıp ekseninde eşit dağılmıyor (takvim hücreleri q < 0,12'de yüzlerce nokta, hızlı yaşlanan çevrim hücreleri 2–3 nokta veriyor).

- **Düzeyler:** q* ∈ {0,05; 0,10; 0,15; 0,20; 0,25; 0,30; 0,35; 0,40}.
- **Hücre değeri y_h(q*):** hücrenin ölçülen eğrisinde (CU0 ve kullanılan noktalar, CU sırasında) q*'ı ilk aşan ardışık nokta çifti arasında, q ekseninde doğrusal ara değer (ln oran üzerinde). Dış değer yok. **Boşluk kuralı:** çiftin q boşluğu 0,10'u aşıyorsa hücrenin o düzeyde değeri yoktur. Gerekçe (keşif k04): doğrusal ara değerin yanlılığı boşluk ≤ 0,10 iken ≤ 0,006, RMSE'si ölçüm gürültüsü düzeyinde (≈ 0,02); boşluk 0,15–0,30 iken yanlılık ≈ 0,02, RMSE 0,04–0,06.
- **Koşul:** bir düzeyde en az 2 hücresinin değeri olan koşullar çözümlemeye girer.
- **Yetersiz:** bir düzeyde (bir grupta) 10'dan az koşul varsa o düzey "yetersiz" yazılır; sayılar yine verilir ama karar ve eğilim hesabına girmez.
- **Gruplar:** (G1, birincil) bütün eğitim koşulları; (G2) yalnız çevrim koşulları (17–64); (G3) yalnız takvim koşulları (1–16).
- **İstatistikler (düzey × grup):** tek yönlü rastgele etkili varyans çözümlemesi (dengesiz):
  - σ_w = √MS_iç (aynı koşulun kopyaları arasındaki saçılım; ölçüm gürültüsünü içerir),
  - σ_b = √max(0, (MS_arası − MS_iç)/n₀), n₀ = (N − Σn_i²/N)/(k − 1) (koşullar arası saçılım, kopya gürültüsünden arındırılmış),
  - oran = σ_b/σ_w, ICC = σ_b²/(σ_b² + σ_w²), F = MS_arası/MS_iç,
  - koşul ortalamalarının dağılımı: en küçük, %5, ortanca, %95, en büyük (hem y hem exp(y) = direnç oranı olarak),
  - permütasyon p değeri: hücre değerleri koşullar arasında (n_i korunarak) 10 000 kez karıştırılır; p = (1 + #{F_perm ≥ F})/(1 + 10 000),
  - σ_b, σ_w ve oran için bootstrap güven aralığı (koşullar yeniden örneklenir, B = 5000).
- **Karar kuralı:**
  - "Direnç artışı o düzeyde koşula bağlıdır": permütasyon p < 0,05/m; m = G1'de yetersiz olmayan düzey sayısı (Bonferroni).
  - "Koşullar arası fark kopya saçılımını aşıyor": oranın %95 güven aralığının alt ucu > 1. Alt uç ≤ 1 ≤ üst uç ise "kopya saçılımı düzeyinde, ayırt edilemiyor"; üst uç < 1 ise "kopya saçılımından küçük".
  - "Fark kapasite kaybıyla büyüyor": aynı bootstrap örneklerinde hesaplanan σ_b(q*=0,30)/σ_b(q*=0,10) oranının %95 aralığının alt ucu > 1 (bu iki düzeyden biri yetersizse, yetersiz olmayan en küçük ve en büyük düzey kullanılır ve hangileri olduğu yazılır). Aynı oran σ_b/σ_w için de verilir. Aralık 1'i içeriyorsa "eğilim gösterilemedi" yazılır.
  - Sonuç ne çıkarsa çıksın tablo eksiksiz yazılır; olumsuz sonuç (koşula bağlılık bulunamaması) da aynı açıklıkla raporlanır.

### 1.2 İkincil çözümlemeler (S1)

1. **Etken ayrıştırması (yalnız çevrim, G2):** her düzeyde koşul ortalamalarına ana etkili doğrusal model (T: 4 düzey; pencere: 0–100, 10–100, 10–90; akım çifti: 0,33/0,33, 0,33/1, 1/1, 1,67/1; etkileşimsiz, en küçük kareler). Her etken için: düzeltilmiş marjinal ortalamaların açıklığı (en büyük − en küçük, ln birimi) ve o etken çıkarıldığında kaybolan açıklanan kareler toplamının toplam kareler toplamına oranı. Bootstrap (koşullar, B = 2000) aralığı. Ayrıca artık sd'si (etkileşim + gürültü).
2. **Boşluk kuralı olmadan** (bosluk_max = yok) aynı tablo.
3. **CU noktalarıyla (dilimli) çözümleme:** q dilimleri 0,05 genişliğinde; her dilimde hücrenin kullanılan noktalarının y ortalaması hücre değeri sayılır; aynı varyans çözümlemesi. (Dilim içinde q konumu farkı koşullar arası saçılıma karışır; bu yüzden ikincildir.)
4. **Duyarlılık (başka direnç tanımları ve SOC düzeyleri), aynı birincil yöntemle:** D1 `Rd_1s`@50; D2 `R_10s`@50; D3 `R_10ms`@50; D4 `R_1s`@30; D5 `R_1s`@70; D6 `R_1s`@50, N2 normalizasyonu (R0 = Rd_1s25(CU0)·exp(c); c = eğitimde CU0'daki ln R_1s25 − ln Rd_1s25 ortalaması). Her biri kendi sıcaklık katsayısıyla.

## 2. S3 (eğitim) — direnç ölçütlü ve kapasite ölçütlü ömür sonu koşulları aynı sıraya diziyor mu?

### 2.1 Eşikler

- **Kapasite ölçütü:** q ≥ 0,20 (birincil; başlangıç kapasitesinin %80'i), q ≥ 0,30 (ikincil).
- **Direnç ölçütü:**
  - E1 (birincil, q ≥ 0,20 ile eşlenir): θ₂₀ = exp(ortanca_k ȳ_k(q*=0,20)); ȳ_k, S1 birincil çözümlemesinde (G1, boşluk kuralıyla) koşul k'nin q* = 0,20 düzeyindeki ortalamasıdır. Yani eşik, eğitim koşullarının %20 kayıpta ortanca direnç oranıdır; iki ölçüt ortalamada aynı sertliktedir ve sıralama farkı ölçütlerden birinin sistematik olarak daha erken dolmasından kaynaklanmaz.
  - E2 (ikincil, q ≥ 0,30 ile eşlenir): θ₃₀, aynı tanım q* = 0,30 düzeyinde.
  - E3 (ikincil, q ≥ 0,20 ile eşlenir): sabit eşik, direnç oranı ≥ 1,5.
  - θ₂₀ ve θ₃₀ S1 hesabından sonra sayı olarak dondurulur ve sınamada aynen kullanılır.

### 2.2 Eşik geçiş anı (hücre)

- Dizi: hücrenin CU0 noktası ile geçerli ve aykırı olmayan noktaları, CU sırasında. Kapasite için v = q, direnç için v = y (eşik ln θ). Direnç dizisinde direnci geçersiz CU'lar bulunmaz; kapasite dizisinde kapasitesi geçerli bütün CU'lar bulunur.
- **Teyitli geçiş:** v_i ≥ eşik olan ve (i son nokta ya da v_{i+1} ≥ eşik) koşulunu sağlayan ilk i ≥ 1. Geçiş anı, (i−1, i) noktaları arasında zaman ekseninde doğrusal ara değerdir.
- **Zaman ekseni:** `gun` (birincil; takvim ve çevrim için ortak) ve `efc` (ikincil; yalnız çevrim koşulları).
- **Eşiğe ulaşmayan hücre:** sağdan sansürlüdür; sansür zamanı dizinin son noktasının zamanıdır.

### 2.3 Koşul düzeyi

- t_k = hücre geçiş anlarının ortancası; sansürlü hücre +∞ sayılır. Ortanca sonluysa (3 hücrenin en az 2'si ulaştıysa) koşul "ulaştı"dır.
- Ortanca sonsuzsa koşul sansürlüdür; alt sınırı L_k = ortanca(ulaşan hücrede geçiş anı, ulaşmayanda sansür zamanı). (Gerçek ortanca ≥ L_k.)

### 2.4 Uyum ölçüleri (kapasite ölçütlü t^Q ile direnç ölçütlü t^R arasında, koşullar üzerinde)

- **(a) İkisine de ulaşan koşullarda:** Spearman ρ ve Kendall τ_b; bootstrap (koşullar, B = 5000) %95 aralığı; koşul sayısı. Ayrıca ln(t^R/t^Q) dağılımı (ortalama, sd, en küçük, en büyük, |·| ortancası): direnç ölçütünün kapasite ölçütünden ne kadar önce/sonra dolduğu.
- **(b) Sansürle birlikte bütün koşullarda:** uyum indeksi C = uyumlu çift / karşılaştırılabilir çift. Bir çift (k, k′) bir ölçütte "sırası belli"dir: ikisi de ulaştıysa (t eşit değilse), ya da biri t anında ulaştı ve öbürü L > t ile sansürlüyse. Çift, iki ölçütte de sırası belliyse karşılaştırılabilirdir; sıralar aynıysa uyumludur. Karşılaştırılabilir çift sayısı ve toplam çift sayısı yazılır. C = 1 tam uyum, 0,5 rastgele.
- **(c) Sayım tablosu:** yalnız kapasite ölçütüne ulaşan, yalnız direnç ölçütüne ulaşan, ikisine de ulaşan, hiçbirine ulaşmayan koşul sayıları.
- **Gruplar:** bütün koşullar (`gun`); yalnız çevrim (`gun` ve `efc`); çevrim koşulları sıcaklığa göre ayrı ayrı yalnız betimsel (sayı azsa "yetersiz").
- **Yetersiz:** (a) için ikisine de ulaşan koşul sayısı < 10 ise; (b) için karşılaştırılabilir çift sayısı < 30 ise "yetersiz" yazılır.
- **Okuma kuralı:** "Aynı sıraya diziyor" denebilmesi için birincil eşik çiftinde (q ≥ 0,20 ile E1, `gun`, bütün koşullar) ρ'nun %95 aralığının alt ucu > 0,9 ve C > 0,9 olmalı. ρ aralığının üst ucu < 0,9 ise "aynı sıraya dizmiyor"; arada kalırsa "kısmen; kararsız" yazılır ve sayılar verilir. Bu sınır (0,9) bir yargıdır; ρ, τ ve C her durumda sayı olarak raporlanır.
