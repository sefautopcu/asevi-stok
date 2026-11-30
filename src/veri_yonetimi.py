# src/veri_yonetimi.py
from src.dagitim_loglari_sql import (
    dagitim_loglari_sql_kaydet,
    dagitim_loglari_sql_oku,
)
from src.dashboard_widgets_sql import (
    dashboard_widgets_sql_kaydet,
    dashboard_widgets_sql_oku,
)
from src.demirbaslar_listesi_sql import (
    demirbaslar_listesi_sql_kaydet,
    demirbaslar_listesi_sql_oku,
)
from src.depolar_listesi_sql import (
    depolar_listesi_sql_kaydet,
    depolar_listesi_sql_oku,
)
from src.kritik_seviyeler_sql import (
    kritik_seviyeler_sql_kaydet,
    kritik_seviyeler_sql_oku,
)
from src.kullanim_loglari_sql import (
    kullanim_loglari_sql_kaydet,
    kullanim_loglari_sql_oku,
)
from src.personel_izinleri_sql import (
    personel_izinleri_sql_kaydet,
    personel_izinleri_sql_oku,
)
from src.silinen_urun_loglari_sql import (
    silinen_urun_loglari_sql_kaydet,
    silinen_urun_loglari_sql_oku,
)
from src.stok_sql_db import stok_girisleri_sql_kaydet, stok_girisleri_sql_oku
from src.yemek_uretim_arsivi_sql import (
    yemek_uretim_arsivi_sql_kaydet,
    yemek_uretim_arsivi_sql_oku,
)
from src.tedarikciler_sql import (
    tedarikciler_sql_kaydet,
    tedarikciler_sql_oku,
)
from src.arac_seferleri_sql import (
    arac_seferleri_sql_kaydet,
    arac_seferleri_sql_oku,
)
from src.haftalik_menu_sql import (
    haftalik_menu_sql_kaydet,
    haftalik_menu_sql_oku,
)
from src.rota_teslimat_sql import (
    rota_teslimat_sql_kaydet,
    rota_teslimat_sql_oku,
)
from src.denetim_izi_sql import (
    denetim_izi_sql_kaydet,
    denetim_izi_sql_oku,
    denetim_kaydini_satira_donustur,
)
from src.sabah_brifingi_sql import (
    sabah_brifingi_sql_kaydet,
    sabah_brifingi_sql_oku,
    sabah_uyarisini_satira_donustur,
)

varsayilan_resmi_tatiller = [
    {"tarih": "2026-01-01", "aciklama": "Yılbaşı"},
    {"tarih": "2026-04-23", "aciklama": "Ulusal Egemenlik ve Çocuk Bayramı"},
    {"tarih": "2026-05-01", "aciklama": "Emek ve Dayanışma Günü"},
    {"tarih": "2026-05-19", "aciklama": "Atatürk'ü Anma, Gençlik ve Spor Bayramı"},
    {"tarih": "2026-07-15", "aciklama": "Demokrasi ve Millî Birlik Günü"},
    {"tarih": "2026-08-30", "aciklama": "Zafer Bayramı"},
    {"tarih": "2026-10-29", "aciklama": "Cumhuriyet Bayramı"},
]

varsayilan_depolar = [
    "Soğuk Hava Deposu +5/+6",
    "Soğuk Hava Deposu -18",
    "Sebze Deposu",
    "Kuru Gıda Deposu"
]

varsayilan_demirbaslar = [
    {
        "id": "DEM-001",
        "ad": "Endüstriyel Çorba Kazanı",
        "kategori": "Mutfak Ekipmanı",
        "adet": 2,
        "durum": "Sağlam",
        "zimmet": "Aşçıbaşı",
        "tarih": "2026-01-15"
    }
]

varsayilan_widgets = [
    {
        "id": "w1",
        "baslik": "Kategori Bazlı Stok Dağılımı (Sütun Grafik)",
        "tur": "Sütun Grafik",
        "aktif": True,
    },
    {
        "id": "w2",
        "baslik": "Aylık Fire ve Zayiat Trendi (Çizgi Grafik)",
        "tur": "Çizgi Grafik",
        "aktif": True,
    },
]

# --- Aziziye Aşevi Faz 1: Hazir Yemek Receteleri Entegrasyonu ---
from src.yemek_receteleri_sql import (
    hesapla_kalori_ve_maliyet as recete_hesapla_kalori_ve_maliyet,
    yemek_receteleri_sql_kaydet,
    yemek_receteleri_sql_oku,
)


def veri_yemek_receteleri_getir(
    client=None, bellek_depo=None, filtre_aktif=None
):
    return yemek_receteleri_sql_oku(
        client=client, bellek_depo=bellek_depo, filtre_aktif=filtre_aktif
    )


