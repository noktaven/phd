# İkinci çalışma: çözümleme planı

Veri: Kirkaldy ve ark. 2024, LG M50T (NMC811 / C–SiOx), 15 koşul, 40 hücre. Yazarın kararları: `Kararlar.md` 40 ve 42.

## 0. Belgenin yeri

- Bu plan direnç değerleri hesaplanmadan ve görülmeden yazıldı. Bağımsız denetimden sonra SHA-256 ile sabitlenir ve dış kayda (GitHub) konur. Sabitlendikten sonra değiştirilmez. Bir sapma gerekirse ayrı bir sapma dosyasına gerekçesiyle yazılır; tek çalıştırmadan önceyse onun da SHA-256'sı dış kayda konur; sonuçta anılır.
- Planı yazarken görülenler:
  1. Verinin yapı notu (`26-Kirkaldy-veri-on-denetimi\cikti\veri_yapisi.md`) ve ön denetim çıktısı (`26-…\cikti\on_denetim_sonuc.txt`): dosya düzeni; dosya, test ve darbe sayımları; darbe örneklemesi ve ortanca darbe süresi (288,2 s); koşulların kapasite kaybı eşik sınıfları (%10, %20, %30, %40); deney 4'ün ayar dosyasındaki sürüş profilinin ortalama akımları (bütün profil 0,18C, karekök ortalama 0,35C).
  2. Veri makalesinin yöntem bölümü (Kirkaldy 2024, 2. bölüm) ve adım 23'te metin aranarak okunan bir cümlesi: sabit akımla ve sürüş profiliyle yaşlanan hücreler arasında, özellikle 10 °C'de, "stark differences" bulunduğu (s. 7; `23-Ikinci-veri-seti-taramasi\cikti\denetim.md`, D36a). Veri sahiplerinin direnç artışını kontrol testi 8'de deney gruplarına göre gösterdiği de biliniyordu (`23-…\cikti\veri_onceki_kullanim.md`, 4. bölüm); şekillerine bakılmadı.
  3. Zenodo açıklamasının `0.1s Resistance` maddesi: değer 25 darbeli GITT'in 12. darbesinden alınıyor, bu darbe "~52% SoC at BoL" (`26-…\veri\zenodo-meta\record.json`).
  4. Yazarın indirdiği beş makalenin okuma notları (`cikti\okuma_notlari.md`).
  5. Birinci makalenin yöntemi ve sonuçları. Planı yazan oturum birinci makalenin sonuçlarını biliyor; tanımlar ve karar kuralları o makaleden aktarıldı ya da uyarlandı (farklar 10.2'de).
  6. Yalnız sentetik veriyle bir güç hesabı (`betik\guc_hesabi.py`, `cikti\guc_hesabi.txt`).
- Ölçüm dosyaları elle açılmadı. Ön denetim betiği yalnız GITT ve PUL dosyalarının zaman ve akım sütunlarını, özet dosyalarının set ve C/10 kapasite sütunlarını okudu ve yalnız sayım ve sınıf yazdı; gerilim sütunu okunmadı, direnç hesaplanmadı. Özet dosyalarının `0.1s Resistance [Ohms]` sütunu ve bozunma modu sütunları okunmadı.
- Bağımsız denetim ve yanıtı: `cikti\plan_denetimi.md`, `cikti\plan_denetimi_yanit.md`.

## 1. Soru ve kapsam

**Soru A (birinci makalenin C1'inin karşılığı).** Aynı kapasite kaybında direnç koşula göre eş hücre saçılımından daha çok değişiyor mu, bu fark kayıpla büyüyor mu?

**Soru B (C2'nin karşılığı).** Kapasite kaybından direnç kestiren tek bir eğri, kurulmasında kullanılmayan koşullarda eş hücre saçılımı içinde kalıyor mu; hangi kayıp diliminde aşıyor?

**Kapsam dışı (sonraki tur):** stres etkenli direnç modeli; direnç ölçütlü ömür sonu (1,5 R0'a ulaşılan kayıp, kapasite ve direnç ölçütlerinin sırası); sürüş profiliyle eşleşen sabit akım karşılaştırması (deney 4 ile 5; ortalama akım eşleşmiyor: 0,18C ile 1C); Stroebl 2024 verisi; zaman ölçeği ayrıştırması; yük altındaki darbeler (PUL); bozunma modu sütunları.

## 2. Veri

- Kaynak: Kirkaldy, Samieian, Offer, Marinescu, Patel 2024, J. Power Sources 603:234185; veri Zenodo 10.5281/zenodo.10637534 sürüm 1 (CC BY 4.0). Yerel kopya `26-Kirkaldy-veri-on-denetimi\veri\kirkaldy2024\` (7 dosya; boyut ve Zenodo MD5'i tutmadan "tamam" yazılmıyor: `26-…\betik\indir.py` satır 64–67, günlük `26-…\cikti\indirme.log`).
- Koşul = (deney, yaşlanma sıcaklığı). Hücre = (deney, hücre harfi). 15 koşul, 40 hücre:

| Deney | SOC penceresi, deşarj | 10 °C | 25 °C | 40 °C |
|---|---|---|---|---|
| 1 | 0–30 %, 1C | A B J | D E F | K L M |
| 2,2 | 70–85 %, 1C | A B | C D | E F |
| 3 | 85–100 %, 1C | A B C | D E F | G H I |
| 4 | 0–100 %, WLTP | A B C | D E | F G H |
| 5 | 0–100 %, 1C | A B C | D E | F G H |

  Bütün deneylerde şarj 0,3C; kontrol testleri 25 °C'de (`veri_yapisi.md` 2. bölüm). Takvim koşulu yok.
- Bütün hücreler çözümlemeye girer. Değere bakılarak hücre ya da nokta dışlanmaz; yalnız 3. bölümdeki tanımsızlık kuralları uygulanır ve her biri sayılarak yazılır.
- **Okunacaklar (yalnız bunlar):**
  - Hücre başına özet: `Summary Data/Performance Summary/Expt <e> - cell <X> (<T>degC) - Processed Data.csv`; sütunlar `Ageing Sets` ve `C/10 Capacity [mA h]`. Sıcaklık dosya adından.
  - Uzun kontrol testinin 25 darbeli GITT dosyası: `Processed Timeseries Data/GITT Voltage Curves/cell <X>/… - RPT<n> - 25-pulse GITT 0.5C discharge data.csv`; sütunlar `Time (s)`, `Voltage (V)`, `Current (mA)`, `Temperature (degC)` (sıcaklık yalnız 7. bölümdeki betimsel denetim için).
- **Okuma biçimi:** ön denetimdeki gibi. Zip'ler açılmadan okunur; dosya ve klasör adları büyük-küçük harf ayrılmadan eşlenir (deney 5'te klasör adı `Cell A`). CSV, `_csv_oku()` (`on_denetim.py` satır 146–149) gibi okunur: utf-8, `errors="replace"`, `usecols`, `index_col=False`; buna `float_precision="round_trip"` eklenir. Değerler `pd.to_numeric(errors="coerce")` ile sayıya çevrilir; set numaraları `_setler()` (satır 444–446) gibi sonlu değerlerden tam sayıya. İşlenmiş GITT dosyalarında parça dosyası yok (`veri_yapisi.md` 1. bölüm); çıkarsa `_oku_zs()` (satır 169–183) gibi ad sırasıyla birleştirilir ve sayılır.
- **Okunmayacaklar:** öbür özet sütunları (`0.1s Resistance [Ohms]`, `SoH`, `LAM *`, `LLI` ve öbürleri), PUL, C/2 ve 5 darbeli GITT dosyaları, ham veri.

## 3. Ölçüler

### 3.1 Kapasite kaybı

Set n'nin kapasitesi C_n = özet dosyasında `Ageing Sets` = n satırının `C/10 Capacity [mA h]` değeri. Kayıp x_n = 1 − C_n / C_0, C_0 set 0'ın değeri. RPT n, set n'nin satırıdır (örnek defterin kuralı; ön denetimde B8 GEÇTİ). Sonlu olmayan C_n o noktayı tanımsız yapar; C_0 tanımsızsa hücrenin bütün noktaları tanımsızdır. Set numaraları 0'dan birer artarak gitmiyorsa ya da bir numara yineleniyorsa (beklenmiyor; 8.3, Ö1) hücrenin bütün noktaları tanımsızdır.

### 3.2 Direnç ölçülen noktalar

Direnç yalnız 25 darbeli GITT dosyası bulunan RPT'lerde (çift numaralı, uzun kontrol testleri) hesaplanır. Hücre başına 5–8 uzun test var (`on_denetim_sonuc.txt` 2. bölüm). Bir noktanın x'i aynı RPT'nin C/10 kapasitesinden gelir.

### 3.3 Darbelerin bulunması

Satırlar dosyadaki sırasıyla tutulur; zamanı ya da akımı sonlu olmayan satır atılır (aslındaki süzgeç, `_oku_zs()` satır 180–183); sıralama yapılmaz. Gerilim yalnız kullanıldığı örneklerde denetlenir (3.4). İki satırdan az kalan test tanımsızdır. Darbeler ön denetim betiğinin kuralıyla bulunur (`26-Kirkaldy-veri-on-denetimi\betik\on_denetim.py`, SHA-256 `ede3711a4adea38dfdfd943abf9b2e9815edf66d56c666d0e929033af4534e6c`):

- Sabitler (satır 64–68): `C_NOM_MAH` = 4865 mAh; `DARBE_ESIK`, darbe örneği |I| ≥ C/20; `AKIMSIZ_ESIK`, akımsız örnek |I| ≤ C/100; `C_SINIFLARI` 0,05 … 3C; `NOKTALAR` (satır 68) nokta toleranslarıdır, burada yalnız 1 s (0,05 s) ve 10 s (0,10 s) kullanılır.
- `darbe_cozumle()` (satır 192–228) içindeki kesimleme ve gruplama: |I| ≥ C/20 olan örnekler işaretlerine göre ardışık kesimlere ayrılır (satır 198–202); işaretsiz kesim atlanır, tek örnekli kesim darbe sayılmaz (satır 205–210); C sınıfı `_sinif()` (satır 186–189) ile ortanca |I|/C'nin logaritmaca en yakın sınıfıdır, ±%10 içindeyse sınıf içidir (satır 211–212); her darbe yönü (eksi, artı), C sınıfı ve sınıf içinde olup olmadığıyla gruplanır (satır 213, 222–223); en çok darbeli grup baskın gruptur, eşitlikte dosyada ilk görülen grup (satır 226). Aynı işlevin yan işleri kullanılmaz: boş girdi denetimi (194–196), zaman sırası bayrağı (197; eksi zaman adımları 3.4 ve 3.5'te ayrıca ele alınır), süre, ilk 2 s örnekleme aralığı, nokta ve boşluk hesapları (215–219, 221), darbe öncesi akımsız örnek denetimi (220; aynı kural 3.4'te yazılı), baskın dışı darbe sayısı (227). t0, darbenin ilk örneğinin zamanıdır (214).
- Baskın gruptaki darbeler dosya sırasıyla 1'den 25'e numaralanır. Baskın grup (eksi, 0,5C, sınıf içi) değilse ya da darbe sayısı 25 değilse o testin bütün noktaları tanımsızdır. (Ön denetimde 265 testin hepsi 25 darbeli, baskın grup eksi işaretli 0,5C; eksi akım deşarjdır.)

Yeni betik bu kesimleme ve gruplamayı birebir kopyalar; her darbenin ilk ve son örneğinin sırasını (a ve b − 1) da döndürür. Kopyanın aynı darbeleri bulduğu sahte veride ve gerçek veride darbe sayısıyla denetlenir (8.3).

### 3.4 Darbe direnci

- Dinlenme örneği: darbenin ilk örneğinden hemen önceki örnek (sıra a − 1); |I| ≤ C/100 olmalıdır (ön denetimde 6625 darbenin hepsinde böyle). a = 0 ise ya da örnek akımsız değilse darbenin direnci tanımsızdır.
- τ süresindeki direnç: R(τ) = [V(t*) − V_d] / [I(t*) − I_d]. V_d, I_d dinlenme örneğinin gerilimi ve akımı; t*, darbenin kendi örnekleri (a … b − 1) içinde zamanı t0 + τ'ya en yakın örnek (eşitlikte önceki). |t* − (t0 + τ)| ≤ tol + 1e-9 değilse (tol: 1 s için 0,05 s, 10 s için 0,10 s) R(τ) tanımsızdır. Akım A'ya çevrilir, R ohm.
- V_d ya da V(t*) sonlu değilse, dinlenme örneğinden t*'a kadar bir zaman adımı eksiyse (zaman geri gidiyorsa) ya da R sonlu ve sıfırdan büyük değilse R(τ) tanımsızdır.
- Ana ölçüde τ = 1 s.

### 3.5 Darbenin SOC'si

- Darbe süresi d_j = t_b − t0; t_b darbeden sonraki ilk örneğin zamanı (ön denetimdeki süre tanımı, `darbe_cozumle()` satır 215; darbe dosyanın son satırında bitiyorsa son örneğin zamanı). a … b aralığında eksi zaman adımı varsa d_j tanımsızdır. Darbenin anma süresi d*_j = 720 / |Ī_j| s (200 mAh; Ī_j darbe örneklerinin ortalama akımı, A). Darbe j "tamdır": d_j tanımlı ve d_j ≥ 0,95 · d*_j.
- Her darbe 200 mAh'dir (veri makalesi, `veri_yapisi.md` 4. bölüm). k. darbenin girişindeki SOC: s_k = 1 − 200 · (k − 1) / C_n, C_n aynı RPT'nin C/10 kapasitesi (mAh). s_k yalnız 1 … k − 1 numaralı darbelerin hepsi tamsa tanımlıdır.
- 1. darbeden önce hücre doludur: her alt testten önce 4,2 V'a CC-CV şarj ve 1 saat dinlenme (`veri_yapisi.md` 4. bölüm). Baskın grup dışındaki kesimler (3.3'teki kesimleme, en az iki örnekli; yükü q, kesimin kendi örnekleri üzerinden yamuk kuralıyla ∫|I| dt) bu hesabı şu iki durumda bozar: (i) 1. darbeden önce, son artı yönlü (şarj) kesimden sonra gelen ve yükü en az 20 mAh olan eksi yönlü bir kesim (1. darbeden önce hiç şarj kesimi yoksa 1. darbeden önceki bütün eksi yönlü kesimler sayılır); (ii) 1. darbe ile R50'yi kuşatan ikinci darbe (k + 1, 3.6) arasında, yönü ne olursa olsun yükü en az 20 mAh olan bir kesim. İki durumda da testin bütün s'leri tanımsızdır (sayısı Ö6).
- Gerekçe: anma yükü, dinlenmelerin örnekleme hızı bilinmediği için yük integralinin darbe kenarlarında yapacağı hatadan ve darbeler arasındaki eksi zaman adımlarından etkilenmez. Ölçülen yük yalnız denetim ve betimleme içindir: darbe içi yük q_j (darbenin kendi örnekleri a … b − 1, yamuk kuralı; Ö8) ve bütün satırlar üzerinden Q(k) = −∫ I dt (1. darbenin ilk örneğinden k. darbenin ilk örneğine; aralıkta eksi zaman adımı varsa hesaplanmaz; 7.7).

### 3.6 Ana ölçü: %50 SOC'de 1 s direnci

s_k ≥ 0,5 > s_{k+1} koşulunu sağlayan ilk k için (ikisi de tanımlı):

w = (s_k − 0,5) / (s_k − s_{k+1}),  R50 = (1 − w) · R_k(1 s) + w · R_{k+1}(1 s).

Böyle bir k yoksa ya da R_k(1 s), R_{k+1}(1 s)'den biri tanımsızsa R50 tanımsızdır.

Gerekçe: darbe numarası sabit tutulursa hücre kapasite kaybettikçe aynı darbe daha düşük bir SOC'ye düşer. Zenodo açıklaması 12. darbeyi yeni hücrede "~52% SoC" diye anıyor; 200 mAh'lik darbeler ve 4 865 mAh ile 12. darbenin girişi yaklaşık %54,8, sonu (13. darbenin girişi) %50,7'dir; %50 yeni hücrede 13. ve 14. darbelerin girişleri arasına düşer (%50,7 ve %46,6). Yüke dayalı SOC, aynı kayıptaki hücrelerde aynı biçimde tanımlanır (4,2 V'taki dolu hâl ve C/10 kapasitesi). Elektrot dengesinin koşula göre kayması bu tanımda da SOC'nin anlamını değiştirebilir; yalnız tanımın dayanağı, birinci makaledeki gerilimle tanımlı SOC'den farklıdır.

### 3.7 Göreli direnç

R0 = hücrenin set 0'daki R50'si; z_n = ln(R50_n / R0). R0 tanımsızsa hücre bütün çözümlemelerden düşer (sayılır).

### 3.8 Duyarlılık ölçüleri (betimsel)

- S1: R50 yerine 12. darbenin 1 s direnci (SOC aradeğerlemesi yok).
- S2: 1 s yerine 10 s, aynı SOC aradeğerlemesiyle.

Her duyarlılık ölçüsü için R0, z, tanımsızlıklar, düzeylere ulaşma ve bütün çözümlemeler o ölçüyle baştan kurulur.

## 4. Çözümleme A: eşit kayıpta koşullar arası fark ve eş hücre saçılımı

### 4.1 Eşit kayıpta değer

Bir hücrenin x ve z'si tanımlı uzun testleri set sırasıyla dizilir (set 0 dahil: x = 0, z = 0); z'si tanımsız testler atlanır, aradeğerleme onların üstünden yapılır ve böyle atlanan test sayısı yazılır. Bir L düzeyi için x_j < L − 1e-9 ve x_{j+1} ≥ L − 1e-9 koşulunu sağlayan ilk ardışık çift (j, j + 1) alınır:

w = min(max((L − x_j) / (x_{j+1} − x_j), 0), 1),  z(L) = z_j + w · (z_{j+1} − z_j).

Böyle bir çift yoksa hücre L'ye ulaşmamıştır. Aynı kural 5. bölümde herhangi bir x > 0 için kullanılır; x ≤ 0 için aradeğerleme yapılmaz.

### 4.2 Nicelikler

L'ye en az iki hücresi ulaşan koşullar L'ye girer; bu koşullardan yalnız L'ye ulaşan hücreler kullanılır. K: giren koşul sayısı; n_c: koşulun L'ye ulaşan hücre sayısı; N = Σ n_c; n̄: n_c'lerin harmonik ortalaması.

- Eş hücre saçılımı: σw(L)² = Σ_c Σ_i (z_ci − z̄_c)² / Σ_c (n_c − 1).
- Koşullar arası yayılma: σb(L) = koşul ortalamalarının (z̄_c) standart sapması (payda K − 1).
- Oran r(L) = σb / σw. Gürültü düzeltmeli oran r_d(L) = √max(σb² − σw²/n̄, 0) / σw. Koşul etkisi yokken r yaklaşık 1/√n̄'dir, yani 1 değil (sentetik hesapta 7 koşul ve 18 hücrede ortanca 0,62; `cikti\guc_hesabi.txt`); karar 4.4'teki sınamaya dayanır.

### 4.3 Düzeyler

- Birincil düzey: L = 0,20.
- İkincil düzeyler: 0,05; 0,10; 0,15; 0,25; 0,30.
- En az 4 koşulun girdiği düzey çıkarım düzeyidir; öbürleri yalnız betimsel verilir. Hangi düzeylerin girdiği yalnız kapasite verisinden ve z'nin tanımlı olup olmamasından belirlenir. Ön denetime göre en az iki hücresi eşiğe ulaşan koşul %10'da 13, %20'de 7, %30'da 3'tür; bunlar üst sınırdır (ön denetim ulaşmayı bütün RPT'lerden saydı, burada yalnız z'si tanımlı uzun testlerden sayılır).

### 4.4 Sınama ve karar

- İstatistik: tek yönlü varyans çözümlemesinin F'si, F = [Σ_c n_c (z̄_c − z̄)² / (K − 1)] / [Σ_c Σ_i (z_ci − z̄_c)² / (N − K)], z̄ giren bütün hücrelerin ortalaması.
- Permütasyon: hücre değerleri, koşulların hücre sayıları korunarak koşullara rastgele yeniden dağıtılır, 10 000 kez (ayrıntı 8.5). F* ≥ F · (1 − 1e-12) olanlar sayılır; p = (1 + sayı) / 10 001.
- Sıfır varsayımı "hücre değerlerinin dağılımı koşuldan bağımsızdır". Yalnız eş hücre saçılımının koşula göre farklı olması da bu varsayımı reddettirebilir; sonuçta bu yazılır.
- Birincil karar (L = 0,20, düzeltmesiz α = 0,05): p < 0,05 ise "aynı kayıpta koşullar arası fark eş hücre saçılımından büyük: gösterildi"; değilse "gösterilmedi". 0,20 çıkarım düzeyi değilse "sınanamadı".
- İkincil düzeyler: 0,20 dışındaki çıkarım düzeylerinin p'leri kendi aralarında Holm'la düzeltilir (Holm ailesinde 0,20 yoktur). p'ler küçükten büyüğe p_(1) ≤ … ≤ p_(m) dizilir; düzeltilmiş p̃_(i) = max_{j ≤ i} min(1, (m − j + 1) · p_(j)). p̃ < 0,05 olan düzey "ikincil düzeyde gösterildi" diye yazılır; 9. bölümdeki okumaya girmez.
- "Gösterilmedi", fark yok demek değildir. Güç (sentetik; 7 koşul, 18 hücre, F dağılımıyla yaklaşık): koşul etkilerinin standart sapması σw'nin 1,5 katıysa %82, 1 katıysa %54, yarısıysa %17 (`cikti\guc_hesabi.txt`).
- Betimsel aralık: r(L) için koşullar yerine koyarak yeniden örneklenir, 10 000 kez; yüzdelik %95 aralık (ayrıntı 8.5). Karar bu aralığa dayanmaz.

### 4.5 Kayıpla büyüme

- Sabit küme: %20'ye en az iki hücresi ulaşan koşullar (K_S) ve bu koşullarda %20'ye ulaşan hücreler. Bu hücreler daha düşük düzeylere de ulaşmıştır. Küme bütün düzeylerde aynı kaldığı için, hangi koşulların yüksek kayba ulaştığı karşılaştırmaya karışmaz.
- D = r_S(0,20) − r_S(0,10); r_S, 4.2'deki oran, yalnız bu kümede. Alt düzey 0,10'dur, 0,05 değil: en hızlı yaşlanan koşullarda ilk uzun testte kayıp %5'i geçmişse z(0,05) yalnız set 0 ile o test arasındaki doğrunun bir noktası olur. Kümede ilk uzun testinde (set 0'dan sonraki) kaybı 0,05'i, 0,10'u ve 0,20'yi geçmiş hücre sayıları D'nin yanında yazılır. (İlk uzun testi 0,20'yi geçmiş bir hücrede z(0,10) tam olarak z(0,20)'nin yarısıdır; bu, D'yi sıfıra, yani tutucu yöne çeker.)
- Aralık: koşul jackknife'ı. Her koşul bir kez çıkarılarak D_(−c) hesaplanır; D̄ bunların ortalaması; SE = √[(K_S − 1)/K_S · Σ_c (D_(−c) − D̄)²]; %95 aralık D ± t_{0,975; K_S − 1} · SE. Rastgelelik gerektirmez.
- Karar (K_S ≥ 6 ise): alt sınır > 0 → "kayıpla büyüme gösterildi"; üst sınır < 0 → "kayıpla küçüldü"; öbür durumlarda "gösterilmedi". K_S < 6 ise ya da bir D_(−c) tanımsızsa (σw = 0) karar "sınanamadı"dır; D betimsel verilir.
- Betimsel: r_S(0,05) ve r_S(0,15); D için koşul bootstrap'ının yüzdelik aralığı (iki düzey aynı çekilişle, 8.5).

### 4.6 Betimsel çıktılar

Her düzeyde koşul ortalamaları ve hücre sayıları; sıcaklığa göre havuzlanmış σw (aynı sıcaklıktaki koşullar içinde; eş hücre saçılımı koşula bağlı olabileceği için: Nikolov 2024, `cikti\okuma_notlari.md` 3. bölüm); gürültü düzeltmeli oran.

## 5. Çözümleme B: dışarıda tutulan koşullarda tek eğri

### 5.1 Tek eğri

Düzey ortalaması eğrisi (birinci makalenin 2.3'teki (b) taban eğrisi). λ_m = 0,025 · m (m = 1, 2, …, 18). f_m: eğitim hücrelerinden λ_m'ye ulaşanların z(λ_m)'lerinin ortalaması (hücre ağırlıklı; 4.1'deki kural); m_m bu hücrelerin sayısı. Eğri, m' ≤ m olan her düzeyde en az iki eğitim koşulunun en az birer hücresinin ulaştığı en büyük m'ye (M) kadar tanımlıdır. M = 0 ise o katın eğrisi ve bütün tahminleri tanımsızdır.

f(x) = 0 (x ≤ 0); (0, 0) ile (λ_1, f_1) arasında ve ardışık λ'lar arasında doğrusal; x > λ_M için tanımsız (dışarıya uzatılmaz; düşen noktalar sayılır).

### 5.2 B1 (ana): koşul dışarıda bırakarak

15 kat. Her katta eğri öbür 14 koşulun hücrelerinden kurulur; dışarıda tutulan koşulun hücrelerinin set 0 dışındaki, x ve z'si tanımlı bütün uzun testleri tahmin edilir. Hata, direncin yüzdesi olarak: e = exp(z − f(x)) − 1.

### 5.3 Eş hücre tabanı

Birinci makalenin σw tabanı (`taslak.md` 2.3). Her nokta (koşul c'nin i hücresi, kayıp x) için c'nin öbür hücreleri 4.1'deki kuralla aynı x'te aradeğerlenir; ulaşan öbür hücre sayısına 1 eklenerek k bulunur (x ≤ 0 ise k = 1). k ≥ 2 ise δ = z − (noktanın z'si ile öbürlerinin ortalaması, k değer üzerinden). Bir kayıp diliminde σw² = Σ δ² / Σ [(k − 1)/k]; taban F = 100 · √(e^{2σw²} − 2 e^{σw²/2} + 1), direncin yüzdesi olarak: koşul ortalamasını kusursuz bilen bir kestiricinin beklenen hatası.

### 5.4 Eğrinin kendi hatası için düzeltme

Koşul etkisi yokken de tek eğrinin hatası tabandan büyük çıkar, çünkü eğri az hücreden kestirilir (yüksek kayıpta az eğitim hücresi var); bu, "aşıyor" yönünde bir yanlılıktır. Düzeltme: her nokta için m_p, noktanın x'ini kuşatan iki düzeyde o katın eğriye katılan eğitim hücresi sayılarının (5.1'deki m_m) küçüğüdür (x ≤ λ_1 ise m_1). Koşul etkisi yokken eğrinin varyansı en çok σw²/m_p'dir. Dilimde σ'² = σw² · (1 + ort_p(1/m_p)); düzeltilmiş taban F' aynı formülle σ'den; karar istatistiği Q'_s = RMSE_s / F'_s. Düzeltmesiz Q_s = RMSE_s / F_s betimsel verilir.

### 5.5 Ölçüt ve karar

- Ortak küme: e'si tanımlı ve k ≥ 2 olan noktalar. Dilimler noktanın x'ine göre: x ≤ 0,10; 0,10 < x ≤ 0,20; x > 0,20.
- RMSE_s = 100 · √ort(e²), dilimin ortak kümedeki noktaları üzerinden (nokta ağırlıklı).
- Aralık: koşul jackknife'ı, ln Q'_s üzerinde. K_s, dilimde ortak kümeye en az bir nokta veren koşulların sayısı. Bu koşullardan her biri bir kez veriden tümüyle çıkarılır: kalan 14 koşulla B1 baştan yapılır (çıkarılan koşul öbür katların eğitiminden de çıkar; eğriler, m_p'ler ve tahminler yeniden kurulur) ve Q'_s kalan koşulların dilimdeki noktalarından hesaplanır (bir yinelemede dilimde ortak kümeden nokta kalmazsa ya da F' = 0 ise Q'_(−c) tanımsızdır). SE ve aralık 4.5'teki gibi (t_{0,975; K_s − 1}); aralık exp ile Q' ölçeğine çevrilir.
- Karar (K_s ≥ 6 ise): alt sınır > 1 → "tek eğrinin hatası eş hücre saçılımını aşıyor"; üst sınır < 1,25 → "eş hücre saçılımı içinde"; öbür durumlarda "karar yok". K_s < 6 ise ya da bir Q'_(−c) tanımsızsa yalnız betimsel.
- 1,25'in anlamı: küçük σ'da Q'² ≈ 1 + (σ_k / σw)², σ_k koşuldan gelen sapmanın standart sapması; Q' = 1,25, σ_k ≈ 0,75 σw'ye karşılık gelir. Birinci makaledeki sonradan yazılmış ±σw ölçütünden daha dardır.
- Betimsel: Q_s ve Q'_s için koşul bootstrap'ının yüzdelik aralığı (8.5; bootstrap'ta tahminler yeniden kurulmaz); koşul ağırlıklı RMSE (önce koşul içinde ort(e²), sonra koşullar üzerinden ortalama) ve buna göre Q'; koşul başına RMSE ve Q'.

### 5.6 B2 (ikincil, betimsel): sabit akımdan sürüş profiline

Eğitim deney 1, 2,2, 3 ve 5 (12 koşul, 32 hücre); sınama deney 4'ün üç koşulu (8 hücre). Aynı eğri, hata, taban ve düzeltme; dilim ve koşul başına RMSE, F, F', Q ve Q'. Aralık ve karar yok: üç koşul var ve veri sahiplerinin sürüş profili ile sabit akım arasındaki farka dair nitel cümlesi plan yazılırken biliniyordu (0. bölüm). B2 bir aktarım sınaması değildir: eşleşen sabit akım karşılaştırması yapılmaz ve deney 4'ün ortalama akımı sabit akımlı deneylerinkinden farklıdır.

### 5.7 Betimsel çıktılar

Ortak kümede iki karşılaştırma tabanı: aynı koşulun öbür hücrelerinin ortalaması (eş hücre tabanı; yalnız bağlam için, dışarıda tutulan koşulun kendisini kullanır) ve değişimsiz kestirici (z = 0). Eğrinin bittiği yerden ötede kalan, k = 1 olan (x ≤ 0 olanlar ayrıca) ve tanımsız noktaların sayıları.

## 6. Duyarlılık çözümlemeleri

S1 ve S2 (3.8) için 4.2'deki oranlar ve aralıklar, 4.4'teki p'ler (Holm'suz), 4.5'teki D ve 5.5'teki Q'_s, jackknife aralıklarıyla. Karar verilmez; ana ölçünün kararlarıyla yan yana yazılır.

## 7. Veri özellikleri (betimsel)

1. Tanımsızlık sayıları, nedenine göre (3.1–3.7): test, darbe, nokta ve hücre düzeyinde.
2. Eksi zaman adımı bulunan testler (ön denetimde 2): her birinin deneyi, hücresi ve RPT'si; adımın hangi iki darbe arasında ya da hangi darbenin içinde olduğu; etkilenen darbe ve nokta.
3. Her GITT testinde sıcaklık sütununun ortancası; ortancası 25 °C'den 2 °C'den çok sapan test sayısı. Sıcaklık düzeltmesi yapılmaz, test dışlanmaz.
4. R50 için kullanılan darbe numarası ve 12. darbenin SOC'si (s_12), kayıp dilimine göre.
5. Ardışık uzun testler arasında kaybın 5 yüzde puanından çok arttığı aralık sayısı (eşit kayıp değerinin kaba olduğu yerler); z'si tanımsız olduğu için atlanan test sayısı (4.1).
6. Baskın grup dışında kalan, en az iki örnekli kesimlerin yerine (1. darbeden önce, darbeler arasında, 25. darbeden sonra) ve yönüne göre sayısı.
7. Ölçülen yük Q(k) ile anma yükü 200 · (k − 1) mAh arasındaki farkın dağılımı (R50'yi kuşatan darbeye kadar).

## 8. Çalıştırma kuralları

1. Kod bu plana göre yazılır. Kod yazılırken ölçüm değeri görülmez: betik geliştirmede yalnız sahte veriyle çalışır; sahte verinin beklenen sonuçları üreticinin kendi tasarımından, çözümleme betiğinden bağımsız hesaplanır (adım 24 ve 26'daki düzen).
2. Kod bağımsız bir denetçiye okutulur. Kodun, sahte sınama çıktısının, biçim ön denetimi betiğinin ve çalıştırma betiğinin SHA-256'ları gerçek çalıştırmadan önce dış kayda (GitHub) konur. Paket sürümleri çalıştırma betiğinde sabitlenir (`uv run --with pandas==… --with numpy==… --with scipy==…`).
3. **Biçim ön denetimi** (gerçek çalıştırmadan önce). Aynı okuma ve darbe bulma işlevleriyle bütün dosyalar okunur; ekrana ve dosyaya yalnız GEÇTİ/KALDI ve sayımlar yazılır; direnç hesaplanmaz, gerilimin yalnız sonlu olup olmadığına bakılır.
   - Ö1. 40 hücrenin özet dosyası okunuyor; her birinde set numaraları 0'dan birer artıyor, yinelenmiyor ve set sayısı hücrenin C/10 dosya sayısını tutuyor. Beklenen 40/40.
   - Ö2. Her çift sette 25 darbeli GITT dosyası var: deney 1, 2,2, 3, 4, 5'te 63, 42, 56, 40, 64; toplam 265. Her uzun testin C/10 kapasitesi sonlu.
   - Ö3. Her testte baskın grup (eksi, 0,5C, sınıf içi) ve 25 darbe. Beklenen 265/265.
   - Ö4. 6625 darbenin her birinde hemen önceki örnek akımsız ve 1 s noktasında (±0,05 s) bir darbe örneği var; gerilim bu iki örnekte sonlu. Beklenen 6625/6625. (10 s noktası için bilgi: ön denetimde 6608/6625.)
   - Ö5. Eksi zaman adımı bulunan test sayısı. Beklenen 2 (ön denetimdeki B11); yerleri 7.2'deki gibi yazılır.
   - Ö6. 3.5'teki (i) ya da (ii) durumu bulunan test sayısı. Geçme koşulu 0 (gerçek sayı bilinmiyor; ön denetim bu kesimlerin yerini, yönünü ve yükünü saymadı).
   - Ö7. Ö5'teki iki test dışında, R50'yi kuşatan darbeden önce tam olmayan (3.5) bir darbesi bulunan test sayısı. Geçme koşulu 0.
   - Ö8. Ö5'teki iki test dışında, R50'yi kuşatan darbeden önceki darbelerin darbe içi yükü q_j: en küçüğü, ortancası, en büyüğü ve 190–210 mAh dışında kalanların sayısı. Geçme koşulu: ortanca 190–210 mAh içinde (anma yükü kabulünün sınanması); öbür sayılar yalnız yazılır.
   - Ö5'teki iki testte 3.4–3.5'in tanımsızlık kuralları olduğu gibi uygulanır; etkilenen darbe ve noktalar 7.2'de sayılır.
   - Geçme ölçütü: Ö1–Ö5 beklenen sayıları, Ö6–Ö8 geçme koşullarını tam veriyorsa geçer. Bir sapma varsa çözümleme çalıştırılmaz; sapma, direnç hesaplanmadan, sapma dosyasına yazılır ve ele alınışı (kural değişikliği ya da olduğu gibi kabul) o dosyanın SHA-256'sı dış kayda konduktan sonra uygulanır.
4. Tek çalıştırma. Çıktılar yalnız bütün hesaplar bitince yazılır. Hata olursa yalnız bölüm ve hata türü yazılır, değer yazılmaz. Düzeltme gerekirse sapma dosyasına yazılır, düzeltilmiş kodun SHA-256'sı dış kayda konur, sonra yeniden çalıştırılır; bu da sonuçta anılır.
5. **Rastgelelik.** Her (çözümleme, ölçü, düzey ya da dilim) için ayrı üreteç: `np.random.default_rng([20261122, a, m, l])`. a: 1 = A permütasyonu, 2 = A'da r(L) bootstrap'ı, 3 = A'da D bootstrap'ı, 4 = B1'de Q ve Q' bootstrap'ı (betimsel; B2'de aralık yok); m: 0 = ana ölçü, 1 = S1, 2 = S2; l: düzeyin (0,05 … 0,30 → 0 … 5) ya da dilimin (0 … 2) sırası, D için 0. Koşul sırası deney (1; 2,2; 3; 4; 5), sonra sıcaklık (10, 25, 40); hücre sırası harf.
   - Permütasyon: hücre değerleri bu sırayla bir vektöre dizilir, `rng.permutation(N)` ile karıştırılır; ilk n_1 değer 1. koşula, sonraki n_2 değer 2. koşula atanır, böyle sürer.
   - Bootstrap: her çekilişte `rng.integers(0, K, K)`; çekilen koşullar bütün hücreleri ya da noktalarıyla kullanılır, yinelenen koşul ayrı koşul sayılır. 10 000 çekiliş; aralık `np.percentile(değerler, [2.5, 97.5])` (doğrusal). σw = 0 ya da F_s = 0 çıkan çekiliş atılır, sayısı yazılır; tek ayrı koşul içeren çekilişte σb = 0 kalır, atılmaz. D'de iki düzey aynı çekilişle hesaplanır.
   - p = 0,05 yakınında permütasyonun Monte Carlo hatası yaklaşık 0,002'dir; karar hesaplanan p'ye göre verilir.
6. Çıktı ne olursa olsun yayımlanır. Çıktılar görüldükten sonra bir kod hatası bulunursa ilk çıktı da yayımlanır; düzeltme sapma dosyasına yazılır, düzeltilmiş sonuç "çalıştırmadan sonra düzeltildi" etiketiyle verilir. Çalıştırmadan sonra eklenen her çözümleme "sonradan" etiketi taşır ve bu planın sonuçlarından ayrı yazılır.
7. Bu çalıştırma bütün hücrelerin direnç değerlerini ortaya çıkarır. Bu yüzden sonraki turdaki stres etkenli model ve direnç ölçütlü ömür sonu, ancak planları bu çalıştırmadan önce sabitlenip dış kayda konursa ön kayıtlı sayılır; öbür durumda "sonradan" etiketi taşır.

## 9. Sonuçların okunması (önceden yazılan)

**Soru A.** İki karar: A1, %20'de koşul farkı (4.4: gösterildi / gösterilmedi / sınanamadı); A2, kayıpla büyüme (4.5: gösterildi / kayıpla küçüldü / gösterilmedi / sınanamadı). A2'nin sabit kümesi %20'ye giren koşullardır; A1 sınanamıyorsa (4'ten az koşul) A2 de sınanamaz (6'dan az koşul) ve sonuç "sınanamadı"dır.

| A1 \ A2 | gösterildi | kayıpla küçüldü | gösterilmedi | sınanamadı |
|---|---|---|---|---|
| gösterildi | yinelendi | çelişti (büyüme yönü); fark gösterildi | kısmen: fark gösterildi, büyüme gösterilmedi | kısmen: fark gösterildi, büyüme sınanamadı |
| gösterilmedi | kısmen: büyüme gösterildi, %20'de fark gösterilmedi | çelişti (büyüme yönü) | kararsız | kararsız; büyüme sınanamadı |

**Soru B** (5.5'teki kararlar). Yineleme etiketi yalnız x > 0,20 diliminde verilir: "aşıyor" → yinelendi; "içinde" → çelişti; "karar yok" ya da K_s < 6 → kararsız. x ≤ 0,10 ve 0,10 < x ≤ 0,20 dilimlerinin kararları yansız adlarıyla ("aşıyor", "içinde", "karar yok") yazılır; birinci makaleyle karşılaştırma Q'_s değerleri ve aralıklarıyla anlatılır, etikete bağlanmaz. Gerekçe: "aşıyor" kararı büyüklük söylemez; koşulların çok olduğu düşük dilimde eş hücre saçılımı büyüklüğünde bir koşul etkisi (Q' ≈ 1,4) de "aşıyor" verir. Birinci makalede yaklaşık %10'a kadar koşul etkisi bu büyüklükteydi ve tek eğrinin bedeli küçük sayılmıştı; %10–20 arasında tek eğri WLTC hücrelerinde eş hücre tabanını aşıyordu ve %20'nin ötesinde eşlemenin koşula özgü olması gerektiği yazıldı (`taslak.md` 4.2).

x > 0,20 diliminde σw az sayıda hücreden (en çok %20'ye ulaşan 18 hücre) gelir; "içinde" kararına ulaşılması beklenmez. Bu dilimde sonuç pratikte "yinelendi" ya da "kararsız" olur; bu bakışımsızlık sonuçta yazılır.

"Gösterilmedi", "kararsız" ve "karar yok" fark yok diye okunmaz. Birinci makaleyle çelişen ya da ondan farklı sonuç raporun ve makalenin başında yazılır.

## 10. Bilinen sınırlar ve birinci makaleden farklar

### 10.1 Sınırlar

- 15 koşul, koşul başına 2–3 hücre. %20'de en çok 7, %30'da en çok 3 koşul var; yüksek kayıpta güç sınırlı (4.4), %30 düzeyi büyük olasılıkla betimsel kalır.
- 6–7 koşulda jackknife aralıklarının kapsaması yaklaşıktır; yüzdelik bootstrap aralıkları az koşulda dar kalabildiği için yalnız betimsel verilir. Permütasyon sınaması sıfır varsayımı altında kesindir.
- 5.4'teki düzeltme yaklaşıktır: eğrinin varyansı için üst sınır kullanır; bu "aşıyor" kararı için tutucu, "içinde" kararı için gevşektir.
- B1'in jackknife'ında derin kayba inen bir koşul çıkarılınca öbür katlarda eğrinin bittiği düzey (M) düşebilir; kalan koşulların en yüksek kayıplı noktaları o yinelemede ortak kümeden çıkar. Bu yalnız standart hatayı büyütür (tutucu yön; "karar yok" olasılığı artar).
- Güç hesabı yalnız A1'i kapsar (4.4); A2 ve B kararlarının boyutu ve gücü hesaplanmadı.
- Eş hücre saçılımı bileşik bir ölçüdür: hücrenin kendisiyle kanal, temas ve konum etkisini birlikte içerir; koşul başına 2–3 hücreyle ayrıştırılamaz (Brehler 2026, `okuma_notlari.md` 2. bölüm). Bu, koşul farkını eş hücre saçılımıyla kıyaslarken ölçütü büyütür. Öte yandan her sıcaklık ayrı düzenekte; koşullar arası fark düzenek farkını da içerebilir. Kayba göre karşılaştırma, düzeneğin yaşlanma hızına etkisini kısmen dışarıda bırakır (aynı kaynak).
- Havuzlanmış σw, eş hücre saçılımının koşula bağlı olmasını yok sayar (Nikolov 2024); sıcaklığa göre σw betimsel verilir. 2–3 hücreyle σw'nin kendisi belirsizdir (Nguyen 2026'da dağılımı yeniden kurmak için 18–20 hücre gerekmiş); oranlar aralıklarıyla verilir.
- Direnç yalnız uzun kontrol testlerinde (hücre başına 5–8); eşit kayıp değerleri yer yer kaba (7.5). En hızlı yaşlanan koşullarda ilk uzun test 0,10'u da geçmiş olabilir; sayısı D'nin yanında yazılır.
- SOC anma yüküyle (darbe başına 200 mAh) tanımlı; ölçülen yükle denetlenir (Ö8).
- Kapasite C/10 deşarjından (CV evresi yok); içinde küçük bir direnç payı vardır.
- Deney 1'de çevrim akımları 5 Ah'ye göre ayarlanmış, öbürlerinde 4,865 Ah'ye göre (veri makalesi); bu yalnız koşul tanımını etkiler.
- Planı yazan oturum birinci makalenin sonuçlarını biliyor; kurallar ondan aktarıldı (0. bölüm).

### 10.2 Birinci makaleden farklar

1. Direnç ölçüsü: dinlenmeden başlayan 0,5C deşarj darbesinin 1 s direnci, yüke dayalı %50 SOC'de. Birinci makalede +1 A şarj darbesinin 1 s direnci, gerilimle tanımlı %50 SOC'de.
2. Kapasite: C/10 deşarjı (CV yok). Birinci makalede CC-CV çevriminin boşalan yükü.
3. Koşullar: yalnız çevrim (takvim koşulu yok); 15 koşul, 2–3 hücre. Birinci makalede 64 eğitim koşulu (16 takvim, 48 çevrim) ve 12 WLTC koşulu, 3'er hücre.
4. Direnç yalnız uzun kontrol testlerinde (iki kontrol testinde bir).
5. σw her düzeyde bütün koşullardan. Birinci makalede eğitim kümesinin çevrim koşullarından.
6. σw tabanı dışarıda tutulan her koşulun noktalarına uygulanır. Birinci makalede yalnız WLTC noktalarına.
7. Tek eğri bütün koşullar sırayla dışarıda bırakılarak sınanır (B1); sabit bir dışarıda tutma kümesinin karşılığı (B2) betimseldir.
8. Üç kayıp dilimi (≤ %10, %10–20, > %20). Birinci makalede dört (%20–30 ve > %30 ayrı).
9. Karar kuralları yenidir: %20'de permütasyon F sınaması, D ve jackknife aralığı, eğri hatası düzeltmeli Q' ve 1,25 sınırı. Birinci makalenin iddiaları bu kurallarla kurulmadı; buradaki "yinelendi" bu ölçütlere göredir.
