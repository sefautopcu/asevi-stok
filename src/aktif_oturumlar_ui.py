# src/aktif_oturumlar_ui.py
import datetime
import time
from typing import Any, Callable, Dict, List, Optional, Tuple

import pandas as pd


def _zaman_formatla(deger: Any) -> str:
    if deger is None or deger == "":
        return "-"
    try:
        ts = float(deger)
        if ts > 0:
            return datetime.datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M:%S")
    except (TypeError, ValueError):
        pass
    metin = str(deger).strip()
    if not metin:
        return "-"
    try:
        dt = datetime.datetime.fromisoformat(metin.replace("Z", "+00:00"))
        if dt.tzinfo is not None:
            dt = dt.astimezone()
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    except ValueError:
        return metin


def _rol_bul(
    kullanici_adi: str,
    kurum_id: str,
    kayit: Dict[str, Any],
    kullanicilar_sozluk: Optional[Dict[str, Any]] = None,
) -> str:
    if kayit.get("rol"):
        return str(kayit["rol"])
    if isinstance(kullanicilar_sozluk, dict):
        u_bilgi = kullanicilar_sozluk.get(kullanici_adi)
        if not isinstance(u_bilgi, dict):
            u_bilgi = next(
                (
                    v
                    for k, v in kullanicilar_sozluk.items()
                    if str(k).strip().lower() == str(kullanici_adi).strip().lower()
                ),
                {},
            )
        if isinstance(u_bilgi, dict) and (u_bilgi.get("rol") or u_bilgi.get("tip")):
            return str(u_bilgi.get("rol") or u_bilgi.get("tip"))
    if str(kullanici_adi).strip().lower() == "admin":
        return "admin"
    return "kurum_kullanicisi" if kurum_id else "kullanici"


def _rest_giris_kayitlarini_cek(
    supabase_url: str,
    basliklar_fn: Optional[Callable[[Optional[Dict[str, str]]], Dict[str, str]]],
    requests_mod: Any,
) -> List[Dict[str, Any]]:
    if not supabase_url or not callable(basliklar_fn) or requests_mod is None:
        return []
    for order_kolon in ("zaman.desc", "id.desc"):
        try:
            r = requests_mod.get(
                f"{supabase_url}/rest/v1/giris_kayitlari",
                headers=basliklar_fn(None),
                params={"select": "*", "order": order_kolon, "limit": "200"},
                timeout=8,
            )
            if r.status_code == 200 and isinstance(r.json(), list):
                return r.json()
        except Exception:
            continue
    return []