def veri_yemek_recetesi_kaydet(
    recete, client=None, bellek_depo=None, son_fiyat_saglayici=None
):
    saglayici = son_fiyat_saglayici
    if saglayici is None and "en_son_urun_birim_fiyati" in globals():
        saglayici = globals()["en_son_urun_birim_fiyati"]
    return yemek_receteleri_sql_kaydet(
        recete=recete,
        client=client,
        bellek_depo=bellek_depo,
        son_fiyat_saglayici=saglayici,
    )


def veri_recete_kalori_maliyet_hesapla(
    kalemler, porsiyon_sayisi=1.0, son_fiyat_saglayici=None
):
    saglayici = son_fiyat_saglayici
    if saglayici is None and "en_son_urun_birim_fiyati" in globals():
        saglayici = globals()["en_son_urun_birim_fiyati"]
    return recete_hesapla_kalori_ve_maliyet(
        kalemler=kalemler,
        porsiyon_sayisi=porsiyon_sayisi,
        son_fiyat_saglayici=saglayici,
    )


def _supabase_baglamini_al():
    from src.app_runtime import (
        SUPABASE_KEY,
        SUPABASE_URL,
        _supa_basliklar,
        get_http_session,
        supabase_veri_kaydet,
        supabase_veri_oku,
    )
    return (
        SUPABASE_URL,
        SUPABASE_KEY,
        _supa_basliklar,
        get_http_session,
        supabase_veri_oku,
        supabase_veri_kaydet,
    )


def widgetlari_yukle():
    url, anahtar, basliklar_fn, session_fn, supabase_veri_oku, _ = _supabase_baglamini_al()
    if url and anahtar:
        durum, sql_kayitlar = dashboard_widgets_sql_oku(url, basliklar_fn, session_fn)
        if durum == "ok" and isinstance(sql_kayitlar, list) and len(sql_kayitlar) > 0:
            return sql_kayitlar
    return supabase_veri_oku("dashboard_widgets", varsayilan_widgets)


def widgetlari_kaydet(veri):
    url, anahtar, basliklar_fn, session_fn, _, supabase_veri_kaydet = _supabase_baglamini_al()
    if not url or not anahtar:
        return
    sql_ok, _ = dashboard_widgets_sql_kaydet(veri, url, basliklar_fn, session_fn)
    if sql_ok:
        supabase_veri_kaydet("dashboard_widgets", veri, zorla=True)
    else:
        supabase_veri_kaydet("dashboard_widgets", veri)


def depoları_yukle():
    url, anahtar, basliklar_fn, session_fn, supabase_veri_oku, _ = _supabase_baglamini_al()
    if url and anahtar:
        durum, sql_kayitlar = depolar_listesi_sql_oku(url, basliklar_fn, session_fn)
        if durum == "ok" and isinstance(sql_kayitlar, list) and len(sql_kayitlar) > 0:
            return sql_kayitlar
    return supabase_veri_oku("depolar_listesi", varsayilan_depolar)


def depoları_kaydet(veri):
    url, anahtar, basliklar_fn, session_fn, _, supabase_veri_kaydet = _supabase_baglamini_al()
    if not url or not anahtar:
        return
    sql_ok, _ = depolar_listesi_sql_kaydet(veri, url, basliklar_fn, session_fn)
    if sql_ok:
        supabase_veri_kaydet("depolar_listesi", veri, zorla=True)
    else:
        supabase_veri_kaydet("depolar_listesi", veri)


def demirbasları_yukle():
    url, anahtar, basliklar_fn, session_fn, supabase_veri_oku, _ = _supabase_baglamini_al()
    if url and anahtar:
        durum, sql_kayitlar = demirbaslar_listesi_sql_oku(url, basliklar_fn, session_fn)
        if durum == "ok" and isinstance(sql_kayitlar, list) and len(sql_kayitlar) > 0:
            return sql_kayitlar
    return supabase_veri_oku("demirbaslar_listesi", varsayilan_demirbaslar)


def demirbasları_kaydet(veri):
    url, anahtar, basliklar_fn, session_fn, _, supabase_veri_kaydet = _supabase_baglamini_al()
    if not url or not anahtar:
        return
    sql_ok, _ = demirbaslar_listesi_sql_kaydet(veri, url, basliklar_fn, session_fn)
    if sql_ok:
        supabase_veri_kaydet("demirbaslar_listesi", veri, zorla=True)
    else:
        supabase_veri_kaydet("demirbaslar_listesi", veri)


def kritik_seviyeleri_yukle():
    url, anahtar, basliklar_fn, session_fn, supabase_veri_oku, _ = _supabase_baglamini_al()
    if url and anahtar:
        durum, sql_kayitlar = kritik_seviyeler_sql_oku(url, basliklar_fn, session_fn)
        if durum == "ok" and isinstance(sql_kayitlar, dict) and len(sql_kayitlar) > 0:
            return sql_kayitlar
    return supabase_veri_oku("kritik_seviyeler", {})


