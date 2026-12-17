# Çözümleme planının bağımsız denetimi (D1)

Denetlenen: `28-Kirkaldy-cozumleme-plani\cozumleme-plani.md` (208 satır). Kanıt kısaltmaları: [P n] planın satırı; [S n] `on_denetim_sonuc.txt`; [B n] `on_denetim.py`; [Y n] `veri_yapisi.md`; [T n] `taslak.md`; [K n] `Kararlar.md`.

## Hüküm

**Düzeltme gerekir.** Sızıntı bulmadım: plan direnç değeri görmeyi gerektirmiyor, seçimleri kapasite sayımlarına dayanıyor. İki yer sabitlemeyi engelliyor: biçim ön denetiminin geçme ölçütü tanımsız ve bilinen bir KALDI ile çakışıyor; üç karardan ikisi 4–7 koşulla kurulan yüzdelik bootstrap aralığına dayanıyor. Ayrıca kodlayanı yeni karara zorlayacak belirsizlikler var. Bulgu sayısı: 2 ağır, 9 orta, 7 hafif.

## Bulgular

**1. Ağır. Bölüm 8.3 (7.2 ile): biçim ön denetiminin içeriği ve geçme ölçütü yok.**
Sorun: [P 186] "Denetim tutmazsa çözümleme çalıştırılmaz" diyor, ama hangi denetimlerin yapılacağı ve neyin "tutmak" sayılacağı yazılı değil. Ön denetimde B11 zaten KALDI (2 dosyada zaman sırası bozuk, [S 206]); plan bunu biliyor [P 176]. Aynı denetim yinelenirse plan kendi çalıştırmasını yasaklar; yinelenmezse neyin geçtiğine sabitlemeden sonra karar verilir.
Öneri: 8.3'e denetim listesini beklenen değerleriyle yaz: 40 özet dosyası, set numaraları 0..x ve yinelenmesiz; 265 test; her testte 25 darbe ve baskın grup (eksi, 0,5C, sınıf içi); 6625 darbede dinlenme örneği ve 1 s noktası; zaman sırası bozuk test sayısı tam 2 (beklenen, kalma nedeni değil). Bu sayılardan sapma kalma nedenidir; sonrası sapma dosyasıyla yürür.

**2. Ağır. Bölüm 4.5 ve 5.4 (4.3, 4.4 ile): kararlar az koşullu yüzdelik bootstrap aralığına dayanıyor.**
Sorun: "kayıpla büyüme" [P 129–131] ve "aşıyor / içinde" [P 157–158] kararları koşulların yeniden örneklenmesinden çıkan yüzdelik aralıkla veriliyor; alt sınır 4 koşul, beklenen en çok 7 [S 146]. Birinci makale 12 koşulda "percentile intervals tend to be too narrow" deyip sonuç çıkarmamıştı [T 118]. 4 koşulda yalnız 35 ayrı örneklem bileşimi vardır. Ayrıca yinelenen koşullar σb'yi küçültür (beklenen varyans (K−1)/K katı; K = 7'de r yaklaşık %7 aşağı kayar), yani r'nin aralığı nokta kestirimine göre aşağı kayıktır. İki kararın yanlış "gösterildi" oranı %5'in üstündedir; ne kadar üstünde olduğu bilinmiyor.
Öneri: (a) Aralığa dayalı kararlar için en az koşul sayısını 6 yap (permütasyon sınaması için 4 kalabilir). (b) Karar aralığını koşul jackknife'ıyla kur: her koşul bir kez çıkarılır, D (ve ln Q) yeniden hesaplanır; standart hata √[(K−1)/K · Σ(θ₍₋c₎ − θ̄)²], aralık t(K−1) ile. Rastgelelik gerektirmez ve az koşulda çoğunlukla daha geniştir. Bootstrap betimsel kalsın, ya da karar iki aralık aynı yöndeyse verilsin. (c) Hangisi seçilirse 10. bölüme "7 koşulda aralıklar dar olabilir" yazılsın.

