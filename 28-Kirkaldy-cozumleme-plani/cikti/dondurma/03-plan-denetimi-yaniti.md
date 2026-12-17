# Denetimin 1. turuna yanıt

Plan aynı dosyada yeniden yazıldı (`cozumleme-plani.md`). Bulgu numaraları `plan_denetimi.md`'deki gibi. Bütün bulgular kabul edildi; ikisinde (8 ve 16) denetçinin seçeneklerinden biri seçildi ya da bir adım öteye gidildi.

| Bulgu | Ağırlık | Yapılan | Planda |
|---|---|---|---|
| 1 | ağır | Biçim ön denetimi Ö1–Ö8 olarak beklenen sayılarıyla ve geçme ölçütüyle yazıldı. Eksi zaman adımlı test sayısının 2 olması (ön denetimdeki B11) geçme nedenidir. Bir sapma çıkarsa çözümleme çalıştırılmaz; sapma direnç hesaplanmadan sapma dosyasına yazılır, SHA-256'sı dış kayda konduktan sonra uygulanır. | 8.3 |
| 2 | ağır | Aralığa dayalı iki karar (D ve Q') koşul jackknife'ı ve t(K − 1) ile; karar için en az 6 koşul; permütasyon sınaması 4 koşulda kalır. Yüzdelik bootstrap aralıkları yalnız betimsel. Az koşulda kapsamanın yaklaşık olduğu 10.1'de. | 4.5, 5.5, 10.1 |
| 3 | orta | %20 tek birincil sınama (düzeltmesiz α = 0,05); öbür düzeyler ikincil, kendi aralarında Holm, formülüyle. Sıfır varsayımı ve yalnız varyans farkının da reddettirebileceği yazıldı. Güç sentetik veriyle hesaplandı (`betik\guc_hesabi.py`, `cikti\guc_hesabi.txt`): 7 koşul ve 18 hücrede τ/σw = 1,5'te %82, 1'de %54, 0,5'te %17; sınamanın boyutu %5,0. | 4.2, 4.3, 4.4 |
| 4 | orta | SOC artık anma yüküyle: s_k = 1 − 200 (k − 1) / C_n, önceki darbelerin hepsi tamsa (d_j ≥ 0,95 · ortanca). Ölçülen yük yalnız denetimde (Ö8, 7.7). 1. darbeden önce deşarj yönlü baskın dışı kesim varsa testin SOC'si tanımsız (3.5) ve sayısı Ö6'da; kesimlerin yeri ve yönü 7.6'da. | 3.5, 8.3, 7 |
| 5 | orta | Anma yükü, darbeler arasındaki eksi zaman adımlarını SOC'den ayırdı. Direnç kuralı (dinlenme örneğinden t*'a kadar) kaldı. Darbe süresi yalnız darbenin kendi örneklerinden. Testlerin yeri Ö5 ve 7.2'de. | 3.4, 3.5, 7.2 |
| 6 | orta | Üreteç `default_rng([20261122, a, m, l])`, kodlarıyla; koşul ve hücre sırası; permütasyonun ve çekilişin işlevi; F* ≥ F · (1 − 1e-12); doğrusal yüzdelik; yinelenen koşul ayrı sayılır; D'de eşli çekiliş; σw = 0 ya da F_s = 0 çekilişi atılır; tek koşullu çekiliş atılmaz; Monte Carlo hatası. | 8.5 |
| 7 | orta | 4.1'de eşitsizliğin iki yanı toleranslı, ağırlık [0, 1]'e kırpılı; z'si tanımsız testler atlanır ve sayılır; x ≤ 0'da k = 1 (5.3); M = 0 (5.1); S1 ve S2 baştan kurulur (3.8); n_c ve n̄ ulaşan hücrelerden (4.2). | 4.1, 4.2, 5.1, 5.3, 3.8 |
| 8 | orta | D'nin alt düzeyi 0,10 yapıldı (gerekçe yapısal: hızlı koşullarda ilk uzun test %5'i geçmiş olabilir); kümede ilk uzun testte 0,05'i ve 0,10'u geçmiş hücre sayıları D'nin yanında yazılır; 10.1'de sınır. Sayılar sabitlemeden önce kapasiteden çıkarılmadı. | 4.5, 10.1 |
| 9 | orta | 9. bölüm iki tabloyla: A'da A1 × A2'nin her bileşimi için etiket ("kararsız", "kısmen"in iki biçimi, "çelişti (büyüme yönü)"); B'de üç dilimin her sonucu; x > 0,20'de "içinde"ye pratikte ulaşılamadığı. | 9 |
| 10 | orta | 0. bölüm: ön denetimin hangi sütunları okuduğu; "farklar 10.2'de"; görülenlere ortanca darbe süresi, sürüş profilinin akımları, Zenodo cümlesi, beş makale ve güç hesabı eklendi; betiğin SHA-256'sı tam. `okuma_notlari.md`'deki bölüm numarası da düzeltildi. | 0, 3.3 |
| 11 | orta | 10.2 "Birinci makaleden farklar" (dokuz madde); 3.6'daki cümle yumuşatıldı. | 3.6, 10.2 |
| 12 | hafif | Süzgeç asıldaki gibi (zaman ve akım); gerilim kullanıldığı örnekte denetlenir; tol + 1e-9; a = 0 ve iki satırdan az kalan test tanımsız; `NOKTALAR` adıyla; parça dosyası kuralı. | 2, 3.3, 3.4 |
| 13 | hafif | Büyük-küçük harf eşlemesi, okuma parametreleri (`_csv_oku()`, `to_numeric`), set numaraları (`_setler()`), MD5 kaydının yeri (`indir.py` satır 64–67, `indirme.log`). | 2, 3.1 |
| 14 | hafif | Zenodo cümlesi birebir anıldı; 12. darbenin girişi ≈ %54,8, %50 13. ve 14. darbeler arasında. | 0, 3.6 |
| 15 | hafif | B2'ye "aktarım sınaması değildir" cümlesi. | 5.6 |
| 16 | hafif | Koşul ağırlıklı ve koşul başına Q' betimsel. Ayrıca yanlılık yalnız not edilmedi, düzeltildi: karar istatistiği Q'_s, tabanı eğrinin kendi varyansı için üst sınırla büyütür (σ'² = σw² · (1 + ort(1/m_p))). Bu yeni bir öğedir. | 5.4, 5.5 |
| 17 | hafif | Çıktılar görüldükten sonra bulunan hata için kural; paket sürümleri çalıştırma betiğinde. | 8.2, 8.6 |
| 18 | hafif | Ön denetim sayılarının üst sınır olduğu yazıldı. | 4.3 |

İkinci turda özellikle bakılması istenen yeni öğeler: 3.5 (anma yükü ve tamlık kuralı), 4.5 (alt düzey 0,10, jackknife), 5.4 (eğri hatası düzeltmesi), 8.3'teki Ö6–Ö8 geçme koşulları, 9. bölümün tabloları.

## 2. turun bulgularına yanıt

| Bulgu | Ağırlık | Yapılan | Planda |
|---|---|---|---|
| Y1 | orta | Ö8 artık darbe içi yükten (q_j, darbenin kendi örnekleri); geçme koşulu q_j'lerin ortancasının 190–210 mAh içinde olması, öbür sayılar yalnız yazılır. Ö6, 3.5'teki iki duruma genişletildi: 1. darbeden önce, son şarj kesiminden sonra gelen deşarj kesimi; 1. darbe ile R50'yi kuşatan ikinci darbe arasında yönü ne olursa olsun bir kesim (ikisinde de yükü en az 20 mAh). Ö7 ve Ö8, Ö5'teki iki testi dışarıda bırakır; o iki testte 3.4–3.5'in kuralları olduğu gibi uygulanır ve 7.2'de sayılır. Bütün satırlar üzerinden Q(k) yalnız betimsel ve eksi zaman adımı olan aralıkta hesaplanmaz. | 3.5, 8.3 |
| Y2 | hafif | (a) Tamlık artık darbenin kendi anma süresine göre: d_j = t_b − t0 (ön denetimdeki süre tanımı) ≥ 0,95 · 720 / \|Ī_j\| s. Testin ortancasına dayanmadığı için kesilmiş darbe sayısından etkilenmez. (b) Baskın dışı kesim yüküyle tanımlı (en az 20 mAh). | 3.5 |
| Y3 | orta | A tablosu dört sütunlu; "sınanamadı" ayrı sütun. A1 sınanamıyorsa A2'nin de sınanamadığı (sabit küme %20'ye giren koşullardır) tablonun önünde yazılı; bu yüzden üçüncü satır kalktı. | 4.5, 9 |
| Y4 | orta | Yineleme etiketi yalnız x > 0,20 diliminde. Alt iki dilimin kararları yansız adlarıyla yazılır; birinci makaleyle karşılaştırma Q' değerleri ve aralıklarıyla anlatılır. Gerekçe ve birinci makalenin 4.2'deki ifadesi plana yazıldı (`taslak.md` satır 233'ü yönetici oturum okudu: "Up to about 10% fade, the condition effect is of the size of the replicate scatter, so a single mapping costs little. Between about 10% and 20% fade the single curve already exceeds the replicate floor on the WLTC cells (Table 3). Beyond about 20% fade the mapping should be condition-specific."). | 9 |
| Y5 | hafif | Düzeltmenin "içinde" için gevşek olduğu 10.1'de. m_p'nin o katın eğitim hücrelerinden sayıldığı 5.4'te. Jackknife için not yerine yöntem değiştirildi: çıkarılan koşul öbür katların eğitiminden de çıkar, B1 kalan 14 koşulla baştan yapılır (5.5). Betimsel bootstrap'ta tahminler yeniden kurulmaz. | 5.4, 5.5, 10.1 |
| Y6 | hafif | 4.1'de kural olarak: x ≤ 0 için aradeğerleme yapılmaz. | 4.1 |
| Y7 | hafif | Holm ailesinde 0,20'nin olmadığı açık yazıldı; güç hesabının yalnız A1'i kapsadığı 10.1'de. | 4.4, 10.1 |
| Y8 | hafif | İlk uzun testi 0,20'yi geçmiş hücre sayısı da yazılır; bunun D'yi sıfıra çektiği belirtildi. | 4.5 |

10.2'nin 2. maddesi (birinci makalede kapasite): `taslak.md` 2.1 (satır 62): "In each CU, the capacity was determined by a full CC-CV cycle. We use the discharged charge as the capacity $C$." Yönetici oturum okudu; denetçinin okuma listesinde yoktu.

## 3. tur

Hüküm "olduğu gibi sabitlenebilir"; Y1–Y8 giderildi, yeni ağır ya da orta bulgu yok. Denetçinin isteğe bağlı üç açıklığı plana işlendi: 3.5 (i)'de 1. darbeden önce hiç şarj kesimi yoksa bütün deşarj kesimlerinin sayılması; 5.5'te dilimde nokta kalmayan ya da F' = 0 olan jackknife yinelemesinin tanımsız sayılması; 10.1'de jackknife yinelemesinde eğrinin bittiği düzeyin düşebileceği ve bunun yalnız standart hatayı büyüttüğü. Denetçinin bu turda okumadığı 6, 7 ve 8.5. bölümler yönetici oturumca değişikliklerle karşılaştırıldı; çelişki bulunmadı (6. bölüm jackknife aralıklarını, 7.7 yalnız eksi zaman adımı olmayan aralıkta Q(k)'yı, 8.5 betimsel bootstrap'ları anıyor).