def kritik_seviyeleri_kaydet(veri):
    url, anahtar, basliklar_fn, session_fn, _, supabase_veri_kaydet = _supabase_baglamini_al()
    if not url or not anahtar:
        return
    sql_ok, _ = kritik_seviyeler_sql_kaydet(veri, url, basliklar_fn, session_fn)
    if sql_ok:
        supabase_veri_kaydet("kritik_seviyeler", veri, zorla=True)
    else:
        supabase_veri_kaydet("kritik_seviyeler", veri)


def verileri_yukle():
    url, anahtar, basliklar_fn, session_fn, supabase_veri_oku, _ = _supabase_baglamini_al()
    if url and anahtar:
        durum, sql_kayitlar = stok_girisleri_sql_oku(url, basliklar_fn, session_fn)
        if durum == "ok" and isinstance(sql_kayitlar, list) and len(sql_kayitlar) > 0:
            return sql_kayitlar
    return supabase_veri_oku("girisler", [])


def verileri_kaydet(veri):
    url, anahtar, basliklar_fn, session_fn, _, supabase_veri_kaydet = _supabase_baglamini_al()
    if not url or not anahtar:
        return
    sql_ok, _ = stok_girisleri_sql_kaydet(veri, url, basliklar_fn, session_fn)
    if sql_ok:
        supabase_veri_kaydet("girisler", veri, zorla=True)
    else:
        supabase_veri_kaydet("girisler", veri)


def loglari_yukle():
    url, anahtar, basliklar_fn, session_fn, supabase_veri_oku, _ = _supabase_baglamini_al()
    if url and anahtar:
        durum, sql_kayitlar = kullanim_loglari_sql_oku(url, basliklar_fn, session_fn)
        if durum == "ok" and isinstance(sql_kayitlar, list) and len(sql_kayitlar) > 0:
            return sql_kayitlar
    return supabase_veri_oku("kullanim_loglari", [])


def loglari_kaydet(veri):
    url, anahtar, basliklar_fn, session_fn, _, supabase_veri_kaydet = _supabase_baglamini_al()
    if not url or not anahtar:
        return
    sql_ok, _ = kullanim_loglari_sql_kaydet(veri, url, basliklar_fn, session_fn)
    if sql_ok:
        supabase_veri_kaydet("kullanim_loglari", veri, zorla=True)
    else:
        supabase_veri_kaydet("kullanim_loglari", veri)


def silinen_urun_loglarini_yukle():
    url, anahtar, basliklar_fn, session_fn, supabase_veri_oku, _ = _supabase_baglamini_al()
    if url and anahtar:
        durum, sql_kayitlar = silinen_urun_loglari_sql_oku(url, basliklar_fn, session_fn)
        if durum == "ok" and isinstance(sql_kayitlar, list) and len(sql_kayitlar) > 0:
            return sql_kayitlar
    return supabase_veri_oku("silinen_urun_loglari", [])


def silinen_urun_loglarini_kaydet(veri):
    url, anahtar, basliklar_fn, session_fn, _, supabase_veri_kaydet = _supabase_baglamini_al()
    if not url or not anahtar:
        return
    sql_ok, _ = silinen_urun_loglari_sql_kaydet(veri, url, basliklar_fn, session_fn)
    if sql_ok:
        supabase_veri_kaydet("silinen_urun_loglari", veri, zorla=True)
    else:
        supabase_veri_kaydet("silinen_urun_loglari", veri)


def dagitim_loglarini_yukle():
    url, anahtar, basliklar_fn, session_fn, supabase_veri_oku, _ = _supabase_baglamini_al()
    if url and anahtar:
        durum, sql_kayitlar = dagitim_loglari_sql_oku(url, basliklar_fn, session_fn)
        if durum == "ok" and isinstance(sql_kayitlar, list) and len(sql_kayitlar) > 0:
            return sql_kayitlar
    return supabase_veri_oku("dagitim_loglari", [])


def dagitim_loglarini_kaydet(veri):
    url, anahtar, basliklar_fn, session_fn, _, supabase_veri_kaydet = _supabase_baglamini_al()
    if not url or not anahtar:
        return
    sql_ok, _ = dagitim_loglari_sql_kaydet(veri, url, basliklar_fn, session_fn)
    if sql_ok:
        supabase_veri_kaydet("dagitim_loglari", veri, zorla=True)
    else:
        supabase_veri_kaydet("dagitim_loglari", veri)


def personel_izinlerini_yukle():
    url, anahtar, basliklar_fn, session_fn, supabase_veri_oku, _ = _supabase_baglamini_al()
    if url and anahtar:
        durum, sql_kayitlar = personel_izinleri_sql_oku(url, basliklar_fn, session_fn)
        if durum == "ok" and isinstance(sql_kayitlar, list) and len(sql_kayitlar) > 0:
            return sql_kayitlar
    veri = supabase_veri_oku("personel_izinleri", [])
    return veri if isinstance(veri, list) else []


