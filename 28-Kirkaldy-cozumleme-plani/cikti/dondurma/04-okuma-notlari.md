# Yazarın indirdiği beş makale: okuma notları

Kaynak dosyalar `23-Ikinci-veri-seti-taramasi\veri\yazar\` altında (künye ve SHA-256 orada, `KAYNAK.md`). Sayfa numarası metin dosyasındaki "=== SAYFA n" işaretidir (PDF sayfası). Alıntılar birebirdir; `betik\alinti_denetle.py` her birini kaynak metinde arar (`cikti\alinti_denetimi.txt`). Okuma yönetici oturumunda, aranarak ve ilgili bölümler okunarak yapıldı; makalelerin tamamı satır satır okunmadı, okunan bölümler her maddede yazılı.

## 1. Sayilgan ve ark. 2026, Energy and AI (dergi ön baskısı, kabul edilmiş)

Okunan: özet, giriş, yöntem 2.1–2.5, bulgular 3.1–3.5, tartışma, veri bildirimi (s. 1–57).

Ne yapıyor: 18 laboratuvar yapımı üç elektrotlu hücre (NMC955 katot, grafit anot; silisyum yok), altı yaşlanma yolu × 3 hücre, 11 kontrol testi. Bozunma modlarının (LLI, LAM) elektrot başına DC direnci kestirip kestirmediğini, kontrol testi sırası ve kapasiteye dayalı SOH'u taban alarak artık permütasyon sınamasıyla ve dışarıda tutulan yaşlanma yollarında sınıyor.

> [sayilgan2026_egyai.txt, s. 2] “18 three-electrode cells with nickel-rich cathodes and graphite anodes aged under six calendaric, cyclic, and fast-charging protocols”

> [sayilgan2026_egyai.txt, s. 2] “Residualized permutation tests show that degradation modes contain resistance information beyond checkup number and capacity-based state of health for both electrodes.”

> [sayilgan2026_egyai.txt, s. 3] “Similar LAMPE can accompany different PE resistance growth across aging paths, while LLI helps distinguish these states.”

> [sayilgan2026_egyai.txt, s. 3] “the mapping is electrode-asymmetric and path dependent”

> [sayilgan2026_egyai.txt, s. 9] “Eighteen EL-CELL® PAT-Cell three-electrode test cells (EL-CELL GmbH, Hamburg, Germany) were fabricated.”

> [sayilgan2026_egyai.txt, s. 49] “The two paths produce nearly identical LAMPE (25.7 % versus 26.4 %, Fig. 2(h)), yet CYCfull generates almost three times the RPE DC increase (26.0 Ω versus 9.4 Ω, Fig. 2(i)).”

> [sayilgan2026_egyai.txt, s. 16] “The pooled associations are not interpreted as invariant across aging paths.”

Birinci makale için anlamı: aynı yönde bir bulgu (kapasiteye dayalı SOH direnci tek başına belirlemiyor; eşleme yaşlanma yoluna bağlı), ama başka bir düzende: ticari hücre değil, üç elektrotlu laboratuvar hücresi; Si'li anot değil; soru elektrot başına direnç ve bozunma modları. Birinci makalenin yenilik cümlesiyle ("up to which capacity fade a single fade–resistance curve stays within replicate scatter") çelişmiyor: eş hücre saçılımını ölçüt olarak kullanmıyor. Atıf önerisi: `cikti\sayilgan_atif_onerisi.md`.

## 2. Brehler ve ark. 2026, SSRN 7001899 (ön baskı, hakemsiz)

Okunan: özet, giriş, yöntemin varyans ayrıştırması kısmı, 3.6 (deney tasarımına çıkarımlar), sonuç.

Ne yapıyor: aynı koşulda 45 LG INR18650-MJ1 (NMC811 / SiOx–grafit) hücresi; 40'ı rastgele dört döngü cihazı, iki iklim dolabı ve iki raf düzeyine dağıtılmış. Ömür saçılımının test düzeneğinden gelen payını ölçüyor.

> [brehler2026_ssrn.txt, s. 1] “Despite a beginning-of-life capacity spread of 0.43%, the coefficient of variation in cycle life to 90% state of health reached 30%.”

> [brehler2026_ssrn.txt, s. 1] “Variance decomposition attributes at least 47% of this scatter to the test setup”

> [brehler2026_ssrn.txt, s. 3] “the within-group component is an upper bound on the intrinsic CtC scatter, since it still includes channel and contact effects, as well as differences in positions on the same shelf.”

> [brehler2026_ssrn.txt, s. 10] “Fourth, groups must be large enough for the within-group scatter to be estimated; with the two or three cells per condition typical of the literature, neither variance component is identifiable.”

> [brehler2026_ssrn.txt, s. 12] “Referenced to the state of health rather than to charge throughput, all setup groups exhibited the same degradation modes, so the setup and intrinsic CtC spread altered the rate of aging rather than its mechanism.”

Plan için anlamı: koşul başına 2–3 hücreyle ölçülen eş hücre saçılımı, hücrenin kendi saçılımıyla kanal ve konum etkisinin toplamıdır (bileşik ölçü); ayrıştırılamaz. Bu, aynı kayıpta koşul farkını eş hücre saçılımına göre ölçerken ölçütü büyütür, yani tutucu yöndedir; ama koşullar arası fark da düzenek farkını içerebilir (Kirkaldy'de her sıcaklık ayrı düzenekte). Karşılaştırmanın zamana göre değil kayba göre yapılması düzeneğin hız etkisini kısmen dışarıda bırakır (son alıntı). Planın 10.1 bölümünde sınır olarak yazıldı.

## 3. Nikolov ve ark. 2024, J. Power Sources 623:235334

Okunan: özet, hücre ve ölçüm tanımı, sonuç.

> [nikolov2024_jps.txt, s. 2] “we perform cyclic aging tests on 48 NCA/Gr-SiOx cells at six temperature levels, ranging from 25 ◦C to 55 ◦C”

> [nikolov2024_jps.txt, s. 6] “10 s pulse resistance measured with 1C at a SOC of 50%”

> [nikolov2024_jps.txt, s. 10] “elevated ambient temperatures have significant effect on both the mean and variance of the cells’ capacity and resistance”

Hücre Samsung INR18650-35E (s. 3'teki hücre tanımı). Plan için anlamı: eş hücre saçılımı koşula (sıcaklığa) bağlı olabilir. Birinci makaledeki gibi havuzlanmış σw bunu yok sayar; planda sıcaklığa göre σw betimsel olarak verilir.

## 4. Nguyen ve ark. 2026, Batteries & Supercaps 9:e70454

Okunan: özet, hücre tablosu, 2.7 (örneklem büyüklüğü yöntemi), 3.1.2 (direnç), 3.7, sonuç.

> [nguyen2026_batt.txt, s. 1] “30 commercial 18650 cells per cell type were aged for up to 323 days at 100% state of charge and 35 °C.”

> [nguyen2026_batt.txt, s. 1] “Si–Gr cells show initially lower capacity variation but higher resistance variation. With aging, their coefficient of variation increases significantly across capacity, resistance, and degradation modes, indicating increasingly heterogeneous behavior. SiOx-Gr cells exhibit low and stable variation, reflecting homogeneous aging.”

> [nguyen2026_batt.txt, s. 6] “The VTC6 cells show a smaller, more homogeneous increase in resistance of about 19% over the same period, with the standard deviation remaining low throughout aging and increasing only from 0.75% at RPT2 to 1.14% at RPT9.”

> [nguyen2026_batt.txt, s. 10] “For ϵ = 5%, the required sample size ranges from 18 to 20 cells, depending on the metric and cell type.”

Plan için anlamı: eş hücre saçılımı yaşlanmayla büyüyebilir ve anot türüne bağlıdır (Si–Gr'de büyüyor, SiOx–Gr'de düşük ve kararlı; M50T'nin anodu SiOx'li). Planda σw her kayıp düzeyinde ayrı hesaplanır. 2–3 hücreyle σw'nin kendisi belirsizdir; bu yüzden oranlar aralıklarıyla verilir ve bire yakın oran eşitlik diye okunmaz.

## 5. Ezeoba ve ark. 2026, J. Energy Storage 179:123856

Okunan: özet, 3.1, 3.2'nin sonu, 3.3 (kapasite kaybı ile polarizasyon direnci), sonuç.

> [ezeoba2026_jes.txt, s. 5] “Three cells were cycled per condition, and the variation among replicates remained low, with a maximum standard deviation of approximately 2.5% (≈30 mAh) in the measured C/20 capacities over the entire cycling period across all test conditions.”

> [ezeoba2026_jes.txt, s. 8] “The ordering of capacity-resistance sensitivity could only be distinctly separated along temperature lines.”

> [ezeoba2026_jes.txt, s. 8] “indicating that temperature is the dominant driver of resistive ageing under the tested conditions”

NMC622 / grafit kese hücre, 1 Ah, 50'den fazla hücre. Kapasite–direnç ilişkisinin koşula (en çok sıcaklığa) bağlı olduğunu nitel olarak gösteriyor; eş hücre saçılımını ölçüt olarak kullanmıyor, dışarıda tutulan koşulda sınama yok. İkinci makalenin giriş bölümü için öncül iş; birinci makaleye de uyuyor (öneri dosyasında ikinci, isteğe bağlı madde).

## 6. Öncül iş açısından sonuç

Beşinden hiçbiri ikinci makalenin sorusunu (aynı kayıpta koşullar arası direnç farkının eş hücre saçılımına göre ölçülmesi ve tek eğrinin dışarıda tutulan koşullarda sınanması) yapmıyor. En yakını Sayilgan 2026 (dışarıda tutulan yaşlanma yolları; ama hedef elektrot başına direnç, ölçüt eş hücre saçılımı değil).
