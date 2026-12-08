import datetime
import html
import re
import streamlit as st

KURUM_AYAR_ANAHTAR_ONEKI = "kurum_kimlik_"


def _kurum_kimlik_anahtari(kurum_id: str) -> str:
    temiz = str(kurum_id or "aziziye-asevi").strip().lower() or "aziziye-asevi"
    return f"{KURUM_AYAR_ANAHTAR_ONEKI}{temiz}"


def kurum_kimlik_bilgisi_getir(kurum_id: str = "aziziye-asevi") -> dict:
    """
    Belirtilen kurumun kayıtlı kimlik/iletişim/KVKK bilgilerini yerel veya bulut veritabanından okur.
    """
    from src.supabase_db import _supabase_ham_oku

    anahtar = _kurum_kimlik_anahtari(kurum_id)
    durum, veri = _supabase_ham_oku(anahtar)
    if durum == "ok" and isinstance(veri, dict):
        return veri
    return {}


def kurum_kimlik_bilgisi_kaydet(
    kurum_id: str,
    kurum_adi: str,
    il_ilce: str = "",
    adres: str = "",
    telefon: str = "",
    eposta: str = "",
    vergi_bilgi: str = "",
    gunluk_kapasite: int = 500,
    kurulum_tamamlandi: bool = True,
) -> tuple[bool, str, dict]:
    """
    Kurum kimlik bilgilerini doğrular ve veritabanına kaydeder.
    """
    temiz_id = str(kurum_id or "aziziye-asevi").strip().lower() or "aziziye-asevi"
    temiz_ad = str(kurum_adi or "").strip()
    if len(temiz_ad) < 3:
        return False, "Kurum / Aşevi unvanı en az 3 karakter olmalıdır.", {}

    temiz_eposta = str(eposta or "").strip()
    if temiz_eposta and not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", temiz_eposta):
        return False, "Lütfen geçerli bir kurumsal e-posta adresi girin.", {}

    kayit = {
        "kurum_id": temiz_id,
        "kurum_adi": temiz_ad,
        "il_ilce": str(il_ilce or "").strip(),
        "adres": str(adres or "").strip(),
        "telefon": str(telefon or "").strip(),
        "eposta": temiz_eposta,
        "vergi_bilgi": str(vergi_bilgi or "").strip(),
        "gunluk_kapasite": max(int(gunluk_kapasite or 0), 0),
        "kurulum_tamamlandi": bool(kurulum_tamamlandi),
        "guncelleme_zamani": datetime.datetime.now().isoformat(timespec="seconds"),
    }

    from src.supabase_db import _yerel_veya_supa_upsert

    _yerel_veya_supa_upsert(_kurum_kimlik_anahtari(temiz_id), kayit)
    return True, f"'{temiz_ad}' kurum kimlik ve KVKK bilgileri kaydedildi.", kayit


def ilk_kurulum_gerekli_mi(kurum_id: str = "aziziye-asevi", mevcut_veri_var_mi: bool = False) -> bool:
    """
    Yalnızca sıfır kurulumlarda (hem kurum kimliği kaydedilmemiş hem de sistemde mevcut operasyonel veri yoksa) True döner.
    Mevcut çalışan kurulumları kesintiye uğratmaz.
    """
    if mevcut_veri_var_mi:
        return False
    kayit = kurum_kimlik_bilgisi_getir(kurum_id)
    return not bool(kayit.get("kurulum_tamamlandi"))


