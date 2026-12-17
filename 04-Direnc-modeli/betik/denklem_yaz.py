# Direnç modeli çalışması: makaleye girecek denklem metni ve türetilmiş parametreler (s = exp(f_1), görünür aktivasyon enerjisi) dondurulmuş JSON'dan.
# Kullanım: python denklem_yaz.py <dondurulmus_json> <cikti_txt>
import sys
import json
import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
D = json.load(open(sys.argv[1], encoding="utf-8"))
RG = 8.314
A = D["modeller"]["ANA_B2"]; y = A["yorum"]; ga = A["boot_GA95"]
B = D["modeller"]["D2f_iki_yol"]; yb = B["yorum"]; gb = B["boot_GA95"]


def ci(g, k, fn=lambda v: v):
    lo, hi = sorted([fn(g[k][0]), fn(g[k][1])])
    return f"[{lo:.4g}, {hi:.4g}]"


L = []
L.append(f"Dondurma zamanı: {D['zaman']}; eğitim: {D['egitim_kosul']} koşul, {D['egitim_hucre']} hücre, {D['egitim_nokta']} nokta (WLTC yok).")
L.append("")
L.append("ANA MODEL (B2; önceden yazılmış seçim kuralıyla seçildi; 7 parametre)")
L.append(r"  \ln\frac{R}{R_0} = f(x)\,\exp\!\Big[\beta_T\Big(\frac{1000}{T_\mathrm{ref}}-\frac{1000}{T}\Big)+\beta_I\,I_\mathrm{ch}+\beta_V\,\mathbb{1}[\mathrm{SOC}_\mathrm{max}=100\%]+\beta_D\,\mathbb{1}[\mathrm{SOC}_\mathrm{min}=0\%]\Big]")
L.append(r"  f(x) = a\Big[x - s\big(1-e^{-x/s}\big)\Big] - d\big(1-e^{-x/x_d}\big),\quad x = 1 - C/C_0,\quad x_d = 0.01\ \text{(sabit)},\quad T_\mathrm{ref}=298.15\ \mathrm{K}")
L.append("  T: yaşlanma sıcaklığı (K); I_ch: şarj akımı (C; takvimde 0); R: 25 °C, %50 SOC, 1 A şarj darbesinin 1 s direnci; R0, C0: ilk kontrol testi.")
L.append("  Parametre (koşullar yeniden örneklenerek %95 GA, 500 tekrar):")
L.append(f"    a       = {y['f_0']:.4f}  {ci(ga, 'f_0')}")
L.append(f"    s       = {np.exp(y['f_1']):.4f}  {ci(ga, 'f_1', np.exp)}   (s = exp(f_1))")
L.append(f"    d       = {y['f_2']:.4f}  {ci(ga, 'f_2')}")
L.append(f"    beta_T  = {y['beta_u']:.4f} K/1000  {ci(ga, 'beta_u')}   -> görünür E = beta_T·1000·R_g = {y['beta_u']*RG:.2f} kJ/mol {ci(ga, 'beta_u', lambda v: v*RG)} (ln R/R0 oranı üzerinde)")
L.append(f"    beta_I  = {y['beta_chg_']:.4f} 1/C  {ci(ga, 'beta_chg_')}")
L.append(f"    beta_V  = {y['beta_h100']:.4f}  {ci(ga, 'beta_h100')}")
L.append(f"    beta_D  = {y['beta_d0']:.4f}  {ci(ga, 'beta_d0')}")
L.append(f"  Eğitim içi RMSE: {A['ic_rmse_pct']:.2f} % (R'nin yüzdesi)")
L.append("")
L.append("İKİ YOLLU FİZİKSEL BİÇİM (D2f; ikincil; 7 parametre; aynı dondurmada)")
L.append(r"  \ln\frac{R}{R_0} = f(x)\,\frac{1+\kappa_B\,r_B}{1+r_B}\,\exp\!\big(\gamma_V\,\mathbb{1}[\mathrm{SOC}_\mathrm{max}=100\%]\big),\qquad r_B = w_B\,I_\mathrm{ch}\,\exp\!\Big[\frac{E_B}{R_g}\Big(\frac{1}{T}-\frac{1}{T_\mathrm{ref}}\Big)\Big]")
L.append("  r_B/(1+r_B): kapasite kaybının 'direnci az artıran' (olası: lityum kaplama) yoldan giden payı; kappa_B: o yolun birim kayıp başına göreli direnç etkisi.")
L.append(f"    a       = {yb['f_0']:.4f}  {ci(gb, 'f_0')}")
L.append(f"    s       = {np.exp(yb['f_1']):.4f}  {ci(gb, 'f_1', np.exp)}")
L.append(f"    d       = {yb['f_2']:.4f}  {ci(gb, 'f_2')}")
L.append(f"    w_B     = {yb['w_B']:.4f}  {ci(gb, 'w_B')}")
L.append(f"    E_B     = {yb['Ea_kJmol']:.2f} kJ/mol  {ci(gb, 'Ea_kJmol')}")
L.append(f"    kappa_B = {yb['kappa_B']:.4f}  {ci(gb, 'kappa_B')}")
L.append(f"    gamma_V = {yb['gamma_h100']:.4f}  {ci(gb, 'gamma_h100')}")
L.append("")
L.append(f"TABANLAR: tek eğri f(x) (aynı biçim, koşulsuz): a={D['modeller']['TEK_EGRI_fED']['yorum']['f_0']:.4f}, s={np.exp(D['modeller']['TEK_EGRI_fED']['yorum']['f_1']):.4f}, d={D['modeller']['TEK_EGRI_fED']['yorum']['f_2']:.4f}")
L.append(f"          üs yasası R/R0 - 1 = a·x^b: a={D['us_yasasi']['a']:.4f}, b={D['us_yasasi']['b']:.4f}")
L.append("          Luh formülü R = 0,05 + 0,1·(1 - C/3) Ω; göreli: R/R0 = (0,05+0,1(1-C/3))/(0,05+0,1(1-C0/3)), hücrenin kendi C0'ı.")
open(sys.argv[2], "w", encoding="utf-8").write("\n".join(L) + "\n")
print("\n".join(L))
