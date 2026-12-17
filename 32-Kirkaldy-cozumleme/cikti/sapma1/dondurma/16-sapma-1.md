# Sapma 1: dinlenme örneği kuralı ve gerilimi düşmeyen darbe koşulu (tek çalıştırmadan sonra)

Ana plan (AP) `28-Kirkaldy-cozumleme-plani\cozumleme-plani.md`, ek plan (EP) `31-Kirkaldy-ek-plan\ek-plan.md`. Bu dosya AP'nin 0. bölümü ile 8.4 ve 8.6'sının istediği sapma dosyasıdır. Sabitlenir, SHA-256'sı dış kayda konur, sonra düzeltilmiş kod bir kez çalıştırılır.

## 1. Ne oldu

- 26 Kasım 2026, 10:10:32–10:11:17 (+03): sabit kod (`cikti\dondurma\LISTE.sha256` = `a26c6667…`, dış kayıt 07:10:23Z) gerçek veride bir kez çalıştı. Biçim ön denetimi sekiz maddenin sekizinden geçti (`cikti\bicim_on_denetim.txt`); çözümleme hatasız bitti (`cikti\sonuc\`, dosyaların SHA-256'ları `cikti\calistirma.log`'da).
- Bu ilk çıktı olduğu gibi durur ve yayımlanır (AP 8.6). Hiçbir dosyası değiştirilmedi.

## 2. İlk çıktıda görülen

- Ana ölçüde koşul ortalamaları z = ln(R/R0) için −2,66'ya kadar iniyor (ör. L = 0,10'da 13 koşulun 9'unda z < −1,5; `cikti\sonuc\sonuc.json`, `olcu.ana.A.duzey`). z = −2,5, direncin başlangıcın yaklaşık 1/12'sine düşmesi demektir; fiziksel olarak olamaz.
- Veri özelliklerinde 1 s ve 0,1 s'de 11, 10 s'de 12 darbenin direnci "R_gecersiz" (R ≤ 0) çıkmış; bir testin (deney 5, hücre A, set 4) R50'si ve 12. darbe direnci dört ölçüde de tanımsız ("z'si tanımsız olduğu için atlanan test 1").
- Test tablosunda (`cikti\sonuc\test_tablosu.csv`) R50 (1 s) iki kümeye ayrılıyor: yaklaşık 28–32 mΩ ve yaklaşık 2–13 mΩ. Aynı hücrede bir uzun testten ötekine 28 mΩ'dan 2,5 mΩ'a düşüyor ve orada kalıyor (ör. deney 5, hücre B: set 2'de 29,9; set 4'te 2,4). 10 s direncinde aynı fark var (ör. 35,0 ve 7,9 mΩ): iki kümenin arası her iki sürede de yaklaşık 26–27 mΩ.
- Yönetici oturum ilk çıktının tamamını gördü: `sonuc.txt`'nin dört ölçüsü, düzeylerdeki koşul ortalamaları, veri özellikleri ve test tablosundaki direnç değerleri (265 test).

## 3. Teşhis (çalıştırmadan sonra, ham örneklere bakılarak)

- `sapma\betik\teshis1.py` → `sapma\cikti\teshis1.txt`: altı darbenin başlangıcındaki ham örnekler. İki kayıt biçimi var. Birinde darbenin ilk örneğinden önceki son örnek 0,14–0,24 s öncedir ve dinlenme gerilimini taşır (ör. 3,7054 V; darbenin ilk örneği 3,6366 V). Öbüründe darbenin ilk örneğinden 0,002 s önce bir kayıt daha vardır: akımı 0,0 mA, gerilimi yük altındaki gerilimdir (ör. dinlenme 3,7401 V; bu kayıt 3,6676 V; darbenin ilk örneği 3,6675 V).
- `sapma\betik\teshis2.py` → `sapma\cikti\teshis2.txt`: 6625 darbenin hepsi.
  - 5400 darbede (216 test, testin 25 darbesinin 25'inde) bu geçiş kaydı var; t0'a uzaklığı hepsinde 0,0020 s. Bu kayıtta gerilim, dinlenmeden darbenin ilk örneğine olan düşüşün 0,974–1,017 katını (ortanca 0,994) çoktan yapmış.
  - 1225 darbede (49 test) geçiş kaydı yok; darbeden önceki son örnek 0,128–0,306 s önce ve gerilimi bir önceki örnekle aynı (fark oranı en çok 0,005).
  - Geçiş kayıtlı darbelerde ondan önceki örnek t0'dan 0,122–0,294 s önce; 6625 darbenin hepsinde akımsız.
  - 49 test, hücrelerin erken testleridir (deney 1, 3 ve 5'in çoğu hücresinde set 0 ve 2; deney 3'ün A–C hücrelerinde ve deney 4'te yalnız set 0); deney 2,2'nin ve deney 1'in J, K, L, M hücrelerinin bütün testleri geçiş kayıtlıdır. Yani kayıt biçimi hücrenin ilk testleriyle sonraki testleri arasında değişiyor ve R0 ile sonraki dirençler farklı biçimde ölçülmüş oluyor.
- Sonuç: AP 3.4'ün kuralı ("dinlenme örneği: darbenin ilk örneğinden hemen önceki örnek; |I| ≤ C/100") geçiş kayıtlı 216 testte dinlenme gerilimi yerine yük altındaki gerilimi alıyor. O testlerde direncin ani gerilim adımına karşılık gelen kısmı (yaklaşık 26 mΩ) ölçüye girmiyor. İlk çıktıdaki z'ler, koşul farkları, tek eğri hataları, model ve ömür sonu sonuçları bu kayıt biçimi farkını yansıtıyor; direnç artışının ölçümü olarak geçersizdir.

### 3.1 Tek bir testte bozuk ölçüm (sapma denetiminin 1. bulgusu üzerine)

- `sapma\betik\teshis3.py` → `sapma\cikti\teshis3.txt`: ilk kuralla direnci geçersiz çıkan darbeler 14 tanedir (en az bir sürede) ve hepsi tek bir testtedir: deney 5, hücre A, set 4 (geçiş kayıtlı). Bu testte dinlenme ile darbenin ilk örneği arasındaki gerilim adımı listelenen 14 darbede 0,38–0,55 V'tur (aynı deneyin B hücresinde, `teshis1.txt`, yaklaşık 0,07 V); yük altında gerilim gürültülüdür ve darbenin ilk saniyesinde yükselir (ör. 11. darbe: ilk örnek 3,3699 V, 1 s'de 3,3837 V). `teshis2`'nin oran istatistiğinde dışarıda kalan darbe yoktur (paydası 0 olan darbe 0).
- `sapma\betik\teshis4.py` → `sapma\cikti\teshis4.txt`: 6625 darbede, t* örneğindeki gerilimin darbenin ilk örneğindekinden küçük olmadığı darbeler 1 s'de 11, 10 s'de 12, 0,1 s'de 10 tanedir ve hepsi aynı testtedir; başka hiçbir testte böyle darbe yoktur. Bu testin ani gerilim adımı (ilk 15 darbenin ortancası) hücrenin öbür testlerinin ortancasının 5,30 katıdır; sıradaki en büyük oran 1,81'dir (deney 1'in en yüksek kayıplı testleri).
- Okuma: sabit deşarj akımı altında gerilimin yükselmesi hücrenin davranışı olamaz; test bir ölçüm bozukluğu taşıyor (büyük olasılıkla temas direnci). İlk çalıştırmada bu test, AP 3.4'ün "R sonlu ve sıfırdan büyük değilse tanımsız" koşuluyla dışarıda kalmıştı: geçiş kaydının gerilimi darbenin ilk örneğininkine eşit sayılabildiği için, o koşul geçiş kayıtlı testlerde "gerilim darbenin başındakinden düşük olmalı" anlamına geliyordu. Yalnız 5. bölümdeki dinlenme örneği düzeltmesi yapılırsa bu koşul anlamını yitirir ve bu test sessizce tanımlı hâle gelir: direnci komşu testlerinin yaklaşık beş katı olan bir nokta olarak A, B, C ve D'ye girer.

## 4. Neden önceden yakalanmadı

- Kural plandadır; kod planı doğru uyguladı (kod denetimi: 776 yeniden hesabın 776'sı tuttu). Hata plandadır.
- Adım 26'nın ön denetimi "son akımsız örnek ile darbenin ilk örneği arasındaki sürenin ortancası 0,002 s" yazmıştı (`26-Kirkaldy-veri-on-denetimi\cikti\on_denetim_sonuc.txt`, satır 124). Bu, 10 Hz örneklemeyle bağdaşmayan bir sayıydı ve bir geçiş kaydının işaretiydi; plan yazılırken, plan denetiminde ve kod denetiminde üzerinde durulmadı (kod denetçisinin okuma listesinde de vardı; denetim kuralın koda uygunluğuna baktı, fiziksel anlamına bakmadı).
- Biçim ön denetiminin Ö4 maddesi o örneğin yalnız akımına ve geriliminin sonlu olmasına bakıyordu; gerilime bakmak yasaktı (direnç değerleri görülmesin diye). Sahte veride geçiş kaydı yoktu.

## 5. Düzeltme: iki kural

**5.1 Dinlenme örneği.** AP 3.4'ün ilk maddesi şununla değiştirilir:

> Dinlenme örneği: darbenin ilk örneğinden (sıra a, zaman t0) önce gelen ve zamanı t0'dan en az 0,05 s önce olan son örnek (sıra j_d < a; t0 − t ≥ 0,05 s). Onunla darbenin ilk örneği arasında kalan örnekler geçiş kaydı sayılır ve atlanır. Dinlenme örneği ve atlanan örneklerin hepsi akımsız (|I| ≤ C/100) olmalıdır; böyle bir örnek yoksa ya da biri akımsız değilse darbenin direnci tanımsızdır.

AP 3.4'ün öbür maddelerinde "dinlenme örneği" bu örnektir: V_d ve I_d onun gerilimi ve akımıdır; "dinlenme örneğinden t*'a kadar eksi zaman adımı" koşulu j_d'den başlar.

0,05 s'nin gerekçesi: geçiş kaydı 6625 darbede ya yok ya da tam 0,002 s önce; ondan önceki örnek en az 0,122 s önce. 0,002 ile 0,122 s arasındaki her eşik 6625 darbenin hepsinde aynı örneği seçer; 0,05 s bu aralığın içindedir ve AP'nin 1 s noktası toleransıyla aynı sayıdır. Eşik sonuçlara bakılarak ayarlanmadı; seçilen örnek eşikten bağımsızdır. Karşılaştırmada AP'nin öbür sınırlarındaki 1e-9 payı yoktur; gerçek veride aralıklar 0,002 s ve en az 0,122 s olduğu için etkisi olmaz.

**5.2 Gerilimi düşmeyen darbe (ek koşul).** AP 3.4'ün üçüncü maddesine eklenir:

> t* örneğindeki gerilim darbenin ilk örneğindeki gerilimden küçük değilse (V(t*) ≥ V(t0); deşarj akımı sürerken gerilim darbenin başındakinden düşük değil) R(τ) tanımsızdır.

Gerekçe 3.1'dedir. Koşul direncin büyüklüğüne bakmaz; fiziksel olarak olamayacak bir durumu arar ve bütün testlere aynı biçimde uygulanır. Gerçek veride yalnız bir testin darbelerini tanımsız yapar (`teshis4.txt`); o testin R50'yi kuşatan iki darbesi (11 ve 12) üç sürede de bu koşula takılır, yani test ilk çalıştırmada olduğu gibi dört ölçüde de tanımsız kalır. Her ölçüde tanımlı testlerin kümesi böylece ilk çalıştırmadakiyle aynıdır. Koşul bir belirti ölçütüdür: bozuk testin bütün darbelerini değil, gerilimin gerçekten düşmediği darbelerini tanımsız yapar (1 s'de 25 darbenin 11'i; ör. 13. darbe tanımlı kalır). Test dört ölçüden, R50'yi kuşatan 11. ve 12. darbeleri üç sürede de koşula takıldığı için çıkar (S1'in darbesi de 12. darbedir). Kodda koşul `v[j] >= v[a]` biçimindedir; V(t0) sonlu değilse koşul uygulanmaz.

Bu ek koşul, o testin ham örnekleri görüldükten sonra yazıldı; AP 2'nin "değere bakılarak hücre ya da nokta dışlanmaz" kuralıyla gerilim içindedir. Bu yüzden iki çözümleme birlikte yapılır ve ikisi de yayımlanır:

- **Ek koşullu (kararların okunduğu):** 5.1 ve 5.2 birlikte. Çıktı `cikti\sapma1\sonuc\`.
- **Ek koşulsuz (karşılaştırma):** yalnız 5.1; bozuk ölçümlü test çözümlemeye girer. Çıktı `cikti\sapma1\sonuc_ek_kosulsuz\`. Karar ve etiketleri yanında yazılır; ek koşullu çözümlemeden farklı çıkan her karar sonucun başında belirtilir.

Hangisinden karar okunacağı düzeltilmiş değerler hesaplanmadan, burada sabitlendi. Gerekçe: çalıştırmadan önce bozuk olduğu bilinen bir ölçüm bir kararı taşıyamaz; öte yandan plana en yakın çözümleme (dışlamasız) okurun önünde olmalıdır.

**5.3 Değişmeyenler.** Darbe bulma (AP 3.3), t0 ve t*, toleranslar, süre ve tamlık, SOC ve (i)/(ii), R50 aradeğerlemesi, z, A, B, C, D'nin bütün tanımları, karar ve okuma kuralları, rastgelelik anahtarları, duyarlılık ölçüleri, EP'nin tamamı. `kirk_ist.py` ve `kirk_model.py` bayt bayt aynıdır. Kod farkının tamamı: `sapma\cikti\kod_farki.diff`. AP 7.7'nin ölçülen yük farkı (betimsel) kayıt biçimine bağlıdır (yamuk kuralı dinlenme örneği ile darbenin ilk örneği arasındaki boşluğu da sayar; boşluk iki biçimde farklıdır); düzeltme buna dokunmaz, hiçbir karara girmez ve sonuçta not edilir.

Koddaki öbür değişiklikler (hesabı etkilemez): Ö4'ün metni ve yanına yazılan üç sayım (geçiş kaydı atlanan darbe, bunların bulunduğu test, bir darbede atlanan en çok kayıt); veri özelliklerine aynı iki sayım; çıktının başına ve `sonuc.json`'a "çalıştırmadan sonra düzeltildi (sapma 1)" etiketi (ek koşullu ya da ek koşulsuz olduğu yazılarak); `calistir.sh`'ta yollar (`betik\sapma1\`, `cikti\sapma1\`) ve ek koşulsuz karşılaştırma çalıştırması (`KIRK_EK_KOSULSUZ=1` ile ikinci çağrı; değişken dışarıdan tanımlıysa betik durur). Sahte veri üretecine gerçek verideki iki kayıt biçimi, darbenin ilk örneğinde 0,1 s örneğinden biraz yüksek gerilim ve (bozuk sürümde) yük altında gerilimi düşmeyen bir test eklendi.

## 6. Sınama (yalnız sahte veriyle)

- Geçiş kayıtlı sahte veride (216 test geçiş kayıtlı, 49 test değil; gerçek verideki dağılım) düzeltilmiş kod: test başına x, k, R50 (üç süre), R12, A'nın nicelikleri ve ömür sonu değerleri tasarımdaki beklenen değerleri veriyor (`cikti\sapma1\sahte_temiz_karsilastirma.txt`, `sahte_bozuk_karsilastirma.txt`: "HEPSİ TUTTU"). Nokta tablosu, ilk kodun geçiş kayıtsız sahte verideki nokta tablosuyla bayt bayt aynı.
- Aynı sahte veride ilk kod: 12 madde tutmuyor (R50'de göreli fark 0,9'a kadar); gerçek veride görülen yapay sonucu yeniden üretiyor (`cikti\sapma1\ilk_kod_gecis_kayitli_sahte_karsilastirma.txt`).
- Ek koşul: bozuk sahte veride gerilimi düşmeyen test ek koşullu kodda tanımsız (beklenen); ek koşulsuz kodda tanımlı çıkıyor ve karşılaştırmada tek tutmayan madde o test oluyor (`cikti\sapma1\ek_kosulsuz_bozuk_sahte_karsilastirma.txt`). Temiz sahte veride ek koşullu ve ek koşulsuz kodun nokta tabloları bayt bayt aynı.

## 7. Sonuçların okunması

- İlk çıktı (`cikti\sonuc\`): yayımlanır; "ilk çalıştırma; dinlenme örneği kuralı kayıt biçimine duyarlı, direnç artışının ölçümü olarak geçersiz" kaydıyla. Kararları (A1 gösterildi, A2 gösterilmedi, Soru A "kısmen"; B'de x ≤ 0,10 ve 0,10–0,20 dilimlerinde karar yok, x > 0,20'de aşıyor, "yinelendi"; C1 karar yok; C2'nin üç katsayısı sıfırdan ayrılamadı; D1 sınanamadı) okunmaz.
- Düzeltilmiş çıktı, ek koşullu (`cikti\sapma1\sonuc\`): AP 9 ve EP 5'in karar ve etiketleri buradan okunur ve her kullanımda "çalıştırmadan sonra düzeltildi (sapma 1)" etiketini taşır. Ek koşulsuz çıktı (`cikti\sapma1\sonuc_ek_kosulsuz\`) yanında verilir (5.2). Yapı gereği: bozuk test yalnız deney 5, hücre A'nın komşu iki uzun testi arasındaki kayıp aralığında (yaklaşık 0,09–0,17) yapılan aradeğerlemelere girer; A1 (L = 0,20) ve Soru B'nin etiketi (x > 0,20 dilimi) iki çözümlemede aynı çıkar; A2, B'nin ilk iki dilimi, C1, C2 ve D1 ayrışabilir.
- Ön kaydın değeri bu sapmayla azalır ve bu, sonuçta açıkça yazılır: ölçünün iki kuralı, ilk çıktı görüldükten sonra değişti; ikincisi tek bir testin ham örnekleri görüldükten sonra eklendi. Düzeltmeyi sınırlayanlar: değişen kurallar veri okuma katmanındadır; dinlenme örneğinin seçimi cihazın kayıt biçimiyle belirlenir ve hiçbir hipotezin yönüne bağlı bir seçim içermez; ek koşul direncin büyüklüğüne değil fiziksel bir olanaksızlığa bakar, tanımlı test kümesini ilk çalıştırmadakiyle aynı bırakır ve onsuz sonuç da yayımlanır; istatistik ve model katmanı bayt bayt aynıdır; düzeltilmiş kod ve bu dosya yeniden çalıştırmadan önce dış kayda konur; yeniden çalıştırma bir kez yapılır ve çıkan sonuç ne olursa olsun yayımlanır.
- Yönetici oturumun bu dosyayı yazarken bildikleri: 2. bölümdekiler ve teşhis çıktıları (`teshis1.txt`–`teshis4.txt`; içlerinde dokuz darbenin ham örnekleri var). Düzeltilmiş değerler hesaplanmadı. İlk çıktının test tablosundan, geçiş kayıtlı testlerin dirençlerine sabit bir pay eklenerek düzeltilmiş değerler kabaca kestirilebilir; böyle bir hesap yapılmadı ve hiçbir karar kuralı değiştirilmedi.
- Bu düzeltmeden sonra bir sorun daha çıkarsa aynı yol izlenir (yeni sapma dosyası, dış kayıt, yeniden çalıştırma) ve hepsi sonuçta anılır.

## 8. Yürütme sırası

1. Bu dosya, kod farkı ve teşhis çıktıları bağımsız denetçiye (kod denetçisi) okutulur; denetçi düzeltilmiş kodu yalnız sahte veriyle çalıştırır. Denetim ve yanıtı: `sapma\cikti\sapma_denetimi.md`, `sapma_denetimi_yanit.md`.
2. `betik\sapma1\dondur.py`: düzeltilmiş betikler, sahte sınama çıktıları, bu dosya, teşhis betikleri ve çıktıları, kod farkı, denetim ve yanıtı ile ilk çalıştırmanın bütün çıktıları `cikti\sapma1\dondurma\` altına kopyalanır; `LISTE.sha256` yazılır.
3. Liste dış kayda konur (`ikinci-calisma/SAPMA1_LISTE.sha256`).
4. `bash betik/sapma1/calistir.sh`: biçim ön denetimi (düzeltilmiş Ö4 ile) ve, geçerse, çözümleme bir kez çalışır: önce ek koşullu, o hatasız biterse ek koşulsuz; çıktılar `cikti\sapma1\` altına yazılır.
