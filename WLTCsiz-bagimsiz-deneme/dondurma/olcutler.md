# Ölçütler — sınama kısmı (S2 ve S3'ün sınama kısmı)

Bu dosya sınama hesabından **önce** yazıldı; sınama ölçümleri bu oturumda hiç görülmedi. Yazıldıktan sonra değiştirilmez; değişiklik gerekirse yeni adla yeni sürüm yazılır.
Yazılırken görülmüş olanlar: eğitim keşfi, S1 ve S3 (eğitim) sonuçları, CV (tur1 hatalı, tur2 geçerli; `cikti/cv/`), sınama tasarım satırları için ölçümsüz kestirim eğrileri (`cikti/kesif/k06/`), eğitimde kopya tabanı ve sınır kalibrasyonu (`cikti/kalibrasyon/`).

## 0. Ortak tanımlar

- **Ön işleme:** `ortak.hazirla`; eğitimle aynı işlev, aynı sabitler; sınama verisine kendiliğinden uygulanır. Birincil ölçü R_1s@50, sıcaklık düzeltmeli, N1 normalizasyonu. Kurallar `olcutler_egitim.md` 0. bölümdeki gibidir.
- **Nokta:** bir sınama hücresinin `kullan` işaretli bir CU'su (cu > 0, direnç geçerli, aykırı değil). CU0 hataya girmez.
- **Nokta hatası:** e = ŷ − y; y = ln(R25/R0) ölçülen, ŷ kestirilen. ln birimi (|e| ≈ bağıl direnç hatası).
- **Kestirim girdileri:** tasarım satırı; hücrenin CU0 direnci ve kapasitesi; her CU'nun kapasitesi (q), `gun`, `efc`. Kopya tabanı dışında hiçbir kestirici sınama hücrelerinin CU0 sonrası direncini kullanmaz.
- **Kayıp ekseni dışı:** q > Q_EGITIM_MAX (eğitimde çevrim koşullarında geçerli dirençle ulaşılan en büyük kayıp; `parametreler.json`) olan noktalar hiçbir özete girmez; sayıları ve hataları ayrı tabloda verilir.
- **Tohum:** 20261120. **Bootstrap:** koşullar yeniden örneklenir (koşulun bütün noktaları birlikte), B = 10 000, yüzdelik aralık.
- CV hatası sınama hatasının kestirimi değildir; sınama koşulları eğitimde olmayan bir yük profiliyle yaşlandı.

## 1. S2 — hata tanımı ve toplama sırası

1. **Dilim:** q dilimleri 0,05 genişliğinde: (0; 0,05], (0,05; 0,10], …
2. **Koşul × dilim:** RMSE_{c,d} = √(dilimdeki noktalarda e² ortalaması); koşulun hücreleri birlikte. Yan_{c,d} = e ortalaması.
3. **Koşul:** E_c = koşulun noktası bulunan dilimlerde RMSE_{c,d} ortalaması; Yan_c aynı biçimde. Aralıklar:
   - **birincil aralık** q ∈ (0; 0,30] (6 dilim);
   - derin aralık q ∈ (0,30; 0,50] (4 dilim);
   - bütün aralık q ∈ (0; Q_EGITIM_MAX].
4. **Koşullar arası:** Ē = E_c ortalaması (koşullar eşit ağırlıklı), %95 bootstrap aralığı.

Bu puan, her 0,05'lik kayıp aralığına ve her koşula eşit söz verir; noktalar kayıp ekseninde eşit dağılmadığı için düz nokta ortalaması kullanılmaz (ikincil olarak verilir).

### 1.1 Kopya tabanı (d)

Bir sınama hücresinin her noktası, **aynı koşulun öbür kopyalarının** ölçülen eğrilerinden kestirilir: her öbür kopyanın eğrisinde (CU0 ve kullanılan noktalar) q ekseninde ln oran üzerinde doğrusal ara değer; noktayı kapsayan kopyaların ortalaması. Dış değer yok; hiçbir öbür kopya kapsamıyorsa taban değeri yoktur (sayısı raporlanır). Bu, ikiz kestiricisiyle aynı ara değer yöntemidir; yalnız eğrilerin kaynağı farklıdır.

Taban, ölçüm saçılımının ve kopya değişkenliğinin belirlediği düzeydir; kesin bir alt sınır değildir (iki gürültülü eğrinin ortalamasını kullandığı için düzgün bir kestirici biraz altına inebilir). Eğitimde değeri (çevrim koşulları, birincil aralık): `cikti/kalibrasyon/egitim_puanlar.csv`.

### 1.2 Eşdeğerlik sınırı δ

