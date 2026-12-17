# Sınanacak kestiriciler ve rolleri

Dondurmadan önce yazıldı. Sınamada (`sina.py`) aşağıdakilerin hepsi tek seferde hesaplanır. Burada bulunmayan her çözümleme "sonradan" sayılır.

Hedef her yerde aynıdır: bir sınama hücresinin her CU'sunda, o CU'da ölçülen kapasite kaybındaki direnç oranı (y = ln(R25/R0); birincil ölçü R_1s, SOC %50, 25 °C'ye düzeltilmiş, CU0'a normalize).

## Ana ve temel kestiriciler (S2 birincil karşılaştırmaları ve S3)

| Kod | Ad | Rol | Tanım | Parametre |
|---|---|---|---|---|
| **b** | Stres etkenli model | **ANA MODEL** | ŷ = a₀ + Σ_j φ_j(q)·(β_j0 + Σ_f β_jf x_f); taban H3 = {q, (q−0,15)₊, (q−0,30)₊}; özellikler M8 = sıcaklık kuklaları (10, 25, 40 °C), sayısal şarj akımı, pencere kuklaları (soc_max = 100, soc_min = 0), sıcaklık × şarj akımı; ridge λ = 0,01; yalnız eğitim çevrim koşulları (48). CV ile seçildi (`secim_kurali.md`). | `parametreler.json` → `tanimlar.ana.modeller.b` |
| **a** | Tek eğri | Temel (S2a) | ŷ = β₁q + β₂q² + β₃q³; bütün eğitim koşulları (64) ortak. CV ile seçildi. | `…modeller.a` |
| **c** | İkiz | Temel (S2c) | `ikiz_esleme.csv` ile eşleşen eğitim çevrim koşulunun üç kopyasının ölçülen eğrilerinde, aynı kayıpta ara değer (ln oran, q'da doğrusal), kapsayan kopyaların ortalaması. Parametresiz. İkizin ulaştığı en büyük kaybın ötesinde kestirim yok. | `ikiz_esleme.csv` + eğitim verisi |
| **d** | Kopya tabanı | Taban (S2d) | Hücre, aynı sınama koşulunun öbür kopyalarının ölçülen eğrilerinden, ikizle aynı ara değer yöntemiyle kestirilir. Yalnız bu kestirici sınama hücrelerinin sonraki direnç ölçümlerini kullanır. | — |

Birincil karşılaştırmalar: K1 = b − a, K2 = c − a, K3 = b − c; hepsi d'ye göre okunur (`olcutler.md`).

## İkincil kestiriciler

| Kod | Ad | Tanım |
|---|---|---|
| **a2** | Tek eğri, yalnız çevrim verisi | a ile aynı yapı (P3, sabit terimsiz), yalnız 48 çevrim koşuluyla uydurulmuş. |
| **b2** | Akımsız model | Özellikler M12 = sıcaklık kuklaları + pencere kuklaları (akım özelliği yok); taban P3, sabit terimsiz, λ = 0,01. M1/M12 içinden aynı kuralla seçildi. |
| **c2** | İkiz + tek eğri uzatması | İkizin kapsadığı yerde c ile aynı. Ötesinde: ŷ(q) = ŷ_ikiz(q_kap) + [f_a(q) − f_a(q_kap)]; q_kap ikiz kopyalarının ulaştığı en büyük kayıp, f_a tek eğri (a). |
| **sifir** | Değişim yok | ŷ = 0 (direnç CU0'daki gibi). Yalnız ölçek/başvuru için; kötü olduğu bilinen kestirici. |

## Duyarlılık çeşitleri (karar verilmez)

1. Aykırı işaretli noktalar dahil (a, b, c, d).
2. İkizde yalnız boşluğu ≤ 0,10 olan kestirimler; ikizde en az 2 kopyanın katıldığı kestirimler.
3. Düz nokta ortalaması (dilimsiz); eşit kayıp düzeyleri; derin ve bütün aralık.
4. Başka direnç tanımları ve SOC düzeyleri; her birinde a, b, c, d aynı yapıyla, katsayılar o tanımın eğitim verisiyle uydurulmuş ve `parametreler.json` içinde dondurulmuş, sıcaklık katsayısı o tanımın kendi kestirimi:
   - D1 `Rd_1s`@50; D2 `R_10s`@50; D3 `R_10ms`@50; D4 `R_1s`@30; D5 `R_1s`@70;
   - D6 `R_1s`@50, N2 normalizasyonu (R0 = Rd_1s25(CU0)·exp(c_norm)).
5. S3: ikincil eşikler (θ₃₀, 1,5) ve ikincil zaman ekseni (`efc`).

## Girdi kısıtları

- a, a2, b, b2, c, c2, sifir: yalnız tasarım satırı, hücrenin CU0 direnci ve kapasitesi, her CU'nun kapasitesi (ve S3 için `gun`, `efc`). Sınama hücresine özgü ayar yok; sınama verisinde hiçbir şey yeniden uydurulmaz.
- Seçilen modeller boşaltım akımını (`dch`), `tur`, `age_profile`, `dch_olcum`, `age_soc` değişkenlerini kullanmaz. `dch` yalnız ikiz eşlemesinde "en yakın aday" seçimi için kullanıldı (dondurulmuş tabloda).
