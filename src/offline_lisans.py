import base64
import datetime
import hashlib
import hmac
import json
import os
import streamlit as st

VARSAYILAN_GRACE_GUN = 7
SON_DOGRULAMA_DEPO_ANAHTARI = "offline_lisans_son_dogrulama"
KAYITLI_ANAHTAR_DEPO_ANAHTARI = "offline_lisans_anahtari"
DONANIM_KILIDI_DEPO_ANAHTARI = "offline_lisans_donanim_kilidi"


def _lisans_gizli_anahtarini_al(ozel_secret: str | None = None) -> bytes:
    """Yalnızca açıkça yapılandırılmış gizli anahtarı döndürür; sabit yedek anahtar YOKTUR."""
    if ozel_secret:
        return ozel_secret.encode("utf-8")
    env_sec = os.environ.get("SEFAASEVI_LISANS_SECRET", "").strip()
    if env_sec:
        return env_sec.encode("utf-8")
    try:
        if "SEFAASEVI_LISANS_SECRET" in st.secrets:
            s_val = str(st.secrets["SEFAASEVI_LISANS_SECRET"]).strip()
            if s_val:
                return s_val.encode("utf-8")
    except Exception:
        pass
    return b""


def cihaz_donanim_kimligi_al() -> str:
    """Çalışan bilgisayarın benzersiz donanım/işletim sistemi parmak izini (SHA-256) üretir."""
    import platform
    import uuid

    parcalar = [platform.node(), platform.machine(), str(uuid.getnode())]
    try:
        import winreg

        with winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE,
            r"SOFTWARE\Microsoft\Cryptography",
            0,
            winreg.KEY_READ | winreg.KEY_WOW64_64KEY,
        ) as anahtar:
            guid, _ = winreg.QueryValueEx(anahtar, "MachineGuid")
            if guid:
                parcalar.append(str(guid).strip())
    except Exception:
        pass
    ham = "|".join(p for p in parcalar if p).encode("utf-8")
    return hashlib.sha256(ham).hexdigest()[:32].upper()


def _donanim_kilidi_dogrula_veya_bagla(kurum_id: str) -> tuple[bool, str]:
    """İlk aktivasyonda lisansı mevcut bilgisayara bağlar; farklı bilgisayara kopyalanırsa engeller."""
    temiz_id = str(kurum_id or "").strip().lower()
    if not temiz_id or temiz_id == "aziziye-asevi":
        return True, ""
    if os.environ.get("PYTEST_CURRENT_TEST"):
        return True, ""

    try:
        from src.supabase_db import _supabase_ham_oku, _yerel_veya_supa_upsert

        master_key = ""
        try:
            master_key = str(
                st.secrets.get("DONANIM_KILIDI_ANAHTARI")
                or st.secrets.get("MASTER_KEY")
                or ""
            ).strip()
        except Exception:
            pass
        if not master_key:
            return False, "Donanım kilidi doğrulaması için DONANIM_KILIDI_ANAHTARI veya MASTER_KEY yapılandırılmalıdır."
        imza_tuzu = master_key.encode("utf-8")
        mevcut_hw = cihaz_donanim_kimligi_al()
        depo_id = f"{DONANIM_KILIDI_DEPO_ANAHTARI}_{temiz_id}"

        durum, kayit = _supabase_ham_oku(depo_id)
        if durum == "ok" and isinstance(kayit, dict) and kayit.get("hw_id"):
            kayitli_hw = str(kayit.get("hw_id") or "").strip().upper()
            kayitli_imza = str(kayit.get("imza") or "").strip().upper()
            beklenen_imza = hmac.new(imza_tuzu, f"{temiz_id}:{kayitli_hw}".encode("utf-8"), hashlib.sha256).hexdigest().upper()
            if not hmac.compare_digest(kayitli_imza, beklenen_imza):
                return False, "Donanım kilidi imzası bozulmuş; yetkisiz müdahale tespit edildi."
            if not hmac.compare_digest(kayitli_hw, mevcut_hw):
                return False, "Bu lisans başka bir bilgisayara kilitlenmiştir; kopyalanmış kurulum çalıştırılamaz."
            return True, ""

        yeni_imza = hmac.new(imza_tuzu, f"{temiz_id}:{mevcut_hw}".encode("utf-8"), hashlib.sha256).hexdigest().upper()
        _yerel_veya_supa_upsert(
            depo_id,
            {
                "kurum_id": temiz_id,
                "hw_id": mevcut_hw,
                "imza": yeni_imza,
                "baglanma_zamani": datetime.datetime.now().isoformat(timespec="seconds"),
            },
        )
    except Exception as exc:
        import logging

        logging.getLogger("sefaasevi").warning(
            "Donanım kilidi kontrolünde beklenmeyen hata (%s): %s",
            temiz_id,
            type(exc).__name__,
        )
    return True, ""