- **δ = 0,010** (ln birimi; ≈ %1 direnç).
- "Kestirici tabana ulaştı": (E_c(kestirici) − E_c(taban)) ortalamasının, ortak destekte, %95 aralığının üst ucu < δ. "Tabandan uzak": alt ucu > δ. Arada: "kararsız".
- **Ayırt edicilik denemesi (eğitim, `cikti/kalibrasyon/egitim_delta_ayirt_edicilik.csv`):** eğitim çevrim koşullarından 12'lik rastgele alt örneklerde (1000 kez), kötü olduğu bilinen kestiriciler δ = 0,010 ile "tabana ulaştı" çıkmıyor: "değişim yok" (ŷ = 0) hiç; ters sıcaklıkla çalıştırılan model hiç; S1'e göre q ≥ 0,20'de sistematik hatalı olan tek eğri ≈ %0,2. δ = 0,020'de tek eğri alt örneklerin ≈ %14'ünde içeride kalıyor (gevşek); δ = 0,015'te ≈ %3. Bu yüzden 0,010 seçildi. Bedeli: 12 koşulla "kararsız" sonucu sık beklenir (eğitimde CV'li model alt örneklerin ≈ %44'ünde "ulaştı", gerisinde "kararsız").

### 1.3 Birincil çözümleme ve karar kuralı

**Tek birincil çözümleme:** CU noktaları, dilim dengeli E_c, birincil aralık (0; 0,30], R_1s@50, N1, aykırılar dışarıda. Aynı karşılaştırmanın öbür yolu (eşit kayıp düzeyleri) ikincildir.

Üç birincil karşılaştırma (A − B; eksi değer A lehine):

- **K1:** model (b) − tek eğri (a)
- **K2:** ikiz (c) − tek eğri (a)
- **K3:** model (b) − ikiz (c)

Her karşılaştırma **ortak destekte** yapılır: iki kestiricinin de kestirim verdiği noktalar (ikiz, ikizin ulaştığı en büyük kaybın ötesinde kestirim vermez). Koşul farkı D_c = E_c(A) − E_c(B); istatistik D_c ortalaması. Ortak destek dışında kalan nokta ve koşul sayısı yazılır.

- **Çoklu karşılaştırma:** Bonferroni, üç karşılaştırma; aralık düzeyi 1 − 0,05/3 = %98,33.
- **"A daha iyi":** aralığın üst ucu < 0. **"B daha iyi":** alt ucu > 0.
- **"Eşdeğer":** aralık bütünüyle (−δ; +δ) içinde ve sıfırı içeriyor.
- **Kararsız:** yukarıdakilerin hiçbiri. Bu durumda şu yazılır: "12 koşulla fark gösterilemedi, eşdeğerlik de gösterilemedi"; nokta kestirimi, aralık, A'nın daha iyi olduğu koşul sayısı ve tam sayımlı işaret-çevirme p değeri verilir; yön hakkında hüküm kurulmaz. (Eğitim CV'sindeki K1 farkı büyüklüğünde bir fark, 12 koşulluk alt örneklerin yalnız ≈ %43'ünde "A daha iyi" kararı veriyordu; kararsız sonuç şaşırtıcı olmaz ve "fark yok" diye okunmaz.)
- **Yetersiz:** ortak destekte 6'dan az koşul kalırsa karar verilmez.
- Hepsi kopya tabanına göre okunur: her kestirici için (kestirici − taban) farkı ve 1.2'deki okuma birlikte verilir.

### 1.4 İkincil çözümlemeler (karar verilmez; sayılar ve %95 aralıklar verilir)