def aktif_oturumlari_listele_hazirla(
    aktif_oturumlar_raw: Any,
    mevcut_token_hash: str = "",
    kullanicilar_sozluk: Optional[Dict[str, Any]] = None,
    giris_kayitlari: Optional[List[Dict[str, Any]]] = None,
    simdi_ts: Optional[float] = None,
) -> List[Dict[str, Any]]:
    """
    Veritabanındaki `aktif_oturumlar` sözlüğünden gerçek aktif oturumları derler.
    Sahte/uydurma kayıt üretmez; süresi dolmuş kayıtları aktif saymaz.
    """
    if not isinstance(aktif_oturumlar_raw, dict) or not aktif_oturumlar_raw:
        return []

    now = float(simdi_ts if simdi_ts is not None else time.time())
    giris_log_listesi = giris_kayitlari if isinstance(giris_kayitlari, list) else []
    satirlar: List[Dict[str, Any]] = []

    for token_hash, ham_kayit in aktif_oturumlar_raw.items():
        if not isinstance(ham_kayit, dict):
            continue
        k_adi = str(ham_kayit.get("kullanici") or ham_kayit.get("kullanici_adi") or "").strip()
        if not k_adi:
            continue

        bitis_raw = ham_kayit.get("bitis")
        if bitis_raw is not None and bitis_raw != "":
            try:
                if float(bitis_raw) <= now:
                    continue
            except (TypeError, ValueError):
                pass

        kurum_kodu = str(ham_kayit.get("kurum_id") or ham_kayit.get("kurum") or "aziziye-asevi").strip()
        ip_bilgisi = str(
            ham_kayit.get("ip")
            or ham_kayit.get("istemci_ip")
            or ham_kayit.get("ip_adresi")
            or ""
        ).strip()

        giris_zamani_raw = (
            ham_kayit.get("giris_zamani")
            or ham_kayit.get("olusturulma")
            or ham_kayit.get("baslangic")
        )

        eslesen_log = next(
            (
                g
                for g in giris_log_listesi
                if isinstance(g, dict)
                and str(g.get("kullanici") or g.get("kullanici_adi") or "").strip().lower()
                == k_adi.lower()
            ),
            None,
        )
        if isinstance(eslesen_log, dict):
            if not giris_zamani_raw:
                giris_zamani_raw = (
                    eslesen_log.get("zaman")
                    or eslesen_log.get("tarih")
                    or eslesen_log.get("created_at")
                )
            if not ip_bilgisi:
                ip_bilgisi = str(eslesen_log.get("ip") or "").strip()

        if not ip_bilgisi:
            ip_bilgisi = "-"

        son_etkinlik_raw = (
            ham_kayit.get("son_etkinlik")
            or ham_kayit.get("son_islem")
            or giris_zamani_raw
        )

        t_hash_str = str(token_hash or "").strip()
        kendi_oturumu_mu = bool(mevcut_token_hash) and (t_hash_str == str(mevcut_token_hash).strip())
        rol_adi = _rol_bul(k_adi, kurum_kodu, ham_kayit, kullanicilar_sozluk)

        satirlar.append(
            {
                "token_hash": t_hash_str,
                "token_ozeti": f"{t_hash_str[:12]}..." if len(t_hash_str) > 12 else (t_hash_str or "-"),
                "kullanici_adi": k_adi,
                "kurum_kodu": kurum_kodu,
                "rol": rol_adi,
                "giris_zamani": _zaman_formatla(giris_zamani_raw),
                "son_etkinlik": _zaman_formatla(son_etkinlik_raw),
                "bitis_suresi": _zaman_formatla(bitis_raw),
                "ip_bilgisi": ip_bilgisi,
                "kendi_oturumu": kendi_oturumu_mu,
            }
        )

    return satirlar


def secili_oturumlari_kapat(
    aktif_oturumlar_raw: Any,
    hedef_token_hashler: List[str],
    kaydet_fn: Callable[[Dict[str, Any]], Tuple[bool, str]],
) -> Tuple[bool, str, int]:
    """Veritabanındaki `aktif_oturumlar` kaydından seçili token hash'lerini siler."""
    if not isinstance(aktif_oturumlar_raw, dict):
        return False, "Aktif oturum verisi sözlük formatında değil.", 0

    hedef_set = {str(h).strip() for h in (hedef_token_hashler or []) if str(h).strip()}
    if not hedef_set:
        return False, "Kapatılacak oturum seçilmedi.", 0

    yeni_sozluk = {k: v for k, v in aktif_oturumlar_raw.items() if str(k).strip() not in hedef_set}
    silinen_adet = len(aktif_oturumlar_raw) - len(yeni_sozluk)
    if silinen_adet <= 0:
        return False, "Seçili oturum kaydı bulunamadı (zaten kapatılmış olabilir).", 0

    ok, msg = kaydet_fn(yeni_sozluk)
    if not ok:
        return False, f"Oturum silinemedi: {msg}", 0
    return True, f"{silinen_adet} aktif oturum kapatıldı.", silinen_adet


def kullanici_oturumlarini_toplu_kapat(
    aktif_oturumlar_raw: Any,
    kullanici_adi: str,
    kaydet_fn: Callable[[Dict[str, Any]], Tuple[bool, str]],
    kurum_kodu: Optional[str] = None,
) -> Tuple[bool, str, int]:
    """Belirtilen kullanıcının (ve istenirse kurumun) tüm aktif oturumlarını `aktif_oturumlar` üzerinden siler."""
    if not isinstance(aktif_oturumlar_raw, dict):
        return False, "Aktif oturum verisi sözlük formatında değil.", 0

    hedef_k = str(kullanici_adi or "").strip().lower()
    if not hedef_k:
        return False, "Geçerli bir kullanıcı adı seçilmedi.", 0

    hedef_kurum = str(kurum_kodu or "").strip().lower()
    yeni_sozluk: Dict[str, Any] = {}
    silinen_adet = 0

    for t_hash, kayit in aktif_oturumlar_raw.items():
        if not isinstance(kayit, dict):
            yeni_sozluk[t_hash] = kayit
            continue
        k_val = str(kayit.get("kullanici") or kayit.get("kullanici_adi") or "").strip().lower()
        kurum_val = str(kayit.get("kurum_id") or kayit.get("kurum") or "").strip().lower()
        kurum_uyusuyor = (not hedef_kurum) or (kurum_val == hedef_kurum)
        if k_val == hedef_k and kurum_uyusuyor:
            silinen_adet += 1
        else:
            yeni_sozluk[t_hash] = kayit

    if silinen_adet <= 0:
        return False, f"'{kullanici_adi}' kullanıcısına ait kapatılacak aktif oturum bulunamadı.", 0

    ok, msg = kaydet_fn(yeni_sozluk)
    if not ok:
        return False, f"Kullanıcı oturumları kapatılamadı: {msg}", 0
    return True, f"'{kullanici_adi}' kullanıcısına ait {silinen_adet} oturum kapatıldı.", silinen_adet