def kurum_kimlik_ve_kurulum_formu_goster(
    kurum_id: str = "aziziye-asevi",
    varsayilan_kurum_adi: str = "",
    sihirbaz_modu: bool = False,
    anahtar_oneki: str = "kurum_form",
) -> None:
    """
    Hem ilk kurulum sihirbazı hem de Sistem Ayarları altındaki Kurum Kimliği düzenleme formu olarak çalışır.
    """
    mevcut = kurum_kimlik_bilgisi_getir(kurum_id)
    baslangic_ad = mevcut.get("kurum_adi") or varsayilan_kurum_adi or ""

    if sihirbaz_modu:
        banner_html = (
            '<div style="padding:18px 20px;border-radius:16px;background:linear-gradient(135deg,rgba(16,185,129,0.16),rgba(56,189,248,0.12));'
            'border:1px solid rgba(16,185,129,0.40);margin-bottom:16px;">'
            '<div style="font-size:0.78rem;font-weight:800;letter-spacing:0.08em;text-transform:uppercase;color:#34d399;margin-bottom:4px;">'
            '🚀 sefaasevi · İlk Kurulum Sihirbazı</div>'
            '<div style="font-size:1.15rem;font-weight:800;color:#f8fafc;margin-bottom:6px;">'
            'Kurum Kimliği &amp; KVKK Veri Sorumlusu Tanımlama</div>'
            '<div style="font-size:0.84rem;color:#cbd5e1;line-height:1.55;">'
            'Sistemi kullanmaya başlamadan önce kurumunuzun resmî bilgilerini tanımlayın. '
            'Girdiğiniz unvan ve iletişim bilgileri <strong>6698 sayılı KVKK Aydınlatma Metni</strong>, '
            'rapor başlıkları ve dağıtım fişlerine otomatik olarak işlenecektir.'
            '</div></div>'
        )
        st.markdown(banner_html, unsafe_allow_html=True)
    else:
        kart_html = (
            '<div style="padding:14px 16px;border-radius:14px;background:rgba(15,23,42,0.88);'
            'border:1px solid rgba(16,185,129,0.35);margin-bottom:14px;">'
            '<div style="font-size:0.98rem;font-weight:800;color:#34d399;margin-bottom:4px;">'
            '🏛️ Kurum Kimliği, İletişim &amp; KVKK Veri Sorumlusu Bilgileri</div>'
            '<div style="font-size:0.82rem;color:#cbd5e1;line-height:1.5;">'
            'Burada tanımlanan kurum unvanı, adres ve iletişim bilgileri KVKK Aydınlatma Metni ve '
            'Gizlilik Politikası pencerelerinde Veri Sorumlusu olarak otomatik görüntülenir.'
            '</div></div>'
        )
        st.markdown(kart_html, unsafe_allow_html=True)

    with st.form(key=f"{anahtar_oneki}_form"):
        c1, c2 = st.columns(2, gap="medium")
        with c1:
            f_ad = st.text_input(
                "Kurum / Vakıf / Aşevi Resmî Unvanı *",
                value=baslangic_ad,
                placeholder="Örn: Aziziye Sosyal Yardımlaşma ve Dayanışma Vakfı Aşevi",
            )
            f_il_ilce = st.text_input(
                "İl / İlçe",
                value=mevcut.get("il_ilce", ""),
                placeholder="Örn: Aziziye / Erzurum",
            )
            f_telefon = st.text_input(
                "Kurumsal Telefon",
                value=mevcut.get("telefon", ""),
                placeholder="Örn: 0442 XXX XX XX",
            )
        with c2:
            f_eposta = st.text_input(
                "Kurumsal E-Posta (KVKK Başvuru Kanalı)",
                value=mevcut.get("eposta", ""),
                placeholder="Örn: bilgi@kurumunuz.gov.tr",
            )
            f_vergi = st.text_input(
                "Vergi Dairesi / VKN veya Kütük No (Opsiyonel)",
                value=mevcut.get("vergi_bilgi", ""),
                placeholder="Örn: Aziziye VD / 1234567890",
            )
            f_kapasite = st.number_input(
                "Günlük Ortalama Porsiyon Kapasitesi",
                min_value=0,
                max_value=100000,
                value=int(mevcut.get("gunluk_kapasite") or 500),
                step=50,
            )

        f_adres = st.text_area(
            "Açık Kurum Adresi",
            value=mevcut.get("adres", ""),
            height=70,
            placeholder="Mahalle, Cadde/Sokak, Bina No, İlçe/İl",
        )

        buton_etiket = "✅ Kurulumu Tamamla ve Sisteme Geç" if sihirbaz_modu else "💾 Kurum Kimlik Bilgilerini Kaydet"
        gonderildi = st.form_submit_button(buton_etiket, type="primary", use_container_width=True)

        if gonderildi:
            ok, mesaj, kayit = kurum_kimlik_bilgisi_kaydet(
                kurum_id=kurum_id,
                kurum_adi=f_ad,
                il_ilce=f_il_ilce,
                adres=f_adres,
                telefon=f_telefon,
                eposta=f_eposta,
                vergi_bilgi=f_vergi,
                gunluk_kapasite=int(f_kapasite),
                kurulum_tamamlandi=True,
            )
            if ok:
                st.session_state["aktif_kurum_adi"] = kayit["kurum_adi"]
                st.success(f"✅ {mesaj}")
                st.rerun()
            else:
                st.error(mesaj)
