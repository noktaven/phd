# Seçim kuralı (S2 kestiricileri: tek eğri ve stres etkenli model)

Bu dosya çapraz doğrulamadan **önce** yazıldı; yazıldıktan sonra değiştirilmez. Yazılırken görülmüş olanlar: keşif çıktıları (`cikti/kesif/`), S1 ve S3 (eğitim) sonuçları (`cikti/s1/`, `cikti/s3_egitim/`). Hiçbir aday model henüz uydurulmadı, hiçbir CV çalıştırılmadı.

## 1. Hedef, veri, hata

- Hedef: y = ln(R25/R0) (`hazirla`, birincil ölçü R_1s@50, N1). Girdi: q (kapasite kaybı) ve koşulun tasarım satırı.
- Uydurmaya giren noktalar: `kullan` işaretli noktalar (cu > 0, geçerli, aykırı değil). CU0 girmez.
- Nokta hatası: e = ŷ − y (ln birimi; ≈ bağıl direnç hatası).
- **Puan (koşul c için):** q dilimleri 0,05 genişliğinde, (0; 0,05], (0,05; 0,10], … Birincil aralık q ∈ (0; 0,30] (6 dilim). E_c = dilimler üzerinde ortalama[ √(dilimdeki noktalarda e² ortalaması) ]; koşulun üç hücresinin noktaları dilimde birlikte alınır; yalnız koşulun noktası olan dilimler sayılır. Puan S = değerlendirilen koşullar üzerinde E_c ortalaması.
  - Neden bu aralık ve bu ağırlık: noktalar kayıp ekseninde eşit dağılmıyor (çevrim koşullarında dilim başına nokta 128–411 arasında, takvimde q < 0,10'da yüzlerce); dilim dengeli puan her 0,05'lik kayıp aralığına eşit söz verir. q > 0,30 hücrelerin uygulamadaki ömür sonu ölçütlerinin (≈ %20–30 kayıp) ötesidir, eğitimde koşul sayısı hızla düşer (0,30–0,50 dilimlerinde 30, 26, 18, 12 koşul) ve son CU'larda direnç ölçümü eksilir; bu yüzden q > 0,30 seçim puanına girmez, ayrı raporlanır.
- **Uydurma ağırlığı:** her noktanın ağırlığı 1/(kendi koşulunun kendi 0,05'lik dilimindeki kullanılan nokta sayısı); böylece her (koşul, dilim) hücresi eşit ağırlık taşır. Bütün q aralığı uydurmaya girer (q > 0,30 dahil; eğrinin derin bölgede de tanımlı kalması için).
- **Değerlendirilen koşullar:** yalnız çevrim koşulları (17–64), çünkü sınama koşullarının hepsi çevrimdir. Takvim koşulları yalnız "veri = hepsi" adaylarında uydurmaya girer ve hiç dışarıda bırakılmaz.

## 2. CV düzeni

Birim koşuldur; bir koşulun üç kopyası birlikte dışarıda kalır.

- **KD (koşul dışarıda):** 48 çevrim koşulu sırayla dışarıda; S_KD = 48 koşulun E_c ortalaması.
- **BAD (boşaltım akımı dışarıda):** iki kat. Kat A: şarj 0,33 C / boşaltım 0,33 C olan 12 koşul dışarıda; kat B: şarj 0,33 C / boşaltım 1 C olan 12 koşul dışarıda. Öbür bütün koşullar eğitimde. S_BAD = bu 24 koşulun E_c ortalaması.
  - Neden: sınama koşulları eğitimdekinden boşaltım yönünde ayrılıyor (WLTC, ortalama boşaltım akımı ızgara dışında), şarj akımı ise ızgarada. BAD, modelin "aynı şarj, başka boşaltım" aktarımını ölçer. KD ise tasarım ızgarasında ara değerdir.
- **Seçim puanı:** S = (S_KD + S_BAD)/2.
- **Yalnız bilgi için (seçime girmez):** akım çifti dışarıda (4 kat: 0,33/0,33; 0,33/1; 1/1; 1,67/1) ve sıcaklık dışarıda (4 kat) puanları; q ∈ (0,30; 0,50] aralığında KD puanı.
- CV hatası sınama hatasının kestirimi değildir (sınama koşulları eğitimde olmayan bir yük profiliyle yaşlandı); yalnız aday sıralamak için kullanılır.

## 3. Adaylar

Bütün adaylar katsayılarında doğrusaldır: ŷ = [a₀] + Σ_j φ_j(q)·(β_j0 + Σ_f β_jf·x_f). φ_j: q tabanı; x_f: tasarım özellikleri. Kapalı biçimli ağırlıklı (ridge) en küçük kareler.

**q tabanları:** P1 {q}; P2 {q, q²}; P3 {q, q², q³}; P4 {q, …, q⁴}; H3 {q, (q−0,15)₊, (q−0,30)₊}; H5 {q, (q−0,10)₊, (q−0,20)₊, (q−0,30)₊, (q−0,40)₊}.

**Sabit terim a₀:** yok / var (ortak; özelliklere bağlı değil). Gerekçe: CU0'dan sonra ilk CU'larda ≈ −0,017'lik düşüş (keşif k03).

### 3a. Tek eğri (özellik yok)

- Taban ∈ {P1, P2, P3, P4, H3, H5} × sabit ∈ {yok, var} × veri ∈ {çevrim (48 koşul), hepsi (64 koşul)} = 24 aday. Ridge yok.

### 3b. Stres etkenli model (yalnız çevrim koşullarıyla uydurulur)

Özellikler yalnız tasarım satırındaki sayılardan kurulur; `tur` ve `age_profile` kodları girdi değildir.

- Tk: sıcaklık kategorik (T = 10, 25, 40 kuklaları; başvuru 0 °C). Tn2: sıcaklık sayısal, t = T/40 ve t².
- cn: şarj akımı sayısal, (chg − 0,33)/1,34. ck: şarj akımı kategorik (chg = 1,0 ve 1,67 kuklaları; başvuru 0,33).
- W: pencere kuklaları, [soc_max = 100] ve [soc_min = 0].
- dn: boşaltım akımı sayısal, (dch − 0,33)/0,67; dch eğitim aralığına [0,33; 1,0] kırpılır.
- Tk×cn: sıcaklık kuklaları × cn.

Özellik kümeleri: M1 {Tk}; M2 {Tk, cn}; M3 {Tk, ck}; M4 {Tk, cn, W}; M5 {Tk, ck, W}; M6 {Tk, cn, W, dn}; M7 {Tk, ck, W, dn}; M8 {Tk, cn, W, Tk×cn}; M9 {Tk, cn, W, dn, Tk×cn}; M10 {Tn2, cn, W}; M11 {cn, W}; M12 {Tk, W}; M13 {Tk, cn, Tk×cn}.

- Taban ∈ {P1, P2, P3, H3} × sabit ∈ {yok, var} × küme ∈ {M1…M13} × λ ∈ {0; 0,001; 0,01; 0,1} = 416 aday.
- Ridge: en küçüklenen Σw_i(y_i − z_iβ)²/Σw_i + λ·Σ_j s_j²β_j²; ceza yalnız özellik katsayılarına (β_jf) uygulanır, taban katsayılarına (β_j0) ve a₀'a uygulanmaz; s_j² = sütunun ağırlıklı kare ortalaması (ölçekten bağımsız ceza). λ = 0'da en küçük normlu çözüm (`numpy.linalg.lstsq`).
- Parametre sayısı (yalınlık ölçüsü) = katsayı sayısı.

## 4. Seçim

Tek eğri ve stres modeli ayrı ayrı, aynı kuralla seçilir:

1. **Elenme:** bir katta katsayıları sonlu olmayan ya da çözümü hata veren aday elenir (kapalı biçim olduğu için yakınsama sorunu beklenmiyor; olursa aday elenir ve yazılır).
2. **Tekdüzelik denetimi (yalnız tasarım satırlarıyla, ölçüm olmadan):** bütün çevrim eğitim verisiyle uydurulan aday, 48 eğitim çevrim satırı ve 12 sınama tasarım satırı için q = 0; 0,01; …; 0,50 ızgarasında hesaplanır. Herhangi bir satırda ŷ, daha küçük q'daki en büyük değerinden 0,02'den fazla düşüyorsa (q ≥ 0,05 bölgesinde) aday elenir. Gerekçe: aynı hücrede direncin kayıpla belirgin biçimde azalması eğitimde görülmüyor; aralık dışında bozulan terim böyle yakalanır (GOREV 4.8).
3. **Bir-standart-hata kuralı:** kalan adaylar içinde en küçük S'li aday A* bulunur. SE = A*'ın KD'deki 48 koşul E_c değerinin standart sapması/√48. S ≤ S(A*) + SE olan adaylar "yakın" sayılır.
4. Yakın adaylar içinde **en az parametreli** olan seçilir; eşitlikte sırasıyla: daha büyük λ, taban sırası (P1, P2, H3, P3, P4, H5), sabit terimsiz olan, küme sırası (M1…M13), veri = hepsi.
5. Seçilen yapı bütün eğitim verisiyle (kendi veri tanımıyla) bir kez yeniden uydurulur; katsayılar dondurulur.

**Sınamaya girecek başka kestiriciler bu kuralla şöyle belirlenir (hepsi CV'den önce burada bildirildi):**

- **a (tek eğri):** 3a adayları içinden seçilen.
- **a2 (ikincil tek eğri):** a'nın seçilmeyen veri tanımıyla ("çevrim" seçildiyse "hepsi", ya da tersi) aynı taban ve sabit terim yapısı.
- **b (ana model):** 3b adayları içinden seçilen.
- **b2 (ikincil, akımsız model):** yalnız M1 ve M12 kümeleri (akım özelliği yok) içinden aynı kuralla seçilen. Gerekçe: yük profili değiştiğinde akım özellikleri en kuşkulu girdidir; b2 "sıcaklığa (ve pencereye) göre eğri" ara basamağıdır.
- Duyarlılık tanımları (D1…D6) için a ve b'nin **yapısı** aynen kullanılır, katsayılar o tanımın eğitim verisiyle yeniden uydurulur; yeniden seçim yapılmaz.

## 5. Aralık dışı girdiler (kestirimde)

- q < 0 ise 0'a; q, eğitimde çevrim koşullarında geçerli dirençle ulaşılan en büyük kayıptan (Q_EGITIM_MAX; dondurulan parametre) büyükse ona kırpılır; bu noktalar işaretlenir, özetlere girmez, ayrı raporlanır.
- dch eğitim aralığına [0,33; 1,0] kırpılır (kullanılıyorsa). Kategorik kodlanan değişkenlerde (T; ck seçilirse chg; pencere kuklaları) eğitimde olmayan bir değer gelirse kestirim yapılmaz, betik durur.
- `tur`, `age_profile`, `dch_olcum`, `age_soc` hiçbir adayda girdi değildir.

## 6. Tohum ve saklama

- CV belirlenimcidir (rastgele bölme yok). Rastgelelik gereken her yerde tohum 20261120.
- Bütün adayların bütün puanları `cikti/cv/` altında saklanır. Aday eklenirse bu dosya değiştirilmez; gerekçesi günlüğe yazılır, yeni tur ayrı adla saklanır ve bu kural aynen uygulanır.