def aktif_oturumlar_sekmesini_goster(
    sekme: Any,
    st: Any,
    ham_oku_fn: Callable[[str], Tuple[str, Any]],
    kaydet_fn: Callable[[str, Any, bool], Any],
    token_hash_fn: Callable[[str], str],
    giris_logla_fn: Optional[Callable[[str, str], Any]] = None,
    supabase_url: str = "",
    basliklar_fn: Optional[Callable[[Optional[Dict[str, str]]], Dict[str, str]]] = None,
    requests_mod: Any = None,
) -> None:
    """Kullanıcı Ayarları / Güvenlik içinde gerçek aktif oturum ve logout yönetim sekmesini çizer."""
    with sekme:
        st.subheader("🛡️ Aktif Oturumlar & Uzaktan Logout Yönetimi")
        st.caption(
            "Veritabanındaki `aktif_oturumlar` ve `giris_kayitlari` kayıtlarından okunan gerçek oturumları görüntüler "
            "ve seçili oturumları veya kullanıcı oturumlarını anında sonlandırır."
        )

        mevcut_token = str(st.session_state.get("oturum_token") or "")
        mevcut_hash = token_hash_fn(mevcut_token) if mevcut_token else ""
        aktif_kullanici = str(st.session_state.get("aktif_kullanici") or "")

        durum, ham_oturumlar = ham_oku_fn("aktif_oturumlar")
        if durum == "hata":
            st.error(f"Aktif oturumlar veritabanından okunamadı: {ham_oturumlar}")
            return

        if not supabase_url or not callable(basliklar_fn) or requests_mod is None:
            try:
                from src.supabase_db import SUPABASE_URL as _sb_url, _supa_basliklar as _sb_hdrs
                import requests as _req
                supabase_url = supabase_url or _sb_url
                basliklar_fn = basliklar_fn or _sb_hdrs
                requests_mod = requests_mod or _req
            except Exception:
                pass

        giris_kayitlari = _rest_giris_kayitlarini_cek(supabase_url, basliklar_fn, requests_mod)

        kullanicilar_sozluk = st.session_state.get("kullanicilar")
        satirlar = aktif_oturumlari_listele_hazirla(
            aktif_oturumlar_raw=ham_oturumlar if isinstance(ham_oturumlar, dict) else {},
            mevcut_token_hash=mevcut_hash,
            kullanicilar_sozluk=kullanicilar_sozluk if isinstance(kullanicilar_sozluk, dict) else {},
            giris_kayitlari=giris_kayitlari,
        )

        if not satirlar:
            st.info(
                "Şu anda veritabanında (`aktif_oturumlar`) kayıtlı ve süresi dolmamış aktif oturum bulunmuyor."
            )
            return

        tablo_verisi = [
            {
                "Oturum": "🟢 Mevcut Oturumunuz" if s["kendi_oturumu"] else "🔵 Aktif Oturum",
                "Kullanıcı Adı": s["kullanici_adi"],
                "Kurum Kodu": s["kurum_kodu"],
                "Rol": s["rol"],
                "Giriş Zamanı": s["giris_zamani"],
                "Son Etkinlik": s["son_etkinlik"],
                "Bitiş Süresi": s["bitis_suresi"],
                "IP Bilgisi": s["ip_bilgisi"],
                "Token Hash Özeti": s["token_ozeti"],
            }
            for s in satirlar
        ]
        st.dataframe(pd.DataFrame(tablo_verisi), use_container_width=True, hide_index=True)

        def _aktif_oturumlari_yaz(yeni_dict: Dict[str, Any]) -> Tuple[bool, str]:
            try:
                kaydet_fn("aktif_oturumlar", yeni_dict, True)
                return True, "OK"
            except Exception as exc:
                return False, str(exc)

        st.markdown("---")
        col_tek, col_toplu = st.columns(2)

        with col_tek:
            st.markdown("#### Seçili Oturumu Kapat")
            secenek_haritasi = {
                s["token_hash"]: (
                    f"{'⚠️ [KENDİ OTURUMUNUZ] ' if s['kendi_oturumu'] else ''}"
                    f"{s['kullanici_adi']} ({s['kurum_kodu']}) · {s['token_ozeti']} · IP: {s['ip_bilgisi']}"
                )
                for s in satirlar
            }
            secili_hash = st.selectbox(
                "Kapatılacak Oturum",
                options=list(secenek_haritasi.keys()),
                format_func=lambda h: secenek_haritasi.get(h, h),
                key="aktif_oturum_secili_hash",
            )
            kendi_secildi = bool(mevcut_hash) and (secili_hash == mevcut_hash)
            kendi_onay = True
            if kendi_secildi:
                st.warning(
                    "⚠️ **Kendi Aktif Oturumunuz Seçildi:** Bu oturumu kapatırsanız `aktif_oturumlar` kaydınız "
                    "silinir ve bir sonraki doğrulamada/istekte **anında oturumdan düşer**, giriş ekranına yönlendirilirsiniz."
                )
                kendi_onay = st.checkbox(
                    "Kendi aktif oturumumu kapatacağımı ve sistemden düşeceğimi anlıyorum.",
                    key="kendi_oturum_kapat_onay",
                )

            if st.button("🚪 Seçili Oturumu Kapat", type="primary", key="btn_secili_oturum_kapat"):
                if kendi_secildi and not kendi_onay:
                    st.error("Kendi oturumunuzu kapatmak için önce uyarı onay kutusunu işaretleyin.")
                else:
                    ok, msg, _ = secili_oturumlari_kapat(
                        ham_oturumlar if isinstance(ham_oturumlar, dict) else {},
                        [secili_hash],
                        _aktif_oturumlari_yaz,
                    )
                    if ok:
                        if callable(giris_logla_fn):
                            giris_logla_fn(aktif_kullanici or "admin", f"oturum kapatıldı ({secili_hash[:12]}...)")
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)

        with col_toplu:
            st.markdown("#### Kullanıcının Tüm Oturumlarını Kapat")
            kullanici_listesi = sorted({s["kullanici_adi"] for s in satirlar if s.get("kullanici_adi")})
            secili_kullanici = st.selectbox(
                "Kullanıcı Seçin",
                options=kullanici_listesi,
                key="aktif_oturum_toplu_kullanici",
            )
            kendi_kullanici_etkileniyor = (
                bool(aktif_kullanici)
                and str(secili_kullanici).strip().lower() == aktif_kullanici.strip().lower()
            )
            toplu_kendi_onay = True
            if kendi_kullanici_etkileniyor:
                st.warning(
                    "⚠️ **Kendi Hesabınız Seçildi:** Bu kullanıcının tüm oturumlarını kapatmak kendi mevcut "
                    "oturumunuzu da sonlandırır ve bir sonraki doğrulamada sistemden düşmenize neden olur."
                )
                toplu_kendi_onay = st.checkbox(
                    "Kendi oturumumun da kapanacağını ve giriş ekranına düşeceğimi onaylıyorum.",
                    key="toplu_kendi_oturum_kapat_onay",
                )

            if st.button("🛑 Kullanıcının Tüm Oturumlarını Kapat", key="btn_kullanici_tum_oturum_kapat"):
                if kendi_kullanici_etkileniyor and not toplu_kendi_onay:
                    st.error("Kendi hesabınızın oturumlarını kapatmak için önce onay kutusunu işaretleyin.")
                else:
                    ok, msg, _ = kullanici_oturumlarini_toplu_kapat(
                        ham_oturumlar if isinstance(ham_oturumlar, dict) else {},
                        secili_kullanici,
                        _aktif_oturumlari_yaz,
                    )
                    if ok:
                        if callable(giris_logla_fn):
                            giris_logla_fn(
                                aktif_kullanici or "admin",
                                f"kullanıcının tüm oturumları kapatıldı ({secili_kullanici})",
                            )
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)