def personel_izinlerini_kaydet(veri_listesi):
    url, anahtar, basliklar_fn, session_fn, _, supabase_veri_kaydet = _supabase_baglamini_al()
    if not url or not anahtar:
        return
    sql_ok, _ = personel_izinleri_sql_kaydet(veri_listesi, url, basliklar_fn, session_fn)
    if sql_ok:
        supabase_veri_kaydet("personel_izinleri", veri_listesi, zorla=True)
    else:
        supabase_veri_kaydet("personel_izinleri", veri_listesi)


def resmi_tatilleri_yukle():
    from src.app_runtime import supabase_veri_oku
    return supabase_veri_oku("resmi_tatiller", varsayilan_resmi_tatiller)


def yemek_uretim_arsivini_yukle():
    url, anahtar, basliklar_fn, session_fn, supabase_veri_oku, _ = _supabase_baglamini_al()
    if url and anahtar:
        durum, sql_kayitlar = yemek_uretim_arsivi_sql_oku(url, basliklar_fn, session_fn)
        if durum == "ok" and isinstance(sql_kayitlar, list) and len(sql_kayitlar) > 0:
            return sql_kayitlar
    return supabase_veri_oku("yemek_uretim_arsivi", [])


def yemek_uretim_arsivini_kaydet(veri):
    url, anahtar, basliklar_fn, session_fn, _, supabase_veri_kaydet = _supabase_baglamini_al()
    if not url or not anahtar:
        return
    sql_ok, _ = yemek_uretim_arsivi_sql_kaydet(veri, url, basliklar_fn, session_fn)
    if sql_ok:
        supabase_veri_kaydet("yemek_uretim_arsivi", veri, zorla=True)
    else:
        supabase_veri_kaydet("yemek_uretim_arsivi", veri)


def test_silme_stoku_iade_et(girisler, silinen_kayitlar):
    """Silinen test kayıtlarına bağlı stok miktarlarını `girisler` listesindeki `kalan` bakiyesine iade eder."""
    guncel_girisler = [dict(g) if isinstance(g, dict) else g for g in (girisler or [])]
    iade_edilen_adet = 0

    # İç içe malzeme listesi olan üretim arşivi kayıtlarını düz kalemlere aç
    duz_kalemler = []
    for kayit in silinen_kayitlar or []:
        if not isinstance(kayit, dict):
            continue
        if isinstance(kayit.get("malzemeler"), list) and kayit["malzemeler"]:
            for m in kayit["malzemeler"]:
                if isinstance(m, dict):
                    duz_kalemler.append(m)
        else:
            duz_kalemler.append(kayit)

    for kayit in duz_kalemler:
        urun_adi = str(
            kayit.get("urun")
            or kayit.get("urun_adi")
            or kayit.get("ad")
            or ""
        ).strip()
        if not urun_adi:
            continue

        miktar_ham = kayit.get("miktar")
        if miktar_ham is None:
            continue
        try:
            iade_miktari = float(str(miktar_ham).replace(",", "."))
        except (TypeError, ValueError):
            continue
        if iade_miktari <= 0:
            continue

        # Önce parti bazlı kayıt varsa partilere dağıt, yoksa en yeni partiden başlayarak `kalan` bakiyesine ekle
        kalan_iade = iade_miktari
        eslesen_girisler = [
            g for g in guncel_girisler
            if isinstance(g, dict)
            and str(g.get("urun") or g.get("urun_adi") or g.get("ad") or "").strip().lower() == urun_adi.lower()
        ]

        # Son kullanılan partilere öncelik vermek için ters sırada dolaş
        for giris in reversed(eslesen_girisler):
            if kalan_iade <= 1e-9:
                break
            mevcut_kalan = float(str(giris.get("kalan", 0) or 0).replace(",", "."))
            toplam_alim = float(str(giris.get("miktar", mevcut_kalan) or mevcut_kalan).replace(",", "."))
            bos_kapasite = max(toplam_alim - mevcut_kalan, 0.0)

            if bos_kapasite > 0:
                eklenecek = min(kalan_iade, bos_kapasite)
                giris["kalan"] = round(mevcut_kalan + eklenecek, 4)
                kalan_iade -= eklenecek
                iade_edilen_adet += 1

        # Tüm partiler dolu olduğu halde hala iade miktarı kaldıysa en son partinin `kalan` alanına ekle
        if kalan_iade > 1e-9 and eslesen_girisler:
            son_giris = eslesen_girisler[-1]
            mevcut_kalan = float(str(son_giris.get("kalan", 0) or 0).replace(",", "."))
            son_giris["kalan"] = round(mevcut_kalan + kalan_iade, 4)
            iade_edilen_adet += 1

    return guncel_girisler, iade_edilen_adet

def tedarikcileri_yukle():
    url, anahtar, basliklar_fn, session_fn, supabase_veri_oku, _ = _supabase_baglamini_al()
    if url and anahtar:
        durum, sql_kayitlar = tedarikciler_sql_oku(url, basliklar_fn, session_fn)
        if durum == "ok" and isinstance(sql_kayitlar, list) and len(sql_kayitlar) > 0:
            return sql_kayitlar
    veri = supabase_veri_oku("tedarikciler", [])
    return veri if isinstance(veri, list) else []


