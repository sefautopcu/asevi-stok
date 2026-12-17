# src/kullanici_yonetimi.py
import datetime
import secrets
import streamlit as st
from src.kullanici_kurulumu import varsayilan_kullanicilari_olustur as _saf_varsayilan_kullanicilar
from src.kullanicilar_utils import kullanicilari_normallestir as _saf_kullanicilari_normallestir

from src.cekirdek import (
    metni_coz, metni_sifrele, SifrelemeHatasi, 
    sifre_hashle_yeni, sifre_politika_hatasi, yeni_id_uret
)

varsayilan_personeller = []

_ESKI_IZIN_TURU_ESLEME = {
    "Yıllık İzin": "Yıllık İzin",
    "Sağlık Raporu": "Hastalık / Rapor",
    "Saatlik İzin": "Mazeret İzni",
}

def ihtiyac_sahiplerini_yukle():
    from src.veri_erisim import supabase_veri_oku
    ham_veri = supabase_veri_oku("ihtiyac_sahipleri", [])
    cozulmus_liste = []
    for k in ham_veri:
        k_kopya = k.copy()
        h_tc = k.get("tc_hane", "")
        h_tel = k.get("telefon", "")
        h_adr = k.get("adres", "")

        k_kopya["tc_hane"] = metni_coz(h_tc) if h_tc else ""
        k_kopya["telefon"] = metni_coz(h_tel) if h_tel else ""
        k_kopya["adres"] = metni_coz(h_adr) if h_adr else ""
        if "aktif" not in k_kopya:
            k_kopya["aktif"] = True
        cozulmus_liste.append(k_kopya)
    return cozulmus_liste

def ihtiyac_sahiplerini_kaydet(veri_listesi):
    from src.veri_erisim import supabase_veri_kaydet
    try:
        sifrelenmis_liste = []
        for k in veri_listesi:
            k_kopya = k.copy()
            k_kopya["tc_hane"] = metni_sifrele(k.get("tc_hane", ""))
            k_kopya["telefon"] = metni_sifrele(k.get("telefon", ""))
            k_kopya["adres"] = metni_sifrele(k.get("adres", ""))
            sifrelenmis_liste.append(k_kopya)
    except SifrelemeHatasi as e:
        st.error(
            f"⚠️ **Kayıt YAPILMADI — hassas veri korunamadı.** {e} "
            "Fernet anahtarını ve sunucu durumunu kontrol edip tekrar deneyin. "
            "Hassas alanlar şifrelenmeden veritabanına yazılmaz."
        )
        st.stop()
    supabase_veri_kaydet("ihtiyac_sahipleri", sifrelenmis_liste)

def personelleri_yukle():
    from src.veri_erisim import supabase_veri_oku
    ham_veri = supabase_veri_oku("personeller", varsayilan_personeller)
    cozulmus_p = []
    for p in ham_veri:
        p_kopya = p.copy()
        h_tc = p.get("tc", "")
        p_kopya["tc"] = metni_coz(h_tc) if h_tc else ""
        cozulmus_p.append(p_kopya)
    return cozulmus_p

def personelleri_kaydet(veri_listesi):
    from src.veri_erisim import supabase_veri_kaydet
    try:
        sifrelenmis_p = []
        for p in veri_listesi:
            p_kopya = p.copy()
            p_kopya["tc"] = metni_sifrele(p.get("tc", ""))
            sifrelenmis_p.append(p_kopya)
    except SifrelemeHatasi as e:
        st.error(
            f"⚠️ **Kayıt YAPILMADI — hassas veri korunamadı.** {e} "
            "Fernet anahtarını kontrol edip tekrar deneyin."
        )
        st.stop()
    supabase_veri_kaydet("personeller", sifrelenmis_p)

