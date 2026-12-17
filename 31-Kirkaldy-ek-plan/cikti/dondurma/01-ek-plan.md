# İkinci çalışma: ek çözümleme planı (stres etkenli model, direnç ölçütlü ömür sonu)

Ana plan: `28-Kirkaldy-cozumleme-plani\cozumleme-plani.md` (sabit kopyasının SHA-256'sı `cc732398afd509313bbaebca05a308dc65de78848e963a390ff0d0bad4fab189`). Bu belgede "ana plan 4.1" gibi göndermeler o belgenin bölümleridir. Yazarın kararları: `Kararlar.md` 40, 42, 45 ve 46.

## 0. Belgenin yeri

- Bu belge ana planı değiştirmez; ona ekler. Ana planın 8.7'si gereği, stres etkenli model ile direnç ölçütlü ömür sonu ancak planları tek çalıştırmadan önce sabitlenip dış kayda konursa ön kayıtlı sayılır. Bu belge o plandır.
- Belge direnç değerleri hesaplanmadan ve görülmeden yazıldı. Ana plan sabitlendikten sonra ölçüm dosyası açılmadı, yeni bir sayım ya da ön denetim yapılmadı. Bu belge sabitlenmeden önce çözümleme kodu yazıldı: veri okuma katmanı, biçim ön denetimi betiği, sahte veri üreteci, A, B ve D'nin işlevleri bu belgenin denetimi sürerken; C'nin kodu 2. tur düzeltmelerinden sonra. Kod yalnız sahte veriyle çalıştırıldı ve bağımsız bir denetçiye okutuldu (`32-Kirkaldy-cozumleme\cikti\kod_denetimi.md`). Gerçek veride hiçbir kod çalıştırılmadı. Bu belgeyi yazarken görülenler ana planın 0. bölümündekilerle aynıdır; ek olarak birinci makalenin model uydurma ve ömür sonu betikleri okundu (`04-Direnc-modeli\betik\ortak.py`, `02-Plan-denetimi\betik\d1_direnc_eol.py`) ve birinci makalenin 2.4, 3.3 ve 3.4 bölümleri yeniden okundu. Planı yazan oturum birinci makalenin sonuçlarını biliyor.
- Bağımsız denetim ve yanıtı: `cikti\ek_plan_denetimi.md`, `cikti\ek_plan_denetimi_yanit.md`. Denetimden sonra SHA-256 ile sabitlenir ve dış kayda konur. Sabitlendikten sonra değiştirilmez; sapma kuralı ana planın 0. bölümündeki gibidir.
- Ek planın hesapları ana planın tek çalıştırmasının içinde, ana planın hesaplarından sonra yapılır. Ana planın 8. bölümü (kod, denetim, dış kayıt, biçim ön denetimi, tek çalıştırma, çıktının yayımlanması) bu belgenin hesapları için de aynen geçerlidir.
- **Tanımsız ile hata ayrımı.** "Tanımsız", bu belgede ya da ana planda adı geçen bir durumdur (2.3'teki atılan başlangıç ve tanımsız uydurma, sonlu olmayan tahmin, boş dilim, eşiğe ulaşmayan hücre, en az koşul sayısının tutmaması). Paydası 0 olan oran tanımsızdır. Bir kural atlamayı ya da dışarıda bırakmayı açıkça söylemedikçe, tanımsız bir niceliğe dayanan her nicelik de tanımsızdır; çıktıya "tanımsız" diye yazılır ve sayılır; karar kuralları tanımsızlığı adıyla ele alır. Tanımsızlık ana planın 8.4'ü anlamında hata değildir ve çalıştırmayı durdurmaz. Hata, bu durumların dışında kalan her istisnadır; hata olursa çalıştırma ana planın 8.4'üne göre durur ve hiçbir çıktı yazılmaz.
- Bu belgenin kararları ana planın 9. bölümündeki okuma tablolarına girmez; ayrı adlarla yazılır (5. bölüm).

## 1. Sorular ve kapsam

**Soru C (birinci makalenin stres etkenli modelinin karşılığı).** Koşul değişkenleriyle ölçeklenen tek taban eğrisi, kurulmasında kullanılmayan koşullarda, koşul terimi olmayan aynı taban eğrisinden daha az hata veriyor mu? Koşul katsayılarının işareti birinci makaledekiyle aynı yönde mi?

**Soru D (direnç ölçütlü ömür sonu).** Direncin 1,25 R0 ve 1,5 R0'a ulaştığı kapasite kaybı koşula göre eş hücre saçılımından daha çok değişiyor mu?

**Betimsel ekler** (`Kararlar.md` 45'in iki kaleminin yanında, karar verilmeyen eklemeler; sabit akımlı koşulla kestirim için madde 46): sabit akımlı koşullardan sürüş profiline model kestirimi ve aynı pencere ile sıcaklıktaki sabit akımlı koşulla kestirim (2.7); 0,1 s direnci (S3; 4. bölüm).

**Kapsam dışı (bu veride yapılmayacak ya da sonraki tur):** model ailesi içinde seçim kuralı; iki yollu model; zamana ya da yük geçişine bağlı terimler; direnç ömür sonuna kadar geçen süre; zaman ölçeği ayrıştırması; yük altındaki darbeler (PUL); bozunma modu sütunları; Stroebl 2024 verisi. Bunlardan biri tek çalıştırmadan sonra yapılırsa "sonradan" etiketi taşır.

## 2. Çözümleme C: stres etkenli model

### 2.1 Noktalar ve koşul değişkenleri

- Uydurma noktaları: her hücrenin set 0 dışındaki, x'i ve z'si tanımlı uzun testleri (ana plan 3.1–3.7). x ≤ 0 olan noktalar da uydurmaya girer. R0'ı tanımsız hücre yoktur (ana plan 3.7'ye göre düşer). Noktaların sırası her yerde: koşul (ana plan 8.5'teki sıra), hücre harfi, set numarası.
- Koşul değişkenleri (koşulun bütün noktalarında aynı):
  - u = 1000 · (1/298,15 − 1/(T + 273,15)); T yaşlanma sıcaklığı (°C; 10, 25, 40). 25 °C'de u = 0. Birinci makaledeki tanım (`04-Direnc-modeli\betik\ortak.py`, koşul değişkenlerini kuran işlevin satır 51'i; `TREF` satır 13).
  - h100 = 1, yaşlanma penceresinin üst sınırı %100 SOC ise (deney 3, 4, 5); değilse 0 (deney 1; 2,2).
  - d0 = 1, pencerenin alt sınırı %0 SOC ise (deney 1, 4, 5); değilse 0 (deney 2,2; 3).
- Şarj hızı bütün deneylerde 0,3C olduğu için birinci makalenin şarj hızı terimi bu veride kurulamaz ve modelde yoktur.

### 2.2 Modeller

Taban eğrisi birinci makalenin f_ED'sidir (`ortak.py`, `f_deger()` satır 65–81, `fED` dalı satır 78–80):

f(x; a, ℓ, d) = a · [x − s · (1 − e^{−x/s})] − d · (1 − e^{−x/0,01}),  s = e^ℓ.

Bütün modeller z = f(x) · exp(g) biçimindedir (`ortak.py`, `Model.tahmin()` satır 138–171, B ailesi dalı satır 145–147):

| Model | g | Parametre |
|---|---|---|
| M0 (tek eğri) | 0 | a, ℓ, d (3) |
| M1 | β_T · u | 4 |
| **M2 (ana)** | β_T · u + β_V · h100 + β_D · d0 | 6 |
| M3 | β_T · u + γ_1 · 1[deney 1] + γ_2 · 1[deney 2,2] + γ_3 · 1[deney 3] + γ_4 · 1[deney 4] | 8 |

M2, birinci makalenin Eq. (1)'inin bu veriye aktarımıdır (şarj hızı terimi olmadan). M2'de deney 4 ile deney 5'in aynı sıcaklıktaki koşulları aynı tahmini alır. M3'te başvuru deney 5'tir. Karar yalnız M2 ile M0 arasında verilir; M1 ve M3 betimseldir. Model seçimi yapılmaz.

### 2.3 Uydurma

- Ağırlıksız en küçük kareler, z üzerinde, verilen eğitim hücrelerinin uydurma noktalarında (birinci makaledeki gibi; `ortak.py`, `uydur()` satır 215–230): `scipy.optimize.least_squares(artık, θ0, method="trf", x_scale="jac", max_nfev=4000)`; sınır (bounds) yok; öbür seçenekler varsayılan. Artık vektörü ẑ − z, noktalar 2.1'deki sırayla. Artık, her başlangıçta çağrıdan önce bir kez hesaplanır: uzunluğu nokta sayısına eşit değilse hatadır (0. bölüm); bir öğesi sonlu değilse o başlangıç atılır.
- Parametre sırası: (a, ℓ, d, sonra g'nin katsayıları tablodaki sırayla). Her uydurmada aynı dört başlangıç, bu sırayla; her birinde g'nin katsayıları 0; başka bir uydurmanın çözümü başlangıç yapılmaz:
  1. (2,0; ln 0,07; 0) (birinci makalenin başlangıcı; `ortak.py`, `F_INIT` satır 85–86)
  2. (1,0; ln 0,02; 0)
  3. (4,0; ln 0,2; 0)
  4. (2,0; ln 0,07; 0,05)
- numpy'nin hata durumu varsayılandır; uyarılar istisnaya çevrilmez (uyarı metni çıktıya yazılmaz). Bir başlangıç şu iki durumda atılır: `least_squares` çağrısı `ValueError`, `FloatingPointError`, `OverflowError` ya da `numpy.linalg.LinAlgError` verirse; ya da sonuç artıklarından biri sonlu değilse. Başka türden bir istisna hatadır (0. bölüm). Kalanlardan maliyeti (`cost`) en küçük olan alınır; eşitlikte sıradaki ilk. Çözücünün yakınsama bayrağına (`success`, `status`) bakılmaz; `max_nfev`'e ulaşan sonuç da geçerlidir (birinci makaledeki gibi). Dört başlangıcın hepsi atılırsa o uydurma tanımsızdır.
- Eğitim noktası sayısı parametre sayısından azsa uydurma tanımsızdır.
- Tanılar (betimsel; ölçü ve model başına, o ölçüyle yapılan bütün uydurmalar üzerinden toplam): uydurma sayısı, tanımsız uydurma sayısı, atılan başlangıç sayısı, seçilen çözümü `max_nfev`'e ulaşmış uydurma sayısı ve atılmayan başlangıçların en büyük maliyetinin en küçüğüne oranı 1,001'i aşan uydurma sayısı.

### 2.4 C1: dışarıda tutulan koşullarda model ile tek eğri

- Koşul dışarıda bırakarak (15 kat): her katta model öbür 14 koşulun uydurma noktalarına uydurulur; dışarıda tutulan koşulun uydurma noktaları tahmin edilir. Hata e = exp(z − ẑ) − 1.
- Ortak küme: dışarıda tutulan koşulun, eş hücre tabanında k ≥ 2 olan uydurma noktaları (k: ana plan 5.3; bu x > 0 gerektirir). Küme modele bağlı değildir. Dilimler ana plan 5.5'teki gibi: x ≤ 0,10; 0,10 < x ≤ 0,20; x > 0,20.
- RMSE_s(M) = 100 · √ort(e²), dilimin ortak kümedeki noktaları üzerinden (nokta ağırlıklı). Puan S(M) = üç dilimin RMSE'lerinin ortalaması. Bir dilimde ortak kümeden nokta yoksa, bir katta M'nin uydurması tanımsızsa ya da ortak kümedeki bir noktada M'nin tahmini ya da hatası sonlu değilse S(M) tanımsızdır.
- Karar istatistiği Λ = ln[S(M2) / S(M0)]; S(M0) ya da S(M2) tanımsızsa Λ tanımsızdır.
- Aralık: koşul jackknife'ı. 15 koşuldan her biri bir kez veriden tümüyle çıkarılır; kalan 14 koşulla koşul dışarıda bırakma (14 kat) M0 ve M2 için baştan yapılır; ortak küme ve eş hücre tabanındaki k kalan koşullardan yeniden kurulur; Λ_(−c) hesaplanır. Λ̄ bunların ortalaması; SE = √[(14/15) · Σ_c (Λ_(−c) − Λ̄)²]; %95 aralık Λ ± t_{0,975; 14} · SE. Bir ölçüde bütün hücreleri düşen bir koşul varsa (ana plan 3.7) kalan K koşulla aynı formül (K − 1)/K ve t_{0,975; K − 1} ile uygulanır; 2.5'te de böyle.
- Karar: üst sınır < 0 → "model tek eğriden iyi"; alt sınır > 0 → "model tek eğriden kötü"; öbür durumlarda "karar yok". Λ ya da bir Λ_(−c) tanımsızsa karar "sınanamadı"dır; tanımlı olanlar betimsel verilir.
- Betimsel (hepsi koşul dışarıda bırakarak ve ortak kümede, ayrıca belirtilmedikçe):
  1. M0–M3 için dilim RMSE'leri ve S; eş hücre tabanı F_s (ana plan 5.3) ve RMSE_s / F_s; koşul başına RMSE (koşulun ortak kümedeki noktaları, dilimsiz).
  2. Kayıp ekseninde dışa uzatma: ortak kümede x'i kendi katının eğitim noktalarının en büyük x'ini aşan nokta sayısı, dilime göre; 15 katlı ana tur için ve her jackknife yinelemesi için ayrı ayrı. Yalnız ana tur için, bu noktalar çıkarılarak S(M0), S(M2) ve Λ (aralıksız).
  3. Koşul başına d_c = ln[RMSE_c(M2) / RMSE_c(M0)] (ortak kümeye en az bir nokta veren koşullar; K_d tanesi): d_c < 0 olan koşul sayısı, ortanca d_c ve işaret değiştirme sınamasının tek yönlü p'si. p, 2^{K_d} işaret dizisinin hepsi sayılarak bulunur: ortalaması gözlenen ortalamadan (1e-12 payla) büyük olmayan dizilerin oranı. Karara girmez.
  4. Sıcaklık dışarıda bırakarak (3 kat; ortak küme aynı kural, k bütün veriden) M0–M3 için dilim RMSE'leri ve S. Bu katlarda β_T iki sıcaklıktan belirlenir ve üçüncüye uzatılır.
  5. Bütün veriye uydurulmuş M0–M3'ün uydurma noktalarındaki RMSE'si (bütün uydurma noktaları, dilimsiz).
  6. Ana planın düzey ortalaması eğrisinin (B1), M0'ın ve M2'nin dilim RMSE'leri, C1'in ortak kümesi ile B1'in ortak kümesinin kesişiminde.

### 2.5 C2: katsayıların işareti

- M2 bütün veriye (15 koşul) uydurulur: β_T, β_V, β_D. Bu uydurma tanımsızsa üç katsayının kararı "sınanamadı"dır.
- Aralık: koşul jackknife'ı. Her koşul bir kez çıkarılarak M2 yeniden uydurulur; her katsayı için SE ve %95 aralık 2.4'teki formülle (t_{0,975; 14}). Bir yinelemenin uydurması tanımsızsa üç katsayının kararı da "sınanamadı"dır.
- Her katsayı için okuma: aralığın tamamı > 0 → "artı"; tamamı < 0 → "eksi"; öbür durumda "sıfırdan ayrılamadı".
- Yanında verilenler: çarpanlar exp(β_T · u(10 °C)), exp(β_T · u(40 °C)), exp(β_V), exp(β_D); çarpanın aralığı, katsayı aralığının iki ucunun dönüşümüdür ve küçük olan alt sınır yazılır (u(10 °C) < 0 olduğu için uçlar yer değiştirir). Görünür etkinleşme enerjisi 1000 · β_T · 8,314 J mol⁻¹ (birinci makaledeki gibi, tepkime engeli diye okunmadan). a, s, d aralıksız verilir.
- Betimsel: M1 ve M3'ün bütün veriye uydurulmuş katsayıları (aralıksız); M2'nin her deney bir kez çıkarılarak (5 uydurma) elde edilen β_T, β_V, β_D'si; sıcaklık dışarıda bırakma katlarındaki (2.4, madde 4) M2 katsayıları.

### 2.6 Bilinen bir özellik

Bu veride her hücrenin set 0'dan sonraki ilk uzun testi 2. settedir. f_ED'nin ikinci terimi (x_d = 0,01) x ≥ 0,05 için sabite çok yakındır (1 − e^{−5} ≈ 0,993); bu terim burada erken direnç düşüşünün biçimini değil, yaklaşık bir sabit kaymayı temsil eder. Biçim, aktarımın birinci makaleyle aynı kalması için değiştirilmedi.

### 2.7 Betimsel: sabit akımlı koşullardan sürüş profiline

Ana planın B2'sinin (5.6) devamıdır; aralık ve karar yoktur. Eğitim deney 1; 2,2; 3 ve 5 (12 koşul); sınama deney 4'ün üç koşulunun uydurma noktaları.

- M0 ve M2, 12 eğitim koşuluna uydurulur ve deney 4 noktalarını tahmin eder.
- Aynı pencere ve sıcaklıktaki sabit akımlı koşul (deney 5): deney 4'ün bir koşulundaki nokta (kayıp x), deney 5'in aynı sıcaklıktaki koşulunun hücrelerinin aynı x'teki z değerlerinin ortalamasıyla tahmin edilir (her hücrede ana plan 4.1'in aradeğerlemesi; x'e ulaşmayan hücre atlanır; hiçbiri ulaşmıyorsa ya da x ≤ 0 ise tahmin tanımsızdır). Uydurulan parametre yoktur.
- İki küme: (a) k ≥ 2 olan deney 4 noktaları: M0 ve M2; (b) bunlardan deney 5 kestirimi tanımlı olanlar: M0, M2 ve deney 5 kestirimi. Ayrıca her iki kümenin ana planın B2 ortak kümesiyle kesişiminde, B2 eğrisi aynı kestiricilerle (M0, M2; (b)'de deney 5 kestirimi de) yan yana verilir. Her kümede dilim ve koşul başına RMSE, F_s ve nokta sayıları; (b)'de nokta başına katkı veren deney 5 hücre sayısının dağılımı; (a)'da olup (b)'de olmayan nokta sayısı, dilime göre.
- Bu bir aktarım sınaması değildir ve birinci makalenin eşleşen sabit akım (ikiz) sonucunun yinelenmesi ya da çelişmesi diye okunmaz: deney 4'ün ortalama akımı (bütün profilde 0,18C) deney 5'inkinden (1C) farklıdır (`Kararlar.md` 40 ve 46); veri sahiplerinin sürüş profili ile sabit akım arasındaki farka dair nitel cümlesi önceden biliniyordu (ana plan 0. bölüm); üç koşul vardır; deney 4'te hücre başına 5, deney 5'te 8 uzun test bulunur; ön denetime göre deney 4'ün 10 °C koşulu %30'u geçerken deney 5'in 10 °C koşulu %20 sınıfında kalır, yani en yüksek kayıplı noktalar (b) kümesinden düşer. Sonuç bu kayıtlarla ve yalnız betimsel olarak yazılır.

## 3. Çözümleme D: direnç ölçütlü ömür sonu

### 3.1 Eşiğe ulaşılan kayıp

- Hücrenin x'i ve z'si tanımlı uzun testleri set sırasıyla dizilir (set 0 dahil: x = 0, z = 0; z'si tanımsız testler ana plan 4.1'deki gibi atlanır): (x_j, z_j), j = 0, 1, ….
- Kümülatif en büyük: z̃_j = max_{i ≤ j} z_i (birinci makaledeki gibi; `02-Plan-denetimi\betik\d1_direnc_eol.py`, hücre döngüsü satır 18–31, kümülatif en büyük satır 19).
- Eşik θ ∈ {1,25; 1,5}. z̃_j ≥ ln θ − 1e-12 olan ilk j (j ≥ 1) için: z̃_j > z̃_{j−1} ise w = (ln θ − z̃_{j−1}) / (z̃_j − z̃_{j−1}), değilse w = 1; w, [0, 1] aralığına kırpılır; x_θ = x_{j−1} + w · (x_j − x_{j−1}) (aynı betik, satır 26–31). Böyle bir j yoksa hücre eşiğe ulaşmamıştır (sansürlü).
- Bir θ'ya en az iki hücresi ulaşan koşullar o θ'ya girer; yalnız ulaşan hücreler kullanılır. K_θ giren koşul sayısı.

### 3.2 D1: koşula bağlılık

- İstatistik ve sınama ana plan 4.4'teki permütasyon F sınamasıdır; z(L) yerine x_θ kullanılır (koşulların hücre sayıları korunur; 10 000 permütasyon; p = (1 + sayı) / 10 001).
- Birincil eşik θ*: K_{1,5} ≥ 4 ise 1,5; değilse K_{1,25} ≥ 4 ise 1,25; ikisi de değilse karar "sınanamadı". θ* yalnız eşiğe ulaşan hücre sayılarından belirlenir.
- Karar (θ*, düzeltmesiz α = 0,05): p < 0,05 → "direnç ölçütlü ömür sonunun kaybı koşula bağlı: gösterildi"; değilse "gösterilmedi".
- Öbür eşik, K_θ ≥ 4 ise, p'siyle birlikte ikincil olarak verilir; karara girmez.
- Rastgelelik: `np.random.default_rng([20261122, 5, m, l])`; m ana plan 8.5'teki ölçü sırası (S3 için 3); l: θ = 1,25 için 0, 1,5 için 1. Koşul ve hücre sırası ana plan 8.5'teki gibi.

### 3.3 Betimsel

Her θ için:
- Ulaşan ve sansürlü hücre sayıları; sansürlü hücrelerin ulaştığı en büyük x'in ortancası ve en büyüğü. Giren her koşul için sansürlü hücre sayısı; her hücrenin ulaştığı en büyük x (3.1'in dizisinde).
- Giren koşulların ortalama x_θ'sı (x̄_θ,c) ve hücre sayısı; en küçük ve en büyük x̄_θ,c; koşul ortalamalarının standart sapması (payda K_θ − 1); eş hücre standart sapması, √[Σ_c Σ_i (x_θ,ci − x̄_θ,c)² / Σ_c (n_c − 1)]; ikisinin oranı. K_θ < 2 ise standart sapmalar ve oran tanımsızdır; eş hücre standart sapması 0 ise oran tanımsızdır.
- Yalnız bütün hücreleri θ'ya ulaşan koşullarla aynı permütasyon F sınamasının p'si (bu koşullar en az 4 ise; üreteç `[20261122, 6, m, l]`). Karara girmez.
- Ölçütlerin sırası: 1,25 R0 için L = 0,20, 1,5 R0 için L = 0,30 (ayrıca çapraz olarak 1,25 R0 ile 0,30 ve 1,5 R0 ile 0,20). Giren koşullardan x̄_θ,c ≤ L olanların (direnç ölçütü önce) ve x̄_θ,c > L olanların (kapasite ölçütü önce) sayısı. Ayrıca θ'ya girmeyen koşullardan, en az iki hücresi kapasite kaybı L'ye ulaşanların sayısı (ana plan 4.1'in ulaşma kuralı; "kapasite ölçütüne ulaşıldı, direnç eşiğine ulaşılmadı").
- Tek eğrinin eşiği: ana plan 5.1'in düzey ortalaması eğrisi 15 koşulun hepsiyle kurulur. Düğümler (0; 0), (λ_1; f_1), …, (λ_M; f_M) sırayla taranır; f_m ≥ ln θ olan ilk m için eşik, (λ_{m−1}; f_{m−1}) ile (λ_m; f_m) arasında doğrusal aradeğerlemeyle bulunan x'tir. Böyle bir m yoksa "eğri eşiğe ulaşmıyor" yazılır.

## 4. Duyarlılık ölçüleri

- Ana planın S1 ve S2'sine bir ölçü eklenir. S3: 1 s yerine 0,1 s (nokta toleransı 0,02 s; ön denetim betiğinin `NOKTALAR` sabitindeki değer, `on_denetim.py` satır 68), aynı SOC aradeğerlemesiyle. Ön denetimde 6625 darbenin hepsinde 0,1 s noktasında örnek vardı. S3 için ana planın 6. bölümündeki çıktılar da (A ve B) üretilir; rastgelelikte m = 3. S3'ün bütün çıktıları "ek plan" etiketiyle yazılır; ana planın sonuçlarını ve kararlarını değiştirmez.
- C ve D'nin bütün nicelikleri S1, S2 ve S3 için de hesaplanır (her ölçüyle R0, z, uydurmalar ve jackknife baştan). D'de K_θ ≥ 4 olan her θ'nın p'si verilir. Karar verilmez; ana ölçünün kararlarıyla yan yana yazılır.

## 5. Sonuçların okunması (önceden yazılan)

| Karar | Sonuç | Okuma |
|---|---|---|
| C1 | model tek eğriden iyi | yinelendi |
| C1 | model tek eğriden kötü | çelişti (yalnız modelin kestirim üstünlüğü için; koşula bağlılığın kendisi Soru A'dadır) |
| C1 | karar yok / sınanamadı | kararsız |
| C2, β_T | artı | aynı yönde (birinci makalede yaşlanma sıcaklığı arttıkça aynı kayıpta direnç artışı büyüktü) |
| C2, β_T | eksi | ters yönde |
| C2, β_T | sıfırdan ayrılamadı / sınanamadı | kararsız |
| C2, β_V | artı | aynı yönde (birinci makalede %100 SOC'ye şarj aynı kayıpta direnç artışını büyütüyordu) |
| C2, β_V | eksi | ters yönde |
| C2, β_V | sıfırdan ayrılamadı / sınanamadı | kararsız |
| C2, β_D | her sonuç | etiket verilmez; birinci makalede sıfırdan ayrılamıyordu. İşareti ve aralığı yazılır |
| D1 | gösterildi | uyumlu |
| D1 | gösterilmedi / sınanamadı | kararsız |

- C2'de "yinelendi" yerine "aynı yönde", D1'de "uyumlu" denir (D1 yönsüz bir sınamadır; uyum, koşula bağlılığın varlığıdır) ve her kullanımda şu kayıtlar yanında yazılır. β_V: gösterge yalnız beş deney arasında değişir, karşıtlık birinci makaledekinden farklıdır (orada üst sınır %100 ile %90, burada %100 ile %30 ve %85) ve koşul jackknife'ının aralığı deney düzeyindeki belirsizliği taşımaz. β_T: üç sıcaklık düzeyi vardır ve her sıcaklık ayrı düzenektedir. D1: yalnız eşiğe ulaşan hücreler girer; koşulların ulaştığı en büyük kayıp farklı olduğu için koşul etkisi olmasa da kesilme tek başına fark üretebilir; D1 ayrıca Soru A'nın (aynı kayıpta z) ters okunuşudur ve ondan bağımsız bir kanıt değildir. D1 "gösterildi" büyüklük söylemez; 3.3'teki oranla ve yalnız bütün hücreleri ulaşan koşullarla hesaplanan p ile birlikte yazılır (birinci makalede 1,5 R0 için koşul ortalamalarının standart sapması 3,6, eş hücre standart sapması 1,2 yüzde puanıydı).
- Soru C için birleşik etiket verilmez; C1, β_T ve β_V yan yana yazılır. C1, β_T, β_V ve D1'in dördü de düzeltmesiz %5 düzeyiyle (ya da %95 aralıkla) karara bağlanır; çoklu karşılaştırma düzeltmesi yoktur ve bu, sonuçta yazılır.
- Karar kuralları yenidir: C1'in jackknife aralığı, C2'nin işaret kuralı ve D1'in permütasyon sınaması birinci makalede kullanılmadı (orada model ile tek eğri çapraz doğrulama puanlarıyla, ömür sonu betimsel olarak verildi). Buradaki etiketler bu ölçütlere göredir.
- "Karar yok", "gösterilmedi", "sıfırdan ayrılamadı" ve "kararsız" fark ya da etki yok diye okunmaz. Birinci makaleyle çelişen ya da ters yönde çıkan sonuç raporun ve makalenin başında yazılır. Bu kararlar ana planın Soru A ve Soru B etiketlerini değiştirmez.

## 6. Bilinen sınırlar ve birinci makaleden farklar

### 6.1 Sınırlar

- 15 koşul, 6 parametreli bir modeli zor taşır; h100 ve d0 dört pencere tipini (0–30, 70–85, 85–100, 0–100 %) iki göstergeye indirger. Bu göstergeler pencerenin genişliği, ortalama SOC'si ve set başına döngü sayısıyla karışıktır ve yalnız beş deney arasında değişir; deneye özgü her fark (ör. deney 1'de akımların 5 Ah'ye göre ayarlanması) katsayılara girer, aralığa girmez. Katsayılar "üst sınır %100" ve "alt sınır %0" etkisi diye ancak bu kayıtla okunur.
- Çarpan, f(x)'in sıfıra yakın olduğu yerde belirlenemez. Deney 2,2 (iki göstergesi de 0 olan tek pencere) ön denetime göre 10 ve 25 °C'de %10 kayba ulaşmıyor; β_V ile β_D'nin dayanağı bu yüzden daha da dardır. Sınır (bounds) olmadığı için M3'ün γ_2'si ya da ℓ çok büyük değerlere gidebilir; 2.3'teki kural ve tanılar bunu olduğu gibi yazar.
- Sıcaklık ile düzenek karışıktır (her sıcaklık ayrı düzenekte; ana plan 10.1). β_T düzenek farkını da içerebilir.
- M2 sürüş profilini sabit akımdan ayırmaz (deney 4 ve 5 aynı tahmini alır); profil etkisi varsa M2'nin hatasına girer.
- C1'de kayıp ekseninde dışa uzatma vardır: M0 ve M2 her x'te tahmin verir, ana planın düzey ortalaması eğrisi ise eğitim aralığının ötesine uzatılmaz. Ön denetime göre %40'a ulaşan hücreler yalnız deney 1'in 10 ve 25 °C koşullarındadır; jackknife'ta bunlardan biri çıkarılıp öbürü dışarıda tutulduğunda sınama noktaları eğitimdeki en büyük kaybı aşar. Bu yinelemelerde Λ_(−c) öbürlerinden kopabilir, SE büyür ve sonuç "karar yok"a kayar (tutucu yön). Büyüklüğü 2.4'ün 2. betimsel maddesiyle yazılır.
- Çapraz doğrulama puanının oranı üzerinde koşul jackknife'ı yaklaşık bir aralıktır; çok başlangıçlı en küçük kareler düzgün bir işlev olmadığı için yerel en küçük değişirse Λ_(−c) sıçrayabilir. Kapsaması hesaplanmadı. C1, C2 ve D1'in gücü hesaplanmadı; 15 koşulda "kararsız" çıkma olasılığı yüksektir.
- Uydurma doğrusal değildir; dört başlangıç yerel en küçüğe takılmayı azaltır ama dışlamaz. Kural önceden sabit olduğu için sonuç ne çıkarsa o yazılır.
- D'de eşiğe ulaşmayan koşullar ve hücreler dışarıda kalır (sansür); giren koşullar direnci hızlı büyüyenlerdir. Sığ bir koşulun ulaşan hücreleri yalnız x_θ'sı küçük olanlardır; iki ya da üç hücreden yalnız ulaşanların ortalaması aşağı yanlıdır. Bu yüzden D1, direnç–kayıp ilişkisi koşuldan bağımsız olsa da reddedebilir. θ*'ın hangisi olacağı önceden bilinmiyor.
- 1,25 ve 1,5 eşikleri birinci makaleden aktarıldı; bu hücrenin veri sayfasındaki bir ömür sonu ölçütüne dayanmaz.
- x_θ, hücre başına 5–8 uzun test arasında doğrusal aradeğerlemedir; kaybın iki test arasında çok arttığı yerlerde kabadır (ana plan 7.5).
- Planı yazan oturum birinci makalenin sonuçlarını biliyor; modeller ve eşikler oradan aktarıldı.

### 6.2 Birinci makaleden farklar

1. Model önceden atanmıştır (M2); seçim kuralı ve aday ailesi yoktur. Birinci makalede 27 biçim puanlanıp kuralla seçildi (`10-Makale-metni\taslak.md`, Table A.2 başlığı, satır 299).
2. Şarj hızı terimi yoktur; eğitimde takvim hücresi yoktur.
3. Dört başlangıç; birinci makalede bu aile tek başlangıçla uyduruldu (`ortak.py`, `Model.baslangiclar()` B ailesi dalı satır 117–118).
4. Üç kayıp dilimi; birinci makalede dört.
5. Karar kuralları yenidir (5. bölüm).
6. Ömür sonunda koşula bağlılık permütasyon sınamasıyla karara bağlanır; birinci makalede betimseldi.
7. Direnç ölçüsü, kapasite tanımı ve koşul yapısındaki farklar ana planın 10.2'sindedir.