**3. Orta. Bölüm 4.4 ve 9: Holm ailesi karar düzeyinin gücünü harcıyor.**
Sorun: 9. bölümde yalnız %20 düzeyi karar veriyor [P 194], ama p'si 4–5 düzeylik Holm ailesinde düzeltiliyor [P 121]. Düzeyler aynı hücrelerden geldiği için çok bağımlı; Holm burada tutucudur. Kaba el hesabı (K = 7, N ≈ 18, serbestlik derecesi 6 ve 11; kod çalıştırılmadı): %80 güç için α = 0,05'te σb/σw ≈ 1,3, α ≈ 0,01'de ≈ 1,5 gerekir. Birinci makaledeki yüksek kayıp oranı (3,59; [T 245]) büyüklüğünde bir etki için güç yeterli, bire yakın etkide zayıf. Permütasyon F sınamasının kendisi 7 koşulda geçerlidir; sıfır varsayımı "dağılım koşuldan bağımsız"dır, yani yalnız varyans farkı da reddettirebilir (bir cümleyle yazılmalı).
Öneri: %20'yi tek birincil sınama yap (düzeltmesiz α = 0,05); öbür çıkarım düzeyleri ikincil, kendi aralarında Holm. Ya da Holm'u koru ve güç kaybını 10. bölüme yaz. Düzeltilmiş p'nin formülünü yaz (sıralı, tekdüze, 1'de kesik).

**4. Orta. Bölüm 3.5: yük integrali darbe kenarlarında denetlenmemiş.**
Sorun: Yamuk kuralı, darbe örneği ile komşu akımsız örnek arasındaki adımı yarım akımla sayar [P 72]. Darbe öncesi boşluğun ortancası 0,002 s [S 124], ama en büyüğü ve darbe sonundaki boşluk ölçülmedi; dinlenmenin örnekleme hızı belgede yok [Y 102]. Boşluk 30 s ise darbe başına yaklaşık 10 mAh, 13 darbede %2–3 SOC kayar. 127 testte baskın grup dışı parça var [S 113]; yerleri bilinmiyor, 7.6 bunu ancak çalıştırmadan sonra sayıyor [P 180]. 1. darbeden önce deşarj yönlü bir parça varsa "hücre dolu" varsayımı [P 74] da bozulur.
Öneri: Plana, ölçüme bakmadan uygulanacak koşullu bir kural ekle: her testte k ≤ 14 için Q(k), anma değeri 200·(k−1) mAh ile [Y 95] karşılaştırılır; sapması bir eşiği (örneğin 20 mAh) aşan test sayısı 8.3'te yazılır; aşan testte ne yapılacağı (anma yüküyle SOC ya da tanımsız) şimdiden belirlenir. Baskın dışı parçaların yeri (1. darbeden önce, arada, sonda) ve yönü de 8.3'te sayılsın.

**5. Orta. Bölüm 3.5 ve 3.7: eksi zaman adımı kuralı bütün bir hücreyi düşürebilir.**
Sorun: İki testte zaman sırası bozuk [S 206]. [P 73]'e göre bozukluk %50 SOC'den önceyse testin R50'si tanımsız olur; test set 0 ise hücre bütün çözümlemelerden düşer [P 88] ve iki hücreli bir koşul düzeylerden çıkar. Kural değere bakmıyor (sızıntı değil), ama bozukluk yalnız bir zaman sıfırlamasıysa kayıp gereksizdir ve sabitlemeden sonra giderilemez.
Öneri: Bulgu 4'teki anma yükünü bu durumun yedeği olarak tanımla (Q aralığında eksi adım varsa ve önceki darbeler tam süreliyse s_k = 1 − 200·(k−1)/C_n). Direnç için [P 67] kuralı kalsın. 8.3'te iki testin hangi RPT olduğu ve bozukluğun hangi darbeler arasına düştüğü yazılsın.