def eski_izinleri_tasi():
    from src.app_runtime import personel_izinlerini_kaydet, simdi_tr_str
    mevcut = st.session_state.personel_izinleri
    anahtarlar = {
        (i.get("personel_ad"), i.get("izin_turu"), i.get("baslangic"), i.get("bitis"), i.get("aciklama"))
        for i in mevcut if i.get("kaynak") == "eski_kayit"
    }
    degisti = False
    for p in st.session_state.personeller:
        eskiler = p.get("izinler") or []
        if not eskiler:
            continue
        ad = p.get("ad_soyad", p.get("ad", p.get("isim", "-")))
        for iz in eskiler:
            eski_tur = iz.get("tur", "Yıllık İzin")
            tur = _ESKI_IZIN_TURU_ESLEME.get(eski_tur, "Resmi Görev / Diğer")
            bas = str(iz.get("baslangic", ""))
            bit = str(iz.get("bitis", bas))
            try:
                gun = (datetime.date.fromisoformat(bit) - datetime.date.fromisoformat(bas)).days + 1
            except Exception:
                gun = 0
            kayit_saat = None
            if eski_tur == "Saatlik İzin":
                kayit_saat = iz.get("saat", 0)
                gun = 0
                aciklama = f"Saatlik izin: {kayit_saat} saat ({iz.get('detay', '-')})"
            else:
                aciklama = str(iz.get("detay") or "Eski sistemden aktarıldı")
            anahtar = (ad, tur, bas, bit, aciklama)
            if anahtar in anahtarlar:
                continue
            yeni = {
                "id": yeni_id_uret("IZN-", mevcut),
                "personel_ad": ad,
                "izin_turu": tur,
                "baslangic": bas,
                "bitis": bit,
                "gun_sayisi": max(gun, 0),
                "aciklama": aciklama,
                "ekleme_tarihi": simdi_tr_str("%Y-%m-%d %H:%M"),
                "kaynak": "eski_kayit",
            }
            if kayit_saat is not None:
                yeni["saat"] = kayit_saat
            mevcut.append(yeni)
            anahtarlar.add(anahtar)
        p["izinler"] = []
        degisti = True
    if degisti:
        personel_izinlerini_kaydet(mevcut)
        personelleri_kaydet(st.session_state.personeller)

def varsayilan_kullanicilar_olustur():
    """İlk kurulumda kullanıcıları oluşturur. Kodda sabit şifre YOKTUR."""
    from src.app_runtime import secret_deger

    kayit, uretilenler = _saf_varsayilan_kullanicilar(
        secret_oku=lambda ad: secret_deger(ad, ""),
        sifre_hashle_yeni=sifre_hashle_yeni,
        sifre_politika_hatasi=sifre_politika_hatasi,
    )
    if uretilenler:
        st.session_state["ilk_kurulum_sifreleri"] = uretilenler
    return kayit

def _aktif_kurum_kodu_kullanici() -> str:
    try:
        aktif_kurum = str(
            st.session_state.get("aktif_kurum_id")
            or (st.session_state.get("kullanici_meta") or {}).get("kurum_id")
            or st.query_params.get("kurum")
            or ""
        ).strip().lower()
        if aktif_kurum:
            return aktif_kurum
    except Exception:
        pass
    try:
        configured_kurum = str(st.secrets.get("KURUM_ID") or "").strip().lower()
        if configured_kurum:
            return configured_kurum
    except Exception:
        pass
    return "aziziye-asevi"


def _kurum_kullanici_kayit_anahtari(kurum_id: str) -> str:
    temiz = str(kurum_id or "aziziye-asevi").strip().lower() or "aziziye-asevi"
    if temiz == "aziziye-asevi":
        return "kullanici_yetkileri"
    return f"kurum_kullanicilari_{temiz}"