def tedarikcileri_kaydet(veri):
    url, anahtar, basliklar_fn, session_fn, _, supabase_veri_kaydet = _supabase_baglamini_al()
    if not url or not anahtar:
        return
    sql_ok, _ = tedarikciler_sql_kaydet(veri, url, basliklar_fn, session_fn)
    if sql_ok:
        supabase_veri_kaydet("tedarikciler", veri, zorla=True)
    else:
        supabase_veri_kaydet("tedarikciler", veri)


def arac_seferlerini_yukle():
    url, anahtar, basliklar_fn, session_fn, supabase_veri_oku, _ = _supabase_baglamini_al()
    if url and anahtar:
        durum, sql_kayitlar = arac_seferleri_sql_oku(url, basliklar_fn, session_fn)
        if durum == "ok" and isinstance(sql_kayitlar, list) and len(sql_kayitlar) > 0:
            return sql_kayitlar
    veri = supabase_veri_oku("arac_seferleri", [])
    return veri if isinstance(veri, list) else []


def arac_seferlerini_kaydet(veri):
    url, anahtar, basliklar_fn, session_fn, _, supabase_veri_kaydet = _supabase_baglamini_al()
    if not url or not anahtar:
        return
    sql_ok, _ = arac_seferleri_sql_kaydet(veri, url, basliklar_fn, session_fn)
    if sql_ok:
        supabase_veri_kaydet("arac_seferleri", veri, zorla=True)
    else:
        supabase_veri_kaydet("arac_seferleri", veri)


def yemek_receteleri_listesini_yukle():
    sonuc = yemek_receteleri_sql_oku()
    if isinstance(sonuc, list):
        return sonuc
    if isinstance(sonuc, tuple) and len(sonuc) >= 2 and sonuc[0] == "ok" and isinstance(sonuc[1], list):
        return sonuc[1]
    _, _, _, _, supabase_veri_oku, _ = _supabase_baglamini_al()
    veri = supabase_veri_oku("yemek_receteleri", [])
    return veri if isinstance(veri, list) else []


def yemek_receteleri_listesini_kaydet(veri):
    liste = veri if isinstance(veri, list) else []
    url, anahtar, basliklar_fn, session_fn, _, supabase_veri_kaydet = _supabase_baglamini_al()

    if url and anahtar:
        aktif_idler = {
            str(k.get("id")).strip()
            for k in liste
            if isinstance(k, dict) and k.get("id")
        }
        try:
            mevcut_resp = session_fn().get(
                f"{url}/rest/v1/yemek_receteleri",
                headers=basliklar_fn(),
                params={"select": "id"},
                timeout=10,
            )
            if mevcut_resp.status_code == 200:
                mevcut_idler = {
                    str(r.get("id")).strip()
                    for r in (mevcut_resp.json() or [])
                    if r.get("id")
                }
                for sil_id in mevcut_idler - aktif_idler:
                    session_fn().delete(
                        f"{url}/rest/v1/yemek_receteleri",
                        headers=basliklar_fn({"Prefer": "return=minimal"}),
                        params={"id": f"eq.{sil_id}"},
                        timeout=10,
                    )
        except Exception:
            pass

    for kayit in liste:
        if isinstance(kayit, dict):
            yemek_receteleri_sql_kaydet(recete=kayit)

    if url and anahtar:
        supabase_veri_kaydet("yemek_receteleri", liste, zorla=True)


def haftalik_menu_yukle():
    url, anahtar, basliklar_fn, session_fn, supabase_veri_oku, _ = _supabase_baglamini_al()
    if url and anahtar:
        durum, sql_kayitlar = haftalik_menu_sql_oku(url, basliklar_fn, session_fn)
        if durum == "ok" and isinstance(sql_kayitlar, list) and len(sql_kayitlar) > 0:
            return sql_kayitlar
    veri = supabase_veri_oku("haftalik_menu", [])
    return veri if isinstance(veri, list) else []


def haftalik_menu_kaydet(veri):
    url, anahtar, basliklar_fn, session_fn, _, supabase_veri_kaydet = _supabase_baglamini_al()
    if not url or not anahtar:
        return
    sql_ok, _ = haftalik_menu_sql_kaydet(veri, url, basliklar_fn, session_fn)
    if sql_ok:
        supabase_veri_kaydet("haftalik_menu", veri, zorla=True)
    else:
        supabase_veri_kaydet("haftalik_menu", veri)


def rota_teslimat_yukle():
    url, anahtar, basliklar_fn, session_fn, supabase_veri_oku, _ = _supabase_baglamini_al()
    if url and anahtar:
        durum, sql_kayitlar = rota_teslimat_sql_oku(url, basliklar_fn, session_fn)
        if durum == "ok" and isinstance(sql_kayitlar, list) and len(sql_kayitlar) > 0:
            return sql_kayitlar
    veri = supabase_veri_oku("rota_teslimat", [])
    return veri if isinstance(veri, list) else []


