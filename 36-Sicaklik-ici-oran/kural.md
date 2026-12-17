# Adım 36: sıcaklık katmanı içinde koşullar arası fark (kural; hesaptan önce yazıldı)

Etiket: **sonradan** (post hoc). Ana planların (adım 28, 31), sapma 1'in ve birinci makalenin dondurulmuş çözümlemelerinin hiçbir kararını değiştirmez; onlardan ayrı raporlanır.

## Soru

Aynı kapasite kaybında koşullar arası direnç farkı, **aynı yaşlandırma sıcaklığını paylaşan koşullar arasında da** eş hücre saçılımını aşıyor mu? İki veri setinde de sıcaklık düzenekle karışıktır (ana sette kartlar sıcaklık odalarına bağlı; ikinci sette her sıcaklık ayrı düzenekte). Aynı sıcaklıktaki koşullar aynı oda ya da düzeneği paylaşır; fark katman içinde de sürüyorsa düzenek ve oda açıklaması tek başına yetmez.

## Veri

- Ana veri seti: `04-Direnc-modeli\veri\kit_cu_R.csv` ve `kit_kosul.csv`. Yalnız çevrim koşulları (`tur = cevrim`; koşul numarası ≤ 64 olduğu denetlenir), %50 SOC, `R_1s`. Takvim ve WLTC hücreleri girmez. Katman: `kit_kosul.csv`'deki `T` (yaşlandırma sıcaklığı).
- İkinci veri seti: `32-Kirkaldy-cozumleme\cikti\sapma1\sonuc\nokta_tablosu.csv` (`olcu = ana`) ve `test_tablosu.csv` (sıcaklık ortancası için). Katman: `sicaklik`.
- Yeni direnç çıkarımı yapılmaz; ham ölçüm dosyaları açılmaz.

## Tanımlar

- Eşit kayıpta değer z(L): ana sette `10-Makale-metni\betik\g8_betimsel.py`'deki kural (doğrusal aradeğerleme, R0 = ilk kontrol testi); ikinci sette ana planın 4.1 kuralı. Bir koşul L düzeyine, L'ye ulaşan en az iki hücresi varsa girer.
- Betik önce makaledeki katmansız sayıları yeniden üretir ve tutmazsa durur: ana sette oran 1,22 / 1,84 / 3,59 (L = 0,10 / 0,20 / 0,30; koşul 48 / 44 / 33); ikinci sette L = 0,20'de K = 7, N = 18, σw = 0,0145, σb = 0,0989, r = 6,814, F = 131,637.
- σw(L): L'ye giren bütün koşullardan, makaledeki tanımla (payda N − K).
- Katkı veren katman: L'ye giren en az iki koşulu olan sıcaklık.
- Katman içi yayılma: σb,iç(L)² = Σ_T Σ_{c∈T} (z̄_c − m_T)² / Σ_T (K_T − 1); m_T, katmandaki koşul ortalamalarının ağırlıksız ortalaması; toplam katkı veren katmanlar üzerinden.
- Katman içi oran: r_iç(L) = σb,iç / σw. Koşul etkisi yokken beklenen değer yaklaşık 1/√n̄'dir (üç hücrede 0,58), 1 değil.
- Her katman ayrıca: r_T = (katmandaki koşul ortalamalarının standart sapması) / (o katmanın koşullarından σw,T). K_T ≥ 4 ise sınanır, değilse yalnız betimsel.

## Sınama