**6. Orta. Bölüm 8.5, 4.4, 4.5, 5.4: rastgelelik ve yeniden örnekleme iki kişide farklı sonuç verir.**
Sorun: Yazılmayanlar: (a) tek üreteçten hangi sırayla çekileceği (düzeyler, S1, S2); (b) hücrelerin ve koşulların sırası ("2,2"nin yeri); (c) çekim işlevi; (d) F* ≥ F karşılaştırmasında kayan nokta toleransı (koşul içi yer değiştirmeler F'yi matematikçe aynı, sayıca farklı verir); (e) yüzdelik yöntemi; (f) yinelenen koşulların ayrı koşul sayıldığı; (g) 4.5'te iki düzeyde aynı örneklemin kullanıldığı (eşli); (h) 5.4'te F_s = 0 olan ve 4.5'te iki düzeyden birinde σw = 0 olan örneklem; (i) tek ayrı koşul içeren örneklem (σb = 0). p = 0,05 yakınında Monte Carlo hatası yaklaşık 0,002'dir; karar uygulamaya göre değişebilir.
Öneri: Her (çözümleme, ölçü, düzey ya da dilim) için ayrı üreteç: `default_rng([tohum, çözümleme kodu, ölçü kodu, düzey sırası])`. Koşul sırası deney (1; 2,2; 3; 4; 5), sonra sıcaklık; hücre sırası harf. Permütasyon `rng.permutation(N)`, yeniden örnekleme `rng.integers(0, K, K)`; F* ≥ F·(1 − 1e-12); `np.percentile` doğrusal, 2,5 ve 97,5. (f)–(i) için birer cümle.

**7. Orta. Bölüm 4.1, 5.1, 5.3, 6: aradeğerlemenin uç durumları.**
Sorun: (a) "1e-9 tolerans" [P 99] hangi yana uygulanıyor? Ön denetimdeki gibi "x ≥ L − 1e-9 ulaşmış sayılır" [Y 123] ise bu yazılmalı ve ağırlık [0, 1]'e kırpılmalı (payda sıfıra yaklaşabilir). (b) x ≤ 0 olan nokta (kapasite artışı): f = 0 tanımlı [P 143], ama eş hücreler için kural çift bulamaz ve k = 1 çıkar; bu amaçlanıyorsa yazılsın. (c) z'si tanımsız bir uzun testin üstünden aradeğerleme yapılıyor [P 99]; açıkça söylenmeli ve sayılmalı. (d) M = 0 durumu. (e) S1 ve S2'de ulaşma kümeleri, R0 ve tanımsızlık o ölçüyle yeniden kuruluyor mu [P 171]? (f) 4.2'de n_c ve n̄ yalnız ulaşan hücrelerden mi?
Öneri: Her biri için bir cümle; (a) için eşitsizliğin iki yanı toleransla yazılsın.

**8. Orta. Bölüm 4.5: %5 düzeyi sabit kümede kaba olabilir.**
Sorun: Sabit küme en hızlı yaşlanan koşullardır, uzun testler iki sette birdir. İlk uzun testte kayıp %5'i geçmişse z(0,05), (0, 0) ile o test arasındaki doğrunun bir noktasıdır: daha yüksek kayıptaki değerin ölçeklenmişidir, direncin başta düşmesi [T 76] de görünmez. O zaman D, %5 ile %20'yi değil, ilk test ile %20'yi karşılaştırır. 7.5 bunu ancak çalıştırmadan sonra sayıyor [P 179].
Öneri: Ya 10. bölüme sınır olarak yaz ve sabit kümede ilk uzun testte kaybı %5'i geçen hücre sayısını D'nin yanında ver; ya da sabitlemeden önce bu sayıyı yalnız kapasiteden (ön denetimle aynı düzende) çıkarıp alt düzeyi ona göre seç ve 0. bölüme yaz. İkisi de direnç bilgisi gerektirmez.

**9. Orta. Bölüm 9: okuma kuralları boşluk bırakıyor.**
Sorun: (a) B'de "çelişti" pratikte ulaşılamaz: x > 0,20 diliminde σw en çok 11 hücre serbestlik derecesinden gelir; Q'nun üst sınırının 1,25'in altına inmesi beklenmez. Sonuç fiilen "yinelendi" ya da "kararsız"dır; bu bakışımsızlık yazılmalı. (b) Aynı bilgi durumu A'da "yinelenmedi", B'de "kararsız" diye adlandırılıyor [P 194–195]. (c) 0,10–0,20 dilimi hiç anılmıyor; x ≤ 0,10 dilimi "ayrıca yazılır" ama hangi sonucun birinci makaleyle uyumlu, hangisinin farklı sayılacağı yok. (d) D'nin üst sınırı sıfırın altındaysa (oran kayıpla küçülüyor) sonuç "gösterilmedi"ye düşüyor. (e) "Kısmen" hangi yarının gösterildiğini söylemiyor.
Öneri: A için de "kararsız" kullan ya da "yinelenmedi"yi r'nin aralığına bağlı bir ölçütle tanımla; üç dilimin her sonucuna etiket yaz; (d) ve (e) için ayrı etiket.

**10. Orta. Bölüm 0: açıklama eksik ve bir yerde yanlış.**
Sorun: (a) "Ölçüm dosyaları açılmadı" [P 12] doğru değil: ön denetim betiği 265 GITT ve 492 PUL dosyasının zaman ve akım sütunlarını [B 169–183; S 109, 127–128], özetlerin set ve kapasite sütunlarını [Y 83; S 133] okudu. (b) "farklar 9. bölümde" [P 11] yanlış; farklar 10. bölümde (`okuma_notlari.md` satır 43'te de aynı yanlış). (c) Görülenler listesinde yok: sürüş profilinin ortalama akımları [S 173–192], ortanca darbe süresi [S 118], beş makalenin okuma notları (plan üçünü anıyor). (d) Betiğin SHA-256'sı kısaltılmış [P 55].
Öneri: (a) "Dosyalar elle açılmadı; betik yalnız zaman, akım, set ve C/10 kapasite sütunlarını okudu ve yalnız sayım yazdı; gerilim sütunu okunmadı" diye düzelt. (b)–(d) düzeltilsin, özet tam yazılsın.

**11. Orta. Bölüm 10 ve 3.6: birinci makaleden farklar eksik; bir cümle fazla iddialı.**
Sorun: x, z, σb, havuzlanmış σw, gürültü düzeltmeli oran, σw tabanı ve düzey ortalaması eğrisi birinci makaledeki formüllerle aynı [T 80, 86, 87]. 10. bölümde yazılmayan farklar: (a) dilimler dört değil üç (20–30 ve > 30 birleşik); (b) σw bütün koşullardan, birinci makalede eğitim kümesinin çevrim koşullarından [T 80]; (c) σw tabanı her koşulun noktalarına uygulanıyor, orada yalnız WLTC noktalarına [T 86]; (d) F sınaması, D, Q ve 1,25 sınırı yeni: birinci makalenin iddiaları bu kurallarla kurulmadı, "yinelendi" bu yeni ölçütlere göredir; (e) takvim koşulu yok; (f) tek eğri bütün koşullar sırayla dışarıda bırakılarak sınanıyor. Ayrıca [P 84] gerilimle tanımlı SOC'nin sınırı için "burada yoktur" diyor; yüke dayalı SOC'de de elektrot dengesi koşula göre kayabilir, yalnız tanımın dayanağı değişir (üst uç 4,2 V'taki dolu hâl, payda C/10 kapasitesi).
Öneri: 10. bölüme kısa bir "birinci makaleden farklar" listesi; [P 84] yumuşatılsın.

**12. Hafif. Bölüm 3.3 ve 3.4: kopya kuralındaki küçük farklar.**
Satır karşılaştırması tuttu (198–202, 205–210, 211–212, 213, 222–223, 226 ve yan işler). Farklar: (a) aslı yalnız zamanı ya da akımı sonlu olmayan satırı atar [B 180–183]; plan gerilimi de katıyor [P 55]; kesimleme değişebilir ve "aynı darbeler" denetimi tutmayabilir. Kesimleme asıldaki süzgeçle yapılsın, gerilim kullanıldığı yerde denetlensin. (b) Aslında nokta toleransı tol + 1e-9 [B 219]; planda yok [P 66]. (c) a = 0 (önce örnek yok, [B 220]) ve n < 2 [B 194–196] durumları "tanımsız" diye yazılsın. (d) "Satır 64–68"in 68. satırı (NOKTALAR) adıyla anılmıyor. (e) Aslı `(part N)` dosyalarını birleştirir [Y 49]; planda parça yok, çıkarsa ne olacağı yazılsın.

**13. Hafif. Bölüm 2 ve 3.1: okuma ayrıntıları.**
Deney 5'te klasör adı `Cell A` [Y 46]; büyük-küçük harf ayırmadan eşleme yazılsın. Okuma parametreleri tam değil (utf-8, `errors="replace"`, BOM, sayıya çevirme; [B 148–154, 180–181]). `Ageing Sets` tam sayıya nasıl çevriliyor? "Zenodo MD5'iyle doğrulanmış" [P 24]: okuduğum çıktı yalnız boyutun tuttuğunu yazıyor [S 6–12]; MD5 kaydının yeri gösterilsin.

**14. Hafif. Bölüm 3.6 ve 3.8: 12. darbenin SOC'si.**
200 mAh'lik darbelerle [Y 95] yeni hücrede 12. darbenin girişi 1 − 2200/4865 ≈ %55'tir; %52–53 darbenin ortasına karşılık gelir. %50, yeni hücrede 13. ve 14. darbe girişleri arasına düşer (%50,7 ve %46,6). [P 84]'teki "girişte yaklaşık %52" düzeltilsin ya da Zenodo'nun tanımı yazılsın.

**15. Hafif. Bölüm 5.5: B2 kapsamın kıyısında.**
Karar 40, sürüş profili aktarımının bu veride sınanmadığını söylüyor [K 87]. B2 ikiz karşılaştırması değil ve karar vermiyor, ama aktarım diye okunabilir. Ya çıkarılsın ya da "aktarım sınaması değildir; deney 4'ün ortalama akımı da farklıdır" cümlesi eklensin.

**16. Hafif. Bölüm 5.4: nokta ağırlığı ve Q'nun sıfır değeri.**
RMSE nokta ağırlıklı; x > 0,20 dilimini en derine inen iki üç koşul belirler (birinci makale bu yüzden koşul ağırlıklı hatayı da verdi, [T 120]). Koşul ağırlıklı Q ve koşul başına Q betimsel eklensin. Koşul etkisi yokken de Q tam 1 değildir: eğrinin kestirim hatası eklenir (yüksek kayıpta az eğitim hücresi), yani "aşıyor" yönünde küçük bir yanlılık vardır; 10. bölüme yazılsın.

**17. Hafif. Bölüm 8.4 ve 8.5.**
Çıktılar görüldükten sonra bulunan kod hatası için kural yok [P 187]; öneri: ilk çıktı da yayımlanır, düzeltme sapma dosyasına yazılır. Paket sürümleri çalıştırma betiğinde sabitlensin; yalnız çıktıya yazmak [P 188] yinelenebilirliği sağlamaz.

**18. Hafif. Bölüm 4.3: ön denetim sayıları üst sınırdır.**
Ön denetim eşiğe ulaşmayı bütün RPT'lerden sayıyor [Y 123]; planda ulaşma yalnız z'si tanımlı uzun testlerden. %20'de 18 hücrenin hepsinde sonrasında uzun test var [S 147], %30'da 6 hücrenin 5'inde [S 154]. [P 115]'teki sayılar "en çok" diye yazılsın.

## Denetlemediklerim ve emin olmadıklarım

- Birinci makalenin kodunu okumadım (`ek_sinama.py` listede yok). Düzey ortalaması eğrisinin "en az iki eğitim koşulu" kuralının, σw paydasının ve σb'nin K − 1 paydasının oradakiyle aynı olduğunu yalnız makale metninden [T 80, 86, 87] denetledim.
- Bulgu 3'teki güç sayıları elle, yaklaşık hesaptır. B çözümlemesinin gücünü kestiremedim; x > 0,20 diliminde kaç koşulun nokta vereceği de bilinmiyor.
- Bulgu 2'deki jackknife önerisi genel bilgiye dayanıyor; kaynağını doğrulamadım. 7 koşulda bir oranın jackknife aralığının kapsaması da tam değildir, yalnız yüzdelik bootstrap'tan daha tutucudur.
- Zenodo açıklamasını, veri makalesini, `denetim.md` (D36a) ve `veri_onceki_kullanim.md` dosyalarını okumadım; 0. bölümün 2. maddesinin doğruluğunu ve "%52 SOC" cümlesinin kaynağını denetleyemedim. `alinti_denetimi.txt` dosyasını açmadım.
- Betiğin SHA-256'sını ve verinin MD5'ini doğrulamadım (kod çalıştırmak yasaktı). `on_denetim.py`'nin yalnız 60–70 ve 140–230 satırlarını gördüm; özet dosyasının okunuşunu [Y 83]'e dayanarak yazdım.
- GITT dosyasının öndeki şarjı ve dinlenmeyi içerip içermediği, dinlenmenin örnekleme hızı ve baskın dışı parçaların yeri bilinmiyor [Y 101–102]; bulgu 4 ve 5 bu yüzden koşullu yazıldı.
- %25 düzeyinin çıkarım düzeyi olup olmayacağı (4–6 koşul) ön denetim çıktısından çıkmıyor; Holm ailesinin büyüklüğü çalıştırmada belli olacak.

## 2. tur

Denetlenen: planın yeni hâli (268 satır; bu bölümde [P n] yeni satır numarasıdır), `cikti\plan_denetimi_yanit.md`, `betik\guc_hesabi.py` ve `cikti\guc_hesabi.txt`; ayrıca `on_denetim.py` satır 132–138 ve 444–446, `indir.py` satır 60–70.

### 2.1 Birinci tur bulgularının durumu

| Bulgu | Durum | Not |
|---|---|---|
| 1 (ağır) | giderildi | Ö1–Ö8 beklenen sayılarıyla yazılmış. Ö6–Ö8 için yeni bulgu Y1. |
| 2 (ağır) | giderildi | Jackknife formülü, t(K − 1) ve en az 6 koşul doğru yazılmış; bootstrap betimsel. |
| 3 | giderildi | Güç betiği planın tanımlarıyla tutarlı (σw paydası N − K, σb paydası K − 1); %82, %54, %17 ve 0,62 çıktıyla aynı. Hücre dağılımı (3, 3, 3, 3, 2, 2, 2) varsayımdır, betikte yazılı. |
| 4 | giderildi | Anma yükü kenar hatasını ortadan kaldırıyor; kalanlar Y1 ve Y2. |
| 5 | giderildi | Darbeler arasındaki eksi adım artık SOC'yi bozmuyor; darbe içindeki adım için Y1. |
| 6 | giderildi | |
| 7 | giderildi | Bir cümle için Y6. |
| 8 | giderildi | Y8'de küçük bir ek. |
| 9 | kısmen | Tablolar bütün bileşimleri kapsıyor; iki etiket sorunu kaldı (Y3, Y4). |
| 10 | giderildi | `indir.py` satır 64–67 boyut ve MD5 tutmadan "tamam" yazmıyor; plandaki anlatım doğru. |
| 11 | giderildi | 10.2'nin 2. maddesini (birinci makalede kapasitenin tanımı) okuduğum satırlardan doğrulayamadım. |
| 12–18 | giderildi | `_setler()` (satır 444–446) planın anlattığı gibi. |

### 2.2 Yeni bulgular

**Y1. Orta. Bölüm 8.3 (Ö5, Ö7, Ö8) ve 3.5: geçme koşulları bilinen iki testle ve yamuk kuralının kenar hatasıyla çakışabilir.**
Sorun: (a) Ö8 ölçülen yükü bütün satırlar üzerinden yamuk kuralıyla hesaplıyor [P 79, 211]. Planın anma yüküne geçme gerekçesi tam da bu integralin darbe kenarlarında güvenilmez olmasıydı [P 79]. Darbe sonundaki ilk dinlenme örneği 10 s sonra geliyorsa darbe başına yaklaşık 3,5 mAh, 13 darbede 45 mAh sapma çıkar; Ö8 bütün testlerde kalır ve anma yükü doğru olduğu hâlde çalıştırma durur. (b) Ö5 iki testte eksi zaman adımı bekliyor [P 208]. Adım, R50'yi kuşatan darbeden önceki bir darbenin içindeyse o darbe "tam" olmaz [P 76] ve Ö7 kalır; Q(k)'nın bu adımın üstünden nasıl hesaplanacağı da yazılı değil. İki durumda da karar sabitlemeden sonraya, sapma dosyasına kalıyor; ikisi de şimdiden öngörülebilir.
Öneri: Ö8'in ölçüsünü darbe içi yükten kur: her darbenin kendi örnekleri (a … b − 1) üzerinden yamuk kuralıyla q_j; Σ_{j<k} q_j ile 200·(k − 1) farkı 20 mAh'yi aşmamalı. Darbe içinde örnekleme 0,1 s olduğu için kenar hatası yoktur. Bütün satırlar üzerinden Q(k) 7.7'de betimsel kalsın. Darbeler arasındaki yükü yakalamak için Ö6'yı "kuşatan darbeden önce, iki yönde, baskın dışı kesim" diye genişlet. Ö7 ve Ö8'e "Ö5'teki iki test dışında" kaydını koy; o iki testte 3.4–3.5'in tanımsızlık kuralları uygulanır ve sayılır.

**Y2. Hafif. Bölüm 3.5: tamlık ve kesim tanımları.**
(a) d̃ testin kendi 25 darbesinin ortancası [P 76]; 13 ya da daha çok darbesi kesilmiş bir testte (kapasitesi yaklaşık 2 500 mAh'nin altındaysa) ortanca kesilmiş süreyi gösterir ve "tam" anlamını yitirir. Kesilen darbeler %50'den sonra geldiği için ana ölçüyü etkilemesi beklenmez; yine de tamlığı Y1'deki darbe içi yükle tanımlamak (q_j ≥ 190 mAh) daha sağlamdır. (b) [P 78] iki örnekli, yükü önemsiz bir kesim yüzünden bütün testin SOC'sini tanımsız yapıyor ve Ö6'yı düşürüyor. Kesimi yüküyle tanımla (örneğin kendi örnekleri üzerinden en az 20 mAh).

**Y3. Orta. Bölüm 9, A tablosu: "betimsel" ile "gösterilmedi" aynı sütunda.**
Sorun: A1 dört koşulla sınanabiliyor [P 124], A2 altı koşul istiyor [P 141]. Küme 4 ya da 5 koşula düşerse (bir iki hücrenin R0'ı tanımsız çıkarsa olur) A2 "betimsel"dir, ama tablo "kısmen: fark gösterildi, büyüme gösterilmedi" yazıyor [P 227]. Büyüme sınanmamıştır; etiket yanıltır.
Öneri: Sütunu ikiye ayır ya da betimsel durumda etiketi "büyüme sınanamadı" yap (ikinci satırda "kararsız" yerine de aynı ayrım).

**Y4. Orta. Bölüm 9, B tablosu: x ≤ 0,10 satırının etiketleri dayanaksız olabilir.**
Sorun: "Aşıyor" kararı yalnız alt sınırın 1'i geçmesidir [P 173]; büyüklük söylemez. 13–15 koşullu düşük dilimde küçük bir koşul etkisi de "aşıyor" verir. Planın kendi cümlesine göre birinci makalede %10'a kadar koşul etkisi eş hücre saçılımı büyüklüğündeydi [P 239]; 1,25'in tanımıyla [P 174] bu Q' ≈ 1,4 demektir, yani bu planın kuralında "aşıyor". O zaman "aşıyor → birinci makaleden farklı" ve "içinde → uyumlu" [P 235] ters düşebilir. `taslak.md` 4.2 okuma listemde yoktu; birinci makalenin düşük kayıptaki sonucunu kendim denetleyemedim.
Öneri: Alt iki dilimde etiketleri yansız yaz ("aşıyor", "içinde", "kararsız") ve birinci makaleyle karşılaştırmayı Q' değeriyle birlikte anlatıma bırak; ya da birinci makalenin bu dilimlerdeki oranını (tek eğri RMSE'si / σw tabanı) yazıp etiketi ona bağla. Karar etiketi yalnız x > 0,20 satırında kalsın.

**Y5. Hafif. Bölüm 5.4, 5.5, 10.1: düzeltmenin öbür yüzü.**
Düzeltmenin türetimi doğru: iki düzey arasındaki doğrusal karışımın varyansı büyük olanı geçmez, x ≤ λ_1'de de σw²/m_1'i geçmez. Ama üst sınır kullanmak Q'yu küçültür; bu "aşıyor" için tutucu [P 249], "içinde" için gevşektir. 10.1'e bu da yazılsın. m_p'nin "o katın eğitim hücreleri"nden sayıldığı [P 166] açıkça söylensin. Jackknife'ta tahminlerin yeniden kurulmaması [P 172], çıkarılan koşulun öbür koşulların eğrisine katkısını yok sayar; aralık dar yönde etkilenir, 10.1'e bir cümle.

**Y6. Hafif. Bölüm 4.1.** "x ≤ 0 için çift bulunamaz" [P 110] genel olarak doğru değil: eksi x'li bir testi olan hücrede çift bulunabilir. 5.3'teki "x ≤ 0 ise k = 1" kural olarak yeterli; 4.1'deki cümle de kural olarak yazılsın ("x ≤ 0 için aradeğerleme yapılmaz").

**Y7. Hafif. Bölüm 4.4.** Holm ailesinin 0,20'yi içermediği açık yazılsın [P 132]. A2 ve B kararlarının boyutu ve gücü sentetik veriyle hesaplanmadı; güç hesabı yalnız A1'i kapsıyor. İsteğe bağlı; yapılmazsa 10.1'e yazılsın.

**Y8. Hafif. Bölüm 4.5.** İlk uzun testinde kaybı 0,20'yi de geçmiş hücrede z(0,10) tam olarak z(0,20)'nin yarısıdır; D sıfıra çekilir (tutucu yönde). Bu hücrelerin sayısı da 0,05 ve 0,10'unkilerle birlikte yazılsın [P 139].

### 2.3 Hüküm

**Düzeltme gerekir, ama küçük.** Ağır bulgu kalmadı; sızıntı yok. Birinci turun 18 bulgusundan 17'si giderildi, biri (9) kısmen. Yeni bulgular: 3 orta (Y1, Y3, Y4), 5 hafif. Üç orta bulgu yalnız metin düzeltmesi ister: Ö6–Ö8'in ölçüsü ve kayıtları, A tablosunda "sınanamadı" ayrımı, B tablosunun alt satırlarının etiketleri. Bunlar yapıldıktan sonra plan sabitlenebilir; yeni bir tam tur gerekmez, değişen satırların gösterilmesi yeter.

Bu turda denetleyemediklerim: `taslak.md` 4.2 (9. bölümdeki birinci makale özeti), 10.2'nin 2. maddesi, betiğin SHA-256 değeri. Güç betiğini çalıştırmadım; yalnız okudum ve çıktısıyla karşılaştırdım.

## 3. tur

Okunan: planın değişen yerleri (3.5; 4.1'in son paragrafı; 4.4'te "İkincil düzeyler"; 4.5; 5.4; 5.5; 8.3; 9; 10.1'in ilk beş maddesi) ve `plan_denetimi_yanit.md`'nin "2. turun bulgularına yanıt" bölümü. Planın geri kalanını yeniden okumadım.

### 3.1 Y1–Y8'in durumu

| Bulgu | Durum | Not |
|---|---|---|
| Y1 (orta) | giderildi | Ö8 darbe içi yükten; Ö6 iki duruma genişlemiş; Ö7 ve Ö8 bilinen iki testi dışarıda bırakıyor. Ö7 ile Ö8 birbirini tamamlıyor: tamlık koşulu (d_j ≥ 0,95 · 720 / \|Ī_j\|) darbe başına yaklaşık 190 mAh alt sınırıdır, Ö8 ortancayı sınar. |
| Y2 (hafif) | giderildi | Tamlık artık testin ortancasına dayanmıyor; kesim yüküyle tanımlı. |
| Y3 (orta) | giderildi | "Sınanamadı" ayrı sütun; 4.5'teki karar maddesiyle tutarlı. A1 sınanamıyorsa A2'nin de sınanamayacağı doğru (aynı küme). |
| Y4 (orta) | giderildi | Yineleme etiketi yalnız x > 0,20'de; alt iki dilim yansız adlarla. Birinci makaleden alıntıyı yönetici oturum okumuş; ben okumadım. |
| Y5 (hafif) | giderildi | Aşağıda. |
| Y6 (hafif) | giderildi | |
| Y7 (hafif) | giderildi | |
| Y8 (hafif) | giderildi | |

### 3.2 Y5'teki yöntem değişikliği (5.5, jackknife)

Çıkarılan koşulun öbür katların eğitiminden de çıkarılması doğru yöndedir: silinen-küme jackknife'ının tanımı budur ve eğrinin koşullar arasında paylaşılmasından gelen bağımlılığı artık hesaba katar. Kodlanabilir: K_s koşulun her biri için 14 koşullu B1, serbestlik derecesi K_s − 1, aralık bütün veriyle hesaplanan ln Q'_s çevresinde.

Bir yan etkisi var, sabitlemeyi engellemez: x > 0,20 diliminde derin kayba inen az sayıda koşuldan biri çıkarılınca öbür katlarda eğrinin bittiği düzey (M) düşebilir ve kalan koşulların en yüksek kayıplı noktaları o yinelemede ortak kümeden çıkar. Yinelemeler arasındaki fark o zaman kısmen nokta kümesinin değişmesinden gelir. Aralık bütün verinin kestirimi çevresinde kurulduğu için bu yalnız standart hatayı büyütür: yön tutucudur ("karar yok" olasılığı artar), yanlış "aşıyor" ya da "içinde" riskini artırmaz. Ağır ya da orta bir sorun saymıyorum.

### 3.3 Yeni ağır ya da orta bulgu

Yok.

İsteğe bağlı, yeni tur gerektirmeyen üç tek cümlelik açıklık (yapılmasa da sabitlenebilir): (a) 10.1'e yukarıdaki yan etki; (b) 5.5'te bir yinelemede dilimde nokta kalmazsa Q'_(−c)'nin tanımsız sayıldığı; (c) 3.5 (i)'de 1. darbeden önce hiç şarj kesimi yoksa 1. darbeden önceki bütün deşarj kesimlerinin sayıldığı.

### 3.4 Hüküm

**Olduğu gibi sabitlenebilir.** Üç turda sızıntı bulunmadı; birinci turun 18, ikinci turun 8 bulgusu giderildi; ağır ya da orta açık bulgu kalmadı.

Sınır: bu turda yalnız değişen yerleri okudum; değişikliklerin planın okumadığım bölümleriyle (özellikle 6, 7 ve 8.5) çelişmediğini ayrıca denetlemedim. Betiğin SHA-256 değerini ve `taslak.md` 4.2 alıntısını da doğrulamadım.
