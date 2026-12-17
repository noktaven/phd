# Kirkaldy ve ark. 2024 verisi: yapı notu (Y1)

Kaynak kısaltmaları:
- **[M]** `06-Kaynakca-dogrulama\txt\kirkaldy2024_jps.txt` (yalnız 2. bölüm, satır 103–480; "Data availability" satır 863–865; bölüm 2.4'ün gönderme yaptığı Şekil 1 başlığı, satır 509–513).
- **[Z]** `26-…\veri\zenodo-meta\record.json`, `metadata.description` (HTML) ve `files`.
- **[X]** `veri\kirkaldy2024\experiment_metadata.xlsx` (yalnız tasarım sütunları okundu).
- **[N]** `veri\kirkaldy2024\Battery_Degradation_Data_example_notebook.ipynb`, hücre 4–5 ve 12.
- **[L-e]** zip içi ad listesi `cikti\y1_zip_liste_expt<e>.txt`; **[H-e]** başlık satırları `cikti\y1_zip_baslik_expt<e>.txt`.

[L] ve [H] dosyalarını `betik\y1_zip_yapisi.py` üretti. Betik zip'leri indirmedi; Zenodo'dan HTTP Range isteğiyle (`User-Agent: data-scan/1.0`) yalnız merkez dizinini ve her ad kalıbından bir CSV'nin ilk 8 KB'ını okudu, bundan yalnız ilk satırı (sütun adlarını) yazdı. Ölçüm değeri okunmadı ya da yazılmadı. `.mpr`, `.mpt` ve `.mps` dosyalarının yalnız adlarına bakıldı. Bu notu yazarken indirme hâlâ sürüyordu; yerelde tamamlanmış zip yoktu (`cikti\indirme.log`).

## 1. Arşiv ve dosya düzeni

Kayıtta 7 dosya var [Z files]: 5 zip (her deneye bir tane), `experiment_metadata.xlsx` ve örnek defter.

| Zip | Bayt [Z] | Zip girdisi [L] |
|---|---|---|
| Expt 1 - Si-based Degradation.zip | 9 126 944 261 | 1765 |
| Expt 2,2 - C-based Degradation 2.zip | 6 465 174 131 | 1146 |
| Expt 3 - Cathode Degradation and Li-Plating.zip | 12 008 811 111 | 1519 |
| Expt 4 - Drive Cycle Aging (Control).zip | 11 376 117 549 | 1170 |
| Expt 5 - Standard Cycle Aging (Control).zip | 10 443 549 687 | 1831 |

Her zip'in kökünde zip adıyla aynı adı taşıyan tek bir klasör var. Klasörün altında üç alt klasör bulunuyor [Z "Data"; L]:

```
<Expt …>/
  Summary Data/
    Performance Summary/        Expt <e> - cell <X> (<T>degC) - Processed Data.csv     (hücre başına 1)
    Ageing Sets Summary/
      Summary per Set/          expt <e> - cell <X> - set_data.csv
      Summary per Cycle/        expt <e> - cell <X> - cycle_data.csv
  Processed Timeseries Data/
    0.1C Voltage Curves/cell <X>/            … - RPT<n> - 0.1C discharge data.csv   (deney 1 ve 5'te ayrıca "0.1C charge data.csv")
    0.5C Voltage Curves/cell <X>/            … - RPT<n> - 0.5C discharge data.csv
    GITT Voltage Curves/cell <X>/            … - RPT<n> - 25-pulse GITT 0.5C discharge data.csv
                                             … - RPT<n> - 5-pulse GITT 0.5C discharge data.csv
    Hybrid CC-Pulse Voltage Curves/cell <X>/ … - RPT<n> - Hybrid CC-Pulse 0.5C discharge data.csv
                                             … - RPT<n> - Hybrid CC-Pulse 1C discharge data.csv
  Raw Data/
    Performance Checks/BoL/{Fast,Slow}/, RPT1/, RPT2/, …    (.mpr ve .mpt)
    Degradation Cycling/Set 1/, Set 2/, …                   (yalnız .mpr; deney 1'de ayrıca 11 .mps)
  Settings/                     (yalnız deney 4: 3 dosya, aşağıda)
```

- Zaman serisi dosya adı: `Expt <e> - cell <X> - RPT<n> - <alt test> data.csv` [N hücre 5; L]. Deney 5'te hücre klasörlerinin adı büyük harfle `Cell A` [L-5]; dosya adlarındaki "cell" küçük harfli. Betik adları büyük-küçük harf ayırmadan eşler.
- Hücre kimlikleri tek harf [X; L]. Deney 1: A, B, J (10 °C), D, E, F (25 °C), K, L, M (40 °C). Deney 2,2: A–F. Deney 3: A–I. Deney 4 ve 5: A–H. Deney 1'de C, G, H ve I harflerinin neden kullanılmadığı: BELGEDE YOK.
- Ham dosya adlandırması [Z "File Naming Convention"]: `NDK - LG M50 deg - exp <e> - rig <r> - <T>degC - cell <X> - RPT<n>_<adım>_MB_<kanal>`. Deney 4 ve 5'in `BoL` klasörlerinde bu kurala uymayan, hücreyi harfle değil sayıyla anan dosyalar da var: `NDK - LG M50 equipment tests - setup <r> - first characterisation (fast|slow) - cell <sayı>_<adım>_MB_<kanal>.mpr` [L-4, L-5]. Bu dosyalar harfli `BoL` dosyalarının yanında duruyor.
- **Bölünmüş dosyalar.** Parça adları yalnız `Raw Data` altında geçiyor; `Processed Timeseries Data` ve `Summary Data` altında parça adı yok [L, "part" araması]. Yazımlar tutarsız: `cycling10 (part 2)`, `cycling10_part2`, `cycling1(part2)_01_MB`, `cell G  (part 2)`, `cell A (part 3, after fix)`. Parça dosyası sayıları: deney 1'de 19, 2,2'de 43, 3'te 36, 4'te 59, 5'te 49. Zenodo bunların ad sırasına göre birleştirilmesini söylüyor [Z "Raw Data"]. Ön denetim betiği işlenmiş zaman serisinde `(part N)` ekini de tanıyor ve parçaları birleştiriyor; gerçek veride böyle bir dosya yok.
- **"2,2".** Klasörün tam adı `Expt 2,2 - C-based Degradation 2`; [X]'te `Expt` = "2,2", [Z] tablosunda deney "2,2" (makale Tablo 1'de yalnız "2") [M#180]. Adın anlamı: BELGEDE YOK. Klasör adındaki "Degradation 2"ye bakılırsa 70–85 % deneyinin ikinci denemesi olabilir; bu bir tahmindir. Bu deneyin bütün hücrelerinde [X] `special_label` = "BoL - RPT0_slow".
- **Kanal.** [X]'te `Channel` sütunu var; deney 1 ve 3'ün 10 °C hücrelerinde ayrıca `special_channel` (CD1–CD2, CD6–CD8) dolu. Ham adlarda `CD*` kanalları geçiyor (10'ar dosya). Deney 4'te `CG1`–`CG3` ve deney 5'te `CG4`–`CG8` kanalları birer dosyada görünüyor, ama meta veride yoklar [L-4, L-5; ör. `… cell A - cycling10 (part 2)_CG4.mpr`]. Ön denetimin B6 maddesi bunları sayar; gerçek veride KALDI vermesi beklenir.
- **Deney 4 `Settings/`** [L-4]. Klasörde üç dosya var: `Experiment 4 - Control 2, drive cycle aging - WLTP c3 for full DoD (100-0pc) at 0,3C and 0,17D(av) (new).mps`, `Expt_4_DriveCycle.txt` ve `WLTP_c3_LGM50_(av 1,62A dis, 0,53A cha),tab-delim.txt`. İçerikleri okunmadı. Adlara göre WLTP deşarjının ortalama akımı 1C değil (adlarda "0,17D(av)" ve "av 1,62A dis" geçiyor; iki ad birbiriyle de tutarlı görünmüyor). Makale yalnız "0.3C/noisy C" diyor [M#205–206] ve profilin "hücrenin nominal kapasitesiyle ölçeklendiğini" yazıyor [M#150–152]. Ortalama deşarj hızı: BELGEDE YOK. Plan maddesi 2 açısından önemli: deney 4 (WLTP) ile deney 5 (1C sabit akım) yalnız profil biçiminde değil, büyük olasılıkla ortalama deşarj akımında da ayrılıyor.

## 2. Koşul tablosu

Pencere, akım ve cycles per ageing set [M Tablo 1, #157–222; Z tablosu]. Hücre ve düzenek [X].

| Deney | SOC penceresi | Deşarj | Set başına döngü | T (°C) | Hücreler [X] | Düzenek (rig) [X] | Belgede hücre [M, Z] | Bulunan (ad listesi) [L] |
|---|---|---|---|---|---|---|---|---|
| 1 | 0–30 % (gerçekte 0–30,8 %; 5 Ah ile ayarlanmış [M#314–316]) | 1C CC | 258 [M], 257 [Z]; döngü 257 kez [M#313] | 10 / 25 / 40 | ABJ / DEF / KLM | 1 / 3 / 6 | 3/3/3 | 3/3/3 |
| 2,2 | 70–85 % | 1C CC | 515 | 10 / 25 / 40 | AB / CD / EF | 1 / 3 / 6 | 2/2/2 | 2/2/2 |
| 3 | 85–100 % | 1C CC | 515 | 10 / 25 / 40 | ABC / DEF / GHI | 1 / 3 / 6 | 3/3/3 | 3/3/3 |
| 4 | 0–100 % | WLTP ("noisy") | 78 | 10 / 25 / 40 | ABC / DE / FGH | 2 / 5 / 5 | 3/2/3 | 3/2/3 |
| 5 | 0–100 % | 1C CC | 78 | 10 / 25 / 40 | ABC / DE / FGH | 2 / 2 / 5 | 3/2/3 | 3/2/3 |

Toplam 40 hücre; belge, meta veri ve dosya adları tutuyor. Bütün deneylerde şarj 0,3C [M#147]. Kontrol testleri hep 25 °C'de yapılmış [M#256–257].

**Set ve kontrol testi sayıları.** [X] `Age sets` sütunuyla ad listesindeki RPT numaraları her hücrede tutuyor [L]:
- Deney 1: A, B, E, F'de 14; D'de 13; J, K, L, M'de 10.
- Deney 2,2: hepsinde 12.
- Deney 3: A, B, C'de 10; D, E, F, G'de 11; H, I'da 12.
- Deney 4: hepsinde 9.
- Deney 5: hepsinde 15.

Buna göre hücre başına uzun kontrol testi (çift RPT, 0 dahil) sayısı deney 4'te 5, deney 5'te 8. Deney 1 ile 3'te en az 6, en çok 8; deney 2,2'de 7. Bunlar yalnız dosya adlarından çıkan sayılardır. Kayıp ya da direnç bilgisi taşımazlar.

## 3. Özet dosyaları

- Biçim: CSV, virgülle ayrılmış, ilk satır başlık [H]. Örnek defter dosyayı `index_col=0` ile okuyor; böylece ilk sütun (`Ageing Sets`) dizin oluyor [N hücre 5].
- `Performance Summary` sütunları (beş deneyde aynı başlık [H-1…H-5]): `Ageing Sets, Ageing Cycles, Age set start date, Age set end date, RPT start date, Days of degradation, Age set av. temperature [°C], Charge Throughput [A h], Energy Throughput [W h], C/10 Capacity [mA h], C/2 Capacity [mA h], 0.1s Resistance [Ohms], Cell Capacity [mA h], PE Capacity [mA h], NE Capacity [mA h], NE_Gr Capacity [mA h], NE_Si Capacity [mA h], Electrode Offset [mA h], SoH, LAM PE, LAM NE_tot, LAM NE_Gr, LAM NE_Si, LLI, PE_lo, NE_lo, PE_hi, NE_hi, Gr_frac, RMSE of OCV-fitting [V]`.
- Set numaralandırması: `Ageing Sets` 0 (BoL) ile x arasında; her satır bir RPT [Z "Ageing Set"; Z "Each row of data corresponds to a different SoH"]. Örnek defter satır k'yi RPTk ile eşliyor [N hücre 5: `for rpt in range(len(main_data[cell_ID]))`].
- C/10 kapasite sütunu `C/10 Capacity [mA h]`: her RPT'deki C/10 deşarj kapasitesi [Z]. `C/2 Capacity` yalnız çift RPT'lerde var [Z].
- Ön denetimin okumayacağı sütunlar: `0.1s Resistance [Ohms]` ([Z]'ye göre çift RPT'lerde, 25 darbeli GITT'in 12. darbesinden, 0,1 s'de); DMA ve bozunma modu sütunları (`Cell/PE/NE… Capacity`, `Electrode Offset`, `SoH`, `LAM *`, `LLI`, `PE_lo` … `Gr_frac`, `RMSE…`); sıcaklık, tarih ve throughput sütunları. Betik yalnız `Ageing Sets` ile `C/10 Capacity [mA h]` sütunlarını `usecols` ile okur.
- `Summary per Set` sütunları: `Age Set, Charge/Energy Throughput, Start/End Dates, Av./Max./Min. Temperature, Av./Max./Min. Voltage, Av. Voltage Range, Cumulative Charge/Energy Throughput`. `Summary per Cycle` sütunları: `Cycle, Discharge Capacity [A h], Charge Capacity [A h], …sıcaklık ve gerilim…, Charge Efficiency, Voltage Range [V], Charge Throughput [A h]` [H]. Ön denetim bu iki dosyayı okumaz.

## 4. Zaman serisi dosyaları (Processed Timeseries Data)

- Sütunlar (bütün alt testlerde aynı [H-1…H-5]): `Time (s), Voltage (V), Current (mA), Charge (mA.h), Temperature (degC)`. Birimler sütun adlarında yazılı.
- Alt testlerin dosyalardaki karşılığı [M#264–283, #478–480; N hücre 5; L]:

| RPT | Alt test [M] | Dosya |
|---|---|---|
| her RPT | C/10 deşarj–şarj | `0.1C discharge data.csv` (deney 1 ve 5'te ayrıca `0.1C charge data.csv`) |
| çift (uzun) | C/2 deşarj–şarj | `0.5C discharge data.csv` |
| çift (uzun) | GITT 0,5C, 25 darbe × 200 mAh, darbeler arası 1 h dinlenme | `25-pulse GITT 0.5C discharge data.csv` |
| çift (uzun) | GITT 0,5C, 5 darbe × 1000 mAh, 1 h dinlenme | `5-pulse GITT 0.5C discharge data.csv` |
| tek (kısa) | PUL, ortalama C/2 (deşarj ve şarj) | `Hybrid CC-Pulse 0.5C discharge data.csv` (yalnız deşarj dosyası var) |
| tek (kısa) | PUL, ortalama 1C (yalnız deşarj) | `Hybrid CC-Pulse 1C discharge data.csv` |

- Uzun ve kısa testin ayrılması: uzun test çift numaralı setlerden sonra, kısa test tek numaralılardan sonra yapılıyor [M#257–260]. Dosya düzeyinde de çift RPT'lerde GITT ve 0.5C dosyaları, tek RPT'lerde Hybrid dosyaları var. Ad listesinde bu kural bütün hücrelerde tutuyor [L]. Örnek defter de aynı kuralı kullanıyor [N hücre 5, `rpt % 2 == 0`].
- Her alt testten önce 0,3C CC-CV şarj (4,2 V, C/100'e kadar) ve 1 h dinlenme var [M#261–263]. Bu şarjın ve dinlenmenin işlenmiş dosyada yer alıp almadığı: BELGEDE YOK. Ön denetim, baskın darbe grubunun dışında kalan darbe benzeri parçaları ayrıca sayıyor.
- Örnekleme: [Z] "10 Hz recording condition" diyor ve 0,1 s'nin olası en kısa zaman ölçeği olduğunu söylüyor ("0.1s Resistance" maddesi). Darbe dışındaki örnekleme hızı ile PUL dosyalarının örnekleme hızı: BELGEDE YOK.
- Akım işaret kuralı (deşarj eksi mi): BELGEDE YOK. Ön denetim, `discharge` adlı GITT dosyalarındaki baskın darbe işaretini yazacak.
- 25 darbeli GITT'te darbe süresi belgede yazmıyor. 200 mAh'nın 0,5C'ye bölünmesinden yaklaşık 296 s (4,865 Ah ile) ya da 288 s (5 Ah ile) çıkıyor; bu türetilmiş bir beklentidir. Hangi kapasitenin C-hızı tanımına girdiği: deney 1'de 5 Ah [M#314–316], diğerlerinde 4,865 Ah [M#240–243, #355–356]. RPT akımlarının hangi değere dayandığı: BELGEDE YOK.
- PUL (HPPC türü) profilinin darbe genliği, süresi ve sayısı: BELGEDE YOK. Makale yalnız taban akımını (C/2, 1C) veriyor [M#279–283, #478–480].

## 5. Ön denetimin cevaplaması gereken sorular

1. Akım işareti: deşarj darbelerinin işareti (B11; 3.1 bölümündeki "baskın darbe grubu").
2. 25 darbeli GITT dosyasında gerçekten 25 darbe var mı (2,5 V altına düşülse de test sürüyor [M#271–272]); dosyada darbe dışında şarj ya da başka parça var mı.
3. Darbe başlangıcındaki örnekleme: ilk 2 s'deki aralık; 0,1, 1 ve 10 s noktalarında örnek bulunup bulunmadığı; darbeden hemen önce akımsız örnek bulunup bulunmadığı. Bu, birinci makaledeki zaman ölçeklerinin bu veride kurulup kurulamayacağını gösterir.
4. PUL dosyalarının örnekleme aralığı.
5. Özet satır sayısı, C/10 dosya sayısı ve ham RPT klasör sayısı her hücrede tutuyor mu.
6. Hangi koşullar %20 ve %30 kayba ulaşıyor (yalnız eşik sınıfı) ve bu noktadan sonra uzun kontrol testi kalıyor mu. Özellikle deney 4 ile 5'in üç sıcaklıktaki eşleri.

## 6. Ön denetim betiği (`betik\on_denetim.py`)

Kullanım: `python on_denetim.py <veri klasörü> <record.json> <çıktı.txt> [--is N] [--meta <xlsx>]`.

Tanımlar:
- Darbe örneği: |I| ≥ C/20. Akımsız örnek: |I| ≤ C/100. C = 4865 mAh [M#242]. Darbe, aynı işaretli ardışık darbe örneklerinden (en az 2) oluşur. Bir testteki baskın grup (işaret × C sınıfı) o testin darbeleridir. C sınıfı, ortanca |I|/C'nin en yakın sınıfa (0,05 … 3C) oranıyla bulunur; sınıfa ±%10 içinde uymayan grup ayrıca işaretlenir.
- t0 = darbenin ilk örneği. Süre: t0'dan darbeden sonraki ilk örneğe kadar. Noktalar: t0 + 0,1 s (±0,02), 1 s (±0,05), 10 s (±0,1) içinde darbe örneği var mı.
- Kayıp = (C0 − Ck)/C0; C0 hücrenin 0. setteki C/10 kapasitesi. Koşulun değeri, hücrelerin en büyük kayıplarının ortancası. Eşik kıyası ≥ (1e-9 tolerans). "Eşiğe ulaştıktan sonra uzun test": eşiğe ilk ulaşılan RPT de dahil, sonraki bir RPT'de 25 darbeli GITT dosyası var.
- Çıktıya yalnız sayımlar, sınıflar, süre ve örnekleme aralığının ortancaları ile GEÇTİ/KALDI yazılır. Kapasite, kayıp, akım ve direnç değerleri yalnız bellekte kalır.

Gerçek veri için yöneticinin bilmesi gerekenler:
- Deney 4 ve 5'in `BoL` klasöründeki "cell <sayı>" adlı ham dosyalar hücreye bağlanmıyor; RPT0 sayımı harfli dosyalardan geliyor.
- Zip'ler yerelde ve boyutları doğru olmalı; boyutu tutmayan zip okunmaz.
- **Ada dayalı, beklenen iki KALDI** (Y2 denetimi, M5). Bunlar betik hatası değil, betikte değişiklik gerekmiyor.
  - B6 (kanal uyumu): 8 ham dosyanın kanalı meta veride yok. Deney 4, Set 6'da A, B, C hücrelerinin `(part 2)` dosyaları `CG1–CG3`; deney 5, Set 10'da A–E hücrelerinin `(part 2)` dosyaları `CG4–CG8`.
  - B8b (yeni ayrılan madde): deney 5'in 8 hücresinde ham `RPT15` klasörü yok, ama işlenmiş `RPT15` dosyaları var.
  - Sürüm 2'de B8 (özet satırı ile C/10 dosyası, set sırası) ile B8b (ham RPT klasörü) ayrı satırlarda. Bu yüzden gerçek veride B8'in GEÇTİ, B8b'nin KALDI vermesi beklenir.

### 6.2 Sürüm 2 (Y2 denetiminden sonra; `cikti\on_denetim_betik_denetimi.md`)

- **Sağlamlık (M1).** Betik on bir bölüme ayrıldı (1.1–1.5, 2.1, 2.2, 3, 4, 6, 5). Her bölüm kendi hatasını yakalar. Hata olursa o bölüme `KALDI (bolum hatasi: <tür>[, dosya: <zip adı>])` satırı, biçim denetimlerine de `BH<kod>` maddesi yazılır; öbür bölümler sürer. Çıktı yolu en başta denenir, çıktı dosyası her durumda yazılır. İstisnanın iletisi hiçbir yerde yazılmaz. Python uyarıları kapatıldı. Sonlu olmayan set ve kapasite değerleri (`inf`, boş) ayıklanır ve sayılır.
- **Darbeler (M2, M3).** Yeni satırlar: süresi 10 s'den kısa (kesilmiş) darbe sayısı; 0,1, 1 ve 10 s oranları hem bütün darbelerde hem kesilmemiş (süre ≥ 10 s) darbelerde; tek örnekli darbe benzeri parça sayısı (darbe sayılmaz); son akımsız örnek ile darbenin ilk örneği arasındaki sürenin ortancası.
- **Okuma (M6, M10, M7).** CSV okumasında `index_col=False` (fazla alanlı satır sütunları kaydırmaz) ve `errors="replace"`. Meta veri `usecols` ile yalnız tasarım sütunlarından okunuyor. `RE_HUCRE` artık `cell A_CB1.mpr` biçimini de eşliyor. Kullanılmayan `HAM_SET` kaldırıldı.
- **Kayıp derinliği, ikinci tanım (yönetici kararı).**
  - Tanım A: hücrenin bütün setlerdeki en büyük kaybı.
  - Tanım B: hücrenin son kontrol testindeki (en büyük set numarası) kaybı.
  - Eşik sayıları ve 15 koşulun sınıf tablosu iki tanımla yan yana yazılır. İki tanımın sınıfının ayrıştığı koşul sayısı ayrıca verilir.
  - "Eşikten sonra uzun test" A'da eşiğe ilk ulaşılan RPT'den, B'de sonuna kadar eşikte kalınan ilk RPT'den sayılır.
- **Bölüm 6** artık planda izinli. Sütun başlığı olarak `ad/birim` biçimli iki alanlı ilk satır aranır; başlık en çok 40 yazdırılabilir ASCII karakterle yazılır (M11).
- Sınama kancası: `ON_DENETIM_SINAMA_HATA=<bölüm kodu>` o bölümün başında yapay hata atar. Yalnız sahte sınama içindir; gerçek çalıştırmada tanımlanmaz.

### 6.1 Bölüm 6: deney 4 sürüş profili (ayar dosyası)

Yönetici, `Settings/` altındaki iki .txt dosyasının okunmasına izin verdi; bu dosyalar ölçüm değil, döngü cihazına verilen profil tanımıdır. `.mps` okunmaz.
- Başlık satırları [Zenodo'dan uzaktan, yalnız ilk satır; sonraki satırların yalnız sayısal olduğu ve sekmeyle ayrılmış iki alan taşıdığı denetlendi]: `Expt_4_DriveCycle.txt` → `#time/s	current/A`; `WLTP_c3_LGM50_(av 1,62A dis, 0,53A cha),tab-delim.txt` → `time/s	current/A`. Buna göre birim A ve s.
- İşaret kuralı iki dosyada da yazmıyor. Betik bu yüzden "BELİRSİZ" yazar ve kesimleri işarete göre "eksi akımlı" ve "artı akımlı" diye verir; hangisinin deşarj olduğunu okuyucu belirler.
- Hesap: her satırın akımı bir sonraki satıra kadar uygulanmış sayılır; son satırın süresi, satır aralıklarının ortancası alınır. Ortalamalar zaman ağırlıklıdır. C = 4865 mAh.
- Yazılanlar: satır sayısı, sütun adları, süre, eksi, artı ve sıfır akımlı kesimlerin zaman payı, eksi kesimde ortalama akım ve ortalama |I|, artı kesimde ortalama akım, bütün profilin ortalaması ve karekök ortalaması (C).

## 7. Sahte veriyle sınama

Üreteç `betik\sahte_veri_uret.py` → `veri\sahte\` (deney 4 ve 5'in sahte zip'leri, `experiment_metadata.xlsx`, `record.json`, `beklenen.json`). Çalıştırma:

```
uv run --no-project --python 3.12 --with pandas --with numpy --with openpyxl python -I -B -X utf8 betik\on_denetim.py veri\sahte veri\sahte\record.json cikti\on_denetim_sahte_sinama.txt --is 2
```

Çıktı: `cikti\on_denetim_sahte_sinama.txt`. Beklenen sayıları üreteç kendi tasarımından, ön denetimden bağımsız olarak hesaplıyor (`veri\sahte\beklenen.json`).

| Sınanan durum | Sahte veride | Beklenen | Bulunan |
|---|---|---|---|
| Bölünmüş dosya | 4/F RPT2 GITT iki parça (`… (part 2).csv`); her hücrede ham `cycling2 (part 2)` | 25 darbe; ham parça 8 + 8 | 25 (44 testin 43'ü tam 25); 8 + 8 |
| Eksik dosya | record.json'da olmayan zip; 4/D RPT4 GITT-25 yok | B1 KALDI (1 yok); B10 KALDI (1 eksik) | aynı |
| Kontrol testi olmayan hücre | 5/H meta veride var, dosyası yok | "hiç olmayan hücre: 1 (5/H)"; 5/40 °C'de özet 2 | aynı; B5 KALDI |
| 1 s noktasında örnek yok | 4/A RPT2'nin ilk 5 darbesi | 1090/1095 | 1090/1095 |
| Darbeden önce akımsız örnek yok | 4/E RPT0'ın ilk 3 darbesi | 1092/1095 | 1092/1095 |
| 25'ten az darbe | 5/A RPT4: 20 darbe | 1 test; en az 20; B12 KALDI | aynı |
| 0,1 s / 10 s noktası, ilk 2 s aralığı, darbe süresi | 10 Hz, 20 s darbe | 1095/1095; 1095/1095; 0,100 s; 20,0 s | aynı |
| PUL örnekleme | 0,5 s ve 0,2 s; 37 + 37 dosya | 0,500 s; 0,200 s | aynı |
| Tam sınırda kayıp | 4/D tam %20, 5/A tam %10 | eşiğe ulaşmış sayılır; 5/10 °C ortancası ≥10 | aynı |
| Tek hücresi eşiğe ulaşan koşul | 4/10 °C'de yalnız C ≥%10; 5/40 °C'de yalnız F ≥%30 | ≥2 hücreli koşul: %10'da 5, %30'da 1 | aynı |
| Eşik sayıları (koşul / hücre / ≥2 hücreli koşul / sonra uzun test) | – | %10: 5/12/5/11; %20: 3/7/3/5; %30: 2/3/1/3; %40: 0/2/0/1 | aynı |
| Koşul sınıfları | – | 4: <10, ≥20, ≥30; 5: ≥10, ≥10, ≥30 | aynı |
| Kanal uyumsuzluğu | 5/A'da bir `_CG1` ham dosyası | B6 KALDI (1) | aynı |
| Sürüş profili (bölüm 6) | deney 4 `Settings/`: aynı profil biri A (`#` başlıklı), biri mA (virgüllü ondalık, CRLF); 100 satır, 1 s adım, her 10 satırda 6 × −1 A, 2 × +0,5 A, 2 × 0; ayrıca okunmaması gereken bir `.mps` | 100 s; pay 60/20/20 %; eksi ort. −0,2055 C, ort. \|I\| 0,2055 C; artı ort. 0,1028 C; bütün ort. −0,1028 C, karekök ort. 0,1657 C; işaret BELİRSİZ | iki dosyada da aynı |

Bütün beklenen sayılar tuttu. B5'in 10 koşulda KALDI vermesi beklenen bir sonuç: sahte veride deney 1, 2,2 ve 3 yok, 5/H'nin de dosyası yok. Betik gerçek veride çalıştırılmadı.

**Sürüm 2 sınaması.** Üreteç yeni durumlarla genişletildi; çıktı `cikti\on_denetim_sahte_sinama.txt`, beklenenler `veri\sahte\beklenen.json`. Önceki satırların hepsi aynen tuttu. Tanım A'nın eşik sayıları aykırı değer yüzünden değişti; tanım B eski sayıları verdi.

| Sınanan durum | Sahte veride | Beklenen | Bulunan |
|---|---|---|---|
| Özet set sütununda `inf` (sürüm 1'i durduruyordu) | 5/B'ye `inf` setli fazladan satır; 4/C RPT1'de C/10 = `inf` | betik durmaz; 1 sonlu olmayan set satırı, 2 atılan satır; B8 GEÇTİ | aynı |
| Kesilmiş darbe | 5/B RPT2'nin son 2 darbesi 5 s | kesilmiş 2/1095; 10 s: bütün 1093/1095, kesilmemiş 1093/1093; 1 s kesilmemiş 1088/1093 | aynı |
| Tek örnekli parça | 5/C RPT2'nin ilk 2 dinlenmesinde birer örnek | 2 (1 testte); darbe sayısı değişmez | aynı |
| Darbe öncesi boşluk | dinlenme 1 Hz | ortanca 1,000 s | aynı |
| Fazla alanlı satır | 4/G RPT0 GITT'te 3 satır 8 alanlı | doğru okunur, 25 darbe | aynı (44 testin 43'ü tam 25; tek eksik 5/A) |
| Aykırı tek C/10 | 5/D RPT2'de C/10 = 0 | A: 5/25 °C ≥40; B: ≥10; ayrışan koşul 1. A: %10 5/12/5/11, %20 4/8/3/6, %30 3/4/1/4, %40 1/3/0/2. B: sürüm 1'in sayıları | aynı |
| Bölüm hatası | `ON_DENETIM_SINAMA_HATA=3` (`cikti\on_denetim_sahte_sinama_bolum_hatasi.txt`) | bölüm 3'e `KALDI (bolum hatasi: RuntimeError)`; 4, 6, 5 sürer; BH3 KALDI; çıkış kodu 0 | aynı |
| Bölüm hatası, gerçek | yanlış record.json yolu (geliştirme sırasında rastlantıyla) | 1.1 KALDI (`FileNotFoundError`), öbür bölümler yazılır | aynı |