def kullanıcıları_yukle():
    from src.supabase_db import SUPABASE_URL, SUPABASE_KEY, _supabase_ham_oku
    from src.yerel_db import yerel_db_aktif_mi

    kayit_anahtari = _kurum_kullanici_kayit_anahtari(_aktif_kurum_kodu_kullanici())
    db_durumu = "yok"
    if yerel_db_aktif_mi() or (SUPABASE_URL and SUPABASE_KEY):
        db_durumu, ham_data = _supabase_ham_oku(kayit_anahtari)
        data = ham_data if db_durumu == "ok" else None
    else:
        data = None

    ilk_kurulum = (not isinstance(data, dict)) or (not data)
    if ilk_kurulum:
        data = varsayilan_kullanicilar_olustur()

    had_misafir = isinstance(data, dict) and "misafir" in data
    data = _saf_kullanicilari_normallestir(
        data=data,
        sifre_hashle_yeni=sifre_hashle_yeni,
    )
    if had_misafir and db_durumu == "ok":
        kullanıcıları_kaydet(data)    

    if ilk_kurulum and db_durumu == "yok":
        kullanıcıları_kaydet(data)
    return data

def kullanıcıları_kaydet(veri):
    from src.supabase_db import SUPABASE_URL, SUPABASE_KEY, _yerel_veya_supa_upsert
    from src.yerel_db import yerel_db_aktif_mi

    if not yerel_db_aktif_mi() and (not SUPABASE_URL or not SUPABASE_KEY):
        return

    kayit_id = _kurum_kullanici_kayit_anahtari(_aktif_kurum_kodu_kullanici())
    _yerel_veya_supa_upsert(kayit_id, veri)


def kurum_kullanicilarini_getir(kurum_id: str = "aziziye-asevi") -> dict:
    from src.yerel_db import yerel_db_aktif_mi, yerel_ham_oku, yerel_upsert_kayit

    temiz = str(kurum_id or "aziziye-asevi").strip().lower() or "aziziye-asevi"
    if temiz == "aziziye-asevi":
        return kullanıcıları_yukle()

    if yerel_db_aktif_mi():
        kayit_anahtari = _kurum_kullanici_kayit_anahtari(temiz)
        durum, veri = yerel_ham_oku(kayit_anahtari)
        if durum == "ok" and isinstance(veri, dict) and veri:
            return {str(k).strip().lower(): v for k, v in veri.items()}

        yapilandirilmis_kurum = ""
        try:
            yapilandirilmis_kurum = str(st.secrets.get("KURUM_ID") or "").strip().lower()
        except Exception:
            pass

        if durum == "yok" and yapilandirilmis_kurum == temiz:
            ilk_veri = _saf_kullanicilari_normallestir(
                data=varsayilan_kullanicilar_olustur(),
                sifre_hashle_yeni=sifre_hashle_yeni,
            )
            norm_veri = {}
            for k_adi, u_bilgi in (ilk_veri or {}).items():
                if isinstance(u_bilgi, dict):
                    kopya = dict(u_bilgi)
                    kopya["kurum_id"] = temiz
                    kopya["sifre_degistirilmeli"] = True
                    norm_veri[str(k_adi).strip().lower()] = kopya
            if norm_veri:
                yerel_upsert_kayit(kayit_anahtari, norm_veri)
                return norm_veri
        return {}

    try:
        from src.lisans_db import kurum_kullanicilarini_yukle as _lisans_db_kullanici_yukle
        veri = _lisans_db_kullanici_yukle(temiz)
        if isinstance(veri, dict):
            return {str(k).strip().lower(): v for k, v in veri.items()}
    except Exception:
        pass
    return {}


def kurum_kullanicilari_kaydet(kullanicilar_dict: dict, kurum_id: str = "aziziye-asevi") -> None:
    from src.yerel_db import yerel_db_aktif_mi, yerel_upsert_kayit

    temiz = str(kurum_id or "aziziye-asevi").strip().lower() or "aziziye-asevi"
    if temiz == "aziziye-asevi":
        kullanıcıları_kaydet(kullanicilar_dict)
        return

    if yerel_db_aktif_mi():
        yerel_upsert_kayit(_kurum_kullanici_kayit_anahtari(temiz), kullanicilar_dict)
        return

    try:
        from src.lisans_db import kurum_kullanicilarini_kaydet as _lisans_db_kullanici_kaydet
        _lisans_db_kullanici_kaydet(temiz, kullanicilar_dict)
    except Exception:
        pass

