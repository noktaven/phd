# Görev: kapasite kaybı direnç artışının yerine geçer mi?

Bu klasörde bir lityum iyon hücre yaşlanma veri setinin eğitim bölümüyle çalışacaksın. Amaç, aşağıdaki soruları yalnız bu verilerle çözmek ve sınama koşulları için kestiricilerini, o koşulların ölçümlerini hiç görmeden dondurmak. Sınama ölçümleri sende yok ve olmayacak. Sen işi bitirip oturum kapandıktan sonra, dondurduğun betik bir kez çalıştırılarak değerlendirilecek.

Sonuçlar bir makalede kullanılacak. Her sayı bir betik çıktısından gelir ve dosya yolu yazılır; elle yuvarlanmış ya da hatırlanan sayı yazılmaz. Olumsuz ya da beklenmeyen sonuç gizlenmez.

## 0. Kurallar

1. Bu klasörün (`C:\WLTCsiz-bagimsiz-deneme`) dışında hiçbir dosyayı okuma, arama ya da listeleme. Sınama ölçümlerine ya da bu veri setiyle yapılmış başka çözümlemelere ulaşmaya çalışma.
2. İnternete çıkma. Tek istisna, `uv`'nin paket indirmesi.
3. Bu veri setiyle ilgili yayınlardan ya da eğitiminden hatırladığın sonuçları kullanma. Bir şey hatırlarsan karar günlüğüne yaz ve ona dayanma.
4. Yöntem kararlarını kendin ver; kullanıcıya yöntem sorusu sorma. Yalnız teknik bir engelde (komut çalışmıyor, izin gerekiyor) sorabilirsin.
5. Her kararı saatiyle (`date`) `cikti/karar_gunlugu.md` dosyasına yaz: ne karar verdin, neden, hangi eğitim kanıtıyla.
6. Dosya silme ya da üzerine yazma; yeni sürüm yeni adla yazılır. `veri/` salt okunurdur. Geçici dosyalar `cikti/gecici/` altına. `cikti/sinama/` adını kullanma.
7. Python yalnız şöyle çalışır: `uv run --no-project --python 3.12 --with pandas==<sürüm> --with numpy==<sürüm> --with scipy==<sürüm> [--with ...] python -E -P -X utf8 <betik> <girdi yolları>`. Sürümleri ilk çalıştırmada seç ve günlüğe yaz; sonra değiştirme. Yollar betiğe argümanla verilir.
8. Kabuk olarak Bash kullan. Uzun çıktıları ekrana değil `cikti/` altında bir dosyaya yaz ve parça parça oku.

## 1. Veri

`veri/` içindeki üç dosya KIT'in açık yaşlanma veri setinden türetildi: LG INR18650HG2 hücreleri (NMC/C–SiO, anma kapasitesi 3,0 Ah); 76 yaşlanma koşulu, her koşulda 3 kopya hücre. Hücreler aralıklarla kontrol testine (CU) alınır. CU'da kapasite ölçülür; ardından oda sıcaklığında (yaklaşık 25 °C) beş SOC düzeyinde darbe ve EIS ölçülür.

- **Eğitim** (ölçümleriyle sende): 16 takvim koşulu (bekletme) ve 48 sabit akımlı çevrim koşulu; 192 hücre, koşul 1–64.
- **Sınama** (sende yalnız tasarımı): 12 koşul, 36 hücre, koşul 65–76. Bu hücreler bir sürüş profiliyle (WLTC) boşaltıldı, sabit akımla şarj edildi.

### `kit_cu_R_egitim.csv`: her satır bir hücrenin bir CU'sundaki bir SOC düzeyi

| Sütun | Anlam |
|---|---|
| `hucre` | Hücre kimliği: `P<koşul>-<kopya>` |
| `cu` | CU sırası (0 = ilk) |
| `gun` | Deneyin başından CU'ya geçen gün |
| `efc` | CU anına kadar eşdeğer tam çevrim (veri setinin sayacı) |
| `cap_Ah` | CU'da ölçülen kapasite (Ah) |
| `soc` | Darbenin yapıldığı nominal SOC (%: 10, 30, 50, 70, 90) |
| `gecikme_h` | Kapasite ölçümünden darbeye geçen süre (saat) |
| `t_pls` | Darbe sırasında ortalama sıcaklık (°C) |
| `R_10ms`, `R_100ms`, `R_1s`, `R_10s` | +1 A, 10 s şarj darbesinin 10 ms, 100 ms, 1 s ve 10 s'deki direnci: (V(t) − V(0)) / (I(t) − I(0)), ham gerilim ve akımdan (mΩ) |
| `Rd_1s` | Şarj darbesinin ardından gelen −1 A boşaltım darbesinin 1 s'deki direnci; başvuru noktası şarj darbesinin son ölçümü (mΩ) |
| `r_ref_10ms`, `r_ref_1s_kayit` | Veri setinin kendi kayıtlı direnç sütunları (adlandırma veri sahibinin, mΩ). `R_*` sütunları ham sinyalden ayrıca hesaplandı. |
| `Z_ref` | Veri setinde kayıtlı EIS başvuru empedansı (mΩ); geçersiz işaretli ölçümlerde boş |
| `t_eis` | EIS sırasında ortalama sıcaklık (°C) |
| `parameter_id` | Koşul numarası |
| `parameter_nr` | Kopya numarası (1–3) |

