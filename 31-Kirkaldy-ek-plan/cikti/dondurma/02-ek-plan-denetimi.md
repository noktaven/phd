# Ek planın bağımsız denetimi (D1)

## Hüküm

**Düzeltme gerekir.** Ağır bulgu yok; 6 orta, 6 hafif bulgu var. Plan direnç değerlerinin önceden görülmesini gerektirmiyor ve ana planın hiçbir tanımını değiştirmiyor. Düzeltilmesi gerekenler: tanımsız uydurmanın ele alınışındaki iç çelişki, istisna kuralının kapsamı, C1'de kayıp ekseninde dışa uzatma, β_V etiketinin gücü, D1'de koşula bağlı kesilme ve 2.7'deki eş koşul kestiriminin `Kararlar.md` 40 ve 45 karşısındaki yeri.

Kısaltmalar: EP = `ek-plan.md`, AP = `cozumleme-plani.md`, ÖD = `on_denetim_sonuc.txt`; "s." satır numarasıdır.

## Bulgular

### 1. Orta — 2.4, 2.3, 0: tanımsız uydurma iki ayrı biçimde ele alınıyor

Ortak küme "M0 ve M2 tahmini tanımlı olan" noktalarla kuruluyor (EP s. 65). Karar cümlesi ise tanımsız uydurmada kararı "sınanamadı" yapıyor (EP s. 69). Bir katta uydurma tanımsız kalırsa bir kodlayıcı o katın noktalarını ortak kümeden düşürüp Λ'yı hesaplar, öbürü Λ'yı tanımsız sayar; karar değişir. Sonlu olmayan tahmin (eğitimde sonlu, dışarıdaki koşulda exp taşması) için kural yok; böyle noktaları ortak kümeden düşürmek tam modelin bozulduğu noktaları silmek olur. Betimsel hesaplarda (M1, M3, sıcaklık dışarıda bırakma, 2.7, S1–S3) tanımsız uydurmanın ne yazdıracağı da yazılmamış. 0. bölüm "hata olursa çalıştırma durur" diyor (EP s. 10); "tanımsız"ın hata olmadığı ancak 2.4'ten çıkarılabiliyor.

Düzeltme: 2.4'ün ortak kümesinden "tahmini tanımlı" koşulunu çıkar. Şunu yaz: herhangi bir katta M0 ya da M2 uydurması tanımsızsa ya da tahminlerden biri sonlu değilse o Λ tanımsızdır. Genel kural ekle: tanımsız uydurmaya dayanan betimsel nicelik "tanımsız" yazılır ve sayılır; tanımsızlık AP 8.4 anlamında hata değildir, çalıştırmayı durdurmaz. Hata, 2.3'te sayılan durumların dışındaki her istisnadır.

### 2. Orta — 2.3: istisna kuralının kapsamı ve sayısal ortam belirsiz

"Bir başlangıç istisna verirse atılır" (EP s. 59) birinci makalenin `except Exception`'ını aktarıyor (`ortak.py` s. 222–225). Bu kapsamda artık işlevindeki bir kod hatası da (boyut uyuşmazlığı, yanlış sütun) dört başlangıcı attırır ve çıktı "sınanamadı" olur; AP 8.4'ün durması gereken yerde çıktı yazılır. numpy'nin hata durumu da yazılmamış: taşma varsayılanda uyarı verip `inf` üretir, `np.seterr(all="raise")` altında istisna olur; iki kodlayıcı farklı başlangıçları atar. Ayrıca yazılmamış: her uydurmada aynı dört soğuk başlangıcın kullanıldığı (birinci makalede `uydur()` önceki çözümü başlangıç alabiliyor, s. 220), artık vektöründe nokta sırası (maliyet eşitliğini etkiler).

Düzeltme: yakalanan istisnayı yalnız `least_squares` çağrısıyla ve adı yazılı türlerle sınırla (ör. `ValueError`, `FloatingPointError`, `OverflowError`, `numpy.linalg.LinAlgError`); numpy hata durumu varsayılan, uyarılar istisnaya çevrilmez. "Her uydurmada aynı dört başlangıç; önceki çözüm başlangıç yapılmaz" ve nokta sırasını (koşul, hücre, set; AP 8.5) yaz. Her uydurma için atılan başlangıç sayısı, `max_nfev`'e ulaşıp ulaşmadığı ve dört başlangıcın maliyet aralığı betimsel yazılsın.

