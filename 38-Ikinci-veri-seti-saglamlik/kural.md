# Adım 38: ikinci veri setinde dış doğrulama ve tek koşula bağlılık (kural; hesaptan önce yazıldı)

Etiket: **sonradan** (post hoc). Ana planın (adım 28), ek planın (adım 31) ve sapma 1'in kararlarını değiştirmez; onlardan ayrı raporlanır. Dört kör okurun dördü bu iki denetimi zorunlu saydı (`35-Capraz-denetim\cikti\birlesik_bulgular.md`, B2 ve B3); yazar yapılmasını onayladı.

## Bölüm 1 (B2): direncin veri setindeki saklı değerle karşılaştırılması

**Soru.** Düzeltilmiş ölçüm kuralıyla (sapma 1) hesaplanan direnç, veri sahiplerinin özet dosyalarında sakladığı `0.1s Resistance [Ohms]` değeriyle aynı direnç artışını veriyor mu? İlk çalıştırma bir ölçüm kuralı hatasıyla geçersiz çıkmıştı; makul görünen bir hatayı yakalayacak başka bağımsız denetim yoktur.

**Not.** Planlar bu sütunun okunmadığını yazıyordu (körlük için). Çözümleme bittiği için gerekçe kalmadı; sütun bu adımda ilk kez okunur ve makaledeki "these columns were not read" cümlesi buna göre değişir. Bozunma modu sütunları yine okunmaz.

**Karşılaştırılan büyüklükler.**
- Bizimki: 25 darbeli testin **12. darbesinin 0,1 s direnci**, dondurulmuş okuma katmanıyla (`32-Kirkaldy-cozumleme\betik\sapma1\kirk_veri.py`, değiştirilmeden; ek koşullu). Saklı değer de 12. darbeden, 0,1 s'de alınıyor (Zenodo açıklaması); SOC aradeğerlemesi yapılmaz, aynı darbe karşılaştırılır.
- Saklı: `Summary Data/Performance Summary/… Processed Data.csv` içindeki `0.1s Resistance [Ohms]`, set numarasıyla eşlenir.
- Çift: ikisi de sonlu ve sıfırdan büyük olan (hücre, set). Eşleşmeyenler nedenine göre sayılır.
- Her hücrede z = ln(R / R_set0), iki kaynak için ayrı. Δz = z_bizim − z_saklı, set 0 dışındaki çiftlerde.

**Yazılacaklar.** Çift sayısı; R_bizim / R_saklı oranının ortancası, %2,5–97,5 yüzdelikleri, en küçüğü ve en büyüğü; aynı sayılar kayıt biçimine göre (testte geçiş kaydı var / yok), sıcaklığa ve deneye göre. Δz'nin ortancası, |Δz − ortanca|'nın %95 yüzdeliği, en büyük |Δz|; kayıt biçimi hücre içinde değişen hücrelerde biçim değişiminden önceki ve sonraki testler için Δz ayrı ayrı. Bozuk test (deney 5, hücre A, set 4) için saklı değer betimsel olarak.

**Saklı dirençle A çözümlemesi.** Saklı değerden kurulan z ile, dondurulmuş istatistik katmanı (`kirk_ist.py`, değiştirilmeden) L = 0,20'de çalıştırılır: K, N, σw, σb, oran, permütasyon p. Yanında aynı düzenle bizim 12. darbe 0,1 s direncimiz.

**Okuma (önceden yazılan).**
- **"doğrulandı":** |ortanca Δz| ≤ 0,02 **ve** |Δz − ortanca|'nın %95 yüzdeliği ≤ 0,05 **ve** saklı dirençle L = 0,20'de permütasyon p < 0,05.
- **"doğrulanmadı":** |ortanca Δz| > 0,05 **ya da** saklı dirençle L = 0,20'de p ≥ 0,05.
- Öbür durumlar: **"kısmen"**; hangi ölçütün tutmadığı yazılır.
- Mutlak düzey (R oranının ortancası) karara girmez; iki kaynağın 0,1 s noktasını ve dinlenme gerilimini farklı seçmesi sabit bir çarpan üretebilir ve z'de sadeleşir. Yalnız yazılır.
- Kayıt biçimi: geçiş kayıtlı ve kayıtsız testlerde R oranının ortancaları %3'ten çok ayrışıyorsa "kayıt biçimi farkı sürüyor" diye ayrıca yazılır (R0 çoğu hücrede kayıtsız, sonraki testler kayıtlı olduğu için böyle bir fark z'ye doğrudan girer).
- "Doğrulanmadı" çıkarsa ikinci veri setinin sonuçları makalede bu hâliyle kalamaz; bu, raporun başına yazılır.