### `kit_kosul_egitim.csv` (koşul 1–64) ve `sinama_tasarimi.csv` (koşul 65–76): her satır bir koşul

| Sütun | Anlam |
|---|---|
| `parameter_id` | Koşul numarası |
| `tur` | `takvim`, `cevrim` ya da `WLTC` |
| `T` | Yaşlanma sıcaklığı (°C) |
| `age_soc` | Takvimde bekletme SOC'u (%); öbürlerinde 0 |
| `age_profile` | 0: takvim ve sabit akımlı çevrim. 2, 3, 4: WLTC profil türleri (2: %10–100 ve 0,33 C şarj; 3: %10–90 ve 0,33 C; 4: %10–90 ve 1,67 C) |
| `soc_min`, `soc_max` | Çevrim penceresi (%); takvimde ikisi de bekletme SOC'u |
| `soc_ort`, `dod` | Pencerenin ortası ve genişliği (%) |
| `chg` | Şarj akımı (C) |
| `dch` | Boşaltım akımı (C). Sabit akımlı çevrimde ayar değeri; WLTC'de ölçülen ortalama (`dch_olcum` ile aynı) |
| `dch_olcum` | Yalnız WLTC: 1. kopyanın çevrim kaydından, WLTP kesiti başına boşaltılan yükün kesit süresine oranının ortancası, 3,0 Ah'a bölünmüş |

## 2. Sorular

Ana soru: Sistem düzeyindeki modellerde sık kullanılan "direnç yalnız kapasite kaybının işlevidir" kabulü bu hücrelerde ne ölçüde tutuyor? Kapasite kaybı direnç artışının yerine ne zaman geçebilir?

- **S1 (yalnız eğitim).** Aynı kapasite kaybında direnç artışı yaşlanma koşuluna bağlı mı? Koşullar arasındaki fark, aynı koşulun kopyaları arasındaki saçılıma göre ne büyüklükte ve kapasite kaybıyla nasıl değişiyor?
- **S2 (eğitim ve sınama).** Sınama koşullarında aynı kapasite kaybındaki direnci şu kestiriciler ne doğrulukla veriyor?
  - a. **Tek eğri:** direnç yalnız kapasite kaybının işlevidir; bütün eğitim koşullarına ortak tek bir ilişki. Biçimi ve hangi hücrelerin uydurmaya girdiği senin seçimin.
  - b. **Stres etkenli model:** direnç artışı kapasite kaybına ve yaşlanma koşulunun tasarım değişkenlerine bağlıdır. Model ailesi, seçimi ve dondurulması senin.
  - c. **Eşleşen sabit akım koşulu ("ikiz"):** bir sınama koşulunu, tasarım değişkenleri ona uyan eğitim çevrim koşulunun (ya da koşullarının) ölçülen eğrisiyle, parametresiz kestiren bir arama. Hangi değişkenlerle eşleşeceğini sen belirlersin, yalnız tasarım tablolarına bakarak.
  - d. **Kopya tabanı:** bir sınama hücresinin aynı koşuldaki öbür kopyalarından kestirilmesi; ölçüm saçılımının alt sınırı. Tanımı senin.

  Başka kestirici de ekleyebilirsin; sınamadan önce bildirmek şartıyla. Karşılaştırmalar: model ile tek eğri, ikiz ile tek eğri, model ile ikiz; hepsi kopya tabanına göre okunur.
- **S3 (eğitim ve sınama).** Direnç ölçütlü ömür sonu. Bir direnç eşiğiyle tanımlanan ömür sonu, koşulları kapasite ölçütlü ömür sonuyla aynı sıraya diziyor mu (eğitimde)? Sınama koşullarında, kestiricilerin verdiği eşik geçiş anı ve koşulların sırası ölçülenle ne kadar uyuşuyor? Eşikleri ve eşiğe ulaşmayan hücrelerin nasıl ele alınacağını sen belirlersin.

