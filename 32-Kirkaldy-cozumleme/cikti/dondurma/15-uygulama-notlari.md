# Uygulama notları: planların koda aktarılışı

AP = `28-Kirkaldy-cozumleme-plani\cozumleme-plani.md` (sabit), EP = `31-Kirkaldy-ek-plan\ek-plan.md`. Bu not, planların tek bir okuma bırakmadığı yerlerde kodun hangi okumayı uyguladığını yazar. Hiçbiri ölçüm değeri görülerek seçilmedi; kod yalnız sahte veriyle çalıştırıldı. Not, kodla birlikte sabitlenir.

## Dosyalar

| Dosya | İş |
|---|---|
| `betik\kirk_veri.py` | Okuma, darbe bulma, darbe direnci, SOC, R50 (AP 2–3; EP 4'ün 0,1 s noktası) |
| `betik\kirk_ist.py` | A (AP 4), B (AP 5), D (EP 3) ve ortak istatistik işlevleri |
| `betik\kirk_model.py` | C (EP 2) |
| `betik\cozumle.py` | Tek çalıştırma: dört ölçü (ana, S1, S2, S3), veri özellikleri (AP 7), çıktılar |
| `betik\bicim_on_denetim.py` | Biçim ön denetimi (AP 8.3, Ö1–Ö8) |
| `betik\calistir.sh` | Sabit kopyalarla karşılaştırma, ön denetim, geçerse tek çalıştırma |
| `betik\sahte_veri_uret.py`, `betik\sahte_karsilastir.py` | Sahte veri ve beklenen değerlerle karşılaştırma (çözümleme kodunu içermez) |

## Okumalar

1. **R50'yi kuşatan darbe (AP 3.5–3.6, Ö7, Ö8).** s_k anma yüküyle hesaplanır ve k'ye göre azalır; "s_k ≥ 0,5 > s_{k+1} olan ilk k" yalnız C_n'ye bağlıdır (`test_cozumle()`, `k_anma`). s'lerin tanımlı olması ayrı bir koşuldur: k bulunur, sonra s_k ve s_{k+1} tanımlı değilse R50 tanımsızdır. AP 3.5 (ii)'deki "R50'yi kuşatan ikinci darbe" (k + 1), Ö7 ve Ö8'deki "kuşatan darbeden önceki darbeler" bu k ile belirlenir: (ii) 1. darbenin ilk örneği ile (k + 1). darbenin ilk örneği arasındaki baskın dışı kesimlere bakar; Ö7 ve Ö8 1 … k numaralı darbelere bakar (s_{k+1}'in tanımlı olması için tam olması gereken darbeler).
2. **Baskın dışı kesimin yeri (AP 3.5, 7.6).** Kesimin ilk örneğinin sırasına göre: 1. darbenin ilk örneğinden önce "önce", 25. darbenin son örneğinden sonra "sonra", öbürleri "arada". Yük, kesimin kendi örnekleri üzerinden yamuk kuralıyla.
3. **Hücrenin düşmesi (AP 3.1, 3.7).** Özeti geçersiz (set numaraları 0'dan birer artmıyor), set 0'ın x'i tanımsız ya da set 0'ın direnci tanımsız olan hücre o ölçüde bütün çözümlemelerden düşer ve sayılır. Her ölçü (ana, S1, S2, S3) için hücre listesi ayrı kurulur.
4. **F tanımsızsa (AP 4.4).** Koşul içi kareler toplamı 0 ve koşullar arası da 0 ise F tanımsızdır, p tanımsız yazılır, karar "sınanamadı" olur. Koşul içi 0, koşullar arası > 0 ise F sonsuzdur; permütasyon olağan biçimde sayılır.
5. **B'de koşul bootstrap'ının K'si (AP 5.5, 8.5).** Her dilimde, o dilimin ortak kümesine en az bir nokta veren koşullar (K_s), AP 8.5'teki sırayla. Çekilişte koşul başına toplamlar (Σe², n, Σδ², Σ(k−1)/k, Σ1/m_p) birleştirilir; tahminler yeniden kurulmaz. σw² ≤ 0 ya da F = 0 çıkan çekiliş atılır.
6. **B'de koşul başına Q' (AP 5.5 betimsel).** Koşulun dilimdeki kendi noktalarından: RMSE, kendi δ'larından σw², kendi m_p'lerinden düzeltme.
7. **Koşul ağırlıklı Q' (AP 5.5 betimsel).** Koşul ağırlıklı RMSE, dilimin (nokta ağırlıklı) F'sine bölünür.
8. **Eğrinin ucu (AP 5.1).** x > λ_M karşılaştırmasında 1e-12 pay vardır (λ_M'ye kayan nokta hatasıyla eşit bir x eğrinin içinde sayılır). x ≤ 0 için f = 0; bu noktalarda k = 1 olduğundan ortak kümeye girmezler.
9. **Ölçülen yük farkı (AP 7.7).** Q, 1. darbenin ilk örneğinden (k + 1). darbenin ilk örneğine kadar bütün satırlar üzerinden; anma yükü 200 · k mAh ile farkı yazılır. Aralıkta eksi zaman adımı varsa hesaplanmaz.
10. **Kaba aralık sayısı (AP 7.5).** Her ölçünün hücre dizisinde (x'i ve z'si tanımlı uzun testler) ardışık iki test arasında x'in 0,05'ten çok arttığı aralıklar.
11. **A2'de küme (AP 4.5).** Sabit kümenin hücreleri alt düzeylerin hepsine ulaşır (dizi x = 0'dan başlar). Bir hücre bir alt düzeye ulaşmamış çıkarsa (beklenmez) o düzeyin r_S'si tanımsızdır.
12. **C'de uydurma önbelleği (EP 2.3).** Aynı model aynı koşul kümesine bir kez uydurulur; sonuç yeniden kullanılır (ör. C2'nin jackknife uydurmaları ile ana turun katları aynı uydurmalardır). Her uydurma aynı dört soğuk başlangıçla yapıldığı için bu, sonucu değiştirmez; tanılardaki uydurma sayısı ayrı koşul kümelerinin sayısıdır.
13. **C'de sonlu olmayan hata (EP 2.4).** Tahmin sonlu ama exp(z − ẑ) − 1 sonlu değilse de S(M) tanımsızdır.
14. **Betimsel RMSE'lerde sonlu olmayan hata (EP 2.4 betimsel, 2.7).** Kümedeki bir noktada hata sonlu değilse o RMSE tanımsız yazılır.
15. **D'de tek eğrinin eşiği (EP 3.3).** İlk düğüm (0; 0) olduğundan f_1 ≥ ln θ ise aradeğerleme (0; 0) ile (λ_1; f_1) arasındadır.
16. **Paralel çalışma.** GITT dosyaları ve dört ölçü ayrı süreçlerde işlenir; her hesap kendi tohumlu üretecini kullandığı için sonuç süreç sayısından bağımsızdır.
17. **Geliştirme anahtarı.** `KIRK_GELISTIRME=1` ortam değişkeni hata izini gösterir; yalnız sahte veriyle kullanıldı. `calistir.sh` bu değişken tanımlıysa durur.

Kod denetiminden (`cikti\kod_denetimi.md`) sonra eklenenler:

18. **Parça dosyalarının sırası (AP 2).** Parçalar parça numarasına göre birleştirilir; parçasız dosya 1. parçadır. Düz ad sırası `(part 10)`'u `(part 2)`'den önce getirirdi. Birden çok parçalı test sayısı ön denetimin Ö3 satırında ve veri özelliklerinde yazılır (gerçek işlenmiş veride beklenen 0).
19. **Ön denetim direnci bellekte hesaplar (AP 8.3).** Ön denetim çözümlemeyle aynı işlevi (`test_cozumle()`) çağırdığı için darbe dirençleri bellekte hesaplanır; ekrana ya da dosyaya yazılmaz. Çıktıda yalnız GEÇTİ/KALDI, sayımlar, yer bilgisi ve Ö8'in plandaki dört yük sayısı vardır. Aynı işlevin kullanılması, ön denetimin sınadığı kuralların çözümlemenin kurallarıyla birebir aynı olmasını sağlar.
20. **S1'de SOC koşulu yok (AP 3.8).** S1, 12. darbenin 1 s direncidir; SOC'nin tanımsız olması ((i), (ii), tam olmayan darbe) bu ölçüyü tanımsız yapmaz.
21. **C1 ve C2'de jackknife'ın koşul sayısı (EP 2.4, 2.5).** EP 15 koşul (14/15, t_{0,975; 14}) yazar. Bir ölçüde bir koşulun bütün hücreleri düşerse (not 3) kalan koşul sayısı K ile (K − 1)/K ve t_{0,975; K − 1} kullanılır.
22. **İlk uzun testte geçilmiş düzey (AP 4.5).** Hücre dizisinin set 0'dan sonraki ilk öğesi (z'si tanımlı ilk uzun test) ve "x ≥ L − 1e-9" ölçütü.
23. **p'nin hesaplandığı yerler.** A'da p, betimsel düzeylerde de (K ≥ 2) hesaplanır ve "betimsel" diye yazılır; karar ve Holm yalnız çıkarım düzeylerinde. D'de p yalnız K_θ ≥ 4 iken hesaplanır.
24. **Maliyet oranı tanısı (EP 2.3).** En küçük maliyet 0 ise oran tanımsızdır ve sayılmaz.
25. **Ö1'de sıcaklık; Ö7'de kuşatan darbe.** Ö1, özet dosyasının adındaki sıcaklığın AP 2'deki koşul tablosunu tutmasını da ister. Ö7 satırında kuşatan darbesi belirlenemeyen test sayısı ayrıca yazılır; geçme koşulu AP'deki gibi yalnız tam olmayan darbe sayısıdır (C/10'u sonlu olmayan test Ö2'yi düşürür).
26. **Sıcaklık sütunu.** Yalnız AP 7.3'ün betimsel denetiminde kullanılır; bir dosyada yoksa test okunur, sıcaklığı tanımsız sayılır.
27. **Duyarlılık ölçülerinde karar yok (AP 6, EP 4).** S1–S3'te karar ve etiket alanlarına "karar verilmez" yazılır, Holm düzeltmesi yapılmaz; nicelikler, aralıklar ve p'ler verilir.
28. **Etiketler.** Soru A'nın birleşik etiketi (AP 9'un A1 × A2 tablosu) ve D1'in etiketi (EP 5) kodda üretilir; çıktıdaki dizgeler Türkçe harfsiz yazılmıştır ("gosterildi", "kismen: fark gosterildi, buyume gosterilmedi" gibi).
29. **Hata iletisi (AP 8.4).** `hata.txt`'ye bölüm ve özgün hata türünün adı yazılır; okuma hatasında tür başına dosya sayısı.
