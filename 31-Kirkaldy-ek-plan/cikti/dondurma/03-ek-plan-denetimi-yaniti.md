# Ek plan denetimine yanıt

Denetim: `ek_plan_denetimi.md`. Bulgu numaraları oradaki gibidir. "EP" = `..\ek-plan.md`.

## 1. tur (0 ağır, 6 orta, 6 hafif)

| Bulgu | Karar | Ne yapıldı |
|---|---|---|
| 1 (orta) tanımsız uydurma | kabul | Ortak küme modelden bağımsız yapıldı (EP 2.4: yalnız k ≥ 2). Bir katta uydurma tanımsızsa ya da ortak kümede tahmin sonlu değilse S(M) ve Λ tanımsız. EP 0'a "tanımsız ile hata ayrımı" maddesi eklendi: tanımsızlık çalıştırmayı durdurmaz, adıyla yazılır; hata sayılan durumların dışındaki her istisnadır |
| 2 (orta) istisna kuralı | kabul | EP 2.3: yalnız `least_squares` çağrısında ve dört adı yazılı türde istisna başlangıcı attırır; başka istisna hatadır. numpy hata durumu varsayılan. Her uydurmada aynı dört başlangıç, önceki çözüm başlangıç yapılmaz. Nokta sırası EP 2.1'de. Tanılar eklendi (atılan başlangıç, `max_nfev`, maliyet oranı) |
| 3 (orta) dışa uzatma | kabul; karar kuralı değişmedi | EP 6.1'e yazıldı. EP 2.4 betimsel madde 2: eğitimdeki en büyük x'i aşan nokta sayısı ve bu noktalar çıkarılarak S ile Λ. Ortak küme yeniden tanımlanmadı: karar, modelin dışa uzatma hatasını da taşımalı; yön tutucu |
| 4 (orta) β_V etiketi | kabul | EP 5: C2'de "yinelendi" yerine "aynı yönde"; karşıtlık farkı, deney düzeyi ve düzenek kayıtları her kullanımda yanında. EP 2.5 betimsel: deney dışarıda bırakarak M2 katsayıları (5 uydurma), sıcaklık katlarındaki katsayılar. EP 6.1'e deney 2,2 ve f(x) ≈ 0 kaydı |
| 5 (orta) D1 ve kesilme | kabul | EP 5: D1 "gösterildi" → "aynı yönde", kesilme ve Soru A'dan bağımsız olmama kayıtlarıyla, oranla birlikte. EP 6.1'e kesilme yanlılığı. EP 3.3: koşul başına sansürlü hücre sayısı, hücre başına en büyük x, yalnız bütün hücreleri ulaşan koşullarla p. Log-rank sınaması eklenmedi (isteğe bağlıydı; yeni bir yöntem ve yeni seçimler getirir) |
| 6 (orta) eş koşul kestirimi | yazarın kararına bırakıldı | Ad değişti ("aynı pencere ve sıcaklıktaki sabit akımlı koşul (deney 5)"); "ikiz sonucunun yinelenmesi ya da çelişmesi diye okunmaz" cümlesi ve üç ek kayıt eklendi; iki küme (a), (b) kesişimle tanımlandı. Kalem EP 1'de "karar verilmeyen ekleme" diye adlandırıldı. Yazar onaylamazsa sabitlemeden önce 2.7'den bu kalem çıkarılır (M0 ve M2 kestirimi kalır); onaylarsa `Kararlar.md`'ye işlenir. Sabitleme bu karardan sonra yapılır |
| 7 (hafif) etiketlerin ölçütü | kabul | EP 5'e dört madde: kurallar yenidir; D1 oranla yazılır; C1 "çelişti"nin kapsamı; birleşik etiket yok, düzeltmesiz %5. EP 6.1'deki "okuma kuralları oradan aktarıldı" düzeltildi ("modeller ve eşikler") |
| 8 (hafif) farklar listesi | kabul | EP 6.2 eklendi |
| 9 (hafif) daha basit seçenek | kabul (betimsel) | EP 2.4 betimsel madde 3: koşul başına d_c, sayım, ortanca, işaret değiştirme sınaması (bütün işaret dizileri sayılarak; rastgelelik yok) |
| 10 (hafif) S3'ün yeri | kabul | EP 1 ve 4: S3 karar verilmeyen bir ekleme; çıktıları "ek plan" etiketiyle; D'de K_θ ≥ 4 olan her θ'nın p'si |
| 11 (hafif) tanım boşlukları | kabul | K_θ < 2 ve sıfır saçılım kuralı (EP 3.3); çarpan aralığının uçları ve a, s, d aralıksız (EP 2.5); bütün veriye uydurma tanımsızsa "sınanamadı" (EP 2.5); koşul başına RMSE ortak kümede (EP 2.4); gerçekleşmeyen "f_m = f_{m−1}" koşulu silindi |
| 12 (hafif) tanımlanabilirlik | kabul | EP 2.4 madde 4 ve EP 6.1'e cümleler |