def kurum_kullanicisi_ekle(
    kullanici_adi: str,
    sifre: str,
    ad_soyad: str,
    rol: str,
    kurum_id: str,
):
    """Belirtilen kuruma izole olarak yeni kullanıcı ekler."""
    temiz_kurum = str(kurum_id or "aziziye-asevi").strip().lower() or "aziziye-asevi"
    k_adi = str(kullanici_adi or "").strip().lower()
    if not k_adi or not sifre:
        return False, "Kullanıcı adı ve şifre zorunludur."

    sifre_hata = sifre_politika_hatasi(sifre)
    if sifre_hata:
        return False, sifre_hata

    mevcut_kurum_k = kurum_kullanicilarini_getir(temiz_kurum)
    if k_adi in mevcut_kurum_k:
        return False, f"'{k_adi}' kullanıcı adı bu kurumda zaten mevcut."

    mevcut_kurum_k[k_adi] = {
        "sifre": sifre_hashle_yeni(sifre),
        "ad_soyad": str(ad_soyad or "").strip(),
        "rol": rol,
        "kurum_id": temiz_kurum,
        "yasakli_menuler": [],
        "maskeli_alanlar": [],
        "salt_okunur": (rol == "rapor_gorevlisi"),
        "sifre_degistirilmeli": True,
    }
    kurum_kullanicilari_kaydet(mevcut_kurum_k, temiz_kurum)
    return True, f"'{k_adi}' kullanıcısı '{temiz_kurum}' kurumuna eklendi."


def kurum_kullanicisi_sil(kullanici_adi: str, kurum_id: str = "aziziye-asevi"):
    """Belirtilen kurumdaki kullanıcıyı siler."""
    temiz_kurum = str(kurum_id or "aziziye-asevi").strip().lower() or "aziziye-asevi"
    k_adi = str(kullanici_adi or "").strip().lower()
    if k_adi == "admin":
        return False, "'admin' sistem hesabı silinemez."  

    mevcut_kurum_k = kurum_kullanicilarini_getir(temiz_kurum)
    if k_adi not in mevcut_kurum_k:
        return False, f"'{k_adi}' bu kurumda bulunamadı."

    del mevcut_kurum_k[k_adi]
    kurum_kullanicilari_kaydet(mevcut_kurum_k, temiz_kurum)
    return True, f"'{k_adi}' kullanıcısı silindi."


def kurum_kullanicisi_guncelle(
    kullanici_adi: str,
    yeni_rol=None,
    yeni_sifre=None,
    kurum_id: str = "aziziye-asevi",
):
    """Belirtilen kurumdaki kullanıcının rolünü veya şifresini günceller."""
    temiz_kurum = str(kurum_id or "aziziye-asevi").strip().lower() or "aziziye-asevi"
    k_adi = str(kullanici_adi or "").strip().lower()
    mevcut_kurum_k = kurum_kullanicilarini_getir(temiz_kurum)
    if k_adi not in mevcut_kurum_k:
        return False, f"'{k_adi}' bu kurumda bulunamadı."

    if yeni_rol:
        mevcut_kurum_k[k_adi]["rol"] = yeni_rol
    if yeni_sifre:
        sifre_hata = sifre_politika_hatasi(yeni_sifre)
        if sifre_hata:
            return False, sifre_hata
        mevcut_kurum_k[k_adi]["sifre"] = sifre_hashle_yeni(yeni_sifre)
        mevcut_kurum_k[k_adi]["sifre_degistirilmeli"] = True

    kurum_kullanicilari_kaydet(mevcut_kurum_k, temiz_kurum)
    return True, f"'{k_adi}' güncellendi."