## Bölüm 2 (B3): tek koşula ve tek ölçüme bağlılık

**Soru.** İkinci veri setinin sonuçları tek bir koşula (0–100 % sabit akım, 40 °C), tek bir aykırı ölçüme ya da sıcaklığı sapan testlere mi dayanıyor?

Ana ölçü (R50, 1 s), ek koşullu çözümleme. Dondurulmuş istatistik katmanı (`kirk_ist.py`: `cozumle_A`, `cozumle_B`, `cozumle_D`) değiştirilmeden, hücre listesi daraltılarak çalıştırılır. Önce tam veride plan çıktısı yeniden üretilir (L = 0,20'de r = 6,814; x > 0,20'de Q' = 5,652; D1 p = 0,0208); tutmazsa betik durur.

**Değişkeler.**
- **K1–K7:** L = 0,20'ye giren yedi koşuldan her biri bir kez tümüyle çıkarılır; yalnız A, L = 0,20 (K, N, σw, σb, oran, permütasyon p; 10 000 permütasyon, üreteç `[20261126, 38, j]`).
- **V1:** koşul (deney 5, 40 °C) tümüyle çıkarılır; A, B, D.
- **V2:** koşul (deney 5, 40 °C) ve (deney 3, 10 °C) çıkarılır (x > 0,20 diliminde en büyük hatalı iki koşul); A, B, D.
- **V3:** tek aykırı kontrol testi çıkarılır (deney 4, hücre C, set 4; bir sonraki testten ln R'de 0,23 yüksek); A, B, D.
- **V4:** sıcaklık ortancası 25 °C'den 2 °C'den çok sapan altı test çıkarılır; set 0'ı çıkan hücre (deney 5, hücre A) düşer; A, B, D.

**Okuma (önceden yazılan).**
- A1: K1–K7'nin hepsinde p < 0,05 ise **"A1 tek koşula bağlı değil"**; biri bile p ≥ 0,05 ise **"A1 tek koşula bağlı"**. Oranın K1–K7'deki en küçük ve en büyük değeri, tam verideki 6,81'in yanında yazılır; makalede tek sayı yerine bu aralık kullanılır.
- B, x > 0,20: V1'de karar dondurulmuş kuralla yeniden okunur (K_s ≥ 6 ve alt sınır > 1 ise "aşıyor"). "Aşıyor" kalırsa **"B tek koşula bağlı değil"**; kalmazsa **"B'nin büyüklüğü ve kararı tek koşula bağlı"**. V2'de K_s < 6 olacağı için yalnız betimsel.
- V3 ve V4: A1, A2, B'nin üç dilimi ve D1 için karar değişiyor mu; değişen her karar yazılır.
- Hiçbir değişke ana planın kararının yerine geçmez.

## Hesaptan önce bilinenler

- Saklı direnç sütunu hiç okunmadı; Bölüm 1'in sonucu bilinmiyor.
- Bölüm 2 için: tam verinin bütün sonuçları (`sonuc.json`), koşul ortalamaları, x > 0,20 diliminde koşul başına hata (deney 5/40 °C %28,6; deney 3/10 °C %21,7), adım 36'nın çıktısı (10 °C katmanı tek başına oran 3,04, p = 0,006; altı test atlanınca 10 °C'de üç koşul ve oran 1,63). Okurların kaba kestirimleri: ayrık koşul çıkınca A1 oranı 3–5 arası, x > 0,20 hatası yaklaşık %9. Yani yön kısmen biliniyor; bu bölüm doğrulayıcı değil, betimsel bir sağlamlık denetimidir.
