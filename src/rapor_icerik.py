import datetime
import secrets
import time
import zoneinfo
from html import escape as html_escape

from src.cekirdek import rapor_mail_durumunu_guncelle, rapor_verilerini_oku
from src.rapor_utils import para_formatla_tr, rapor_donemini_hesapla

TR_AYLAR = {
    1: "Ocak",
    2: "Şubat",
    3: "Mart",
    4: "Nisan",
    5: "Mayıs",
    6: "Haziran",
    7: "Temmuz",
    8: "Ağustos",
    9: "Eylül",
    10: "Ekim",
    11: "Kasım",
    12: "Aralık",
}


def _rapor_html_metni(deger, varsayilan="-"):
    """Rapor HTML'inde kullanıcı/veritabanı kaynaklı metni güvenli biçimde gösterir."""
    return html_escape(str(varsayilan if deger is None else deger))


def _rapor_sayi(deger, varsayilan=0.0):
    """Sayısal alanları güvenli biçimde float'a çevirir."""
    if deger in (None, ""):
        return varsayilan
    try:
        return float(str(deger).replace(",", "."))
    except (TypeError, ValueError):
        return varsayilan


def _rapor_dagitim_kisi_sayisi(kayit):
    """Dağıtım kaydındaki yardım alan ihtiyaç sahibi vatandaş/porsiyon sayısını döndürür."""
    for alan in ("kisi", "kisi_sayisi", "vatandas_sayisi", "porsiyon", "miktar"):
        deger = kayit.get(alan)
        if deger not in (None, ""):
            try:
                sayi = float(deger)
                return int(sayi) if sayi.is_integer() else sayi
            except (TypeError, ValueError):
                continue
    return 0


def _rapor_menu_detay_metni(
    yemek_kaydi, yemek_menu_ogelerini_kayittan_al, yemek_menu_alanlari
):
    """Yemek üretim kaydındaki menü bölümlerini okunabilir metne çevirir."""
    menu_ogeleri = yemek_menu_ogelerini_kayittan_al(yemek_kaydi)
    parcalar = [
        f"{etiket}: {menu_ogeleri[alan]}"
        for alan, etiket in yemek_menu_alanlari()
        if menu_ogeleri.get(alan)
    ]
    if parcalar:
        return " | ".join(parcalar)
    return str(yemek_kaydi.get("yemek_adi") or "-")


def _rapor_periyot_rozeti(rapor_baslik):
    """Rapor başlığından e-posta üst rozet etiketini üretir."""
    metin = str(rapor_baslik or "").lower()
    if "aylık" in metin or "aylik" in metin:
        return "AYLIK YÖNETİCİ RAPORU"
    if "haftalık" in metin or "haftalik" in metin:
        return "HAFTALIK OPERASYON RAPORU"
    return "GÜNLÜK OPERASYON RAPORU"


def _rapor_bolum_basligi_html(ikon_emoji, baslik, alt_bilgi="", vurgu="#10b981"):
    """E-posta istemcileriyle tam uyumlu kurumsal bölüm başlığı HTML'i döndürür."""
    alt_html = (
        f"<div style='font-size:12px;color:#64748b;margin-top:2px;'>{_rapor_html_metni(alt_bilgi)}</div>"
        if alt_bilgi
        else ""
    )
    return (
        f"<table width='100%' cellpadding='0' cellspacing='0' border='0' style='margin:28px 0 12px 0;'>"
        f"<tr><td style='border-left:4px solid {vurgu};padding-left:12px;'>"
        f"<div style='font-size:16px;font-weight:700;color:#0f172a;letter-spacing:0.2px;'>{ikon_emoji} {_rapor_html_metni(baslik)}</div>"
        f"{alt_html}</td></tr></table>"
    )


def _rapor_oran_cubugu_satiri(etiket, deger_metni, oran_yuzde, bar_rengi="#10b981"):
    """Gmail ve Outlook uyumlu yatay ilerleme çubuğu satırı üretir."""
    yuzde = max(4, min(100, int(round(oran_yuzde))))
    return (
        f"<tr>"
        f"<td style='padding:8px 10px;border-bottom:1px solid #e2e8f0;font-size:13px;color:#1e293b;width:44%;font-weight:600;'>{_rapor_html_metni(etiket)}</td>"
        f"<td style='padding:8px 10px;border-bottom:1px solid #e2e8f0;width:36%;'>"
        f"<div style='background:#e2e8f0;border-radius:999px;height:9px;width:100%;overflow:hidden;'>"
        f"<div style='background:{bar_rengi};height:9px;width:{yuzde}%;border-radius:999px;'></div>"
        f"</div></td>"
        f"<td style='padding:8px 10px;border-bottom:1px solid #e2e8f0;font-size:13px;color:#0f172a;font-weight:700;text-align:right;width:20%;white-space:nowrap;'>{_rapor_html_metni(deger_metni)}</td>"
        f"</tr>"
    )