Denetçinin doğrulayamadıkları için yönetici oturumun denetimi:
- `ortak.py` satır 239–244 (`rmse_pct()`): birinci makalede hata exp(artık) − 1, RMSE 100 · √ort(e²); EP'deki tanımla aynı.
- `d1_direnc_eol.py` `m.groupby("hucre")` ilk testi içerir (z = 0); satır 27–28 ilk testte eşiğe ulaşılmış sayılmasını önler. EP 3.1'de j ≥ 1 koşulu bunun karşılığıdır.
- scipy davranışı kod yazılırken sahte veriyle sınanır (başlangıç noktasında sonlu olmayan artık `ValueError` verir mi; verirse o başlangıç atılır).

## 2. tur (0 ağır, 1 orta, 6 hafif)

| Bulgu | Karar | Ne yapıldı |
|---|---|---|
| Y1 (orta) belgenin geçmişi | kabul | EP 0: durum olduğu gibi yazıldı. Ek plan denetlenirken çözümleme kodu yazılmaya başlandı (veri okuma katmanı, biçim ön denetimi betiği, sahte veri üreteci, A, B ve D'nin işlevleri) ve yalnız sahte veriyle çalıştırıldı; gerçek veride hiçbir kod çalıştırılmadı. 1. turdaki "çözümleme kodu yazılmadı" cümlesi yazıldığı anda doğruydu; düzeltmeler sırasında kod başladığı için değiştirildi ve bu değişiklik 1. tur yanıtında anılmamıştı. Cümle sabitlemeden hemen önce o anki duruma göre bir kez daha güncellenir |
| Y2 (hafif) yayılma kuralı | kabul | EP 0: "bir kural atlamayı ya da dışarıda bırakmayı açıkça söylemedikçe"; "paydası 0 olan oran tanımsızdır"; listeye atılan başlangıç eklendi |
| Y3 (hafif) `ValueError` | kabul | EP 2.3: artık her başlangıçta çağrıdan önce bir kez hesaplanır; uzunluk tutmazsa hata, sonlu değilse başlangıç atılır. Tanılar ölçü ve model başına, bütün uydurmalar |
| Y4 (hafif) 2.4 madde 2 | kabul | Sayım dilime göre, ana tur ve her jackknife yinelemesi için ayrı; çıkarılmış Λ yalnız ana tur için, aralıksız |
| Y5 (hafif) 2.7 kesişim | kabul | Kesişimde B2 eğrisi aynı kestiricilerle yan yana |
| Y6 (hafif) 3.3 | kabul | "En büyük x" 3.1'in dizisinde; EP 5'te D1'in yanında ek p de verilir |
| Y7 (hafif) etiket ve sayı | kabul | D1 etiketi "uyumlu"; "27 biçim"in kaynağı yazıldı (`taslak.md` satır 299, Table A.2 başlığı) |

Bulgu 6 (1. tur): yazar kalemi onayladı (literatüre ve bilimsel yönteme aykırı olmaması koşuluyla; aykırılık görülmedi). `Kararlar.md` 46'ya işlendi; EP'nin başındaki karar listesine, 1. bölüme ve 2.7'ye madde numarası eklendi. Kalemin metni 2. turda denetçinin yeterli bulduğu metindir.

## 3. tur

Y1–Y7 giderildi. Tek yeni sorun (6.2'de kaynak yolundaki sekme karakteri) düzeltildi. Denetçinin hükmü: 0. bölümdeki kod durumu cümlesi sabitleme anında son kez güncellendikten ve bulgu 6 karara bağlandıktan sonra olduğu gibi sabitlenebilir. 0. bölümdeki cümle sabitlemeden hemen önce güncellendi.

## Sabitlemeden önceki son iki değişiklik (denetimden sonra)

- EP 0: kod durumu cümlesi sabitleme anındaki duruma göre yazıldı (kodun tamamı yazıldı, yalnız sahte veriyle çalıştırıldı, bağımsız kod denetiminden geçti; gerçek veride kod çalıştırılmadı).
- EP 2.4: bir cümle eklendi. Bir ölçüde bütün hücreleri düşen bir koşul varsa jackknife kalan K koşulla (K − 1)/K ve t_{0,975; K − 1} ile uygulanır; 2.5'te de böyle. Kaynağı kod denetiminin 10. bulgusudur (`32-Kirkaldy-cozumleme\cikti\kod_denetimi.md`): plan 15 koşul yazıyordu, koşul sayısının azaldığı durumu söylemiyordu. Karar kuralı değişmedi. Bu cümle ek plan denetçisinin üç turundan sonra eklendi; denetçi görmedi.