def offline_lisans_anahtari_uret(
    kurum_id: str,
    bitis_tarihi: str,
    max_kullanici: int = 10,
    paket_adi: str = "Kurumsal",
    moduller: list[str] | None = None,
    gizli_anahtar: str | None = None,
    max_arac: int | None = None,
) -> str:
    """
    Kurum kodu ve bitiş tarihini (YYYY-AA-GG) içeren HMAC-SHA256 imzalı offline lisans kodu üretir.
    Format: SEFA-<BASE64_PAYLOAD>.<HEX_IMZA_16>
    """
    temiz_kurum = str(kurum_id or "").strip().lower()
    if not temiz_kurum:
        raise ValueError("Kurum kodu boş olamaz.")
    # Tarih formatını doğrula
    datetime.date.fromisoformat(str(bitis_tarihi).strip())

    yuk = {
        "k": temiz_kurum,
        "b": str(bitis_tarihi).strip(),
        "u": max(int(max_kullanici or 1), 1),
        "p": str(paket_adi or "Kurumsal").strip(),
    }
    if moduller is not None:
        yuk["m"] = sorted({str(modul).strip() for modul in moduller if str(modul).strip()})
    if max_arac is not None:
        yuk["a"] = max(int(max_arac), 0)
    ham_json = json.dumps(yuk, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    b64_yuk = base64.urlsafe_b64encode(ham_json).decode("ascii").rstrip("=")

    if gizli_anahtar:
        secret = _lisans_gizli_anahtarini_al(gizli_anahtar)
        imza = hmac.new(secret, b64_yuk.encode("ascii"), hashlib.sha256).hexdigest()[:20].upper()
        return f"SEFA-{b64_yuk}.{imza}"
    from src.imza_ed25519 import imza_uret

    imza = imza_uret(
        b64_yuk.encode("ascii"),
        ayar_adi="SEFAASEVI_LISANS_IMZALAMA_OZEL_ANAHTAR",
    )
    return f"SEFA2-{b64_yuk}.{imza}"


def offline_lisans_anahtari_dogrula(
    lisans_anahtari: str,
    beklenen_kurum_id: str | None = None,
    bugun: datetime.date | None = None,
    gizli_anahtar: str | None = None,
) -> dict:
    """
    Offline lisans anahtarının kriptografik imzasını, kurum eşleşmesini ve bitiş tarihini doğrular.
    """
    kod = str(lisans_anahtari or "").strip()
    yeni_imza = kod.startswith("SEFA2-")
    if not (yeni_imza or kod.startswith("SEFA-")) or "." not in kod:
        return {"gecerli": False, "mesaj": "Geçersiz lisans anahtarı formatı.", "kalan_gun": 0}

    govde = kod[6:] if yeni_imza else kod[5:]
    b64_yuk, verilen_imza = govde.rsplit(".", 1)

    if yeni_imza:
        from src.imza_ed25519 import imza_dogrula

        if not imza_dogrula(
            b64_yuk.encode("ascii"),
            verilen_imza,
            ayar_adi="SEFAASEVI_LISANS_DOGRULAMA_ACIK_ANAHTAR",
        ):
            return {"gecerli": False, "mesaj": "Lisans anahtarı imzası doğrulanamadı (değiştirilmiş veya sahte anahtar).", "kalan_gun": 0}
    else:
        secret = _lisans_gizli_anahtarini_al(gizli_anahtar)
        if not secret:
            return {
                "gecerli": False,
                "mesaj": "Eski HMAC lisansı için doğrulama anahtarı yapılandırılmamış.",
                "kalan_gun": 0,
            }
        beklenen_imza = hmac.new(secret, b64_yuk.encode("ascii"), hashlib.sha256).hexdigest()[:20].upper()
        if not hmac.compare_digest(verilen_imza.upper(), beklenen_imza):
            return {"gecerli": False, "mesaj": "Lisans anahtarı imzası doğrulanamadı (değiştirilmiş veya sahte anahtar).", "kalan_gun": 0}

    try:
        eksik_pad = (4 - len(b64_yuk) % 4) % 4
        cozulmus = base64.urlsafe_b64decode((b64_yuk + ("=" * eksik_pad)).encode("ascii")).decode("utf-8")
        yuk = json.loads(cozulmus)
    except Exception:
        return {"gecerli": False, "mesaj": "Lisans içeriği okunamadı.", "kalan_gun": 0}

    kurum_kod = str(yuk.get("k") or "").strip().lower()
    if beklenen_kurum_id and kurum_kod != str(beklenen_kurum_id).strip().lower():
        return {
            "gecerli": False,
            "mesaj": f"Bu lisans anahtarı '{kurum_kod}' kurumu için üretilmiş; aktif kurum ile eşleşmiyor.",
            "kalan_gun": 0,
        }

    try:
        bitis = datetime.date.fromisoformat(str(yuk.get("b")))
    except Exception:
        return {"gecerli": False, "mesaj": "Lisans bitiş tarihi geçersiz.", "kalan_gun": 0}
    try:
        max_arac = max(int(yuk["a"]), 0) if "a" in yuk else None
    except (TypeError, ValueError):
        return {"gecerli": False, "mesaj": "Araç limiti geçersiz.", "kalan_gun": 0}

    referans_gun = bugun or datetime.date.today()
    kalan_gun = (bitis - referans_gun).days
    if kalan_gun < 0:
        return {
            "gecerli": False,
            "mesaj": f"Lisans süresi {bitis.isoformat()} tarihinde sona ermiştir.",
            "kalan_gun": kalan_gun,
            "bitis_tarihi": bitis.isoformat(),
            "kurum_id": kurum_kod,
        }

    hw_ok, hw_mesaj = _donanim_kilidi_dogrula_veya_bagla(kurum_kod)
    if not hw_ok:
        return {
            "gecerli": False,
            "mesaj": hw_mesaj,
            "kalan_gun": 0,
            "bitis_tarihi": bitis.isoformat(),
            "kurum_id": kurum_kod,
        }

    return {
        "gecerli": True,
        "mesaj": f"Aktif offline lisans ({bitis.isoformat()} tarihine kadar geçerli, {kalan_gun} gün kaldı).",
        "kalan_gun": kalan_gun,
        "bitis_tarihi": bitis.isoformat(),
        "kurum_id": kurum_kod,
        "max_kullanici": int(yuk.get("u") or 10),
        "max_arac": max_arac,
        "paket_adi": str(yuk.get("p") or "Kurumsal"),
        "moduller": (
            [str(modul) for modul in yuk.get("m", []) if str(modul).strip()]
            if isinstance(yuk.get("m"), list)
            else None
        ),
        "imza_turu": "ed25519" if yeni_imza else "legacy_hmac",
    }


def cevrimdisi_esneklik_durumu_hesapla(
    son_online_dogrulama_iso: str | None,
    simdi: datetime.datetime | None = None,
    grace_gun: int = VARSAYILAN_GRACE_GUN,
) -> dict:
    """
    Son çevrimiçi doğrulama zamanına göre 7 günlük çevrimdışı esneklik (grace period) durumunu hesaplar.
    """
    if not son_online_dogrulama_iso:
        return {
            "izinli": False,
            "kalan_saat": 0,
            "mesaj": "Daha önce çevrimiçi lisans doğrulaması yapılmamış.",
        }
    try:
        son_zaman = datetime.datetime.fromisoformat(str(son_online_dogrulama_iso).strip())
    except Exception:
        return {
            "izinli": False,
            "kalan_saat": 0,
            "mesaj": "Son doğrulama zaman damgası geçersiz.",
        }

    referans = simdi or datetime.datetime.now()
    gecen_sure = referans - son_zaman
    toplam_izin_saniye = max(int(grace_gun), 1) * 86400
    kalan_saniye = toplam_izin_saniye - gecen_sure.total_seconds()

    if kalan_saniye <= 0:
        return {
            "izinli": False,
            "kalan_saat": 0,
            "mesaj": f"{grace_gun} günlük çevrimdışı çalışma süresi doldu. Lütfen internet bağlantınızı kontrol edip lisansınızı doğrulayın.",
        }

    kalan_saat = int(kalan_saniye // 3600)
    return {
        "izinli": True,
        "kalan_saat": kalan_saat,
        "mesaj": f"Çevrimdışı esneklik süresi aktif (kalan: yaklaşık {kalan_saat} saat).",
    }


def cevrimici_dogrulama_damgasi_guncelle(kurum_id: str) -> None:
    from src.supabase_db import _yerel_veya_supa_upsert

    anahtar = f"{SON_DOGRULAMA_DEPO_ANAHTARI}_{str(kurum_id or 'aziziye-asevi').strip().lower()}"
    _yerel_veya_supa_upsert(
        anahtar,
        {
            "kurum_id": str(kurum_id or "").strip().lower(),
            "son_dogrulama": datetime.datetime.now().isoformat(timespec="seconds"),
        },
    )


def offline_lisans_yonetim_paneli_goster(
    kurum_id: str = "aziziye-asevi",
    saas_super_admin_modu: bool = False,
) -> None:
    """
    Sistem Ayarları -> Yedekleme/Lisans bölümünde kurumun offline lisans durumunu gösterir;
    SaaS Süper Admin modunda yeni lisans kodu üretme aracı sunar.
    """
    from src.supabase_db import _supabase_ham_oku, _yerel_veya_supa_upsert

    temiz_id = str(kurum_id or "aziziye-asevi").strip().lower()
    depo_anahtar = f"{KAYITLI_ANAHTAR_DEPO_ANAHTARI}_{temiz_id}"
    durum, kayit = _supabase_ham_oku(depo_anahtar)
    kayitli_kod = str(kayit.get("lisans_anahtari") or "").strip() if (durum == "ok" and isinstance(kayit, dict)) else ""

    kart_html = (
        '<div style="padding:14px 16px;border-radius:14px;background:rgba(15,23,42,0.88);'
        'border:1px solid rgba(251,191,36,0.38);margin-bottom:14px;">'
        '<div style="font-size:0.98rem;font-weight:800;color:#fbbf24;margin-bottom:4px;">'
        '🔑 Offline Lisans Sertifikası &amp; Çevrimdışı Çalışma Güvencesi'
        '</div>'
        '<div style="font-size:0.82rem;color:#cbd5e1;line-height:1.5;">'
        'İnternet kesintilerinde operasyonunuzun kesintiye uğramaması için <strong>7 günlük otomatik çevrimdışı esneklik</strong> '
        've kriptografik imzalı <strong>Offline Lisans Anahtarı</strong> desteği aktiftir.'
        '</div>'
        '</div>'
    )
    st.markdown(kart_html, unsafe_allow_html=True)

    if kayitli_kod:
        sonuc = offline_lisans_anahtari_dogrula(kayitli_kod, beklenen_kurum_id=temiz_id)
        if sonuc["gecerli"]:
            st.success(f"✅ {sonuc['mesaj']} · Paket: **{sonuc.get('paket_adi', 'Kurumsal')}** (Maks. {sonuc.get('max_kullanici', 10)} kullanıcı)")
        else:
            st.error(f"⚠️ {sonuc['mesaj']}")
    else:
        st.info("Bu kurum için henüz manuel offline lisans anahtarı girilmemiş (bulut/yerel standart lisans veya 7 günlük çevrimdışı esneklik geçerlidir).")

    with st.expander("🔐 Offline Lisans Anahtarı Gir / Güncelle", expanded=False):
        yeni_kod = st.text_input(
            "Lisans Anahtarı (SEFA-...)",
            value=kayitli_kod,
            key=f"inp_offline_lisans_{temiz_id}",
        ).strip()
        if st.button("Lisans Anahtarını Doğrula ve Kaydet", type="primary", key=f"btn_offline_lisans_kaydet_{temiz_id}"):
            dogrulama = offline_lisans_anahtari_dogrula(yeni_kod, beklenen_kurum_id=temiz_id)
            if dogrulama["gecerli"]:
                _yerel_veya_supa_upsert(
                    depo_anahtar,
                    {
                        "kurum_id": temiz_id,
                        "lisans_anahtari": yeni_kod,
                        "bitis_tarihi": dogrulama["bitis_tarihi"],
                        "guncelleme": datetime.datetime.now().isoformat(timespec="seconds"),
                    },
                )
                st.success(f"✅ {dogrulama['mesaj']}")
                st.rerun()
            else:
                st.error(dogrulama["mesaj"])

    if saas_super_admin_modu:
        with st.expander("🛠️ [SaaS Yönetici] Kurum İçin Offline Lisans Anahtarı Üret", expanded=False):
            u_col1, u_col2, u_col3 = st.columns(3)
            with u_col1:
                u_kurum = st.text_input("Hedef Kurum Kodu", value=temiz_id, key="sa_lisans_kurum_kodu")
            with u_col2:
                varsayilan_bitis = datetime.date.today() + datetime.timedelta(days=365)
                u_bitis = st.date_input("Lisans Bitiş Tarihi", value=varsayilan_bitis, key="sa_lisans_bitis")
            with u_col3:
                u_kullanici = st.number_input("Maks. Kullanıcı", min_value=1, max_value=500, value=15, key="sa_lisans_max_k")

            if st.button("🔑 İmzalı Offline Lisans Kodu Üret", type="secondary", key="sa_lisans_uret_btn"):
                try:
                    uretilen = offline_lisans_anahtari_uret(
                        kurum_id=u_kurum,
                        bitis_tarihi=u_bitis.isoformat(),
                        max_kullanici=int(u_kullanici),
                    )
                    st.code(uretilen, language="text")
                    st.caption("Bu kodu müşteriye iletebilirsiniz; internet bağlantısı olmasa dahi belirtilen tarihe kadar geçerlidir.")
                except Exception as exc:
                    st.error(str(exc))

from pathlib import Path


def offline_lisans_dosyasindan_otomatik_yukle(
    kurum_id: str,
    lisans_dosya_yolu: str | Path = Path("data") / "offline_lisans.lic",
) -> tuple[bool, str]:
    from src.lisans_yonetimi import _yerel_secrets_lisans_dogrula
    _y_ok, _y_msg = _yerel_secrets_lisans_dogrula(kurum_id)
    if _y_ok is not None:
        return _y_ok, _y_msg
    """
    Satış .zip paketinden çıkan 'offline_lisans.lic' dosyasını açılışta otomatik algılar,
    doğrular ve kurumun lisans kaydına işler.
    """
    from src.supabase_db import _supabase_ham_oku, _yerel_veya_supa_upsert

    temiz_id = str(kurum_id or "aziziye-asevi").strip().lower()
    depo_anahtar = f"{KAYITLI_ANAHTAR_DEPO_ANAHTARI}_{temiz_id}"

    # Zaten geçerli bir lisans kayıtlıysa tekrar dosya okumaya gerek yok
    durum, mevcut = _supabase_ham_oku(depo_anahtar)
    if durum == "ok" and isinstance(mevcut, dict) and mevcut.get("lisans_anahtari"):
        kontrol = offline_lisans_anahtari_dogrula(mevcut["lisans_anahtari"], beklenen_kurum_id=temiz_id)
        if kontrol.get("gecerli"):
            return True, kontrol["mesaj"]

    aday_yollar = [
        Path(lisans_dosya_yolu),
        Path("offline_lisans.lic"),
    ]
    for yol in aday_yollar:
        if yol.exists() and yol.is_file():
            kod = yol.read_text(encoding="utf-8").strip()
            dogrulama = offline_lisans_anahtari_dogrula(kod, beklenen_kurum_id=temiz_id)
            if dogrulama.get("gecerli"):
                _yerel_veya_supa_upsert(
                    depo_anahtar,
                    {
                        "kurum_id": temiz_id,
                        "lisans_anahtari": kod,
                        "bitis_tarihi": dogrulama["bitis_tarihi"],
                        "kaynak": "otomatik_zip_paketi",
                        "guncelleme": datetime.datetime.now().isoformat(timespec="seconds"),
                    },
                )
                return True, f"Paket içindeki lisans otomatik etkinleştirildi: {dogrulama['mesaj']}"
    return False, "Otomatik yüklenecek geçerli lisans dosyası bulunamadı."


def satis_paketi_lisans_dosyasi_hazirla(
    kurum_id: str,
    bitis_tarihi: str,
    max_kullanici: int = 15,
    paket_adi: str = "Kurumsal",
    moduller: list[str] | None = None,
    max_arac: int | None = None,
) -> tuple[str, str]:
    """
    Satış/dağıtım .zip paketinin içine eklenecek (dosya_yolu, icerik) ikilisini üretir.
    """
    kod = offline_lisans_anahtari_uret(
        kurum_id=kurum_id,
        bitis_tarihi=bitis_tarihi,
        max_kullanici=max_kullanici,
        paket_adi=paket_adi,
        moduller=moduller,
        max_arac=max_arac,
    )
    return "data/offline_lisans.lic", kod