def _rapor_icerigi_olustur(
    rapor_baslik,
    rapor_tarih_str,
    baslangic_str,
    bitis_str,
    supabase_ham_oku=None,
    yemek_menu_ogelerini_kayittan_al=None,
    yemek_menu_alanlari=None,
):
    """Otomatik ve manuel e-posta raporları için eksiksiz, yüksek görsel seviyeli HTML rapor içeriği üretir."""
    if supabase_ham_oku is None:
        raise ValueError("supabase_ham_oku fonksiyonu sağlanmalıdır.")

    rapor_verileri = rapor_verilerini_oku(supabase_ham_oku)
    tum_girisler = rapor_verileri.get("girisler", [])
    tum_kullanim_loglari = rapor_verileri.get("kullanim_loglari", [])
    tum_silinenler = rapor_verileri.get("silinen_urun_loglari", [])
    tum_yemekler = rapor_verileri.get("yemek_uretim_arsivi", [])
    tum_izinler = rapor_verileri.get("personel_izinleri", [])

    tum_dagitimlar = rapor_verileri.get("dagitim_loglari")
    if tum_dagitimlar is None:
        _d_durum, _d_veri = supabase_ham_oku("dagitim_loglari")
        tum_dagitimlar = (
            _d_veri if (_d_durum == "ok" and isinstance(_d_veri, list)) else []
        )

    _sfr_durum, _sfr_veri = supabase_ham_oku("arac_seferleri")
    tum_seferler = _sfr_veri if (_sfr_durum == "ok" and isinstance(_sfr_veri, list)) else []

    _rts_durum, _rts_veri = supabase_ham_oku("rota_teslimat")
    tum_rotalar = _rts_veri if (_rts_durum == "ok" and isinstance(_rts_veri, list)) else []

    def _filtre(liste, anahtar="tarih"):
        return [
            i
            for i in liste
            if isinstance(i, dict) and baslangic_str <= str(i.get(anahtar, ""))[:10] <= bitis_str
        ]

    secilen_girisler = _filtre(tum_girisler)
    filtreli_loglar = _filtre(tum_kullanim_loglari)
    secilen_fireler = [l for l in filtreli_loglar if l.get("tur") == "Fire/Zayiat"]
    secilen_sarfiyatlar = [
        l for l in filtreli_loglar if l.get("tur") != "Fire/Zayiat"
    ]
    secilen_silinenler = _filtre(tum_silinenler)
    secilen_yemekler = _filtre(tum_yemekler)
    secilen_dagitimlar = _filtre(tum_dagitimlar)
    secilen_seferler = _filtre(tum_seferler)
    secilen_rotalar = _filtre(tum_rotalar)
    secilen_izinler = [
        i
        for i in tum_izinler
        if isinstance(i, dict)
        and str(i.get("baslangic", ""))
        and str(i.get("bitis", ""))
        and baslangic_str <= str(i.get("bitis", ""))
        and bitis_str >= str(i.get("baslangic", ""))
    ]

    # Finansal ve operasyonel özet metrikler
    toplam_yardim_alan = sum(
        _rapor_dagitim_kisi_sayisi(d) for d in secilen_dagitimlar
    )
    toplam_stok_giris_tutari = sum(
        _rapor_sayi(g.get("fiyat"), _rapor_sayi(g.get("miktar")) * _rapor_sayi(g.get("birim_fiyat")))
        for g in secilen_girisler
    )
    toplam_sarfiyat_tutari = sum(_rapor_sayi(s.get("tutar")) for s in secilen_sarfiyatlar)
    toplam_fire_tutari = sum(_rapor_sayi(f.get("tutar")) for f in secilen_fireler)
    toplam_uretim_maliyeti = sum(_rapor_sayi(y.get("toplam_maliyet")) for y in secilen_yemekler)
    toplam_uretim_porsiyon = sum(int(_rapor_sayi(y.get("kisi_sayisi"))) for y in secilen_yemekler)
    toplam_uretim_kalori = sum(_rapor_sayi(y.get("toplam_kalori")) for y in secilen_yemekler)
    toplam_sefer_km = sum(
        max(0.0, _rapor_sayi(s.get("bitis_km")) - _rapor_sayi(s.get("baslangic_km")))
        for s in secilen_seferler
    )

    periyot_rozeti = _rapor_periyot_rozeti(rapor_baslik)
    th_style = (
        "background:#0f172a;color:#f8fafc;padding:10px 12px;text-align:left;"
        "font-size:12px;text-transform:uppercase;letter-spacing:0.4px;border-bottom:2px solid #10b981;"
    )
    td_style = "padding:10px 12px;border-bottom:1px solid #e2e8f0;font-size:13px;color:#1e293b;"

    html = f"""<!DOCTYPE html>
<html lang="tr">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1.0"></head>
<body style="margin:0;padding:24px 12px;background-color:#0b1120;font-family:'Segoe UI',Arial,Helvetica,sans-serif;color:#1e293b;">
  <table width="100%" cellpadding="0" cellspacing="0" border="0" style="max-width:840px;margin:0 auto;background:#ffffff;border-radius:16px;overflow:hidden;box-shadow:0 16px 36px rgba(0,0,0,0.35);">
    <!-- ÜST KURUMSAL BANNER -->
    <tr>
      <td style="background:linear-gradient(135deg,#040711 0%,#064e3b 55%,#0f172a 100%);padding:28px 32px;border-bottom:3px solid #10b981;">
        <table width="100%" cellpadding="0" cellspacing="0" border="0">
          <tr>
            <td style="vertical-align:middle;">
              <div style="display:inline-block;background:rgba(16,185,129,0.18);border:1px solid rgba(52,211,153,0.45);color:#6ee7b7;font-size:11px;font-weight:700;letter-spacing:1px;padding:4px 10px;border-radius:999px;margin-bottom:10px;">
                {periyot_rozeti}
              </div>
              <div style="font-size:24px;font-weight:800;color:#ffffff;letter-spacing:0.3px;line-height:1.25;">
                🍲 Aziziye Aşevi — {_rapor_html_metni(rapor_baslik)}
              </div>
              <div style="font-size:13px;color:#cbd5e1;margin-top:8px;">
                📅 <strong style="color:#f8fafc;">Rapor Dönemi:</strong> {_rapor_html_metni(rapor_tarih_str)}
                &nbsp;•&nbsp; <span style="color:#6ee7b7;">({_rapor_html_metni(baslangic_str)} → {_rapor_html_metni(bitis_str)})</span>
              </div>
            </td>
            <td style="text-align:right;vertical-align:middle;width:72px;">
              <div style="width:56px;height:56px;border-radius:14px;background:rgba(16,185,129,0.20);border:1px solid rgba(52,211,153,0.45);text-align:center;line-height:56px;font-size:28px;color:#ffffff;margin-left:auto;">
                🏛️
              </div>
            </td>
          </tr>
        </table>
      </td>
    </tr>

    <!-- ANA İÇERİK GÖVDESİ -->
    <tr>
      <td style="padding:26px 30px 32px 30px;">
        <!-- 1. SATIR: OPERASYONEL ADET KARTLARI -->
        <table width="100%" cellpadding="0" cellspacing="0" border="0" style="border-collapse:separate;border-spacing:8px 0;margin:0 -8px 10px -8px;">
          <tr>
            <td width="20%" style="background:#ecfdf5;border:1px solid #a7f3d0;border-top:3px solid #10b981;border-radius:10px;padding:12px 8px;text-align:center;">
              <div style="font-size:10px;color:#065f46;text-transform:uppercase;font-weight:700;letter-spacing:0.4px;">Stok Girişi</div>
              <div style="font-size:22px;font-weight:800;color:#059669;margin-top:4px;">{len(secilen_girisler)}</div>
              <div style="font-size:10px;color:#047857;margin-top:2px;">Fatura / Kalem</div>
            </td>
            <td width="20%" style="background:#fffbeb;border:1px solid #fde68a;border-top:3px solid #f59e0b;border-radius:10px;padding:12px 8px;text-align:center;">
              <div style="font-size:10px;color:#92400e;text-transform:uppercase;font-weight:700;letter-spacing:0.4px;">Stok Sarfiyatı</div>
              <div style="font-size:22px;font-weight:800;color:#d97706;margin-top:4px;">{len(secilen_sarfiyatlar)}</div>
              <div style="font-size:10px;color:#b45309;margin-top:2px;">Çıkış Hareketi</div>
            </td>
            <td width="20%" style="background:#fef2f2;border:1px solid #fecaca;border-top:3px solid #ef4444;border-radius:10px;padding:12px 8px;text-align:center;">
              <div style="font-size:10px;color:#991b1b;text-transform:uppercase;font-weight:700;letter-spacing:0.4px;">Fire / Zayiat</div>
              <div style="font-size:22px;font-weight:800;color:#dc2626;margin-top:4px;">{len(secilen_fireler)}</div>
              <div style="font-size:10px;color:#b91c1c;margin-top:2px;">Kayıp Kaydı</div>
            </td>
            <td width="20%" style="background:#eff6ff;border:1px solid #bfdbfe;border-top:3px solid #3b82f6;border-radius:10px;padding:12px 8px;text-align:center;">
              <div style="font-size:10px;color:#1e40af;text-transform:uppercase;font-weight:700;letter-spacing:0.4px;">Üretilen Yemek</div>
              <div style="font-size:22px;font-weight:800;color:#2563eb;margin-top:4px;">{len(secilen_yemekler)}</div>
              <div style="font-size:10px;color:#1d4ed8;margin-top:2px;">Menü Öğünü</div>
            </td>
            <td width="20%" style="background:#f5f3ff;border:1px solid #ddd6fe;border-top:3px solid #8b5cf6;border-radius:10px;padding:12px 8px;text-align:center;">
              <div style="font-size:10px;color:#5b21b6;text-transform:uppercase;font-weight:700;letter-spacing:0.4px;">Yardım Alan Kişi</div>
              <div style="font-size:22px;font-weight:800;color:#7c3aed;margin-top:4px;">{toplam_yardim_alan}</div>
              <div style="font-size:10px;color:#6d28d9;margin-top:2px;">Vatandaş / Pors.</div>
            </td>
          </tr>
        </table>

        <!-- 2. SATIR: FİNANSAL & ENERJİ YÖNETİCİ KPI ŞERİDİ -->
        <table width="100%" cellpadding="0" cellspacing="0" border="0" style="border-collapse:separate;border-spacing:8px 0;margin:0 -8px 22px -8px;">
          <tr>
            <td width="25%" style="background:#f8fafc;border:1px solid #cbd5e1;border-radius:10px;padding:11px 10px;text-align:center;">
              <div style="font-size:10px;color:#475569;text-transform:uppercase;font-weight:700;">💰 Mal Alım Tutarı</div>
              <div style="font-size:15px;font-weight:800;color:#0f172a;margin-top:4px;">{_rapor_html_metni(para_formatla_tr(toplam_stok_giris_tutari))}</div>
            </td>
            <td width="25%" style="background:#f8fafc;border:1px solid #cbd5e1;border-radius:10px;padding:11px 10px;text-align:center;">
              <div style="font-size:10px;color:#475569;text-transform:uppercase;font-weight:700;">🍳 Mutfak Üretim Maliyeti</div>
              <div style="font-size:15px;font-weight:800;color:#059669;margin-top:4px;">{_rapor_html_metni(para_formatla_tr(toplam_uretim_maliyeti))}</div>
            </td>
            <td width="25%" style="background:#f8fafc;border:1px solid #cbd5e1;border-radius:10px;padding:11px 10px;text-align:center;">
              <div style="font-size:10px;color:#475569;text-transform:uppercase;font-weight:700;">🍽️ Üretilen Porsiyon &amp; Kalori</div>
              <div style="font-size:14px;font-weight:800;color:#2563eb;margin-top:4px;">{toplam_uretim_porsiyon:,} Pors • {toplam_uretim_kalori:,.0f} kcal</div>
            </td>
            <td width="25%" style="background:#f8fafc;border:1px solid #cbd5e1;border-radius:10px;padding:11px 10px;text-align:center;">
              <div style="font-size:10px;color:#475569;text-transform:uppercase;font-weight:700;">⚠️ Fire Maliyet Kaybı</div>
              <div style="font-size:15px;font-weight:800;color:#dc2626;margin-top:4px;">{_rapor_html_metni(para_formatla_tr(toplam_fire_tutari))}</div>
            </td>
          </tr>
        </table>"""

    # Dönem İçi En Çok Tüketilen Ürünler (Görsel Oran Barları)
    urun_tuketim_haritasi = {}
    for srf in secilen_sarfiyatlar:
        u_ad = str(srf.get("urun") or "").strip().upper()
        if not u_ad:
            continue
        kayit = urun_tuketim_haritasi.setdefault(
            u_ad, {"miktar": 0.0, "birim": str(srf.get("birim") or "Kg"), "tutar": 0.0}
        )
        kayit["miktar"] += _rapor_sayi(srf.get("miktar"))
        kayit["tutar"] += _rapor_sayi(srf.get("tutar"))

    if urun_tuketim_haritasi:
        sirali_urunler = sorted(
            urun_tuketim_haritasi.items(), key=lambda x: x[1]["miktar"], reverse=True
        )[:5]
        en_yuksek_miktar = max(v["miktar"] for _, v in sirali_urunler) or 1.0
        html += _rapor_bolum_basligi_html(
            "📊",
            "Dönem İçi En Çok Kullanılan Ürünler (Top 5)",
            f"Toplam sarfiyat tutarı: {para_formatla_tr(toplam_sarfiyat_tutari)}",
            vurgu="#f59e0b",
        )
        html += "<table width='100%' cellpadding='0' cellspacing='0' border='0' style='border:1px solid #e2e8f0;border-radius:10px;overflow:hidden;margin-bottom:18px;'>"
        for u_ad, bilgi in sirali_urunler:
            oran = (bilgi["miktar"] / en_yuksek_miktar) * 100.0
            deger_txt = f"{bilgi['miktar']:g} {bilgi['birim']} ({para_formatla_tr(bilgi['tutar'])})"
            html += _rapor_oran_cubugu_satiri(u_ad, deger_txt, oran, bar_rengi="#f59e0b")
        html += "</table>"

    if secilen_girisler:
        html += _rapor_bolum_basligi_html(
            "📦",
            "Gelen Stok Girişleri",
            f"Toplam {len(secilen_girisler)} kalem giriş • {para_formatla_tr(toplam_stok_giris_tutari)}",
            vurgu="#10b981",
        )
        html += f"<table width='100%' cellpadding='0' cellspacing='0' border='0' style='border-collapse:collapse;margin-bottom:18px;'><tr><th style='{th_style}'>Ürün</th><th style='{th_style}'>Miktar</th><th style='{th_style}'>Fatura No</th><th style='{th_style}'>Tutar</th></tr>"
        for idx, g in enumerate(secilen_girisler):
            row_bg = "#ffffff" if idx % 2 == 0 else "#f8fafc"
            g_tutar = _rapor_sayi(g.get("fiyat"), _rapor_sayi(g.get("miktar")) * _rapor_sayi(g.get("birim_fiyat")))
            html += (
                f"<tr style='background:{row_bg};'>"
                f"<td style='{td_style}font-weight:600;'>{_rapor_html_metni(g.get('urun'))}</td>"
                f"<td style='{td_style}'>{_rapor_html_metni(g.get('miktar'))} {_rapor_html_metni(g.get('birim', ''), '')}</td>"
                f"<td style='{td_style}'>{_rapor_html_metni(g.get('fatura_no'))}</td>"
                f"<td style='{td_style}font-weight:600;color:#059669;'>{_rapor_html_metni(para_formatla_tr(g_tutar))}</td></tr>"
            )
        html += "</table>"

    if secilen_sarfiyatlar:
        html += _rapor_bolum_basligi_html(
            "🔄",
            "Genel Stok Çıkışları / Sarfiyatlar",
            f"Toplam {len(secilen_sarfiyatlar)} çıkış işlemi • {para_formatla_tr(toplam_sarfiyat_tutari)}",
            vurgu="#3b82f6",
        )
        html += f"<table width='100%' cellpadding='0' cellspacing='0' border='0' style='border-collapse:collapse;margin-bottom:18px;'><tr><th style='{th_style}'>Tarih</th><th style='{th_style}'>İşlem / Açıklama</th><th style='{th_style}'>Ürün</th><th style='{th_style}'>Miktar</th><th style='{th_style}'>Tutar</th></tr>"
        for idx, srf in enumerate(secilen_sarfiyatlar):
            row_bg = "#ffffff" if idx % 2 == 0 else "#f8fafc"
            html += (
                f"<tr style='background:{row_bg};'>"
                f"<td style='{td_style}'>{_rapor_html_metni(srf.get('tarih'))}</td>"
                f"<td style='{td_style}'>{_rapor_html_metni(srf.get('tur'))}</td>"
                f"<td style='{td_style}font-weight:600;'>{_rapor_html_metni(srf.get('urun'))}</td>"
                f"<td style='{td_style}'>{_rapor_html_metni(srf.get('miktar'))} {_rapor_html_metni(srf.get('birim', ''), '')}</td>"
                f"<td style='{td_style}font-weight:600;'>{float(srf.get('tutar', 0) or 0):,.2f} ₺</td></tr>"
            )
        html += "</table>"

    if secilen_fireler:
        html += _rapor_bolum_basligi_html(
            "🗑️",
            "Fire / Zayiat Kayıtları",
            f"Toplam {len(secilen_fireler)} kayıt • Kayıp Tutarı: {para_formatla_tr(toplam_fire_tutari)}",
            vurgu="#ef4444",
        )
        html += f"<table width='100%' cellpadding='0' cellspacing='0' border='0' style='border-collapse:collapse;margin-bottom:18px;'><tr><th style='{th_style}'>Ürün</th><th style='{th_style}'>Fatura No</th><th style='{th_style}'>Miktar</th><th style='{th_style}'>Tutar</th><th style='{th_style}'>Açıklama</th></tr>"
        for idx, f in enumerate(secilen_fireler):
            row_bg = "#fef2f2" if idx % 2 == 0 else "#ffffff"
            html += (
                f"<tr style='background:{row_bg};'>"
                f"<td style='{td_style}font-weight:600;color:#991b1b;'>{_rapor_html_metni(f.get('urun'))}</td>"
                f"<td style='{td_style}'>{_rapor_html_metni(f.get('fatura_no'))}</td>"
                f"<td style='{td_style}'>{_rapor_html_metni(f.get('miktar'))}</td>"
                f"<td style='{td_style}font-weight:700;color:#dc2626;'>{float(f.get('tutar', 0) or 0):,.2f} ₺</td>"
                f"<td style='{td_style}'>{_rapor_html_metni(f.get('aciklama'))}</td></tr>"
            )
        html += "</table>"

    if secilen_silinenler:
        html += _rapor_bolum_basligi_html(
            "❌",
            "Silinen Ürün Kayıtları",
            f"Toplam {len(secilen_silinenler)} silme işlemi",
            vurgu="#f43f5e",
        )
        html += f"<table width='100%' cellpadding='0' cellspacing='0' border='0' style='border-collapse:collapse;margin-bottom:18px;'><tr><th style='{th_style}'>Ürün</th><th style='{th_style}'>Kayıt ID</th><th style='{th_style}'>Neden</th></tr>"
        for idx, s in enumerate(secilen_silinenler):
            row_bg = "#ffffff" if idx % 2 == 0 else "#f8fafc"
            html += (
                f"<tr style='background:{row_bg};'>"
                f"<td style='{td_style}font-weight:600;'>{_rapor_html_metni(s.get('urun'))}</td>"
                f"<td style='{td_style}'>{_rapor_html_metni(s.get('kayit_id'))}</td>"
                f"<td style='{td_style}'>{_rapor_html_metni(s.get('neden'))}</td></tr>"
            )
        html += "</table>"

    if secilen_yemekler:
        html += _rapor_bolum_basligi_html(
            "🍲",
            "Üretilen Yemekler ve Menü Detayları",
            f"Toplam {toplam_uretim_porsiyon:,} porsiyon • Maliyet: {para_formatla_tr(toplam_uretim_maliyeti)} • Enerji: {toplam_uretim_kalori:,.0f} kcal",
            vurgu="#10b981",
        )
        for y in secilen_yemekler:
            toplam = float(y.get("toplam_maliyet", 0) or 0)
            kisi = int(y.get("kisi_sayisi", 1) or 1)
            kisi_basi = toplam / kisi if kisi > 0 else 0
            y_kalori = float(y.get("toplam_kalori", 0) or 0)
            kisi_kalori = y_kalori / kisi if kisi > 0 else 0
            if yemek_menu_ogelerini_kayittan_al and yemek_menu_alanlari:
                menu_detayi = _rapor_menu_detay_metni(
                    y, yemek_menu_ogelerini_kayittan_al, yemek_menu_alanlari
                )
            else:
                menu_detayi = str(y.get("yemek_adi") or "-")
            html += (
                f"<div style='background:#f8fafc;border:1px solid #cbd5e1;border-left:4px solid #10b981;padding:16px;margin-bottom:14px;border-radius:10px;'>"
                f"<div style='font-size:15px;font-weight:800;color:#0f172a;margin-bottom:6px;'>"
                f"📅 {_rapor_html_metni(y.get('tarih'))} — {_rapor_html_metni(y.get('yemek_adi'))} "
                f"<span style='display:inline-block;background:#d1fae5;color:#065f46;font-size:12px;padding:2px 8px;border-radius:999px;margin-left:6px;'>{kisi:,} Kişilik</span></div>"
                f"<div style='font-size:13px;color:#334155;margin-bottom:8px;'><strong>Çıkan Menü Detayı:</strong> {_rapor_html_metni(menu_detayi)}</div>"
                f"<div style='font-size:13px;color:#0f172a;background:#ffffff;border:1px solid #e2e8f0;border-radius:8px;padding:8px 12px;margin-bottom:10px;'>"
                f"<strong>Toplam Maliyet:</strong> <span style='color:#059669;font-weight:700;'>{toplam:,.2f} ₺</span> &nbsp;|&nbsp; "
                f"<strong>Kişi Başı:</strong> {kisi_basi:,.2f} ₺ &nbsp;|&nbsp; "
                f"<strong>Enerji:</strong> {y_kalori:,.0f} kcal ({kisi_kalori:,.0f} kcal/kişi)</div>"
            )
            if y.get("malzemeler"):
                html += f"<table width='100%' cellpadding='0' cellspacing='0' border='0' style='border-collapse:collapse;background:#ffffff;'><tr><th style='{th_style}'>Kullanılan Malzeme</th><th style='{th_style}'>Miktar</th><th style='{th_style}'>Maliyet</th></tr>"
                for m in y.get("malzemeler", []):
                    html += (
                        f"<tr><td style='{td_style}'>{_rapor_html_metni(m.get('urun'))}</td>"
                        f"<td style='{td_style}'>{_rapor_html_metni(m.get('miktar'))} {_rapor_html_metni(m.get('birim', ''), '')}</td>"
                        f"<td style='{td_style}font-weight:600;'>{float(m.get('tutar', 0) or 0):,.2f} ₺</td></tr>"
                    )
                html += "</table>"
            html += "</div>"

    if secilen_dagitimlar:
        html += _rapor_bolum_basligi_html(
            "🤝",
            f"İhtiyaç Sahibi Yemek Dağıtımları (Toplam {toplam_yardim_alan} Kişi / Porsiyon)",
            f"Toplam {len(secilen_dagitimlar)} dağıtım kaydı",
            vurgu="#8b5cf6",
        )
        html += f"<table width='100%' cellpadding='0' cellspacing='0' border='0' style='border-collapse:collapse;margin-bottom:18px;'><tr><th style='{th_style}'>Tarih</th><th style='{th_style}'>İhtiyaç Sahibi / Grup</th><th style='{th_style}'>Menü</th><th style='{th_style}'>Kişi / Porsiyon</th></tr>"
        for idx, d in enumerate(secilen_dagitimlar):
            row_bg = "#ffffff" if idx % 2 == 0 else "#f8fafc"
            alici = (
                d.get("ad_soyad")
                or d.get("kisi_adi")
                or d.get("aciklama")
                or d.get("tur")
                or "Toplu Dağıtım"
            )
            kisi_degeri = _rapor_dagitim_kisi_sayisi(d)
            html += (
                f"<tr style='background:{row_bg};'>"
                f"<td style='{td_style}'>{_rapor_html_metni(d.get('tarih'))}</td>"
                f"<td style='{td_style}font-weight:600;'>{_rapor_html_metni(alici)}</td>"
                f"<td style='{td_style}'>{_rapor_html_metni(d.get('menu'))}</td>"
                f"<td style='{td_style}font-weight:700;color:#7c3aed;'>{_rapor_html_metni(kisi_degeri)}</td></tr>"
            )
        html += "</table>"

    if secilen_seferler:
        toplam_sefer_porsiyon = sum(
            int(_rapor_sayi(s.get("teslim_edilen_porsiyon") or s.get("sefertas_porsiyon_sayisi")))
            for s in secilen_seferler
        )
        html += _rapor_bolum_basligi_html(
            "🚐",
            "Sıcak Yemek Dağıtım Araç Seferleri",
            f"Toplam {len(secilen_seferler)} sefer • {toplam_sefer_km:,.1f} km yol • {toplam_sefer_porsiyon:,} porsiyon",
            vurgu="#0ea5e9",
        )
        html += f"<table width='100%' cellpadding='0' cellspacing='0' border='0' style='border-collapse:collapse;margin-bottom:18px;'><tr><th style='{th_style}'>Tarih</th><th style='{th_style}'>Plaka / Şoför</th><th style='{th_style}'>Güzergah / Mahalle</th><th style='{th_style}'>Porsiyon</th><th style='{th_style}'>Durum</th></tr>"
        for idx, sfr in enumerate(secilen_seferler):
            row_bg = "#ffffff" if idx % 2 == 0 else "#f8fafc"
            plaka_sofor = f"{sfr.get('arac_plaka') or '-'} ({sfr.get('sofor_adi') or '-'})"
            pors_sfr = int(_rapor_sayi(sfr.get("teslim_edilen_porsiyon") or sfr.get("sefertas_porsiyon_sayisi")))
            html += (
                f"<tr style='background:{row_bg};'>"
                f"<td style='{td_style}'>{_rapor_html_metni(sfr.get('tarih'))}</td>"
                f"<td style='{td_style}font-weight:600;'>{_rapor_html_metni(plaka_sofor)}</td>"
                f"<td style='{td_style}'>{_rapor_html_metni(sfr.get('guzergah_mahalle'))}</td>"
                f"<td style='{td_style}font-weight:700;color:#0284c7;'>{pors_sfr:,}</td>"
                f"<td style='{td_style}'>{_rapor_html_metni(sfr.get('durum'))}</td></tr>"
            )
        html += "</table>"

    if secilen_rotalar:
        mahalle_ozet = {}
        for r in secilen_rotalar:
            m_ad = str(r.get("mahalle") or "Belirtilmemiş").strip() or "Belirtilmemiş"
            m_kayit = mahalle_ozet.setdefault(m_ad, {"hane": 0, "planlanan": 0, "teslim": 0})
            m_kayit["hane"] += 1
            m_kayit["planlanan"] += int(_rapor_sayi(r.get("planlanan_porsiyon")))
            m_kayit["teslim"] += int(_rapor_sayi(r.get("teslim_edilen_porsiyon")))
        html += _rapor_bolum_basligi_html(
            "📍",
            "Rota & Mahalle Bazlı Teslimat Özeti",
            f"Toplam {len(secilen_rotalar)} hane teslimat kaydı • {len(mahalle_ozet)} mahalle/rota",
            vurgu="#14b8a6",
        )
        html += f"<table width='100%' cellpadding='0' cellspacing='0' border='0' style='border-collapse:collapse;margin-bottom:18px;'><tr><th style='{th_style}'>Mahalle / Rota</th><th style='{th_style}'>Hane Sayısı</th><th style='{th_style}'>Planlanan Porsiyon</th><th style='{th_style}'>Teslim Edilen</th></tr>"
        for idx, (m_ad, m_bilgi) in enumerate(sorted(mahalle_ozet.items(), key=lambda x: x[1]["teslim"], reverse=True)):
            row_bg = "#ffffff" if idx % 2 == 0 else "#f8fafc"
            html += (
                f"<tr style='background:{row_bg};'>"
                f"<td style='{td_style}font-weight:600;'>{_rapor_html_metni(m_ad)}</td>"
                f"<td style='{td_style}'>{m_bilgi['hane']}</td>"
                f"<td style='{td_style}'>{m_bilgi['planlanan']:,}</td>"
                f"<td style='{td_style}font-weight:700;color:#0d9488;'>{m_bilgi['teslim']:,}</td></tr>"
            )
        html += "</table>"

    if secilen_izinler:
        html += _rapor_bolum_basligi_html(
            "👥",
            "Personel İzinleri",
            f"Dönem içinde aktif {len(secilen_izinler)} izin kaydı",
            vurgu="#6366f1",
        )
        html += f"<table width='100%' cellpadding='0' cellspacing='0' border='0' style='border-collapse:collapse;margin-bottom:18px;'><tr><th style='{th_style}'>Personel</th><th style='{th_style}'>Tür</th><th style='{th_style}'>Başlangıç</th><th style='{th_style}'>Bitiş</th><th style='{th_style}'>İzin Nedeni</th></tr>"
        for idx, i in enumerate(secilen_izinler):
            row_bg = "#ffffff" if idx % 2 == 0 else "#f8fafc"
            neden = i.get("aciklama") or i.get("detay") or "-"
            html += (
                f"<tr style='background:{row_bg};'>"
                f"<td style='{td_style}font-weight:600;'>{_rapor_html_metni(i.get('personel_ad'))}</td>"
                f"<td style='{td_style}'>{_rapor_html_metni(i.get('izin_turu'))}</td>"
                f"<td style='{td_style}'>{_rapor_html_metni(i.get('baslangic'))}</td>"
                f"<td style='{td_style}'>{_rapor_html_metni(i.get('bitis'))}</td>"
                f"<td style='{td_style}'>{_rapor_html_metni(neden)}</td></tr>"
            )
        html += "</table>"

    if not (
        secilen_girisler
        or secilen_sarfiyatlar
        or secilen_fireler
        or secilen_silinenler
        or secilen_yemekler
        or secilen_dagitimlar
        or secilen_seferler
        or secilen_rotalar
        or secilen_izinler
    ):
        html += (
            "<div style='text-align:center;padding:34px 20px;background:#f8fafc;border:1px dashed #cbd5e1;"
            "border-radius:12px;color:#64748b;font-size:14px;'>"
            "<strong>Bu dönemde hareket kaydı bulunmuyor.</strong></div>"
        )

    html += """
      </td>
    </tr>
    <!-- ALT BİLGİ FOOTER -->
    <tr>
      <td style="background:#f8fafc;border-top:1px solid #e2e8f0;padding:18px 30px;text-align:center;font-size:12px;color:#64748b;">
        <strong style="color:#0f172a;">Aziziye Aşevi • Stok, Mutfak &amp; Sosyal Yardım Yönetim Sistemi</strong><br>
        Bu rapor sistem tarafından otomatik olarak derlenmiştir.
      </td>
    </tr>
  </table>
</body>
</html>"""
    return html


