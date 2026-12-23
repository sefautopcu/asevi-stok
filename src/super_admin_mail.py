# src/super_admin_mail.py
import datetime
import html as _html
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Any, Dict, List, Tuple

import streamlit as st

from src.demo_ortami import demo_talepleri_ve_kodlari_getir
from src.lisans_yonetimi import PAKET_TANIMLARI, lisans_durumu_degerlendir


def _tl_bicimlendir_yerel(tutar: Any) -> str:
    try:
        sayi = float(tutar or 0)
    except (TypeError, ValueError):
        sayi = 0.0
    negatif = sayi < 0
    sayi = abs(sayi)
    tam, kesir = f"{sayi:,.2f}".split(".")
    tam_tr = tam.replace(",", ".")
    isaret = "-" if negatif else ""
    return f"{isaret}{tam_tr},{kesir} ₺"


def _tum_kullanicilari_topla() -> List[Dict[str, Any]]:
    """Sistemdeki tüm kurum ve yerel/bulut kullanıcı hesaplarını toplar."""
    sonuc: List[Dict[str, Any]] = []
    gorulen: set[tuple[str, str]] = set()
    try:
        from src.supabase_db import _supabase_ham_oku

        for kayit_id in ("kullanicilar", "saas_kullanicilar", "kurum_kullanicilari"):
            durum, veri = _supabase_ham_oku(kayit_id)
            if durum != "ok" or not veri:
                continue
            if isinstance(veri, dict):
                for k1, v1 in veri.items():
                    if isinstance(v1, dict) and any(isinstance(sub, dict) for sub in v1.values()):
                        for k2, u_bilgi in v1.items():
                            if isinstance(u_bilgi, dict):
                                anahtar = (str(k1).lower(), str(k2).lower())
                                if anahtar not in gorulen:
                                    gorulen.add(anahtar)
                                    sonuc.append({
                                        "kurum_id": str(k1),
                                        "kullanici_adi": str(k2),
                                        "ad_soyad": str(u_bilgi.get("ad_soyad") or u_bilgi.get("isim") or "-"),
                                        "rol": str(u_bilgi.get("rol") or "Kullanıcı"),
                                        "durum": "Pasif" if u_bilgi.get("pasif") else "Aktif",
                                    })
                    elif isinstance(v1, dict):
                        k_id = str(v1.get("kurum_id") or "aziziye-asevi")
                        anahtar = (k_id.lower(), str(k1).lower())
                        if anahtar not in gorulen:
                            gorulen.add(anahtar)
                            sonuc.append({
                                "kurum_id": k_id,
                                "kullanici_adi": str(k1),
                                "ad_soyad": str(v1.get("ad_soyad") or v1.get("isim") or "-"),
                                "rol": str(v1.get("rol") or "Kullanıcı"),
                                "durum": "Pasif" if v1.get("pasif") else "Aktif",
                            })
            elif isinstance(veri, list):
                for item in veri:
                    if isinstance(item, dict):
                        k_id = str(item.get("kurum_id") or "aziziye-asevi")
                        k_ad = str(item.get("kullanici_adi") or item.get("username") or "-")
                        anahtar = (k_id.lower(), k_ad.lower())
                        if anahtar not in gorulen:
                            gorulen.add(anahtar)
                            sonuc.append({
                                "kurum_id": k_id,
                                "kullanici_adi": k_ad,
                                "ad_soyad": str(item.get("ad_soyad") or "-"),
                                "rol": str(item.get("rol") or "Kullanıcı"),
                                "durum": "Pasif" if item.get("pasif") else "Aktif",
                            })
    except Exception:
        pass

    if not sonuc:
        sonuc.append({
            "kurum_id": "aziziye-asevi",
            "kullanici_adi": "admin",
            "ad_soyad": "Sefa Ünal Topcu (Sistem Yöneticisi)",
            "rol": "Süper Admin",
            "durum": "Aktif",
        })
    return sonuc