def rota_teslimat_kaydet(veri):
    url, anahtar, basliklar_fn, session_fn, _, supabase_veri_kaydet = _supabase_baglamini_al()
    if not url or not anahtar:
        return
    sql_ok, _ = rota_teslimat_sql_kaydet(veri, url, basliklar_fn, session_fn)
    if sql_ok:
        supabase_veri_kaydet("rota_teslimat", veri, zorla=True)
    else:
        supabase_veri_kaydet("rota_teslimat", veri)


def denetim_izi_yukle():
    url, anahtar, basliklar_fn, session_fn, supabase_veri_oku, _ = _supabase_baglamini_al()
    if url and anahtar:
        durum, sql_kayitlar = denetim_izi_sql_oku(url, basliklar_fn, session_fn)
        if durum == "ok" and isinstance(sql_kayitlar, list) and len(sql_kayitlar) > 0:
            return sql_kayitlar
    veri = supabase_veri_oku("denetim_izi", [])
    return veri if isinstance(veri, list) else []


def denetim_izi_kaydet(veri):
    url, anahtar, basliklar_fn, session_fn, _, supabase_veri_kaydet = _supabase_baglamini_al()
    if not url or not anahtar:
        return
    sql_ok, _ = denetim_izi_sql_kaydet(veri, url, basliklar_fn, session_fn)
    if sql_ok:
        supabase_veri_kaydet("denetim_izi", veri, zorla=True)
    else:
        supabase_veri_kaydet("denetim_izi", veri)


def denetim_kaydi_ekle(
    mevcut_kayitlar,
    modul,
    islem,
    kullanici="sistem",
    rol="",
    kayit_id="",
    onceki_veri=None,
    sonraki_veri=None,
    maks_kayit=500,
):
    """Yeni bir denetim izi kaydı oluşturup listenin başına ekler."""
    liste = list(mevcut_kayitlar) if isinstance(mevcut_kayitlar, list) else []
    mevcut_id_sayisi = len(liste) + 1
    yeni_satir = denetim_kaydini_satira_donustur(
        {
            "id": f"DNT-{mevcut_id_sayisi:05d}",
            "kullanici": kullanici,
            "rol": rol,
            "modul": modul,
            "islem": islem,
            "kayit_id": kayit_id,
            "onceki_veri": onceki_veri,
            "sonraki_veri": sonraki_veri,
        },
        sira=mevcut_id_sayisi,
    )
    mevcut_idler = {str(k.get("id") or "") for k in liste if isinstance(k, dict)}
    sayac = mevcut_id_sayisi
    while yeni_satir["id"] in mevcut_idler:
        sayac += 1
        yeni_satir["id"] = f"DNT-{sayac:05d}"

    guncel = [yeni_satir] + liste
    if maks_kayit and len(guncel) > maks_kayit:
        guncel = guncel[:maks_kayit]
    return guncel


def sabah_brifingi_yukle():
    url, anahtar, basliklar_fn, session_fn, supabase_veri_oku, _ = _supabase_baglamini_al()
    if url and anahtar:
        durum, sql_kayitlar = sabah_brifingi_sql_oku(url, basliklar_fn, session_fn)
        if durum == "ok" and isinstance(sql_kayitlar, list) and len(sql_kayitlar) > 0:
            return sql_kayitlar
    veri = supabase_veri_oku("sabah_brifingi_uyarilari", [])
    return veri if isinstance(veri, list) else []


def sabah_brifingi_kaydet(veri):
    url, anahtar, basliklar_fn, session_fn, _, supabase_veri_kaydet = _supabase_baglamini_al()
    if not url or not anahtar:
        return
    sql_ok, _ = sabah_brifingi_sql_kaydet(veri, url, basliklar_fn, session_fn)
    if sql_ok:
        supabase_veri_kaydet("sabah_brifingi_uyarilari", veri, zorla=True)
    else:
        supabase_veri_kaydet("sabah_brifingi_uyarilari", veri)


def sabah_brifingi_uyarisi_olustur(
    mevcut_uyarilar,
    baslik,
    kategori="Genel",
    onem_seviyesi="Orta",
    detay="",
    kaynak_id="",
    tarih="",
    guncelleyen="",
):
    """Yeni veya güncellenmiş sabah brifingi uyarısı üretir; aynı kaynak_id için tekrar üretmez."""
    liste = list(mevcut_uyarilar) if isinstance(mevcut_uyarilar, list) else []
    hedef_kaynak = str(kaynak_id or "").strip()
    if hedef_kaynak:
        for kayit in liste:
            if isinstance(kayit, dict) and str(kayit.get("kaynak_id") or "").strip() == hedef_kaynak:
                return liste

    mevcut_idler = {str(k.get("id") or "").strip() for k in liste if isinstance(k, dict)}
    sira = len(liste) + 1
    yeni_id = f"BRF-{sira:04d}"
    while yeni_id in mevcut_idler:
        sira += 1
        yeni_id = f"BRF-{sira:04d}"

    yeni_satir = sabah_uyarisini_satira_donustur(
        {
            "id": yeni_id,
            "tarih": tarih,
            "kategori": kategori,
            "onem_seviyesi": onem_seviyesi,
            "baslik": baslik,
            "detay": detay,
            "kaynak_id": hedef_kaynak,
            "durum": "Aktif",
            "guncelleyen": guncelleyen,
        },
        sira=sira,
    )
    return [yeni_satir] + liste
