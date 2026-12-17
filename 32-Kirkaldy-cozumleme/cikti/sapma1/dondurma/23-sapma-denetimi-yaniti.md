# Sapma 1 denetimine yanıt

Denetim: `sapma_denetimi.md`. Sapma dosyası: `..\sapma-1.md`.

## 1. tur (0 ağır, 1 orta, 4 hafif)

| Bulgu | Karar | Ne yapıldı |
|---|---|---|
| 1 (orta) geçersiz dirençli darbeler | kabul; sonucu bir kural eklemesi | `teshis3.py` ve `teshis4.py` yazıldı ve çalıştırıldı. İlk kuralla geçersiz çıkan 14 darbenin hepsi tek testte (deney 5, hücre A, set 4): yük altında gerilim yükseliyor, ani gerilim adımı hücrenin öbür testlerinin 5,30 katı; 6625 darbede "V(t*) ≥ V(t0)" yalnız bu testte görülüyor. `teshis2`'de paydası 0 olan darbe yok. Yalnız dinlenme örneği düzeltilseydi bu test sessizce tanımlı olacaktı. Sapma dosyasına 3.1 ve 5.2 eklendi: ek koşul (V(t*) ≥ V(t0) ise R tanımsız). Ek koşul ham örnekler görüldükten sonra yazıldığı için iki çözümleme birlikte yapılır: ek koşullu (kararların okunduğu) ve ek koşulsuz (karşılaştırma); hangisinden karar okunacağı düzeltilmiş değerler hesaplanmadan sabitlendi |
| 2 (hafif) eşikte pay yok | not | Sapma dosyası 5.1'e cümle; kod değişmedi |
| 3 (hafif) ölçülen yük farkı | not | Sapma dosyası 5.3'e cümle; sonuç raporunda anılacak |
| 4 (hafif) metin | kabul | z'nin en küçüğü −2,66; ilk çıktının kararlarının tam listesi; 0,002 s'nin kod denetiminde de görülüp sorgulanmadığı cümlesi |
| 5 (hafif) liste ve sınama | kabul | Denetçinin `denetim\sapma1\` altındaki betik ve çıktıları, teşhis 3 ve 4, ek koşulsuz sahte karşılaştırma sabitlenen listeye eklendi. `calistir_sinamasi.sh`'a ek koşulsuz çıktının yazıldığı, iki etiketin doğru olduğu ve `KIRK_EK_KOSULSUZ` dışarıdan tanımlıyken durduğu eklendi |

Ek koşulun kodu: `betik\sapma1\kirk_veri.py`, `test_cozumle()` içinde eksi adım denetiminden sonra tek koşul (`EK_KOSUL and not (v[j] < v[a])` → "gerilim_dusmuyor"); `KIRK_EK_KOSULSUZ=1` ortam değişkeni kapatır. `calistir.sh` çözümlemeyi iki kez çağırır (ek koşullu, sonra ek koşulsuz). Sahte sınama: sapma dosyası 6. bölüm.

## 2. tur

Denetçinin hükmü: küçük düzeltme gerekir (tek satır kod, iki açıklama); sonrasında yeni tur gerekmez. 1. turun beş bulgusu giderildi; ek koşul savunulabilir bulundu; kararların ek koşullu çözümlemeden okunması önerildi.

| Bulgu | Karar | Ne yapıldı |
|---|---|---|
| Koşulun kodu (orta) | kabul | `betik\sapma1\kirk_veri.py`: `not (v[j] < v[a])` yerine `v[j] >= v[a]`; V(t0) sonlu değilse koşul uygulanmaz. Sahte çıktılar yeniden üretildi, karşılaştırmalar yinelendi, kod farkı yeniden yazıldı |
| Belirti ölçütü (hafif) | kabul | Sapma dosyası 5.2'ye yazıldı: koşul bozuk testin bütün darbelerini değil gerilimi düşmeyen darbelerini tanımsız yapar; test, kuşatan 11. ve 12. darbeler üç sürede de takıldığı için dört ölçüden çıkar |
| İki çözümlemenin ayrışabileceği yerler (hafif) | kabul | Sapma dosyası 7. bölüme yazıldı: A1 ve Soru B etiketi yapı gereği aynı; A2, B'nin ilk iki dilimi, C1, C2 ve D1 ayrışabilir |

Bu düzeltmelerden sonra `calistir_sinamasi.sh` yeniden çalıştırıldı.