### 3. Orta — 2.4, 6: C1'de kayıp ekseninde dışa uzatma var ve yazılmamış

AP'nin tek eğrisi eğitim aralığının ötesine uzatılmıyor (AP s. 154). M0 ve M2 ise her x'te tahmin veriyor; ortak küme yalnız k ≥ 2 istiyor. ÖD'ye göre %40'a ulaşan 4 hücre yalnız deney 1'in 10 ve 25 °C koşullarında (ÖD s. 159–160, 166); %30'a ulaşan öbür iki hücre deney 4, 10 °C'de (ÖD s. 153, 169). Jackknife'ta bu iki derin koşuldan biri çıkarılıp öbürü dışarıda tutulduğunda eğitimdeki en büyük kayıp %40'ın altında kalır, sınama noktaları %40'ın üstüne çıkar (z tanımlıysa). Bu, en az iki yinelemede kesin bir dışa uzatmadır. x > 0,20 dilimi S'nin üçte biridir; bu yinelemelerde Λ_(−c) öbürlerinden kopar, SE büyür ve sonuç "karar yok"a kayar. Yön tutucudur ama okunuşu etkiler; 6. bölümde yok.

Düzeltme (karar kuralı aynı kalabilir): 6. bölüme yaz. Betimsel ekle: her katta ve her jackknife yinelemesinde ortak kümede x'i o katın eğitim noktalarının en büyük x'ini aşan nokta sayısı; bu noktalar çıkarılarak S(M0), S(M2) ve Λ. Yazar isterse ortak kümeyi baştan böyle tanımlar; bu bir tasarım kararıdır.

### 4. Orta — 2.5, 5, 6: β_V "yinelendi" etiketi fazla güçlü; aralık deney düzeyindeki belirsizliği taşımıyor