1. **Dilim tablosu:** her kestirici için 0,05'lik dilimlerde ve 0,10'luk aralıklarda [(0; 0,10], (0,10; 0,20], (0,20; 0,30], (0,30; 0,40], (0,40; 0,50]] koşullar üzerinde ortalama RMSE ve yan; kestirici − taban ve K1–K3 farkları (ortak destek). Bir dilimde/aralıkta 6'dan az koşul varsa "yetersiz" yazılır.
2. **Derin aralık** (0,30; 0,50] ve **bütün aralık** için 1.3'teki tablo.
3. **Eşit kayıp düzeyleri:** q* ∈ {0,05; …; 0,40}; ölçülen değer hücre eğrisinde ara değerle (boşluk ≤ 0,10; S1'deki kural), kestirim q*'da. Düzey başına koşullar üzerinde ortalama RMSE ve yan; < 6 koşul "yetersiz".
4. **Düz nokta ortalaması:** koşul içinde bütün noktaların RMSE'si (dilimsiz), koşullar üzerinde ortalama.
5. **Alt gruplar (betimsel):** şarj akımı 0,33 C (8 koşul) / 1,67 C (4 koşul; bu şarj–boşaltım birleşimi eğitimde yok); sıcaklık (4 × 3 koşul); pencere; ikizin kapsadığı / kapsamadığı noktalar (tek eğri ve model için).
6. **İkincil kestiriciler:** a2, b2, c2 ve "değişim yok" için 1.3 tablosu; b2 − a ve b − b2 farkları.
7. **Duyarlılık:** (i) aykırı işaretli noktalar dahil; (ii) ikizde yalnız boşluk ≤ 0,10 olan kestirimler; (iii) ikizde en az 2 kopyanın katıldığı kestirimler; (iv) D1–D6 tanımları (her biri için a, b, c, d ve K1–K3; yapılar aynı, katsayılar o tanımın eğitim verisiyle uydurulmuş ve dondurulmuş).

## 2. S3 (sınama) — direnç ölçütlü ömür sonu

Eşikler, teyitli geçiş, sansür, koşul ortancası ve uyum ölçüleri `olcutler_egitim.md` 2. bölümdeki gibidir; eşik sayıları `parametreler.json` içindedir (θ₂₀, θ₃₀ eğitimden; sabit 1,5).

- **Birincil:** direnç ölçütü E1 (θ₂₀), zaman ekseni `gun`. İkincil: E2 (θ₃₀), E3 (1,5); eksen `efc`.
- **Ölçülen geçiş:** hücrenin ölçülen y dizisinde (CU0 + kullanılan noktalar).
- **Kestirilen geçiş:** aynı CU'larda (aynı destek) kestirilen ŷ dizisinde (CU0'da ŷ = 0); aynı teyitli geçiş kuralı. Tek eğri için bu, kapasite kaybının sabit bir değeri aşmasıyla aynıdır: "kapasite kaybı direnç ölçütünün yerine geçer" kabulünün kendisi.
- **Hücre sınıfları:** (i) ikisi de ulaştı → ε = ln(t̂/t); (ii) ölçülen ulaştı, kestirilen ulaşmadı ("kaçırıldı"); (iii) kestirilen ulaştı, ölçülen ulaşmadı ("erken alarm"); (iv) ikisi de ulaşmadı; (v) kapsam dışı: kestiricinin destekteki bazı CU'larda kestirimi yok (ikiz) ve bulunan kestirimlerde geçiş yok.
- **Özet (kestirici başına):** sınıf sayıları; (i) sınıfındaki hücrelerde koşul ortalaması ε ve |ε| → koşullar üzerinde ortalama, %95 bootstrap aralığı. Böyle koşul sayısı < 6 ise "yetersiz".
- **Sıra uyumu:** koşul düzeyinde (ortanca kuralı) ölçülen t_k ile kestirilen t̂_k arasında Spearman ρ, Kendall τ (ikisine de ulaşan koşullar; < 6 ise "yetersiz"; bootstrap B = 5000) ve sansürlü uyum indeksi C (karşılaştırılabilir çift < 15 ise "yetersiz").
- **Sınamada ölçülen iki ölçütün birbirine uyumu:** q ≥ 0,20 ile E1 (ve ikincil çiftler) için eğitimdeki tablonun aynısı (ρ, τ, C, ln(t_R/t_Q) dağılımı, sayım tablosu); 12 koşulla (a) için alt sınır 6 koşul, (b) için 15 çift.
- **Karşılaştırmalar (S3):** koşul ortalaması |ε| farkı, K1–K3 çiftleri için, iki kestiricinin de (i) sınıfında hücresi olan koşullarda; Bonferroni %98,33 aralık; 1.3'teki karar sözcükleri; < 6 koşul "yetersiz". Bunlar ikincildir (S2'nin birincil kararını değiştirmez).
- **Eşiğe ulaşmayan hücreler:** sağdan sansürlüdür; ε hesabına girmez, sınıf sayılarında ve C'de yer alır.
- **Okuma:** "Kestiricinin sırası ölçülenle uyuşuyor" denebilmesi için C > 0,9 ve ρ'nun %95 aralığının alt ucu > 0,9; ρ aralığının üst ucu < 0,9 ise "uyuşmuyor"; arada "kısmen; kararsız". 12 koşulla aralığın geniş çıkması beklenir; sayılar her durumda verilir.

## 3. Raporlama

- Betik bütün tabloları `cikti_klasoru` altına CSV olarak ve bir metin raporu olarak yazar; ön işleme günlüğü (dışlanan hücre ve ölçümler, nedenleriyle) ayrı dosyadır.
- Olumsuz ya da beklenmeyen sonuç (model tek eğriden iyi değil, ikiz tabandan uzak, sıra uyuşmuyor vb.) aynı tablolarla, aynı açıklıkla yazılır.
- Sınamadan sonra eklenen her çözümleme "sonradan" diye işaretlenir.