- İstatistik: F_iç = [Σ_T Σ_{c∈T} n_c (z̄_c − z̄_T)² / Σ_T (K_T − 1)] / [Σ_T Σ_{c∈T} Σ_i (z_ci − z̄_c)² / Σ_T (N_T − K_T)]; z̄_T katmandaki hücrelerin ortalaması; toplamlar katkı veren katmanlar üzerinden.
- Katmanlı permütasyon: her katmanın içinde hücre değerleri o katmanın koşullarına, koşulların hücre sayıları korunarak rastgele yeniden dağıtılır; 10 000 kez; p = (1 + [F* ≥ F·(1 − 1e-12) olanların sayısı]) / 10 001. Hücreler katmanlar arasında yer değiştirmez.
- Tek katman sınaması (K_T ≥ 4): aynı istatistik ve permütasyon yalnız o katmanda; katmanların p'leri kendi aralarında Holm'la düzeltilir. İkincildir.
- Aralık (betimsel): r_iç için katmanlı koşul bootstrap'ı (her katmanda koşullar yerine koyarak yeniden örneklenir, 10 000 çekiliş, yüzdelik %95). σw = 0 çıkan çekiliş atılır, sayısı yazılır. Karar aralığa dayanmaz.
- Üreteç: `np.random.default_rng([20261126, a, v, l])`; a: 1 = katmanlı permütasyon, 2 = bootstrap, 3 = tek katman permütasyonu (katman sırası dördüncü öğeye eklenir); v: veri seti ve sürüm sırası; l: düzey sırası.

## Düzeyler ve sürümler

- Ana veri seti: birincil düzey L = 0,30 (Özet'teki 3,6 oranının düzeyi); ikincil düzeyler 0,10 ve 0,20.
  - Sürüm D (kararın okunduğu): 25 °C'ye düzeltilmiş direnç, ln R25 = ln R + 0,0196·(t_pls − 25), her ölçüm kendi darbe sıcaklığıyla, R0 dahil (`04-Direnc-modeli\betik\veri_varyant.py`, `tduz` ile aynı). Darbe sıcaklığı eksik ölçüm düzeltilmeden kalır; sayısı yazılır.
  - Sürüm H: makaledeki gibi düzeltmesiz. Yanında verilir.
  - İki sürümde de katmansız oran da verilir (düzeltmenin ve katmanlamanın etkisi ayrı görülsün).
- İkinci veri seti: yalnız L = 0,20 (ana planın birincil düzeyi). Sıcaklık düzeltmesi yapılmaz (bu hücre için katsayı yok).
  - Duyarlılık: `test_tablosu.csv`'de sıcaklık ortancası 25 °C'den 2 °C'den çok sapan testler (6 bekleniyor) z'si tanımsız test gibi atlanır. Atlanan test bir hücrenin set 0'ıysa o hücre duyarlılıktan düşer; sayısı yazılır.

## Okuma (önceden yazılan)

- Birincil karar, veri seti başına bir tane: katmanlı permütasyon p < 0,05 (düzeltmesiz) ise **"katman içinde de sürüyor"**; değilse **"katman içinde gösterilemedi"**. Ana sette sürüm D, L = 0,30; ikinci sette L = 0,20. "Gösterilemedi" fark yok demek değildir.
- Büyüklük: r_iç aralığıyla, aynı düzeyin katmansız oranının yanında yazılır. r_iç katmansız orandan küçük çıkarsa, farkın sıcaklık ya da düzenek katmanları arasındaki kısmı bu kadardır; o kısım sıcaklığın etkisinden ve düzenek farkından ayrılamaz.
- İki karar ayrı ayrı yazılır; birleşik etiket verilmez. Sonuç ne çıkarsa yayımlanır.

## Hesaptan önce bilinenler

- İkinci veri seti: `sonuc.json`'daki %20 düzeyi koşul ortalamaları ve sıcaklığa göre σw görüldü. Yönetici oturumun kaba hesabı: 10 °C'de dört koşul, koşul ortalamalarının standart sapması 0,054, σw 0,018, oran yaklaşık 3,0; 40 °C'de iki koşul 0,180 ve 0,460, σw 0,013. İkinci veri setinde sonucun yönü bu yüzden biliniyor; o karar doğrulayıcı değildir, yalnız biçimsel sınaması ve aralığı yenidir.
- Ana veri seti: katman içi oran, sıcaklık düzeltmeli oran ya da katman içi herhangi bir sınama hesaplanmadı ve görülmedi. Bilinenler makaledeki sonuçlardır (katmansız oranlar; şarj hızı ve sıcaklık çarpanlarının birden farklı olduğu; yalnız şarj hızı farklı çiftlerin Tablo A.6'daki farkı). Yönün "sürüyor" olması bekleniyor.
- Dört kör okurun raporları okundu; bu çözümlemeyi biri (yıkıcı okuma, Opus) önerdi.