def _super_admin_rapor_html_uret(
    kurumlar: List[Dict[str, Any]],
    lisanslar: List[Dict[str, Any]],
    kullanicilar: List[Dict[str, Any]],
    demo_verisi: Dict[str, Any],
    paket_tanimlari: Dict[str, Dict[str, Any]],
    tetikleme_tipi: str = "Sistem Değişikliği Bildirimi",
) -> str:
    """Süper Admin için kurumsal koyu/altın temalı, zengin HTML rapor e-postası üretir."""
    simdi_str = datetime.datetime.now().strftime("%d.%m.%Y %H:%M:%S")
    bugun = datetime.date.today()
    talepler = list(demo_verisi.get("talepler") or [])
    kodlar = list(demo_verisi.get("kodlar") or [])

    aktif_musteri_sayisi = 0
    yillik_hacim = 0.0
    for kayit in lisanslar:
        k_norm = str(kayit.get("kurum_id") or "").strip().lower()
        if k_norm == "aziziye-asevi":
            continue
        deger = lisans_durumu_degerlendir(kayit, bugun=bugun, paket_tanimlari=paket_tanimlari)
        if deger["aktif"]:
            aktif_musteri_sayisi += 1
            p_tipi = str(kayit.get("paket_tipi") or "Profesyonel")
            p_bilgi = paket_tanimlari.get(p_tipi) or PAKET_TANIMLARI.get("Profesyonel", {})
            periyot = str(kayit.get("periyot") or "Yillik").lower()
            if periyot.startswith("ay"):
                yillik_hacim += float(p_bilgi.get("aylik_fiyat_tl", 0)) * 12
            else:
                yillik_hacim += float(p_bilgi.get("yillik_fiyat_tl", 0))

    kul_satirlari_html = ""
    for u in kullanicilar:
        durum_renk = "#10b981" if u.get("durum") == "Aktif" else "#ef4444"
        kul_satirlari_html += f"""
        <tr>
          <td style="padding:10px 12px;border-bottom:1px solid #1e293b;color:#e2e8f0;font-weight:600;">{_html.escape(str(u.get('kurum_id', '-')))}</td>
          <td style="padding:10px 12px;border-bottom:1px solid #1e293b;color:#38bdf8;font-family:monospace;">{_html.escape(str(u.get('kullanici_adi', '-')))}</td>
          <td style="padding:10px 12px;border-bottom:1px solid #1e293b;color:#cbd5e1;">{_html.escape(str(u.get('ad_soyad', '-')))}</td>
          <td style="padding:10px 12px;border-bottom:1px solid #1e293b;color:#fbbf24;">{_html.escape(str(u.get('rol', '-')))}</td>
          <td style="padding:10px 12px;border-bottom:1px solid #1e293b;">
            <span style="background:rgba(16,185,129,0.15);color:{durum_renk};padding:3px 9px;border-radius:999px;font-size:11px;font-weight:700;">
              {_html.escape(str(u.get('durum', 'Aktif')))}
            </span>
          </td>
        </tr>
        """

    lisans_satirlari_html = ""
    for kayit in lisanslar:
        k_kod = str(kayit.get("kurum_id") or "-")
        is_sahip = k_kod.strip().lower() == "aziziye-asevi"
        deger = lisans_durumu_degerlendir(kayit, bugun=bugun, paket_tanimlari=paket_tanimlari)
        durum_txt = "Süresiz Aktif" if is_sahip else ("Aktif" if deger["aktif"] else str(kayit.get("durum") or "Pasif"))
        badge_bg = "rgba(245,158,11,0.18)" if is_sahip else ("rgba(16,185,129,0.16)" if deger["aktif"] else "rgba(239,68,68,0.16)")
        badge_fg = "#fbbf24" if is_sahip else ("#34d399" if deger["aktif"] else "#f87171")
        bitis_txt = "Süresiz (∞)" if is_sahip else f"{kayit.get('bitis_tarihi', '-')} ({deger['kalan_gun']} gün)"
        lisans_satirlari_html += f"""
        <tr>
          <td style="padding:10px 12px;border-bottom:1px solid #1e293b;color:#f8fafc;font-weight:600;">{_html.escape(k_kod)}</td>
          <td style="padding:10px 12px;border-bottom:1px solid #1e293b;color:#94a3b8;font-family:monospace;font-size:12px;">{_html.escape(str(kayit.get('lisans_anahtari', '-')))}</td>
          <td style="padding:10px 12px;border-bottom:1px solid #1e293b;color:#e2e8f0;">{_html.escape('Süper Admin' if is_sahip else str(kayit.get('paket_tipi', '-')))}</td>
          <td style="padding:10px 12px;border-bottom:1px solid #1e293b;color:#cbd5e1;">{_html.escape(bitis_txt)}</td>
          <td style="padding:10px 12px;border-bottom:1px solid #1e293b;">
            <span style="background:{badge_bg};color:{badge_fg};padding:3px 9px;border-radius:999px;font-size:11px;font-weight:700;">
              {_html.escape(durum_txt)}
            </span>
          </td>
        </tr>
        """

    if not lisans_satirlari_html:
        lisans_satirlari_html = '<tr><td colspan="5" style="padding:12px;color:#94a3b8;text-align:center;">Kayıtlı lisans bulunmuyor.</td></tr>'

    demo_satirlari_html = ""
    for t in talepler[:10]:
        demo_satirlari_html += f"""
        <tr>
          <td style="padding:9px 12px;border-bottom:1px solid #1e293b;color:#f8fafc;">{_html.escape(str(t.get('kurum_adi', '-')))}</td>
          <td style="padding:9px 12px;border-bottom:1px solid #1e293b;color:#cbd5e1;">{_html.escape(str(t.get('ad_soyad', '-')))} ({_html.escape(str(t.get('eposta', '-')))})</td>
          <td style="padding:9px 12px;border-bottom:1px solid #1e293b;color:#38bdf8;">{_html.escape(str(t.get('durum', 'Bekliyor')))}</td>
        </tr>
        """
    if not demo_satirlari_html:
        demo_satirlari_html = '<tr><td colspan="3" style="padding:12px;color:#94a3b8;text-align:center;">Aktif demo talebi bulunmuyor.</td></tr>'

    return f"""
    <!DOCTYPE html>
    <html lang="tr">
    <head><meta charset="UTF-8"></head>
    <body style="margin:0;padding:24px;background-color:#040711;font-family:'Segoe UI',Roboto,Helvetica,Arial,sans-serif;color:#f8fafc;">
      <div style="max-width:780px;margin:0 auto;background:#0b1120;border:1px solid #1e293b;border-radius:16px;overflow:hidden;box-shadow:0 20px 45px rgba(0,0,0,0.55);">
        <div style="background:linear-gradient(135deg,#064e3b 0%,#0f172a 60%,#1e1b4b 100%);padding:28px 32px;border-bottom:1px solid #1e293b;">
          <table width="100%" cellpadding="0" cellspacing="0">
            <tr>
              <td>
                <div style="display:inline-block;background:rgba(245,158,11,0.16);border:1px solid rgba(245,158,11,0.45);color:#fbbf24;font-size:11px;font-weight:700;letter-spacing:0.8px;padding:4px 10px;border-radius:999px;text-transform:uppercase;">
                  🛡️ SÜPER ADMİN GÜVENLİK &amp; KULLANICI RAPORU
                </div>
                <h1 style="margin:12px 0 4px 0;font-size:22px;color:#ffffff;letter-spacing:-0.3px;">sefaasevi — Sistem &amp; Müşteri Özeti</h1>
                <p style="margin:0;font-size:13px;color:#94a3b8;">Tetikleme: <strong style="color:#e2e8f0;">{_html.escape(tetikleme_tipi)}</strong> &bull; Tarih: <strong style="color:#e2e8f0;">{simdi_str}</strong></p>
              </td>
            </tr>
          </table>
        </div>

        <div style="padding:24px 32px 8px 32px;">
          <table width="100%" cellpadding="0" cellspacing="0" style="border-collapse:separate;border-spacing:10px 0;margin:0 -10px;">
            <tr>
              <td width="25%" style="background:#0f172a;border:1px solid #1e293b;border-radius:12px;padding:14px;">
                <div style="font-size:11px;color:#94a3b8;text-transform:uppercase;">Toplam Kullanıcı</div>
                <div style="font-size:22px;font-weight:800;color:#38bdf8;margin-top:4px;">{len(kullanicilar)}</div>
              </td>
              <td width="25%" style="background:#0f172a;border:1px solid #1e293b;border-radius:12px;padding:14px;">
                <div style="font-size:11px;color:#94a3b8;text-transform:uppercase;">Kayıtlı Kurum</div>
                <div style="font-size:22px;font-weight:800;color:#f8fafc;margin-top:4px;">{len(kurumlar)}</div>
              </td>
              <td width="25%" style="background:#0f172a;border:1px solid #1e293b;border-radius:12px;padding:14px;">
                <div style="font-size:11px;color:#94a3b8;text-transform:uppercase;">Aktif Müşteri</div>
                <div style="font-size:22px;font-weight:800;color:#34d399;margin-top:4px;">{aktif_musteri_sayisi}</div>
              </td>
              <td width="25%" style="background:#0f172a;border:1px solid #1e293b;border-radius:12px;padding:14px;">
                <div style="font-size:11px;color:#94a3b8;text-transform:uppercase;">Yıllık Hacim</div>
                <div style="font-size:18px;font-weight:800;color:#fbbf24;margin-top:6px;">{_html.escape(_tl_bicimlendir_yerel(yillik_hacim))}</div>
              </td>
            </tr>
          </table>
        </div>

        <div style="padding:18px 32px;">
          <h2 style="margin:0 0 10px 0;font-size:15px;color:#fbbf24;border-left:3px solid #fbbf24;padding-left:10px;">
            👥 Sistemdeki Tüm Kullanıcı Hesapları ({len(kullanicilar)})
          </h2>
          <table width="100%" cellpadding="0" cellspacing="0" style="background:#0f172a;border:1px solid #1e293b;border-radius:10px;overflow:hidden;font-size:13px;">
            <thead>
              <tr style="background:#1e293b;color:#94a3b8;text-align:left;font-size:11px;text-transform:uppercase;">
                <th style="padding:10px 12px;">Kurum Kodu</th>
                <th style="padding:10px 12px;">Kullanıcı Adı</th>
                <th style="padding:10px 12px;">Ad Soyad</th>
                <th style="padding:10px 12px;">Yetki Rolü</th>
                <th style="padding:10px 12px;">Durum</th>
              </tr>
            </thead>
            <tbody>{kul_satirlari_html}</tbody>
          </table>
        </div>

        <div style="padding:8px 32px 18px 32px;">
          <h2 style="margin:0 0 10px 0;font-size:15px;color:#34d399;border-left:3px solid #34d399;padding-left:10px;">
            🏢 Kayıtlı Kurumlar ve Lisans Durumları ({len(lisanslar)})
          </h2>
          <table width="100%" cellpadding="0" cellspacing="0" style="background:#0f172a;border:1px solid #1e293b;border-radius:10px;overflow:hidden;font-size:13px;">
            <thead>
              <tr style="background:#1e293b;color:#94a3b8;text-align:left;font-size:11px;text-transform:uppercase;">
                <th style="padding:10px 12px;">Kurum</th>
                <th style="padding:10px 12px;">Lisans Anahtarı</th>
                <th style="padding:10px 12px;">Paket</th>
                <th style="padding:10px 12px;">Bitiş / Süre</th>
                <th style="padding:10px 12px;">Durum</th>
              </tr>
            </thead>
            <tbody>{lisans_satirlari_html}</tbody>
          </table>
        </div>

        <div style="padding:8px 32px 24px 32px;">
          <h2 style="margin:0 0 10px 0;font-size:15px;color:#38bdf8;border-left:3px solid #38bdf8;padding-left:10px;">
            📩 Demo Talepleri ({len(talepler)} Talep &bull; {len(kodlar)} Kod)
          </h2>
          <table width="100%" cellpadding="0" cellspacing="0" style="background:#0f172a;border:1px solid #1e293b;border-radius:10px;overflow:hidden;font-size:13px;">
            <thead>
              <tr style="background:#1e293b;color:#94a3b8;text-align:left;font-size:11px;text-transform:uppercase;">
                <th style="padding:9px 12px;">Kurum Adı</th>
                <th style="padding:9px 12px;">Yetkili &amp; E-Posta</th>
                <th style="padding:9px 12px;">Durum</th>
              </tr>
            </thead>
            <tbody>{demo_satirlari_html}</tbody>
          </table>
        </div>

        <div style="background:#070b14;padding:16px 32px;border-top:1px solid #1e293b;text-align:center;font-size:11px;color:#64748b;">
          Bu bildirim yalnızca <strong>aziziye-asevi / admin</strong> oturumunda yapılan kurum, lisans, paket ve demo değişikliklerinde veya manuel talepte sistem yöneticisi e-posta adresine gönderilmektedir.
        </div>
      </div>
    </body>
    </html>
    """