## 3. Sabit seçimler

- Ana direnç ölçüsü `R_1s`'dir, `soc == 50` satırlarından: oda sıcaklığında, %50 SOC'ta, +1 A şarj darbesinin 1 s direnci. Öbür direnç tanımları ve SOC düzeyleri yalnız duyarlılık çözümlemesidir; sınanacaklarsa sınamadan önce dondurulurlar.
- Birim koşuldur. Çapraz doğrulamada bir koşulun üç kopyası birlikte dışarıda kalır; güven aralıkları koşullar yeniden örneklenerek hesaplanır.
- Sınama koşulları (65–76) hiçbir uydurmada, ölçeklemede, model seçiminde ya da ölçüt seçiminde kullanılmaz. Onlardan elinde olan tek şey tasarım satırlarıdır; bunlar yalnız kestirim girdisidir.

## 4. Yöntem kuralları

1. **Keşif** serbesttir, ama yalnız eğitim verisinde. Keşif çıktılarını sakla.
2. **Kestirim girdileri.** Bir sınama hücresi için kestirimde yalnız şunlar kullanılabilir: koşulun tasarım satırı; hücrenin ilk CU'sundaki direnç ve kapasite (normalizasyon için); her CU'da ölçülen kapasite (kapasite kaybı); kullanıyorsan her CU'nun `gun` ve `efc` değeri. İlk CU'dan sonraki hiçbir direnç ölçümü girdi olamaz ve sınama hücresine özgü ayar yapılmaz. Tek istisna kopya tabanıdır: tanımı gereği aynı koşulun öbür kopyalarının direncini kullanır.
3. **Ön işleme** (eksik ve aykırı ölçüm kuralları, sıcaklık düzeltmesi, normalizasyon noktasının tanımı, hangi CU'ların kullanılacağı) bir işlev olarak yazılır ve sınama verisine aynen, kendiliğinden uygulanır. Normalizasyon noktası tanım gereği sıfır sapma veriyorsa ne uydurmaya ne hataya girer.
4. **Seçim kuralı** çapraz doğrulamadan önce `dondurma/secim_kurali.md` dosyasına yazılır ve SHA-256'sı günlüğe alınır. Kuralda şunlar bulunur: aday listesi, CV düzeni, puan, yakın sonuçlarda hangisinin seçileceği, yakınsamayan uydurmalar, tohum. Aday eklersen gerekçesini yaz; kural değişmez ve bütün turların çıktısı saklanır.
5. **Puan:** puanın hangi kayıp aralığını temsil ettiğini düşün. Noktalar kapasite kaybı ekseni boyunca eşit dağılmıyor.
6. **CV hatası:** koşul dışarıda CV hatası, sınama hatasının kestirimi değildir. Sınama koşulları eğitimde olmayan bir yük profiliyle yaşlandı.
7. **Aralık dışı:** tasarım satırlarındaki her girdiyi eğitimdeki aralığıyla karşılaştır. Aralık dışındakiler ve eğitimde hiç görülmeyen kategoriler için ne yapılacağını yaz. Eğitimde görülmeyen bir kategori kodu girdi olamaz. Kapasite kaybı ekseninde de, eğitimde hiçbir koşulun ulaşmadığı bölgeye düşen sınama noktaları ayrı raporlanır.
8. **Kestirim eğrileri:** dondurmadan önce tasarım satırları için kestirim eğrilerine (ölçüm olmadan, bir kayıp ızgarasında) bakabilirsin. Aralık dışında bozulan bir terim burada görülür.
9. **Ölçütler** hesaptan önce dosyaya yazılır ve SHA-256'ları günlüğe alınır: S1 için `dondurma/olcutler_egitim.md`, S2 ve S3'ün sınama kısmı için `dondurma/olcutler.md`. Bu dosyalarda şunlar bulunur:
   - hata tanımı ve toplama sırası (nokta, koşul, koşullar arası);
   - kayıp dilimleri ya da düzeyleri; bir dilime en az kaç koşul düşmezse "yetersiz" sayılacağı;
   - tek bir birincil çözümleme ve ikincil çözümlemeler. Aynı karşılaştırmanın iki yolu varsa (CU noktaları mı, eşit kayıp düzeyleri mi) hangisinin birincil olduğu;
   - kopya tabanının ve eşdeğerlik sınırının tanımı. Sınırın ayırt ediciliğini eğitimde dene: kötü olduğu bilinen bir kestirim de sınırın içinde kalıyorsa sınır gevşektir;
   - karar kuralı: "daha iyi" ne demek, çoklu karşılaştırma düzeltmesi, bootstrap sayısı ve tohum. 12 koşulla sonuç kararsız çıkarsa ne yazılacağı;
   - S3 için eşikler ve eşiğe ulaşmayan hücreler.

   Yazılmış bir ölçüt dosyası değiştirilmez. Değişmesi gerekirse yeni sürüm yeni adla yazılır, eskisi kalır ve nedeni günlüğe yazılır.
10. **İkiz kuralı** yalnız tasarım tablolarından kurulur ve `dondurma/ikiz_esleme.csv` olarak dondurulur. Şunlar yazılır: hangi değişkenlerle eşleştiği; birden çok aday ya da hiç aday çıkarsa ne yapıldığı; neyin aktarıldığı (oran mı, mutlak değer mi); aynı kayıpta ara değerin nasıl bulunduğu; kopyaların nasıl ortalandığı; sınama hücresinin kaybı ikizin ulaştığı en büyük kaybı aşarsa ne olduğu.
11. **Sınanacaklar:** sınamada değerlendirilecek bütün kestiriciler ve rolleri (bir ana model, az sayıda ikincil, duyarlılık çeşitleri) dondurmadan önce `dondurma/sinanacaklar.md` dosyasına yazılır. Sınamadan sonra eklenen her şey "sonradan" sayılır.

## 5. Sınama betiği: `dondurma/sina.py`

- **Çağrı:** `sina.py <dondurma_klasoru> <veri_klasoru> <sinama_olcum.csv> <cikti_klasoru>`. `veri_klasoru`, `veri/` içindeki üç dosyayı içerir. `sinama_olcum.csv`, `kit_cu_R_egitim.csv` ile aynı sütunlarda olacak ve koşul 65–76'nın 36 hücresini içerecek.
- **Tek komut:** betik tek komutla çalışır ve çalışırken seçim gerektirmez. S2 ve S3'ün bütün sonuçlarını (ana, ikincil, duyarlılık, tabanlar) bir seferde `cikti_klasoru` altına yazar. Sınama verisinde hiçbir şey yeniden uydurulmaz.
- **Denetimler:** betik başlarken `dondurma/LISTE.sha256` içindeki her dosyanın SHA-256'sını denetler; tutmazsa durur. Girdinin sütunlarını, koşul numaralarını ve hücre sayısını denetler. Beklenmeyen bir durumda sessizce sürmez; durur ve nedenini yazar.
- **Yeniden üretilebilirlik:** paket sürümleri ve tohumlar sabittir. Dondurulan komut `dondurma/SINAMA_KOMUTU.txt` dosyasına birebir yazılır (girdi ve çıktı yolları yer tutucuyla). Komut tam o biçimde denenir: aynı python seçenekleri, `-X utf8` dahil. Dondurmadan sonra tek satır bile değişse SHA tutmaz.
- **Deneme:** eğitim verisinden aynı biçimde bir sahte sınama kur (12 koşul, 36 hücre) ve betiği uçtan uca çalıştır. Ayrıca eksik ölçüm, kısa kalan hücre ve ikizin kapsamını aşan kayıp içeren yapay bir dosyayla dene. Deneme çıktıları `cikti/deneme/` altına yazılır.
- **Çalıştıran:** `sina.py`'yi gerçek sınama için sen çalıştırmayacaksın. Sınama, oturum kapandıktan sonra bu komutla bir kez çalıştırılacak.

## 6. Dondurma ve bitiş

1. Dondurulacak her şey `dondurma/` içinde durur: seçim kuralı, ölçütler, sınanacaklar, ikiz eşlemesi, model parametre dosyaları, ön işleme ve kestirim kodu, `sina.py`, `SINAMA_KOMUTU.txt`.
2. `dondurma/LISTE.sha256` dosyası, `dondurma/` içindeki her dosyanın, `GOREV.md`'nin, `CLAUDE.md`'nin ve `veri/` dosyalarının SHA-256'larını `sha256sum` biçiminde içerir. En üst satıra `date` ile alınmış saat yazılır.
3. `cikti/ozet.md` (Türkçe, kısa): neyi seçtiğin ve neden; S1'in ve S3'ün eğitim kısmının sonuçları; sınamada neyin hesaplanacağı.
4. Son iletine yalnız şunu yaz: `DONDURMA TAMAM` ve `LISTE.sha256` dosyasının kendi SHA-256'sı. Sonra dur ve başka işlem yapma.
