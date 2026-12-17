# Kod denetimine yanıt

Denetim: `kod_denetimi.md`. Bulgu numaraları oradaki gibidir. Notlar: `..\uygulama-notlari.md`.

## 1. tur (0 ağır, 4 orta, 8 hafif; 714 yeniden hesabın 714'ü tuttu)

| Bulgu | Karar | Ne yapıldı |
|---|---|---|
| 1 (orta) hata türü | kabul | `cozumle.py`: `Dur` istisnası bölümü ve özgün tür adını taşır; `hata.txt`'ye o yazılır. Okuma hatasında tür başına dosya sayısı (not 29) |
| 2 (orta) eksik etiketler | kabul | `kirk_ist.py`: `A_ETIKET` (AP 9'un A1 × A2 tablosu) ve `D1_etiket` (EP 5); `sonuc.json` ve `sonuc.txt`'ye yazılır (not 28) |
| 3 (orta) duyarlılıkta karar | kabul | `cozumle.py`, `karar_sil()`: S1–S3'te karar ve etiket alanları "karar verilmez", Holm boş; nicelik, aralık ve p'ler kalır (not 27) |
| 4 (orta) `calistir.sh` | kabul | Kilitten önce veri klasörü, beş zip ve `uv` denetlenir. Betik sahte veriyle uçtan uca sınandı: `betik\calistir_sinamasi.sh`, çıktı `calistir_sinamasi.txt` (13 durum: geliştirme anahtarı, temiz veride ön denetim ve tek çalıştırma, sonucun doğrudan çalıştırmayla bayt bayt aynı olması, ikinci çalıştırma, bozuk veride durma, değişmiş betik, yanlış dış kayıt, bozulmuş sabit kopya, eksik klasör, boş klasör; hepsi tuttu). Sınama kopyasında yalnız `VERI` satırı değişir |
| 5 (hafif) Ö1 ve sıcaklık | kabul | Ö1 dosya adındaki sıcaklığın koşul tablosunu tutmasını da ister (not 25) |
| 6 (hafif) parça sırası | kabul | Not 18; çok parçalı test sayısı Ö3 satırında ve veri özelliklerinde |
| 7 (hafif) ön denetimde direnç | not | Kod değişmedi; not 19. Aynı işlevin kullanılması ön denetimle çözümlemenin kurallarını aynı tutar; değer yazılmaz |
| 8 (hafif) sonsuz F | kabul | `g()` dizgeyi olduğu gibi döndürür |
| 9 (hafif) okuma hatası türü, sıcaklık sütunu | kabul | Ö3 satırında okuma hatasının tür adları; sıcaklık sütunu yoksa `nan` (not 26) |
| 10 (hafif) notta olmayan seçimler | kabul | Notlar 20–25 |
| 11 (hafif) eğri ucu, M = 1 | kabul | `egri_tahmin()`: M = 1 iken de pay içeride |
| 12 (hafif) sahte sınamanın kapsamı | kabul | Denetçinin yeniden hesap, kenar durumu ve hata yolu betikleri ile çıktıları sabitlenen listeye eklendi (`betik\dondur.py`, 20–28) |

Düzeltmelerden sonra: iki sahte veride ön denetim ve çözümleme yeniden çalıştırıldı; beklenen değerlerle karşılaştırma iki sürümde de "HEPSİ TUTTU" (`sahte_temiz_karsilastirma.txt`, `sahte_bozuk_karsilastirma.txt`).

## 2. tur

Denetçinin hükmü: olduğu gibi çalıştırılabilir. On iki bulgunun hepsi giderildi; düzeltmelerde yeni hata bulunmadı. Denetçinin yeniden hesabı yeni çıktıya karşı 776 karşılaştırmanın 776'sını, kenar durumu betiği 56 denetimin 56'sını tutturdu; `calistir_sinamasi.sh` denetçide de 13/13.

İsteğe bağlı iki öneri işlendi: `betik\calistir_sinamasi.sh` ve denetçinin kendi çalıştırma sınaması çıktısı sabitlenen listeye eklendi (`betik\dondur.py`, 31 ve 32); denetçinin `denetim\` altındaki betik ve çıktılarının son hâlleri sabitlendi. `dondur.py`'deki bu iki satır dışında 2. turdan sonra hiçbir betik değişmedi; liste değiştiği için `calistir_sinamasi.sh` yeniden çalıştırıldı (13/13).

Sınanmayan tek yol (denetçinin notu): ön denetim geçtikten sonra çözümlemenin hata vermesi. Bu durumda `calistir.sh` çıkış kodunu günlüğe yazar ve `cikti\sonuc\hata.txt` kalır; yeniden çalıştırma ana planın 8.4'üne göre sapma dosyası ve yeni dış kayıt gerektirir.