def _super_admin_rapor_mail_gonder(
    kurumlar: List[Dict[str, Any]],
    lisanslar: List[Dict[str, Any]],
    paket_tanimlari: Dict[str, Dict[str, Any]],
    tetikleme_tipi: str = "Sistem Değişikliği Bildirimi",
) -> Tuple[bool, str]:
    """Süper Admin kullanıcı & lisans özetini HTML e-posta olarak yapılandırılmış alıcıya gönderir."""
    alici = str(st.secrets.get("MAIL_RECIPIENT") or st.secrets.get("DESTEK_EPOSTA") or "").strip()
    if not alici:
        return False, "Alıcı e-posta adresi (secrets.toml -> MAIL_RECIPIENT) tanımlı değil."

    gonderen = str(st.secrets.get("MAIL_SENDER") or st.secrets.get("SMTP_USER") or "").strip()
    sifre = str(st.secrets.get("MAIL_PASSWORD") or st.secrets.get("SMTP_PASS") or "").strip()
    smtp_host = str(st.secrets.get("SMTP_HOST") or st.secrets.get("MAIL_SERVER") or "smtp.gmail.com").strip()
    smtp_port = int(str(st.secrets.get("SMTP_PORT") or st.secrets.get("MAIL_PORT") or 587).strip())

    if not gonderen or not sifre:
        return False, "SMTP gönderici veya uygulama şifresi (secrets.toml -> MAIL_SENDER / MAIL_PASSWORD) tanımlı değil."

    kullanicilar = _tum_kullanicilari_topla()
    demo_verisi = demo_talepleri_ve_kodlari_getir()
    html_icerik = _super_admin_rapor_html_uret(
        kurumlar=kurumlar,
        lisanslar=lisanslar,
        kullanicilar=kullanicilar,
        demo_verisi=demo_verisi,
        paket_tanimlari=paket_tanimlari,
        tetikleme_tipi=tetikleme_tipi,
    )

    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"🛡️ sefaasevi Süper Admin Raporu ({len(kullanicilar)} Kullanıcı / {len(kurumlar)} Kurum)"
    msg["From"] = f"sefaasevi Güvenlik Merkezi <{gonderen}>"
    msg["To"] = alici

    duz_metin = (
        f"sefaasevi Süper Admin Raporu ({tetikleme_tipi})\n"
        f"Toplam Kullanıcı: {len(kullanicilar)} | Kayıtlı Kurum: {len(kurumlar)} | Lisans: {len(lisanslar)}\n"
        f"Detaylı tablo görünümü için HTML destekli e-posta görünümünü açınız."
    )
    msg.attach(MIMEText(duz_metin, "plain", "utf-8"))
    msg.attach(MIMEText(html_icerik, "html", "utf-8"))

    try:
        with smtplib.SMTP(smtp_host, smtp_port, timeout=12) as server:
            server.ehlo()
            server.starttls()
            server.login(gonderen, sifre)
            server.sendmail(gonderen, [alici], msg.as_string())
        return True, f"Tüm kullanıcı ve kurum raporu {alici} adresine başarıyla gönderildi."
    except Exception as exc:
        return False, f"E-posta gönderim hatası: {exc}"