- h100 ve d0 yalnız deneyler arasında değişir: beş deney, dört pencere tipi (EP s. 30–31). Eklemeli model deney düzeyinde beş ortalamaya üç serbestlik harcar (ölçek, β_V, β_D). Koşul jackknife'ı 15 koşulu bağımsız birim sayar; aynı deneyin üç sıcaklığı pencere etkisinin yinelemesi değildir. Deneye özgü her fark (deney 1'de akımların 5 Ah'ye göre ayarlanması, AP s. 251) β_V ve β_D'ye girer, aralığa girmez.
- Karşıtlık birinci makaledekiyle aynı değil: orada %100 ile %90 üst sınır karşılaştırılıyor (`taslak.md` s. 162), burada %100 ile %30 ve %85.
- Deney 2,2 (başvuru tipi) 10 ve 25 °C'de %10'a ulaşmıyor (ÖD s. 167); çarpan f(x)'in sıfıra yakın olduğu yerde belirlenemez. Pratikte β_V ve β_D'nin dayanağı daha da dardır.
- β_T için benzeri: her sıcaklık ayrı düzenekte (EP s. 145'te yazılı), üç düzey var.

Düzeltme: 5. bölümde β_V ve β_T etiketlerini "aynı yönde (kayıtlı)" gibi zayıflat ya da "yinelendi"nin yanına 6. bölümdeki kaydı zorunlu ekle; karşıtlık farkını yaz. Betimsel ekle: M2'nin her deney bir kez çıkarılarak (5 uydurma) elde edilen β_V ve β_D'si; sıcaklık dışarıda bırakma katlarındaki β_T'ler (zaten hesaplanıyor, yazılması yeter).

### 5. Orta — 3.1, 3.2, 6: D1'in sıfır varsayımı koşula bağlı kesilmeyle bozulur

θ*'ın K_θ'dan seçilmesi sınamanın boyutunu bozmaz: seçim yalnız ulaşma örüntüsüne bağlıdır ve permütasyon bu örüntüyü korur. Sorun ulaşma örüntüsünün kendisinde. Koşulların ulaştığı en büyük kayıp %10'un altından %40'ın üstüne kadar değişiyor (ÖD s. 166–170). Koşul etkisi hiç olmasa da sığ bir koşulun ulaşan hücreleri yalnız x_θ'sı küçük olanlardır; iki ya da üç hücreden yalnız ulaşanların ortalaması da aşağı yanlıdır. Yani "x_θ koşullar arasında değiş tokuş edilebilir" varsayımı, "direnç–kayıp ilişkisi koşuldan bağımsız" varsayımından çıkmaz; D1 yalnız kesilme yüzünden de reddedebilir. 6. bölüm sansürü yazıyor (EP s. 149) ama bu yönü yazmıyor. Ayrıca D1, AP'nin A1'inin (aynı kayıpta z) ters okunuşudur; ikisinin birden "yinelendi" çıkması iki bağımsız kanıt değildir.

Düzeltme: 6. bölüme ve D1'in okumasına bu iki kaydı ekle. 3.3'e ekle: giren her koşul için sansürlü hücre sayısı ve her hücrenin ulaştığı en büyük x; D1'in p'si yalnız bütün hücreleri ulaşan koşullarla (betimsel, K ≥ 4 ise). İsteğe bağlı: 40 hücrenin hepsiyle, ulaşmayanı en büyük x'inde sansürlü sayan bir permütasyon log-rank sınaması (betimsel).

### 6. Orta — 2.7: eş sabit akım koşulu kestirimi yazar kararı gerektiriyor

`Kararlar.md` 40: sürüş profilinin eşleşen sabit akım testiyle aktarımı "bu veride sınanmaz". Madde 45 ek planın kapsamını iki kalemle çiziyor: stres etkenli model ve direnç ölçütlü ömür sonu. AP 5.6: "eşleşen sabit akım karşılaştırması yapılmaz" (AP s. 179); AP s. 24 bunu sonraki tura bırakıyor. 2.7'nin model bölümü (M0, M2) madde 45'in içinde. Deney 5'ten deney 4'e eş koşul kestirimi (EP s. 89) ise iki kalemin dışında ve birinci makalenin ikiz karşılaştırmasının adını taşıyor. Plan "aktarım sınaması değildir" diyor (EP s. 91); bu, sözle çelişkiyi önlüyor ama okurun onu ikiz sınaması diye okumasını önlemez.

Düzeltme: yazar ya bu kalemi `Kararlar.md`'ye işler ya da 2.7'den çıkarır. Kalırsa: adı "aynı pencere ve sıcaklıktaki sabit akımlı koşul (deney 5)" olsun; "birinci makalenin ikiz sonucunun yinelemesi ya da çelişmesi diye okunmaz" cümlesi eklensin. Ek kayıtlar: nokta başına katkı veren deney 5 hücre sayısı; deney 4, 10 °C %30'u geçerken deney 5, 10 °C'nin %20 sınıfında kalması (ÖD s. 169–170), yani yüksek kayıplı noktaların ortak kümeden düşeceği; deney 4'te hücre başına 5, deney 5'te 8 uzun test (ÖD s. 101–102). "Ana planın B2 eğrisi tanımlıysa o da" (EP s. 90) belirsiz: 2.4'teki gibi kesişim kümesi diye yaz.

### 7. Hafif — 5, 6: etiketlerin ölçütü ve kapsamı yazılmamış

- C1'in jackknife aralığı, C2'nin işaret kuralı ve D1'in permütasyon sınaması yenidir; birinci makale bunlarla kurulmadı (orada puan farkı 5,93'e karşı 7,76, `taslak.md` s. 160; ömür sonunda standart sapma 3,6'ya karşı 1,2, s. 152). AP 10.2'nin 9. maddesinin karşılığı EP'de yok. EP s. 152 "okuma kuralları oradan aktarıldı" diyor; bu doğru değil.
- D1 "gösterildi" büyüklük söylemez; birinci makalenin cümlesi "çok daha fazla"dır. Etiketin yanında 3.3'teki oran verilmeli.
- C1 "çelişti" yalnız modelin kestirim üstünlüğüne ilişkindir; koşula bağlılığın kendisi Soru A'dadır.
- Soru C'nin üç etiketi (C1, β_T, β_V) için birleşik okuma yok; "birleşik etiket verilmez, üçü yan yana yazılır" denmeli. Dört karar düzeltmesiz α ile veriliyor; yazılmalı.

### 8. Hafif — 2.2–2.4: birinci makaleden farklar listesi yok

Dört başlangıç (birinci makalede B ailesi tek başlangıç: `ortak.py` s. 117–118); üç dilim (birinci makalede dört: `ortak.py` s. 15, `taslak.md` s. 110); seçim kuralı yok, model önceden atanmış; eğitimde takvim hücresi yok. Bunlar kısa bir liste olarak yazılmalı.

### 9. Hafif — 2.4: jackknife ve daha basit seçenek

Baştan kurulan koşul jackknife'ı savunulabilir ve AP 5.5 ile aynı türdendir; beklentide tutucudur. Zayıf yanı: çok başlangıçlı en küçük kareler düzgün bir işlev değildir (yerel en küçük değişirse Λ_(−c) sıçrar) ve yüksek dilime az koşul hâkimdir (bulgu 3). Daha basit ve en az o kadar geçerli bir tamamlayıcı: tek koşul dışarıda bırakma turundan koşul başına d_c = ln[RMSE_c(M2) / RMSE_c(M0)]; d_c < 0 olan koşul sayısı, ortanca d_c ve işaret değiştirme permütasyonunun p'si. Betimsel olarak eklenmesi yeter; kararı değiştirmeye gerek görmedim.

### 10. Hafif — 4: S3'ün yeri

AP 3.3 `NOKTALAR` için "burada yalnız 1 s ve 10 s kullanılır" diyor (AP s. 61); S3 0,1 s'yi ekliyor ve AP'nin A ve B çıktılarını da S3 için üretiyor (EP s. 120). Bu bir ekleme, değişiklik değil; ama S3'ün A ve B çıktılarının "ek plan" etiketiyle yazılacağı ve S3'ün madde 45'in iki kaleminin dışında bir ekleme olduğu belirtilmeli. Duyarlılık ölçülerinde D için hangi θ'ların p'sinin verileceği (K_θ ≥ 4 olan her θ) yazılmalı.

### 11. Hafif — 2.5, 3.3: küçük tanım boşlukları

- K_θ < 2 iken koşul ortalamalarının standart sapması ve oran: "tanımsız" kuralı yok (EP s. 114).
- u(10 °C) < 0 olduğundan exp(β_T · u) aralığının uçları yer değiştirir; "küçük uç alt sınırdır" yazılmalı. a, s, d'nin aralıklı mı aralıksız mı verileceği belirsiz (EP s. 77).
- C2'de bütün veriye uydurma tanımsızsa ne olacağı yazılmamış (yalnız yinelemeler için var, EP s. 75).
- 2.4'te "koşul başına RMSE"nin ortak kümede hesaplandığı yazılmalı.
- EP s. 116'daki "f_m = f_{m−1} ise λ_m" koşulu hiç gerçekleşmez (f_{m−1} < ln θ ≤ f_m); zararsız.

### 12. Hafif — 2.2, 6: tanımlanabilirlik kaydı

Biçimsel olarak sorun yok: iki koşul çıkarıldığında her pencere tipinde en az bir, her sıcaklıkta en az üç koşul kalır; M2 ve M3'ün tasarımı tam ranklıdır; 2.7'nin 12 koşulunda da dört tip var. Sıcaklık dışarıda bırakmada β_T iki sıcaklıktan, serbestlik artmadan belirlenir ve üçüncüye uzatılır; betimsel kaldığı için yeterli, ama yazılmalı. Pratikte zayıf yer: çarpan f(x) ≈ 0 iken belirlenemez; sınır olmadığı için M3'ün γ_2'si (deney 2,2) ya da ℓ ıraksayabilir. Kural bunu taşıyor (EP s. 59); 6. bölüme bir cümle ve bulgu 2'deki tanılar yeter.

## Denetlemediğim ya da emin olmadığım yerler

- `Model.tahmin()`'in 148–171. satırları, `d1_ortak.tablo()` ve birinci makalenin RMSE ve puan hesabı okuma listesinde değildi. e = exp(z − ẑ) − 1 ve 100 · √ort(e²) tanımlarının birinci makaleyle aynı olduğunu, `tablo()`'nun ilk testi (x = 0, z = 0) içerdiğini doğrulamadım. Okuduğum aralıklarda f_ED, u, h100, d0, `F_INIT`, `uydur()` çağrısı ve ömür sonu aradeğerlemesi (s. 18–31) EP'ye doğru aktarılmış; satır göndermeleri tutuyor.
- Birinci makalenin çarpan aralıklarının (s. 162) hangi yöntemle kurulduğunu görmedim.
- scipy davranışına ilişkin söylediklerim (`trf`'nin sonlu olmayan deneme adımını küçültmesi, ilk noktada sonlu olmayan artıkta `ValueError`) bellekten; kod çalıştırmadım.
- Bulgu 3'teki dışa uzatma ÖD'nin eşik sınıflarından çıkarıldı; hücrelerin gerçek en büyük kayıplarını ve o testlerde z'nin tanımlı olup olmadığını bilmiyorum. Büyüklüğünü kestiremem.
- Bulgu 5'teki kesilme yanlılığının büyüklüğü x_θ'nın hücreler arası saçılımına bağlı; kestirmedim.
- `veri_yapisi.md`'yi açmadım; pencere sınırlarını AP'nin tablosundan aldım. Ana planı denetlemedim.
- C1, C2 ve D1'in gücü hesaplanmamış (EP de böyle yazıyor); 15 koşulda "kararsız" çıkma olasılığının yüksek olduğunu düşünüyorum ama sayıya dökemem.

## 2. tur

Okunanlar: düzeltilmiş `ek-plan.md` (baştan) ve `ek_plan_denetimi_yanit.md`. Satır numaraları düzeltilmiş EP'nindir.

### Hüküm

**Küçük düzeltme gerekir.** 1. turun 12 bulgusundan 11'i giderildi; bulgu 6 yazarın kararını bekliyor. Yeni: 0 ağır, 1 orta, 6 hafif. Hepsi birer cümlelik düzeltmedir; karar kurallarına dokunmaz.

### 1. turdaki bulguların durumu

| Bulgu | Durum |
|---|---|
| 1 | giderildi (yeni bulgu Y2'ye bak) |
| 2 | giderildi (kalan pay Y3'te) |
| 3 | giderildi (Y4'e bak) |
| 4 | giderildi |
| 5 | giderildi; log-rank'ın eklenmemesi yerinde |
| 6 | kısmen: metin düzeltildi, yazarın kararı ve `Kararlar.md` kaydı eksik |
| 7 | giderildi |
| 8 | giderildi (Y7'ye bak) |
| 9 | giderildi |
| 10 | giderildi |
| 11 | giderildi |
| 12 | giderildi |

### Yeni bulgular

**Y1. Orta — 0. bölüm (s. 8): belgenin nasıl yazıldığına dair cümle açıklamasız değişmiş.** 1. turda "çözümleme kodu yazılmadı" yazıyordu; şimdi "gerçek veride kod çalıştırılmadı". Yanıt dosyasında bu değişiklik yok. İki cümle aynı şeyi söylemez: yenisi, ek plan sabitlenmeden kod yazılmaya başlanmış olmasına izin verir. Bu veri sızıntısı değildir (AP 8.1: geliştirme yalnız sahte veriyle), ama sabitlenecek belgenin kendi geçmişini doğru ve açık yazması gerekir. Düzeltme: durumu olduğu gibi yaz (ör. "ana planın kodu yazılmaya başlandı, yalnız sahte veriyle çalıştırıldı; ek planın hesaplarının kodu yazılmadı" ya da hangisi doğruysa) ve değişikliği yanıt dosyasına işle. Hangi durumun doğru olduğunu denetleyemedim.

**Y2. Hafif — 0. bölüm (s. 11): yayılma kuralı fazla genel.** "Tanımsız bir niceliğe dayanan her nicelik de tanımsızdır" cümlesi, açıkça atlama söyleyen kurallarla sözce çelişiyor: eşiğe ulaşmayan hücre "tanımsız" sayılanlar arasında, ama 3.1 "yalnız ulaşan hücreler kullanılır" diyor (s. 108); 2.7'de "x'e ulaşmayan hücre atlanır" (s. 97); 2.4 madde 2'de noktalar çıkarılıyor. Düzeltme: cümleye "bir kural atlamayı ya da dışarıda bırakmayı açıkça söylemedikçe" ekle. Aynı yere: "paydası 0 olan oran tanımsızdır" (2.4 madde 1'deki RMSE_s / F_s ve madde 3'teki d_c için kural yok; numpy burada istisna vermez, `inf` üretir). Tanımsızlar listesine "2.3'te atılan başlangıç" da eklenirse 0 ile 2.3 (s. 60) sözce de örtüşür.

**Y3. Hafif — 2.3 (s. 60, 62): `ValueError` kod hatasını hâlâ gizleyebilir; tanıların kapsamı belirsiz.** Artık işlevindeki boyut uyuşmazlığı da `ValueError`'dır ve çağrının içinde doğar. Düzeltme: artık, her başlangıçta çağrıdan önce bir kez hesaplanır; uzunluğu nokta sayısına eşit değilse hatadır, sonlu değilse başlangıç atılır. "Model başına toplam" hangi uydurmaları kapsıyor (ölçü, kat, jackknife, 2.7) yazılmalı; önerim ölçü ve model başına, bütün uydurmalar.

**Y4. Hafif — 2.4 madde 2 (s. 74): üç yer açık değil.** (i) Sayım dilime göre mi; (ii) jackknife'ta toplam yineleme başına mı, hepsi birden mi; (iii) noktalar çıkarılarak hesaplanan Λ yalnız 15 katlı ana tur için mi, aralığı da isteniyor mu. Önerim: dilime ve yinelemeye göre sayım; çıkarılmış Λ yalnız ana tur için, aralıksız. Çıkarma sonrası dilim boşalırsa 0. bölümün kuralı yeter. Madde 3 kodlanabilir; ek gerekmiyor (K_d ≤ 15, 32 768 dizi).

**Y5. Hafif — 2.7 (s. 98): kesişimde yalnız B2 eğrisi veriliyor.** "B2 eğrisi … kesişiminde ayrıca verilir" cümlesine göre M0, M2 ve deney 5 kestirimi (a) ve (b)'nin tamamında, B2 eğrisi daha dar bir kümede hesaplanır; yan yana konamaz. 2.4 madde 6'daki gibi yaz: kesişimde B2 eğrisi ile birlikte M0, M2 (ve (b)'de deney 5 kestirimi). (a) ve (b)'nin tanımı bunun dışında açık ve kodlanabilir.

**Y6. Hafif — 3.3 (s. 121, 123).** "Her hücrenin ulaştığı en büyük x" hangi diziden: 3.1'in dizisi (x'i ve z'si tanımlı uzun testler) diye yaz. Ek p kodlanabilir; üreteç `[20261122, 6, m, l]` öbürleriyle çakışmıyor. Yalnız 5. bölümde (s. 149) D1'in kayıtları arasında bu ek p'nin de yanında verileceği yazılabilir; zorunlu değil.

**Y7. Hafif — 5 ve 6.2.** (i) D1 yönsüz bir sınamadır; "aynı yönde" etiketi (s. 146) yön çağrıştırıyor. "Uyumlu" daha doğru olur; kalırsa s. 149'a "yön, koşula bağlılığın varlığıdır" cümlesi yeter. (ii) 6.2'nin 1. maddesindeki "27 biçim" sayısını okuma listemdeki satırlardan doğrulayamadım (`taslak.md` s. 110 aday sayısı vermiyor); kaynağı gösterilmeli ya da sayı çıkarılmalı.

Sorulan öbür yerlerde sorun görmedim: 0. bölümün ayrımı 2.4'ün karar cümlesi (s. 71) ve 2.5 (s. 82–83) ile tutarlı; 5. bölümün yeni etiketleri 1. bölümdeki Soru C ile ve s. 152'deki "ters yönde" cümlesiyle örtüşüyor.

### Bulgu 6: iki durum

**Kalem kalırsa.** Şimdiki metin yeterli: ad değişti, "ikiz sonucunun yinelenmesi ya da çelişmesi diye okunmaz" cümlesi ve kayıtlar var (s. 97–99). Eksik olan plan dışında: kararın `Kararlar.md`'ye işlenmesi ve EP s. 3 ile s. 20'deki göndermeye yeni maddenin numarasının eklenmesi. Y5 düzeltilmeli.

**Kalem çıkarılırsa.** Silinecekler:
- s. 20: "ve aynı pencere ile sıcaklıktaki sabit akımlı koşulla kestirim".
- s. 97: maddenin tamamı.
- s. 98: "İki küme: (a) … (b) …" yerine tek küme (k ≥ 2 olan deney 4 noktaları: M0 ve M2); "her iki kümenin" → "bu kümenin"; "(b)'de nokta başına katkı veren deney 5 hücre sayısının dağılımı; (a)'da olup (b)'de olmayan nokta sayısı, dilime göre" silinir.
- s. 99: "ve birinci makalenin eşleşen sabit akım (ikiz) sonucunun yinelenmesi ya da çelişmesi diye okunmaz", "deney 4'te hücre başına 5, deney 5'te 8 uzun test bulunur" ve "ön denetime göre … (b) kümesinden düşer" silinir. Ortalama akım, veri sahiplerinin cümlesi ve "üç koşul vardır" kalır.

Başka yer etkilenmiyor: 4. bölüm kalemi adıyla anmıyor ("C'nin bütün nicelikleri"); 5. bölümde etiketi yok; 6.1'in s. 161'deki cümlesi M2'ye ilişkin, kalır. Yanıt dosyasının 6. satırı güncellenmeli.

İki durumda da, Y1 ve hafif düzeltmeler işlendikten sonra sabitlenebilir.

### Emin olmadığım yerler

- Y1'de hangi cümlenin doğru olduğunu bilmiyorum; yeni dosya açmadım.
- Yanıt dosyasındaki yönetici denetimini (`ortak.py` s. 239–244, `tablo()`) kendim doğrulamadım; bu satırlar okuma listemde değil.
- scipy'nin istisna türlerine ilişkin söylediklerim yine bellekten.

## 3. tur

Okunanlar: düzeltilmiş `ek-plan.md`'nin değişen yerleri, yanıt dosyasının "2. tur" bölümü, `taslak.md` satır 299.

| Bulgu | Durum |
|---|---|
| Y1 | giderildi (EP s. 8 durumu olduğu gibi yazıyor; yanıt dosyası değişikliği anıyor) |
| Y2 | giderildi (EP s. 11: açık atlama istisnası, sıfır payda, atılan başlangıç) |
| Y3 | giderildi (EP s. 54: çağrıdan önce artık denetimi; s. 62: tanıların kapsamı) |
| Y4 | giderildi (EP s. 74) |
| Y5 | giderildi (EP s. 98) |
| Y6 | giderildi (EP s. 121; ek p s. 149'da D1'in yanında) |
| Y7 | giderildi: (i) D1 etiketi "uyumlu" (s. 146, 149); (ii) "27 scored forms" `taslak.md` s. 299'da yazıyor, sayı doğru |

### Yeni sorun (tek, yazım)

EP s. 172'de kaynak yolu bozuk: `10-Makale-metni` ile `aslak.md` arasında ters eğik çizgi ve "t" yerine bir sekme karakteri var (`\t` sekmeye çevrilmiş). `10-Makale-metni\taslak.md` olarak düzeltilmeli; sabitlenecek dosyada başka `\t`, `\n` gibi bozulma olup olmadığına da bir kez bakılmalı (okuduğum yerlerde başka görmedim).

### Hüküm

s. 172'deki yazım hatası düzeltildikten ve s. 8'deki cümle sabitleme anındaki duruma göre son kez güncellendikten sonra, **bulgu 6'nın kararından sonra olduğu gibi sabitlenebilir.** Başka eksik yok. Bulgu 6 için 2. turda yazdıklarım geçerli: kalem kalırsa `Kararlar.md` kaydı ve EP s. 3 ile s. 20'ye madde numarası; çıkarsa orada sayılan cümleler silinir (s. 98'in yeni "Ayrıca her iki kümenin …" cümlesi de tek kümeye göre yeniden yazılır).