def manuel_rapor_maili_gonder(
    rapor_tipi="gunluk",
    st=None,
    log=None,
    supabase_ham_oku=None,
    smtp_gonder=None,
    yemek_menu_ogelerini_kayittan_al=None,
    yemek_menu_alanlari=None,
):
    """Buton ile tetiklendiğinde çalışır, tarih/saat kontrolünü atlar ve veritabanına kayıt atmaz."""
    try:
        simdi = datetime.datetime.now(zoneinfo.ZoneInfo("Europe/Istanbul"))
    except Exception:
        simdi = datetime.datetime.now()
    bugun = simdi.date()

    secili_tip = rapor_tipi if rapor_tipi in ("gunluk", "haftalik", "aylik") else "aylik"
    baslangic_tarih, bitis_tarih, rapor_baslik, rapor_tarih_str = rapor_donemini_hesapla(
        bugun, secili_tip, manuel=True
    )

    baslangic_str = baslangic_tarih.strftime("%Y-%m-%d")
    bitis_str = bitis_tarih.strftime("%Y-%m-%d")

    try:
        html = _rapor_icerigi_olustur(
            rapor_baslik,
            rapor_tarih_str,
            baslangic_str,
            bitis_str,
            supabase_ham_oku=supabase_ham_oku,
            yemek_menu_ogelerini_kayittan_al=yemek_menu_ogelerini_kayittan_al,
            yemek_menu_alanlari=yemek_menu_alanlari,
        )
    except (RuntimeError, ValueError) as e:
        if log is not None:
            log.error("Manuel rapor verileri okunamadı: %s", e)
        if st is not None:
            st.error(
                "Rapor oluşturulamadı; veritabanı verileri alınamadı. Lütfen tekrar deneyin."
            )
        return False

    if smtp_gonder is None:
        return False

    if st is not None:
        with st.spinner("📤 Rapor gönderiliyor..."):
            ok, hata = smtp_gonder(
                f"Aziziye Aşevi {rapor_baslik} - {rapor_tarih_str}", html
            )
    else:
        ok, hata = smtp_gonder(
            f"Aziziye Aşevi {rapor_baslik} - {rapor_tarih_str}", html
        )

    if not ok:
        if log is not None:
            log.error("Manuel rapor hatası: %s", hata)
        return False
    return True