# =========================================================================
# STOK & MALİYET MUTABAKAT DENETLEYİCİSİ
# =========================================================================

def _mutabakat_fatura_alim_tutari(g: dict) -> float:
    try:
        if g.get("birim_fiyat") is not None:
            return float(g.get("fiyat") or 0.0)
        return float(g.get("fiyat") or 0.0) * float(g.get("miktar") or 0.0)
    except (TypeError, ValueError):
        return 0.0


def _mutabakat_guncel_stok_tutari(g: dict) -> float:
    try:
        kalan = float(g.get("kalan") or 0.0)
        if kalan <= 0:
            return 0.0
        if g.get("birim_fiyat") is not None:
            birim_f = float(g.get("birim_fiyat") or 0.0)
        else:
            birim_f = float(g.get("fiyat") or 0.0)
        return kalan * birim_f
    except (TypeError, ValueError):
        return 0.0


def stok_mutabakat_analizi_yap(
    girisler: list,
    kullanim_loglari: list,
    yemek_uretim_arsivi: list,
    silinen_urun_loglari: list | None = None,
) -> dict:
    """
    Toplam Mal Alımı ile (Güncel Stok + Üretim + Fire + Toplu Sarfiyat) arasındaki
    farkın hangi işlem türlerinden ve satırlardan kaynaklandığını hesaplar.
    """
    girisler = girisler or []
    kullanim_loglari = kullanim_loglari or []
    yemek_uretim_arsivi = yemek_uretim_arsivi or []
    silinen_urun_loglari = silinen_urun_loglari or []

    toplam_alim = sum(_mutabakat_fatura_alim_tutari(g) for g in girisler)
    guncel_stok = sum(_mutabakat_guncel_stok_tutari(g) for g in girisler)

    # 1. Günlük Yemek Üretimi Arşivi
    uretim_toplam = 0.0
    for u in yemek_uretim_arsivi:
        maliyet = float(u.get("toplam_maliyet") or 0.0)
        if maliyet == 0.0 and u.get("malzemeler"):
            maliyet = sum(float(m.get("tutar") or 0.0) for m in u.get("malzemeler", []))
        uretim_toplam += maliyet

    # 2. Kullanım Loglarını Türlerine Göre Ayır
    fire_toplam = 0.0
    toplu_sarfiyat_toplam = 0.0
    gunluk_kullanim_log_toplam = 0.0
    qr_ve_diger_kayitlar = []
    iade_kayitlari = []

    for l in kullanim_loglari:
        tur = str(l.get("tur") or "").strip()
        tur_kucuk = tur.lower()
        tutar = float(l.get("tutar") or 0.0)

        if tur == "Fire/Zayiat":
            fire_toplam += tutar
        elif "Toplu Sarfiyat" in tur:
            toplu_sarfiyat_toplam += tutar
        elif tur_kucuk.startswith("günlük kullanım"):
            gunluk_kullanim_log_toplam += tutar
        elif tur_kucuk in {
            "iade", "i̇ade", "iade edilen",
            "ürün iadesi", "urun iadesi",
            "tedarikçi iadesi", "tedarikci iadesi",
        }:
            iade_kayitlari.append(l)
        else:
            qr_ve_diger_kayitlar.append(l)

    iade_toplam = sum(float(x.get("tutar") or 0.0) for x in iade_kayitlari)
    qr_ve_diger_toplam = sum(float(x.get("tutar") or 0.0) for x in qr_ve_diger_kayitlar)

    # 3. Silinen Ürün Logları
    silinen_toplam = 0.0
    for s in silinen_urun_loglari:
        silinen_toplam += float(s.get("tutar") or s.get("silinen_tutar") or 0.0)

    # 4. Günlük Üretim Arşivi ile Günlük Kullanım Logları Arasındaki Sapma
    uretim_arsiv_log_farki = gunluk_kullanim_log_toplam - uretim_toplam

    # 5. Fatura Satır İçi Tutar Tutarsızlıkları (miktar * birim_fiyat != fiyat)
    fatura_sapmalari = []
    fatura_sapma_toplam = 0.0
    for g in girisler:
        if g.get("birim_fiyat") is not None:
            beklenen = round(float(g.get("miktar") or 0.0) * float(g.get("birim_fiyat") or 0.0), 2)
            kayitli = round(float(g.get("fiyat") or 0.0), 2)
            fark = round(kayitli - beklenen, 2)
            if abs(fark) >= 0.01:
                fatura_sapma_toplam += fark
                fatura_sapmalari.append({
                    "ID": g.get("id", "-"),
                    "Fatura No": g.get("fatura_no", "-"),
                    "Ürün": g.get("urun", "-"),
                    "Kayıtlı Tutar": kayitli,
                    "Hesaplanan (Miktar×Birim)": beklenen,
                    "Fark": fark,
                })

    dort_kalem_toplam = guncel_stok + uretim_toplam + fire_toplam + toplu_sarfiyat_toplam
    aciklanmayan_fark = round(toplam_alim - dort_kalem_toplam, 2)
    aciklanan_alt_kalemler = round(
        iade_toplam + qr_ve_diger_toplam + silinen_toplam + uretim_arsiv_log_farki + fatura_sapma_toplam,
        2,
    )
    kalan_izsiz_fark = round(aciklanmayan_fark - aciklanan_alt_kalemler, 2)

    return {
        "toplam_alim": round(toplam_alim, 2),
        "guncel_stok": round(guncel_stok, 2),
        "uretim_toplam": round(uretim_toplam, 2),
        "fire_toplam": round(fire_toplam, 2),
        "toplu_sarfiyat_toplam": round(toplu_sarfiyat_toplam, 2),
        "aciklanmayan_fark": aciklanmayan_fark,
        "alt_kalemler": {
            "QR Sarfiyat ve Diğer Loglar": round(qr_ve_diger_toplam, 2),
            "Tedarikçi İadeleri": round(iade_toplam, 2),
            "Silinen Ürün Kayıtları": round(silinen_toplam, 2),
            "Üretim Arşivi ↔ Log Farkı": round(uretim_arsiv_log_farki, 2),
            "Fatura Satır Tutarsızlıkları": round(fatura_sapma_toplam, 2),
        },
        "kalan_izsiz_fark": kalan_izsiz_fark,
        "detay_qr_diger": qr_ve_diger_kayitlar,
        "detay_iadeler": iade_kayitlari,
        "detay_fatura_sapmalari": fatura_sapmalari,
    }


