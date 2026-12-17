# Çözümleme kodunun bağımsız denetimi (K1)

## Hüküm

**Küçük düzeltme gerekir.** Sonucu ya da kararı değiştirecek bir hata bulunmadı (ağır bulgu yok). Sahte veride kodu içe aktarmadan yaptığım 714 yeniden hesabın hepsi kodun sayılarını verdi. Düzeltilmesi gereken dört yer var: hata türünün kaybolması, iki etiketin kodda üretilmemesi, duyarlılık ölçülerinde karar dizgelerinin yazılması ve hiç çalıştırılmamış `calistir.sh`'ın tek seferlik kilidi. Sekiz hafif bulgu isteğe bağlıdır. Gerçek veriye dokunulmadı; `calistir.sh` çalıştırılmadı.

AP = ana plan, EP = ek plan. Satır numaraları `32-Kirkaldy-cozumleme\betik\` altındaki dosyalarındır. Denetim betikleri ve çıktıları `32-Kirkaldy-cozumleme\denetim\` altındadır.

## Bulgular

### 1. Hata türü çıktıya yazılmıyor (orta)

- Yer: `cozumle.py`, `main()` satır 258–314; özellikle satır 260–263 (okuma hatası), 278–281 (ölçü çözümlemesinden dönen hata) ve 307–314 (hata iletisi).
- Plan: AP 8.4 ("yalnız bölüm ve hata türü yazılır").
- Sorun: `olcu_cozumle()` gerçek hata türünü dizge olarak döndürüyor (`type(ex).__name__`), ama `main()` bunu `RuntimeError(hata[1])` içine sarıyor ve ileti `type(ex).__name__` ile kurulduğu için `hata.txt`'ye her zaman `tur RuntimeError` yazılıyor. Okuma hatasında da aynı: dosyanın gerçek hata türü `hata_turu` alanında duruyor, yazılmıyor.
- Kanıt: `denetim\hata_yolu.py`. Sahte temiz veride B bölümüne `ValueError("R50 = 0.0123456 ohm")` fırlattım; çıktı `HATA: bolum ana/B; tur RuntimeError`, çıkış kodu 3, klasörde yalnız `hata.txt`. Değer sızmadı; bölüm doğru, tür yanlış.
- Öneri: `main()`'de bölüm ve tür adını ayrı değişkenlerde taşıyıp iletiyi onlardan kurmak; okuma hatasında dosya başına tür adlarının sayımını yazmak (tür adı değer içermez).

### 2. Soru A'nın birleşik etiketi ve D1'in etiketi kodda yok (orta)

- Yer: `kirk_ist.py`, `cozumle_A()` satır 190–194 (A1) ve 227–234, 256 (A2); `cozumle_D()` satır 551–556; `cozumle.py`, `metin_ozeti()` satır 219–222 ve 245.
- Plan: AP 9 (A1 × A2 tablosu), EP 5 (D1: "gösterildi → uyumlu", "gösterilmedi / sınanamadı → kararsız").
- Sorun: Soru B (`B_etiket`), C1 ve C2 için etiket kodda üretiliyor; Soru A için tablodaki okuma ("yinelendi", "kısmen: …", "çelişti (büyüme yönü)", "kararsız", "sınanamadı") ve D1 için "uyumlu / kararsız" üretilmiyor. Bu iki etiket çalıştırmadan sonra elle türetilecek.
- Öneri: A1 ve A2 dizgelerinden AP 9 tablosunu veren bir sözlük ve D1 için iki satırlık eşleme; `sonuc.json` ve `sonuc.txt`'ye yazmak.

### 3. Duyarlılık ölçülerinde karar, etiket ve Holm yazılıyor (orta)

- Yer: `cozumle.py`, `metin_ozeti()` satır 206–246 (dört ölçü için aynı satırlar); dizgeler `kirk_ist.cozumle_A/B/D` ve `kirk_model._cozumle_C`'den geliyor.
- Plan: AP 6 ("4.4'teki p'ler (Holm'suz) … Karar verilmez"), EP 4 ("Karar verilmez").
- Sorun: S1, S2 ve S3 bölümlerinde de `A1 (L=0.20): gosterildi`, `-> A2: …`, `-> asiyor`, `Soru B etiketi (x>0.20): yinelendi`, `C1: … (kararsiz)`, `(ayni yonde)`, `D1: … -> gosterildi` ve `Holm p=…` yazılıyor; `sonuc.json`'da da aynı alanlar var. Yalnız bölüm başlığında "duyarlilik, karar verilmez" notu bulunuyor. Çıktı olduğu gibi yayımlanacağı için bu satırlar karar diye okunabilir.
- Kanıt: `cikti\sahte_temiz\sonuc.txt`, S1–S3 bölümleri.
- Öneri: `m_olcu != 0` iken karar ve etiket alanlarını "karar verilmez" yapmak, Holm'u yalnız ana ölçüde hesaplamak; aralık ve p'ler kalır.

### 4. `calistir.sh` hiç çalıştırılmadı; ortam hatası tek seferlik kilidi kapatıyor (orta)

- Yer: `calistir.sh` satır 33–46; `bicim_on_denetim.py`, `main()` satır 116–123.
- Plan: AP 8.3–8.4.
- Sorun: (a) Betik gerçek veriyi gösterdiği için hiç çalıştırılmamış; ben de çalıştırmadım, yalnız okudum ve `bash -n` ile sözdizimine baktım (hatasız, satır sonları LF). Mantığında hata görmedim, ama ilk gerçek çalıştırma aynı zamanda betiğin ilk çalıştırması olacak. (b) Veri klasörü bulunamazsa ya da içinde zip yoksa ön denetim `BETIK HATASI: FileNotFoundError` (ya da Ö1–Ö4 KALDI) yazıp çıktı dosyasını oluşturuyor; satır 33 bundan sonraki her denemeyi "ikinci kez çalıştırılmaz" diye durduruyor. Hiçbir ölçüm okunmadan kilit kapanmış olur.
- Kanıt: `bicim_on_denetim.py`'yi var olmayan bir klasörle çalıştırdım: çıktı `BETIK HATASI: FileNotFoundError`, çıkış kodu 2, çıktı dosyası oluştu (`denetim\cikti\yok_klasor_on.txt`).
- Öneri: kilitten önce `[ -d "$VERI" ]` ve beş `Expt *.zip` dosyasının varlığını denetlemek. Sabitlemeden önce betiği, yalnız `VERI`, `ON`, `SONUC`, `GUNLUK` yolları sahte veriye çevrilmiş bir kopyayla uçtan uca bir kez çalıştırmak (sabit kopya, dış kayıt, ikinci çalıştırma ve KALDI yolları dahil).

### 5. Ö1 hücre–sıcaklık eşlemesine bakmıyor (hafif)

- Yer: `bicim_on_denetim.py`, `calistir()` satır 31–39; `cozumle.py`, `hucre_listesi()` satır 51–54 ve 76.
- Plan: AP 2 (koşul tablosu), AP 8.3 Ö1.
- Sorun: Ö1 yalnız (deney, harf) çiftine bakıyor; `BEKLENEN_HUCRE`'deki sıcaklık kullanılmıyor. Koşul, özet dosyasının adındaki sıcaklıktan kuruluyor. Ad tablodan farklı olsaydı koşullar sessizce değişirdi; sıcaklığı 10, 25, 40 dışında olan hücre yalnız `kosul_disi_hucre` sayımıyla düşerdi. Adım 26'nın ön denetimi (1.3) eşlemenin tuttuğunu gösteriyor; risk küçük.
- Öneri: Ö1'e `h["T"] == Tc` koşulunu eklemek.

### 6. Parça dosyaları: sıra kuralı planın sözünden farklı, sayım yazılmıyor (hafif)

- Yer: `kirk_veri.py`, `gitt_oku()` satır 118–131 (sıralama satır 122); `_isci()` satır 344–352 (`n_parca`).
- Plan: AP 2 ("ad sırasıyla birleştirilir ve sayılır").
- Sorun: Parçalar parça numarasına göre sıralanıyor; ad sırası başka bir sıra verir (`(part 10)` < `(part 2)` < parçasız dosya). Kodun seçimi doğru olan, ama uygulama notlarında yok. `n_parca` hesaplanıyor, hiçbir çıktıya girmiyor. Gerçek işlenmiş veride parça yok; etkisi beklenmez.
- Kanıt: `denetim\kenar_durumlari.txt`, 5. grup.
- Öneri: notlara bir madde; ön denetime ve AP 7 çıktısına "birden çok parçalı test sayısı".

### 7. Ön denetim direnci bellekte hesaplıyor (hafif)

- Yer: `kirk_veri.py`, `test_cozumle()` satır 218–244 ve 315–332; `bicim_on_denetim.py` satır 23.
- Plan: AP 8.3 ("direnç hesaplanmaz, gerilimin yalnız sonlu olup olmadığına bakılır").
- Sorun: Ön denetim çözümlemeyle aynı işlevi çağırdığı için R ve R50 bellekte hesaplanıyor. Ekrana ya da dosyaya yazılmıyor (çıktıda yalnız GEÇTİ/KALDI, sayım, yer ve Ö8'in dört yük sayısı var; sahte çıktılarda ve kodda başka değer görmedim). Planın sözüne uymuyor, sızıntı yok.
- Öneri: notlara yazmak ya da `test_cozumle()`'ye direnç hesabını atlatan bir parametre eklemek.

### 8. Sonsuz F metin özetini durdurur (hafif)

- Yer: `cozumle.py`, `temizle()` satır 187–193 ve `g()` satır 197–200.
- Plan: uygulama notu 4; AP 8.4.
- Sorun: `temizle()` sonsuzu `"inf"` dizgesine çeviriyor; `g()` dizgeyi `f"{v:.3f}"` ile biçimlemeye çalışıp `ValueError` veriyor. Koşul içi kareler toplamı tam 0 çıkarsa çalıştırma "cikti" bölümünde hatayla durur. Gerçek veride eş hücrelerin z'leri bit düzeyinde eşit olmadıkça olmaz.
- Kanıt: `denetim\kenar_durumlari.txt`, 7. grup (F = inf, p = 0,3294 hesaplanıyor; `g(temizle(inf))` ValueError).
- Öneri: `g()`'de dizgeyi olduğu gibi döndürmek.

### 9. Ön denetimde okuma hatasının türü görünmüyor; sıcaklık sütunu zorunlu (hafif)

- Yer: `kirk_veri.py`, `_isci()` satır 351–352 ve `gitt_oku()` satır 124; `bicim_on_denetim.py` satır 64–70.
- Sorun: `_isci()` her istisnayı (dosya okunamaması da, `test_cozumle()` içindeki olası bir programlama hatası da) `okuma_hatasi` diye etiketliyor; Ö3 satırı yalnız sayıyı yazıyor, `hata_turu` yazılmıyor. Çözümleme bu durumda duruyor (sessiz yanlış sonuç yok), ama neden anlaşılmaz. Ayrıca dört sütun birlikte isteniyor: yalnız AP 7.3'ün betimsel denetiminde kullanılan sıcaklık sütunu bir dosyada eksikse test bütünüyle okunamaz ve Ö3 kalır. `veri_yapisi.md` başlıkların aynı olduğunu deney başına birer dosyadan biliyor.
- Öneri: Ö3 satırına tür adlarının sayımını eklemek; sıcaklık sütunu yoksa `nan` ile sürmek.

### 10. Notlarda yazmayan seçimler (hafif)

17 okumanın hiçbiri planların açık bir sözünü değiştirmiyor. Kodda olup notta olmayanlar:
- S1'de SOC tanımsızlığı ((i), (ii), tam olmayan darbe) 12. darbenin direncini tanımsız yapmıyor (`cozumle.py` `direnc()` satır 38–39; `kirk_veri.py` satır 332). AP 3.8'e uygun.
- C1 ve C2'nin jackknife'ında koşul sayısı o ölçüde kalan koşul sayısıdır (`kirk_model.py` satır 171–182, 263–272). EP 2.4 "14/15" ve t_{0,975; 14} diyor; bir koşulun bütün hücreleri düşerse kod 13/14 ve t_13 kullanır.
- `ilk_test_gecmis` z'si tanımlı ilk testi ve "≥ L − 1e-9" ölçütünü kullanıyor (`kirk_ist.py` satır 236).
- A'da p, betimsel düzeylerde de (K ≥ 2) hesaplanıyor; D'de yalnız K ≥ 4 iken (`kirk_ist.py` satır 178–181, 525).
- Tanıda en küçük maliyet 0 ise 1,001 oranı sayılmıyor (`kirk_model.py` satır 103).
- Ö7'de "kuşatan darbesi belirlenemeyen test" sayısı yazılıyor ama geçme koşuluna bağlı değil (`bicim_on_denetim.py` satır 90–93).

### 11. Eğri ucundaki pay M = 1 iken işlemiyor (hafif)

- Yer: `kirk_ist.py`, `egri_tahmin()` satır 286–294; not 8.
- Sorun: M = 1 ve λ_1 < x ≤ λ_1 + 1e-12 ise döngü hiç dönmediği için "egri_otesi" çıkıyor; M ≥ 2'de aynı pay içeride sayılıyor. Etkisi yok denecek kadar küçük.
- Kanıt: `denetim\kenar_durumlari.txt`, 6. grup.

### 12. Sahte sınamanın kapsamı dar (hafif; eksikleri kendim sınadım)

- Yer: `sahte_veri_uret.py`, `beklenen_hesapla()` satır 226–323 ve `gitt_satirlar()` satır 180–186; `sahte_karsilastir.py`.
- Bağımsızlık: beklenen değerler tasarımdan hesaplanıyor; çözümleme kodu içe aktarılmıyor, üretilen dosyalar geri okunmuyor. Test başına x, k, R50 (üç süre) ve R12 gerçekten bağımsız. Düzey değeri, A'nın nicelikleri ve x_θ ise çözümleme kodundakiyle aynı döngüyle yazılmış (ayrı yazım, aynı okuma).
- Hiç beklenen değerle karşılaştırılmayanlar: permütasyon p'si, Holm, bootstrap, D ve jackknife, B'nin tamamı, C'nin tamamı, D1'in p'si, S1–S3 çözümlemeleri, AP 7 çıktıları, etiketler, `cozumle.py`'nin hata yolu.
- Sınanmayan kurallar: t* seçimi (darbe gerilimi üç basamaklı olduğu için 0,55–5,5 s arasındaki her örnek aynı R'yi verir; yanlış örnek seçen bir kod fark edilmezdi), eşitlik ve tolerans sınırı, dinlenme örneğinde sonlu olmayan gerilim, zamanı ya da akımı sonlu olmayan satır, dosyanın darbeyle başlaması ya da bitmesi, (i) ve (ii)'nin 20 mAh sınırı ve yer sınırları, baskın grubun başka olması, eğrinin ucu ve M = 0, tanımsız uydurma ve atılan başlangıç.
- Kurduğum üç sınama (`denetim\kenar_durumlari.py` ve `denetim\hata_yolu.py`; ilkindeki 47 denetimden 44'ü beklendiği gibi, kalan üçü bulgu 8, bulgu 11 ve kendi sınamamdaki 2e-17'lik bir yuvarlama farkı):
  1. Rampa gerilimli darbelerle t* seçimi: 25 darbede üç sürede de tam o örneğin direnci (göreli fark < 1e-14); elle hesaplanan R50 tuttu; eşitlikte önceki örnek, 0,05 s sınırı kabul, 1,0501 s ret; dinlenme örneğinin gerilimi, akım sınırı (C/100 dahil), dinlenme ile darbe arasındaki eksi adım, dosya ucu, a = 0, 1C darbeler, 26 darbe.
  2. (i) ve (ii): 20,0 mAh sayılıyor, 19,8 mAh sayılmıyor; şarjdan önceki eksi kesim sayılmıyor, sonraki sayılıyor; (ii) k ile k + 1 arasında sayılıyor, k + 1'den sonra sayılmıyor.
  3. Tanımsız uydurma: bütün başlangıçlar atıldığında C1 ve C2 "sinanamadi", JSON ve metin özeti hatasız; her yedinci çağrıda `LinAlgError` verildiğinde 71 başlangıç atılıp çalıştırma sürüyor. Hata yolu: bulgu 1.
- Öneri: bu denetim çıktılarının SHA-256'larını sabitlenen listeye eklemek.

## Bağımsız yeniden hesaplar

`denetim\yeniden_hesap.py`: kodu içe aktarmaz; `cikti\sahte_temiz\nokta_tablosu.csv`'den planlara göre hesaplar, `sonuc.json` ile karşılaştırır (hoşgörü 1e-9; uydurmalarda 1e-6). Dört ölçüde 179 + 179 + 177 + 179 = 714 karşılaştırma; tutmayan yok. Ana ölçüden seçilenler:

| Nicelik | Kod | Denetçi | Sonuç |
|---|---|---|---|
| A, L = 0,20: r; F | 2,786997; 23,302057 | aynı | tuttu |
| A, L = 0,25: permütasyon p (anahtar [20261122, 1, 0, 4]) | 0,00159984 | 0,00159984 | tuttu |
| A, L = 0,30: permütasyon p | 0,01109889 | 0,01109889 | tuttu |
| A, L = 0,20: r'nin bootstrap aralığı | 1,450767; 4,212967 | aynı | tuttu |
| A: Holm p'leri (dört düzey) | – | aynı | tuttu |
| D; jackknife aralığı | 1,143727; [−2,386586; 4,674039] | aynı | tuttu |
| D'nin bootstrap aralığı | – | aynı | tuttu |
| B1, x > 0,20: RMSE; F; F′; Q′ | 3,560327; 0,936294; 0,984756; 3,615440 | aynı | tuttu |
| B1, x > 0,20: Q′ jackknife aralığı | 1,956984; 6,679362 | aynı | tuttu |
| B1, öbür iki dilim: Q′ ve jackknife aralığı | 3,058036 [2,109525; 4,433029]; 3,004138 [2,103945; 4,289487] | aynı | tuttu |
| B1: Q ve Q′ bootstrap uçları, koşul ağırlıklı RMSE, eş hücre RMSE'si | – | aynı | tuttu |
| B2: dilim n, RMSE, Q′ | ör. x > 0,20: 6,687497; 4,573641 | aynı | tuttu |
| C: bütün veriye M2; β_T, β_V, β_D | 0,158468; 0,165478; −0,023491 | aynı | tuttu |
| C1: (1; 10 °C) katında M2'nin RMSE'si | 3,539194 | 3,539194 | tuttu |
| C1: Λ; jackknife aralığı (M0 ve M2 için 15'er kat ve 105'er çift uydurması baştan) | −0,006929; [−1,426595; 1,412737] | aynı | tuttu |
| C2: β_V jackknife aralığı | 0,008351; 0,322605 | aynı | tuttu |
| C: işaret sınaması p; dışa uzatma sayıları; sıcaklık dışarıda S(M2); B1 kesişimi | 0,110229; [0, 0, 2]; – | aynı | tuttu |
| EP 2.7: (a) ve (b) kümelerinde n, M0, M2 ve deney 5 kestirimi RMSE'leri | – | aynı | tuttu |
| D1, θ = 1,25: p; koşul ve eş hücre SD'si; tek eğri eşiği | 0,00009999; 0,014684; 0,005556; 0,201989 | aynı | tuttu |
| S2, θ = 1,25: yalnız tam koşullarla p (K = 4) | 0,0012 | aynı | tuttu |
| Veri katmanı: rampa gerilimli test, elle R50 (1 s) | 0,029253299 | 0,029253299 | tuttu |

Ek denetimler:
- `cozumle.py` sahte temiz veride `--is 1` ile yeniden çalıştırıldı (49 s): dört çıktı dosyası saklananlarla bayt bayt aynı. Ön denetim `--is 4` ile saklanan çıktıyla aynı. Sonuç süreç sayısına bağlı değil; Windows'ta süreç havuzu `-I` ile çalışıyor.
- AP 7 çıktıları tasarımla karşılaştırıldı: baskın dışı kesim 21 artı ve 6 eksi, tek örnekli parça 1, tam olmayan darbe 1, eksi adımların yeri, ölçülen yük farkı (darbe başına −0,36 mAh; tasarımın örneklemesinden beklenen) tutuyor.
- 972 025 satırlık (25 saat, 10 Hz) yapay bir GITT dosyası 0,2 saniyede okunup çözümlendi; tepe bellek yaklaşık 94 MB.
- Darbe bulma `on_denetim.py` satır 192–226 ile satır satır karşılaştırıldı: kesimleme, sınıf, gruplama ve baskın grup seçimi aynı; dosyanın SHA-256'sı planda yazanı veriyor.
- Sızıntı: `bicim_on_denetim.py` yalnız sayım, yer ve Ö8'in dört yük sayısını yazıyor. `cozumle.py` hata durumunda yalnız `hata.txt` yazıyor; öbür çıktılar bütün hesaplardan sonra yazılıyor. Günlüğe giden standart hata akışına uyarı metinleri düşebilir; değer taşıyan bir ileti bulmadım.

## Denetlemediğim ya da emin olmadığım yerler

- `calistir.sh` ve `dondur.py` çalıştırılmadı; yalnız okundu (bulgu 4).
- Gerçek verinin düzeni yalnız `veri_yapisi.md` ve `on_denetim_sonuc.txt`'den biliniyor. 265 GITT dosyasının hepsinde dört sütunun bulunduğu, baskın dışı 173 parçanın yeri ve yükü, 17 kesilmiş darbenin hangi darbeler olduğu ve Ö6–Ö8'in sonucu bilinmiyor. Kod bu maddeleri plandaki anlamıyla sayıyor (Ö7 ve Ö8: 1 … k numaralı darbeler, not 1); kalırlarsa çalıştırma planın öngördüğü gibi durur.
- Gerçek dosyaların boyutu bilinmiyor; süre ve bellek yalnız yukarıdaki yapay dosyayla sınandı.
- Sahte veride permütasyon p'lerinin çoğu en küçük değerde (1/10 001); permütasyon kodunu ayırt eden karşılaştırmalar L = 0,25, L = 0,30 ve S2'nin tam koşullu p'sidir.
- Sahte veride atılan başlangıç, tanımsız uydurma, `max_nfev`'e ulaşma, atılan bootstrap çekilişi ve σw = 0 hiç oluşmuyor; atılan başlangıç ve tanımsız uydurma yolunu yapay hatayla sınadım, öbürlerini yalnız okudum.
- Yeniden hesabım planların benim okumamla yazıldı; kodla ortak bir yanlış okuma varsa bu yolla yakalanmaz. Planla kod arasında okuma farkı görmedim.
- Yalnız sabitlenen paket sürümleriyle (pandas 3.1.1, numpy 2.5.5, scipy 1.18.1; Python 3.12) çalıştım. `sahte_veri_uret.py`'yi yeniden çalıştırıp zip'lerin aynı çıktığına bakmadım.

## 2. tur

**Hüküm: olduğu gibi çalıştırılabilir.** On iki bulgunun hepsi giderildi; düzeltmelerde yeni hata bulmadım. Aşağıdaki üç not isteğe bağlıdır, hiçbiri sonucu etkilemez. Gerçek veriye yine dokunulmadı.

### Bulguların durumu

| Bulgu | Durum | Nasıl doğrulandı |
|---|---|---|
| 1 hata türü | giderildi | `hata_yolu.py` yinelendi: B bölümüne atılan `ValueError("R50 = 0.0123456 ohm")` için `HATA: bolum ana/B; tur ValueError`; gerilim sütunu olmayan dosyada `HATA: bolum veri okuma; tur KeyError (1 dosya)`. Çıkış kodu 3, klasörde yalnız `hata.txt`, değer sızmadı |
| 2 etiketler | giderildi | `A_ETIKET`, AP 9 tablosunun sekiz hücresini ve "A1 sınanamadı → sınanamadı" kuralını veriyor (plandan elle yazdığım tabloyla karşılaştırdım). D1: "gosterildi → uyumlu", öbürleri "kararsiz". K < 4 olan yapay veride üçü de "sinanamadi" |
| 3 duyarlılıkta karar | giderildi | `karar_sil()` öncesi ve sonrası sonuç ağacını yaprak yaprak karşılaştırdım: değişen 17 alanın hepsi karar ya da etiket dizgesi, yeni değer "karar verilmez"; ayrıca dört Holm p'si siliniyor. Hiçbir sayı, aralık ya da p değişmiyor. Yalnız `m != 0` iken çağrılıyor; ana ölçünün kararları yerinde |
| 4 `calistir.sh` | giderildi | aşağıda |
| 5 Ö1 ve sıcaklık | giderildi | Sahte temiz verinin bir kopyasında 2,2/A'nın dosya adını 25 °C yaptım: `O1 KALDI`, 39/40, "tutmayan 1"; öbür maddeler geçti |
| 6 parça sırası ve sayımı | giderildi | Not 18; sayı Ö3 satırında ve `veri_ozellikleri`'nde (sahte temizde 1) |
| 7 ön denetimde direnç | giderildi (notla) | Not 19; kod değişmedi, önerdiğim iki yoldan biri |
| 8 sonsuz F | giderildi | `g(temizle(inf))` artık "inf" döndürüyor |
| 9 okuma hatası türü, sıcaklık sütunu | giderildi | Ö3 satırında `okuma hatasinin turu: KeyError: 1`. Sıcaklık sütunu olmayan dosyada test okunuyor, R50 aynı, sıcaklık `nan` |
| 10 notta olmayan seçimler | giderildi | Notlar 20–25 kodla tutuyor |
| 11 eğri ucu | giderildi | M = 1 ve x = λ_1 + 5e-13 için tahmin veriliyor |
| 12 sahte sınamanın kapsamı | giderildi | Denetim betikleri ve çıktıları `dondur.py` listesinde (20–28) |

### Yeni hata denetimi

- **Yeniden hesap.** `yeniden_hesap.py`'yi yeni `sonuc.json`'a karşı dört ölçüde çalıştırdım: 196 + 194 + 192 + 194 = 776 karşılaştırma, tutmayan yok. 1. turdaki 714 sayının 702'si aynen duruyor ve tutuyor; kalan 12'si S1–S3'ün bilerek kaldırılan Holm p'leriydi. Betiğe eklenenler: ana ölçüde karar ve etiket dizgelerinin plandan bağımsız türetilip karşılaştırılması (17 dizge), S1–S3'te bu alanların "karar verilmez" ve Holm'un boş olduğu.
- **Kenar durumları.** `kenar_durumlari.py` yinelendi ve 2. tur denetimleriyle genişletildi: 56 denetimin 56'sı beklendiği gibi (1. turdaki üç sapmanın ikisi düzeltme, biri kendi sınamamın gereksiz katılığıydı).
- **`gitt_oku()`.** Çağrılabilir `usecols`, liste `usecols` ile aynı dizileri veriyor: altı sahte dosyada (fazla alanlı, iki parçalı, boş gerilimli, eksi adımlı dahil; 61 374 satır) zaman, gerilim, akım ve sıcaklık bit bit aynı. Zorunlu üç sütundan biri yoksa `KeyError` ile okuma hatası oluyor; önceki davranışla eşdeğer.
- **Yeniden üretilebilirlik.** `cozumle.py --is 1` saklanan dört çıktıyla, ön denetim `--is 4` saklanan çıktıyla bayt bayt aynı. İki karşılaştırma dosyası "HEPSI TUTTU".

### `calistir.sh` ve sınaması

- `calistir_sinamasi.sh` gerçek betiğin mantığını sınıyor: kopyayla asıl arasında `diff` yalnız 8. satırı (`VERI`) gösteriyor; kopya, `dondur.py` ve dış kayıt dosyasıyla gerçek akıştaki gibi sabitlenip çalıştırılıyor.
- Sınamayı kendim de çalıştırdım: 13 durumun 13'ü tuttu (`denetim\cikti\calistir_sinamasi_denetci.txt`). Günlükte yalnız zaman, çıkış kodu, "TAMAM" satırı ve dört SHA-256 var; değer yok.
- Sınamada olmayan iki durumu kopyalar üzerinde elle denedim: ön denetim çıktısı silinmişken sonuç klasörü kilidi ("sonuc klasoru zaten var") ve dış kayıt dosyasının yokluğu; ikisi de durdu. Ön denetim geçip çözümlemenin hata vermesi (çıkış kodu 3'ün iletilmesi) sınanmadı; betikleri değiştirmeden kurulamıyor, yalnız okudum.
- Yeni ortam denetimi kilitten önce çalışıyor; klasör ya da zip eksikken çıktı dosyası oluşmuyor.

### İsteğe bağlı notlar

1. `betik\calistir_sinamasi.sh` sabitlenen listede yok; çıktısı (29) var. Betiğin de eklenmesi yerinde olur.
2. Sınama betiği `denetim\` klasörünü bütünüyle kopyalıyor; geçici klasör `denetim\cikti\` altında verilirse kopya kendini içerir ve her durumda büyür. Bu yüzden geçici klasörü proje dışında, oturumun geçici alanında verdim; rapor dosyası `denetim\cikti\` altındadır.
3. S1–S3 satırlarında "-> karar verilmez (karar verilmez)" yinelemesi yalnız görünüştür. `find` GNU sürümü değilse ortam denetimi "bulunan 0" ile durur; güvenli yöndedir.
4. Sabitlenen pandas sürümü `float_precision` için kullanımdan kalkma uyarısı veriyor (kendi betiğimde gördüm). AP 2'nin istediği seçenek bu sürümde çalışıyor ve `calistir.sh` günlüğüne uyarı düşmedi; paket sürümleri sabit kaldıkça etkisi yok.

### Emin olmadığım yerler

1. turdakiler geçerli: gerçek verinin Ö3–Ö8 sonuçları, gerçek dosya boyutları ve `calistir.sh`'ın gerçek veri yoluyla ilk çalışması bilinmiyor. `denetim\` altındaki betik ve çıktılarım son hâlleriyle aynı adlarda duruyor.