def _rapor_sahiplen(rapor_tipi, deger, atomik_dict_guncelle):
    """Aynı dönemin raporunu tekilleştirir ve gönderim için süreli sahiplenme alır."""
    sonuc = {"sahiplendi": False}
    claim_id = secrets.token_urlsafe(16)

    def _mutate(mevcut):
        yeni, sonuc["sahiplendi"] = rapor_mail_durumunu_guncelle(
            mevcut, rapor_tipi, deger, time.time(), "sahiplen", claim_id
        )
        return yeni

    durum, _ = atomik_dict_guncelle("mail_loglari", _mutate)
    return claim_id if durum == "ok" and sonuc["sahiplendi"] else None


def _rapor_geri_al(rapor_tipi, deger, claim_id, atomik_dict_guncelle, log=None):
    """Gönderim başarısızsa sahiplenmeyi bırak → bir sonraki tetikleme yeniden denesin."""
    def _mutate(mevcut):
        yeni, _ = rapor_mail_durumunu_guncelle(
            mevcut, rapor_tipi, deger, time.time(), "basarisiz", claim_id
        )
        return yeni

    durum, sonuc = atomik_dict_guncelle("mail_loglari", _mutate)
    if durum != "ok" and log is not None:
        log.error("Rapor gönderim durumu kaydedilemedi (basarisiz): %s", sonuc)


def _rapor_gonderim_tamamlandi(rapor_tipi, deger, claim_id, atomik_dict_guncelle, log=None):
    def _mutate(mevcut):
        yeni, _ = rapor_mail_durumunu_guncelle(
            mevcut, rapor_tipi, deger, time.time(), "tamamlandi", claim_id
        )
        return yeni

    durum, sonuc = atomik_dict_guncelle("mail_loglari", _mutate)
    if durum != "ok":
        if log is not None:
            log.error("Rapor gönderildi fakat durumu kaydedilemedi: %s", sonuc)
        return False
    return True