def stok_mutabakat_paneli_goster(st, ozel_html_tablo_goster):
    """Streamlit ekranında fark dökümünü tablo halinde gösterir."""
    sonuc = stok_mutabakat_analizi_yap(
        st.session_state.get("girisler", []),
        st.session_state.get("kullanim_loglari", []),
        st.session_state.get("yemek_uretim_arsivi", []),
        st.session_state.get("silinen_urun_loglari", []),
    )

    st.markdown("### 🧮 Stok & Maliyet Mutabakat Analizi")
    ozet_satirlar = [
        {"Kalem": "Toplam Mal Alımı", "Tutar": f"{sonuc['toplam_alim']:,.2f} ₺"},
        {"Kalem": "(-) Güncel Stok Değeri", "Tutar": f"{sonuc['guncel_stok']:,.2f} ₺"},
        {"Kalem": "(-) Günlük Yemek Üretimi", "Tutar": f"{sonuc['uretim_toplam']:,.2f} ₺"},
        {"Kalem": "(-) Fire / Zayiat", "Tutar": f"{sonuc['fire_toplam']:,.2f} ₺"},
        {"Kalem": "(-) Toplu Stok Düşümü", "Tutar": f"{sonuc['toplu_sarfiyat_toplam']:,.2f} ₺"},
        {"Kalem": "= İncelenen Fark", "Tutar": f"{sonuc['aciklanmayan_fark']:,.2f} ₺"},
    ]
    for ad, deger in sonuc["alt_kalemler"].items():
        ozet_satirlar.append({"Kalem": f"↳ {ad}", "Tutar": f"{deger:,.2f} ₺"})
    ozet_satirlar.append(
        {"Kalem": "⚠️ Kayıtsız / Manuel Stok Düzeltme Farkı", "Tutar": f"{sonuc['kalan_izsiz_fark']:,.2f} ₺"}
    )
    ozel_html_tablo_goster(ozet_satirlar)

    if sonuc["detay_qr_diger"]:
        with st.expander(f"📋 QR Sarfiyat & Diğer Log Kayıtları ({len(sonuc['detay_qr_diger'])} adet)"):
            ozel_html_tablo_goster([
                {
                    "Tarih": k.get("tarih", "-"),
                    "Tür": k.get("tur", "-"),
                    "Ürün": k.get("urun", "-"),
                    "Miktar": k.get("miktar", 0),
                    "Tutar": f"{float(k.get('tutar') or 0):,.2f} ₺",
                    "İşlemi Yapan": k.get("islem_yapan", "-"),
                }
                for k in sonuc["detay_qr_diger"]
            ])

    if sonuc["detay_fatura_sapmalari"]:
        with st.expander(f"⚠️ Fatura Satır Tutarsızlıkları ({len(sonuc['detay_fatura_sapmalari'])} adet)"):
            ozel_html_tablo_goster(sonuc["detay_fatura_sapmalari"])
