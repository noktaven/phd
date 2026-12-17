# Sapma 1'in bağımsız denetimi

## Hüküm

**Küçük düzeltme gerekir.** Teşhis doğru, düzeltme en dar düzeltme ve doğru kodlanmış; kodda değişiklik istemiyorum. Yeniden çalıştırmadan önce yapılması gereken tek iş bulgu 1'dir: ilk çıktıda görünen ve teşhisin açıklamadığı 11–12 geçersiz dirençli darbenin ne olduğuna bakılıp sapma dosyasına yazılması. Öbür bulgular hafiftir. Gerçek veriye dokunmadım; `betik\sapma1\calistir.sh`'ı ve sınamasını çalıştırmadım, yalnız okudum. Betiklerim ve çıktıları `denetim\sapma1\` altındadır.

## Bulgular

### 1. İlk çıktıdaki geçersiz dirençli darbeler teşhis edilmemiş (orta)

- İlk çıktıda (`cikti\sonuc\sonuc.json`, `veri_ozellikleri.darbe_R_tanimsiz`) 1 s ve 0,1 s'de 11, 10 s'de 12 darbenin direnci "R_gecersiz" (R ≤ 0 ya da sonlu değil). Bunlardan en az biri deney 5, hücre A, RPT4'ün 12. darbesidir: o testin R50'si üç sürede de, R12'si de tanımsız (`test_tablosu.csv`; ana ölçüde atlanan tek test).
- Geçiş kaydı açıklaması bunu karşılamıyor. `teshis2.txt`'ye göre geçiş kaydının gerilimi darbenin ilk örneğininkinden en çok adımın %1,7'si kadar aşağıda; 10 s'de R ≤ 0 olması için gerilimin 10 s boyunca hiç düşmemesi gerekir. Ayrıca `teshis2.py` oran istatistiğinde paydası 0 olan darbeleri (dinlenme ile darbenin ilk örneği aynı gerilimde) `nan` yapıp sessizce dışarıda bırakıyor; kaç darbe olduğu yazılmıyor.
- Düzeltilmiş kuralda bu darbelerin tanımlı mı tanımsız mı çıkacağı bilinmiyor. Gerilim o darbelerde donuksa yine tanımsız kalırlar; başka bir kayıt bozukluğuysa sessizce artı bir dirence dönüşebilir ve 5/A'nın dizisine bir nokta ekler.
- Öneri: yeniden çalıştırmadan önce üçüncü bir teşhis. İlk kuralla R ≤ 0 çıkan darbelerin listesi (test, darbe numarası, kayıt biçimi, hangi sürede) ve 5/A RPT4'ün 11. ve 12. darbelerinin `teshis1.py` biçiminde ham örnekleri; `teshis2`'de dışarıda kalan darbe sayısı. Sonuç sapma dosyasına yazılır. Kural değişikliği gerekmiyorsa yeniden çalıştırılır; gerekiyorsa aynı sapma dosyasında, yeniden çalıştırmadan önce çözülür.

### 2. Eşik sınırında pay yok (hafif)

`betik\sapma1\kirk_veri.py`, `test_cozumle()`, `jd` döngüsü: `(t0 - t[jd]) < DINLENME_ARA` karşılaştırmasında AP'nin öbür sınırlarındaki 1e-9 payı yok; t0 − t ondalık olarak tam 0,05 olan bir örnek kayan noktaya göre seçilir ya da atlanır. Gerçek veride aralıklar 0,002 s ve en az 0,122 s olduğu için etkisi yok; kodu değiştirmeden sapma dosyasına bir cümle yeter.

### 3. Ölçülen yük farkı (AP 7.7) kayıt biçimine bağlı (hafif, betimsel)

Yamuk kuralı dinlenme örneği ile darbenin ilk örneği arasındaki boşluğu da sayıyor; boşluk geçiş kayıtlı testte 0,002 s, öbüründe 0,13–0,31 s. İlk çıktıdaki dağılım iki tepeli (yüzdelik 5: 0,17; 95: 1,50 mAh); sahte veride de iki biçim arasında fark çıkıyor. Düzeltme buna dokunmuyor, hiçbir karara girmiyor; sonuçta not edilmeli. Darbe içi yük (Ö8), süre, tamlık, SOC ve (i)/(ii) geçiş kaydından etkilenmiyor (akımı 0 olduğu için darbe örneği sayılmıyor).

### 4. Sapma dosyasının metni (hafif)

- 2. bölüm: "z −2,5'e kadar iniyor"; en küçük koşul ortalaması −2,66.
- 7. bölüm: ilk çıktının kararları eksik sayılmış. Tam liste: A1 gösterildi, A2 gösterilmedi (Soru A: kısmen), B'de x ≤ 0,10 ve 0,10–0,20 karar yok, x > 0,20 aşıyor (yinelendi), C1 karar yok, C2'nin üç katsayısı sıfırdan ayrılamadı, D1 sınanamadı.
- AP 8.6 "kod hatası" der; burada kod planı doğru uyguladı, değişen planın kuralıdır. Dosya bunu 4. ve 7. bölümde açıkça yazıyor ve ön kaydın değerinin azaldığını söylüyor; bunu yeterli ve dürüst buluyorum. Fazla iddia görmedim. Eklenebilecek tek cümle: adım 26'daki 0,002 s kod denetiminde de görüldü (görev listesinde vardı) ve sorgulanmadı; ben de kuralın koda uygunluğuna baktım, fiziksel anlamına bakmadım.

### 5. Sabitleme listesi ve sınama (hafif)

`betik\sapma1\dondur.py` ilk çalıştırmanın altı çıktısını ve ilk kod listesini içeriyor (24–30). Bu denetimin betikleri ve çıktıları listede yok; eklenebilir. `calistir_sinamasi.sh` 12 durumla ilkinden kısa (bozulmuş sabit kopya ve boş klasör durumları yok); o satırlar ilk betikle aynı.

## Sorulara kısa yanıtlar

1. **Teşhis.** Doğru. İlk çıktıdaki iki küme `teshis2`'nin kayıt biçimiyle test test örtüşüyor: 49 geçiş kayıtsız testin hepsi yüksek kümede, 216 geçiş kayıtlı testin hepsi düşük kümede, kümeler ayrık. Biçimin değiştiği 29 hücrenin 29'unda R50 (1 s) tam o testte 25,1–29,8 mΩ düşüyor (ortanca 27,3); biçim aynıyken ardışık testler arasındaki değişim −0,3 ile +4,8 mΩ. Dinlenme örneğine bağlı olmayan iki fark, R(10 s) − R(1 s) ve R(1 s) − R(0,1 s), biçim değişiminde sıçramıyor (ortanca +0,28 ve +0,04; biçim aynıyken +0,30 ve +0,06). Bu, birim hatasını (fark çarpan değil toplam), darbe bulmayı ve t0 kaymasını, SOC'yi (aradeğerlemesiz R12 aynı kümeleri veriyor; k aralıkları örtüşüyor) ve sıcaklığı (test ortancaları 24,6 ve 25,1 °C) dışlıyor.
2. **En dar düzeltme.** Evet. `kod_farki.diff` kendi `diff`imle gövde gövde aynı; `kirk_ist.py`, `kirk_model.py` ve `sahte_karsilastir.py` bayt bayt aynı. Hesabı etkileyen tek değişiklik `jd`'nin seçimi ve onu kullanan satırlardır (akımsızlık, gerilim, eksi adım, V_d ve I_d). Karar, eşik, rastgelelik, ölçü ya da küme tanımına dokunan satır yok. `teshis2`'ye göre 0,002 < eşik ≤ 0,122 s olan her değer aynı örneği seçer; gerçek aralıklarla kurduğum dizide altı eşikle 25 darbenin direnci bit bit aynı çıktı. Hipotez yönüne bağlı bir seçim görmedim.
3. **Kodlama.** Doğru. Sınır durumları (19 denetim, hepsi beklendiği gibi): a = 0; yalnız geçiş kaydı varken dosyanın başı; iki geçiş kaydı; akımsız olmayan geçiş kaydı; dinlenme örneğinde ya da geçiş kaydında sonlu olmayan gerilim; zamanı t0'dan sonra olan örnek ("eksi_adim"); I_d'nin dinlenme örneğinden alınması; 0,1 s ve 10 s ölçülerinin aynı örneği kullanması. İki biçimde de t0 tam akımlı ilk örnektir ve darbe örnekleri t0 + 0,1 s'nin katlarındadır; 0,002 s'lik bir kayma olsa bile `teshis1`'deki eğimlerle R(0,1 s)'yi en çok 0,07 mΩ (yaklaşık %0,2), R(1 s)'yi daha az değiştirir.
4. **Gizli sorun.** Bulgu 1 ve 3. Darbenin sonunda biçime bağlı bir fark görmedim: `teshis1`'de iki biçimde de darbe 2883–2884 örnek. Ö4'ün düzeltilmiş kuralla 6625/6625 geçmesini bekliyorum (`teshis2`: a − 2 hep akımsız, gerilimi sonlu, araya eksi adım girmiyor).
5. **Süreç.** Sapma dosyası AP 0, 8.4 ve 8.6'nın istediklerini karşılıyor. `calistir.sh` yalnız `cikti\sapma1\` altına yazıyor, ilk çıktılara dokunmuyor, tek seferlik kilitleri duruyor. İlk kod sabit kopyalarıyla, ilk çıktılar günlükteki SHA-256'larla aynı.

## Yeniden hesaplar

| Nicelik | Kod / dosya | Denetçi | Sonuç |
|---|---|---|---|
| Geçiş kayıtlı sahte veride 265 testin R50'si (1 s, 10 s, 0,1 s) ve R12, ham CSV'den, kodu içe aktarmadan | `cikti\sapma1\sahte_temiz\test_tablosu.csv` | en büyük göreli fark 0 | tuttu |
| Aynı hesap ilk kuralla | aynı tablo | 216 testte farklı (göreli fark 0,92'ye kadar) | kural ayırt ediliyor |
| Düzeltilmiş kod, sahte temiz veride yeniden (`--is 4`) | saklanan dört çıktı ve ön denetim | bayt bayt aynı | tuttu |
| Düzeltilmiş kod + geçiş kayıtlı sahte ile ilk kod + eski sahte: `olcu` ve `sayim` ağaçları | iki `sonuc.json` | aynı | tuttu |
| Sapma dosyası 2. bölüm: 5/B set 2 ve 4, 1 s ve 10 s | 29,9; 2,4; 35,0; 7,9 mΩ | aynı | tuttu |
| L = 0,10'da z < −1,5 olan koşul | 13'te 9 | 13'te 9 | tuttu |
| `teshis1`'deki altı darbe, 1 s direnci, ilk ve düzeltilmiş kural | – | geçiş kayıtlı üçünde fark 25,9–29,3 mΩ, öbür üçünde 0 | açıklamayla uyumlu |

## Emin olmadıklarım

- Teşhis çıktılarını gerçek veriye karşı doğrulayamam; betiklerini okudum, sayıları ilk çıktıyla tutarlı.
- Bulgu 1'deki darbelerin ne olduğunu bilmiyorum; yalnız birinin yerini ilk çıktıdan çıkarabildim.
- Gerçek veride düzeltilmiş kuralın seçeceği örneklerin gerilimine yalnız `teshis2`'nin özetleri üzerinden bakabildim.
- `sapma_denetimi_yanit.md` ve dış kayıt adımı henüz yok; denetlemedim.

## 2. tur

**Hüküm: küçük düzeltme gerekir.** Ek koşul savunulabilir ve doğru kodlanmış; kararların ek koşullu çözümlemeden okunmasını doğru buluyorum. İstediğim tek zorunlu iş aşağıdaki A maddesidir (tek satır); B ve C sapma dosyasına eklenecek iki açıklamadır. Bunlardan sonra yeni bir denetim turuna gerek görmüyorum. Gerçek veriye dokunmadım; `calistir.sh`'ı ve sınamasını çalıştırmadım.

### 1. turun bulguları

Beşi de giderildi: 1 (teşhis 3 ve 4 yapıldı), 2 ve 3 (notla; 5.1 ve 5.3), 4 (metin), 5 (liste ve sınama).

### Yapılacaklar

**A (orta). Kod ile kural metni sonlu olmayan gerilimde ayrışıyor.** Kural "V(t*) ≥ V(t0) ise tanımsız" diyor ve `teshis4.py` bunu `v[j] >= v[a]` ile saydı. Kod `not (v[j] < v[a])` yazıyor (`betik\sapma1\kirk_veri.py`, `test_cozumle()`); darbenin ilk örneğinde gerilim sonlu değilse de direnci tanımsız yapıyor (kenar durumu 24: ek koşullu "gerilim_dusmuyor", ek koşulsuz 25,6 mΩ). Teşhislerin hiçbiri V(t0)'ın 6625 darbede sonlu olduğunu göstermiyor (`teshis2` `nan`'ı atlıyor, Ö4 bu örneğe bakmıyor). Böyle bir darbe varsa "tanımlı test kümesi ilk çalıştırmadakiyle aynı" iddiası sessizce bozulur. Öneri: koşulu `v[j] >= v[a]` yapmak; iddia o zaman doğrudan `teshis4.txt`'den çıkar. Sahte çıktılar yeniden üretilir.

**B (hafif). Koşul bir belirti ölçütüdür; bu açıkça yazılmalı.** Bozuk testin 25 darbesinin 14'ü 1 s'de koşula takılmıyor. Örneğin 13. darbede gerilim adımı aynı büyüklükte (yalnız dinlenme düzeltmesiyle direnç komşu testin 5,3 katı), ama V(1 s) < V(t0) olduğu için tanımlı kalıyor. Test dört ölçüden, yalnız 11. ve 12. darbeleri üç sürede de takıldığı için çıkıyor; ana ölçüde k = 15 olsaydı (15. ve 16. darbeler) çıkmazdı. Bu veride sonuç değişmez (takılmayan darbeler hiçbir ölçüye girmiyor), ama 5.2'nin "fiziksel olarak olamayacak durumu arar" cümlesi kuralın testi bütünüyle yakalamadığını da söylemeli.

**C (hafif). İki çözümlemenin nerede ayrışabileceği önceden yazılabilir.** İlk çıktının tablosuna göre 5/A'nın kayıpları: set 2'de 0,089; 4'te 0,136; 6'da 0,172; 8'de 0,196; 10'da 0,218. Bozuk nokta yalnız 0,089–0,172 arasındaki aradeğerlemelere girer. Buna göre A1 (L = 0,20; kuşatan çift set 8 ve 10) ve Soru B'nin etiketi (x > 0,20 dilimi) iki çözümlemede yapı gereği aynıdır. Ayrışabilecekler: A'nın 0,10 ve 0,15 düzeyleri, A2 (5/A sabit kümedeyse, z(0,10) üzerinden), B'nin ilk iki dilimi, C1, C2 ve D1 (5/A'nın x_θ'sı). Bunun 7. bölüme yazılması okuma kuralını somutlaştırır.

### Sorulara yanıtlar

- **(a)** Koşul direncin büyüklüğüne bakmıyor: işarete dayalı, parametresiz ve AP 3.4'ün kayıtlı "R > 0" koşulunun, ilk çalıştırmanın geçiş kayıtlı testlerde fiilen ölçtüğü parçaya uygulanmış hâli. Yine de etkisi tek bir testin dışlanmasıdır ve o testin ham örnekleri görüldükten sonra yazılmıştır; sapma dosyası bunu 5.2 ve 7'de açıkça söylüyor. Örtülü aykırı değer dışlaması demem; "sonradan yazılmış, tek testi dışlayan bir geçerlilik koşulu" doğru addır.
- **(b)** Doğru. İlk çıktıda 5/A RPT4'ün k'si 11; R50'si üç sürede ve R12'si tanımsız, başka tanımsız test yok. `teshis4`'te 11. ve 12. darbe üç sürede de listede; S1'in 12. darbesi 1 s listesinde; koşula takılan başka test yok. A maddesindeki kayıtla.
- **(c)** Ek koşullu. Bozuk olduğu çalıştırmadan önce bilinen bir ölçüm karar taşımamalı; ek koşulsuz çözümleme de planın kendisi değildir, çünkü dinlenme düzeltmesi bu testi dışarıda tutan kayıtlı koşulu yan etki olarak etkisiz bırakıyor. Seçimin yönü tek değil: bozuk nokta eş hücre saçılımını büyütür (D1'de "gösterildi"yi zorlaştırır), ama r_S(0,10)'u küçülterek A2'de D'yi büyütebilir. İki çözümlemenin yan yana yayımlanması yeterli güvence; C maddesi bunu güçlendirir.
- **(d)** Görünmüyor. `teshis4` 0,1 s'de koşula takılan 10 darbenin hepsini aynı testte buluyor; geçiş kayıtsız 49 testte ve düşük SOC'li darbelerde tek darbe yok. Pay küçük (`teshis1`'de V(t0) − V(0,1 s) en az 1,2 mV), ama kural yalnız bu veriye uygulanıyor.
- **(e)** Hiç kural eklememek ve testi sonradan duyarlılıkta çıkarmak daha zayıf: bozukluk şimdi biliniyorken kararları ona taşıtır, dışlamayı "sonradan" etiketine bırakır. Testi adıyla dışlamak aynı etkiyi verir ama açık bir değer dışlamasıdır; işaret koşulu kayıtlı kurala daha yakın. Seçilen yol üçünün en savunulabiliri.

### Kod, anahtar ve çalıştırma betiği

- `kod_farki.diff` kendi `diff`imle aynı; `kirk_ist.py` ve `kirk_model.py` bayt bayt aynı. Ek koşul tek satır; Ö4'ün sayımını, tamlığı, SOC'yi ve k'yi değiştirmiyor.
- `KIRK_EK_KOSULSUZ` alt süreçlere geçiyor: bozuk sahte veride `--is 4` ile gerilimi düşmeyen test ek koşullu çalıştırmada tanımsız, ek koşulsuzda tanımlı çıktı. `calistir.sh` ikinci çağrıyı yalnız birincisi hatasız biterse yapıyor, `cikti\sapma1\sonuc_ek_kosulsuz\` altına yazıyor, bu klasör varsa ve değişken dışarıdan tanımlıysa baştan duruyor; birinci çıktıyı ezemez.

| Nicelik | Kod / dosya | Denetçi | Sonuç |
|---|---|---|---|
| Geçiş kayıtlı temiz sahte veride 265 testin R50'si (üç süre) ve R12, ek koşulla, ham CSV'den | saklanan tablo | göreli fark 0 | tuttu |
| Bozuk sahte veride 5/F RPT4: ek koşullu | 1 s ve 10 s tanımsız; 0,1 s 21,786 mΩ | aynı | tuttu |
| Aynı test, ek koşulsuz (kendi çalıştırmam); dört komşu test iki kipte | 19,608; 19,608; 21,786; R12 19,582 mΩ | aynı | tuttu |
| Ek koşullu kod, temiz sahte veride yeniden; iki kipin nokta tablosu | saklanan çıktılar | bayt bayt aynı | tuttu |
| Kenar durumları (1. turun 19'u ve ek koşul için 8) | – | 27'nin 27'si beklendiği gibi | tuttu |

### 7. bölüm

Yeni durumu dürüst anlatıyor: iki kuralın ilk çıktıdan sonra değiştiği, ikincisinin tek bir testin ham örnekleri görüldükten sonra eklendiği ve ön kaydın değerinin azaldığı yazılı. Fazla iddia görmedim; eksikler B ve C'dir.

### Emin olmadıklarım

- `teshis3` ve `teshis4`'ün çıktılarını gerçek veriye karşı doğrulayamam; betiklerini okudum, sayımları ilk çıktıyla tutuyor (11, 12, 11 geçersiz darbe; birleşimi 14).
- Bozukluğun nedeni (temas direnci) bir yorumdur; veriden yalnız belirtisi görülüyor.
