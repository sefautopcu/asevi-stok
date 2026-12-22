import html
import streamlit as st

YAZILIM_SAGLAYICI_UNVAN = "sefaasevi Kurumsal Aşevi ve Mutfak Yönetim Sistemleri"
YAZILIM_DESTEK_EPOSTA = "sefaunaltopcu@gmail.com"


def _aktif_kurum_bilgilerini_al(
    kurum_adi: str = "",
    kurum_kodu: str = "",
    kurum_kaydi: dict | None = None,
) -> dict:
    kod = (
        str(kurum_kodu or "").strip()
        or str(st.session_state.get("aktif_kurum_id") or "").strip()
        or "aziziye-asevi"
    )
    kayit = dict(kurum_kaydi) if isinstance(kurum_kaydi, dict) else {}
    try:
        from src.kurulum_sihirbazi import kurum_kimlik_bilgisi_getir

        sihirbaz_bilgi = kurum_kimlik_bilgisi_getir(kod) or {}
        if isinstance(sihirbaz_bilgi, dict):
            kayit = {**kayit, **{k: v for k, v in sihirbaz_bilgi.items() if v}}
    except Exception:
        pass

    ad = (
        str(kurum_adi or "").strip()
        or str(kayit.get("kurum_adi") or "").strip()
        or str(st.session_state.get("aktif_kurum_adi") or "").strip()
    )
    adres = str(kayit.get("adres") or kayit.get("il_ilce") or "").strip()
    eposta = str(
        kayit.get("yetkili_eposta") or kayit.get("eposta") or kayit.get("email") or ""
    ).strip()
    telefon = str(kayit.get("yetkili_telefon") or kayit.get("telefon") or "").strip()
    yetkili = str(kayit.get("yetkili_ad_soyad") or kayit.get("yetkili") or "").strip()
    vergi_bilgi = str(kayit.get("vergi_no") or kayit.get("vergi_bilgi") or "").strip()

    return {
        "oturum_acik": bool(st.session_state.get("oturum_aktif", False)),
        "kurum_adi": ad or "Lisanslı Kurum / Aşevi İşletmesi",
        "kurum_kodu": kod,
        "adres": adres,
        "eposta": eposta,
        "telefon": telefon,
        "yetkili": yetkili,
        "vergi_bilgi": vergi_bilgi,
    }


def _iletisim_dialog_goster(bilgi: dict) -> None:
    kurum_blok = ""
    if bilgi["oturum_acik"]:
        ek_detaylar = []
        if bilgi["adres"]:
            ek_detaylar.append(f"Adres / Bölge: <strong>{html.escape(bilgi['adres'])}</strong>")
        if bilgi["eposta"]:
            ek_detaylar.append(f"Kurum E-Posta: <strong>{html.escape(bilgi['eposta'])}</strong>")
        if bilgi["telefon"]:
            ek_detaylar.append(f"Kurum Telefon: <strong>{html.escape(bilgi['telefon'])}</strong>")
        detay_html = ("<br/>" + " · ".join(ek_detaylar)) if ek_detaylar else ""
        kurum_blok = (
            '<div style="margin-bottom:12px;padding:11px 13px;border-radius:10px;'
            'background:rgba(16,185,129,0.12);border:1px solid rgba(16,185,129,0.35);'
            'font-size:0.83rem;color:#e2e8f0;line-height:1.55;">'
            '<div style="font-weight:800;color:#34d399;margin-bottom:3px;">'
            'Aktif Lisanslı Kurum (Operasyonel Veri Sorumlusu)</div>'
            f'<div>Kurum Unvanı: <strong>{html.escape(bilgi["kurum_adi"])}</strong> '
            f'(Kod: <code>{html.escape(bilgi["kurum_kodu"])}</code>){detay_html}</div>'
            '</div>'
        )

    kart_html = (
        '<div style="padding:16px;border-radius:14px;background:rgba(15,23,42,0.96);'
        'border:1px solid rgba(251,191,36,0.42);line-height:1.6;">'
        '<div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:10px;">'
        '<span style="font-size:0.76rem;font-weight:800;letter-spacing:0.06em;text-transform:uppercase;color:#fbbf24;">'
        'sefaasevi Teknik Destek &amp; Lisans Hattı</span>'
        '<span style="font-size:0.74rem;color:#34d399;font-weight:700;">● Aktif</span>'
        '</div>'
        f'{kurum_blok}'
        '<div style="font-size:0.86rem;color:#e2e8f0;margin-bottom:12px;">'
        'Kurumsal lisanslama, yerel kurulum ve yedekleme desteği, demo erişim talepleri '
        've 6698 sayılı KVKK kapsamındaki başvurularınız için bizimle iletişime geçebilirsiniz:'
        '</div>'
        '<div style="padding:10px 12px;border-radius:10px;background:rgba(251,191,36,0.14);'
        'border:1px solid rgba(251,191,36,0.38);color:#fde68a;font-family:monospace;'
        'font-size:0.92rem;font-weight:700;text-align:center;">'
        f'{YAZILIM_DESTEK_EPOSTA}'
        '</div>'
        '</div>'
    )
    st.markdown(kart_html, unsafe_allow_html=True)


def _kvkk_dialog_goster(bilgi: dict) -> None:
    if bilgi["oturum_acik"]:
        detay_parcalari = []
        if bilgi.get("adres"):
            detay_parcalari.append(f"Adres/Bölge: {bilgi['adres']}")
        if bilgi.get("vergi_bilgi"):
            detay_parcalari.append(f"Vergi/Kurum No: {bilgi['vergi_bilgi']}")
        if bilgi.get("yetkili"):
            detay_parcalari.append(f"Yetkili: {bilgi['yetkili']}")
        if bilgi.get("eposta"):
            detay_parcalari.append(f"İletişim: {bilgi['eposta']}")
        ek_str = (" — " + " | ".join(detay_parcalari)) if detay_parcalari else ""
        kurum_tanitim = f"**{bilgi['kurum_adi']}** (`{bilgi['kurum_kodu']}`){ek_str}"        
    else:
        kurum_tanitim = (
            "Yazılımı lisanslayarak kendi yerel bilgisayarında veya yerel sunucusunda "
            "çalıştıran ilgili **Müşteri Kurum / Aşevi İşletmesi**"
        )

    st.markdown(
        f"""
### 6698 Sayılı Kişisel Verilerin Korunması Kanunu (KVKK) Aydınlatma Metni

Bu aydınlatma metni, **6698 sayılı Kişisel Verilerin Korunması Kanunu'nun ("KVKK") 10. maddesi** ile **Aydınlatma Yükümlülüğünün Yerine Getirilmesinde Uyulacak Usul ve Esaslar Hakkında Tebliğ** hükümleri uyarınca veri sahiplerini bilgilendirmek amacıyla hazırlanmıştır.

---

#### 1. Veri Sorumlusunun Kimliği ve Hukuki Rol Ayrımı
* **Aşevi ve Sosyal Yardım Operasyonları Bakımından Veri Sorumlusu:** {kurum_tanitim}.
  * Sistem içerisine kaydedilen **ihtiyaç sahipleri, hane bireyleri, personel, bağışçı, tedarikçi ve teslimat kayıtlarına** ait tüm kişisel veriler **müşteri kurumun kendi yerel bilgisayarında/sunucusunda** (`sefaasevi.sqlite` yerel veritabanı ve kurumun belirlediği yerel yedek dizini) saklanır.
  * Bu kişisel verilerin hangi amaçlarla ve hangi vasıtalarla işleneceğine karar veren **Veri Sorumlusu münhasıran ilgili müşteri kurumdur** (KVKK m.3/1-ı).
* **Yazılım Lisanslama ve Teknik Destek Süreçleri Bakımından Veri Sorumlusu:** **{YAZILIM_SAGLAYICI_UNVAN}** (`{YAZILIM_DESTEK_EPOSTA}`).
  * Yazılım sağlayıcı; müşteri kurumun kendi yerel ortamında tuttuğu ihtiyaç sahibi, personel veya operasyonel verilere **erişemez, görüntüleyemez ve kendi sunucularında barındırmaz**.
  * Yazılım sağlayıcı yalnızca abonelik/lisans yönetimi, teknik destek ve demo/teklif talepleri kapsamında kurum yetkilileri tarafından doğrudan paylaşılan iletişim verileri bakımından Veri Sorumlusu sıfatını taşır.

---

#### 2. İşlenen Kişisel Veri Kategorileri
* **Müşteri Kurum Yerel Ortamında İşlenen Veriler (Kurum Sorumluluğunda):**
  * *Kimlik ve İletişim Verileri:* İhtiyaç sahibi ve hane halkı ad-soyad, T.C. Kimlik / Hane Numarası, telefon numarası, açık adres ve bölge bilgisi.
  * *Sosyal Yardım ve Dağıtım Verileri:* Hane birey sayısı, günlük/haftalık sıcak yemek ve erzak teslimat kayıtları, rota teyit bilgileri (KVKK m.6 kapsamında hassasiyet arz eden yardım/durum kayıtları dahil).
  * *Personel ve Özlük Verileri:* Personel ad-soyad, T.C. Kimlik Numarası, görev unvanı, işe başlama tarihi, izin ve çalışma süresi kayıtları.
  * *PDKS (Personel Devam Kontrol) ve Mesai Verileri:* Dinamik QR kod, kişisel PIN veya personel kartı (RFID/NFC) ile oluşturulan giriş/çıkış tarih ve saatleri, okutma noktası, vardiya, fazla/eksik mesai, otomatik puantaj ve kurum tarafından tanımlanması halinde opsiyonel saatlik ücret / tahmini hak ediş verileri. **Sistemde yüz tanıma, parmak izi veya retina taraması gibi hiçbir biyometrik (KVKK m.6) veri işlenmemektedir.**
  * *İşlem Güvenliği Verileri:* Sistem kullanıcı hesapları, rol/yetki tanımları ve denetim izi (Audit Log) kayıtları.
* **Yazılım Sağlayıcı Tarafından İşlenen Veriler (Lisans & Destek Kapsamında):**
  * Kurum yetkilisinin Ad-Soyadı, Kurum/Firma Unvanı, Kurumsal E-Posta Adresi, Telefon Numarası ve lisans doğrulama kayıtları.

---

#### 3. Kişisel Verilerin İşlenme Amaçları ve Hukuki Sebepleri
Kişisel verileriniz KVKK'nın 5. ve 6. maddelerinde öngörülen işleme şartları dahilinde:
* **Sözleşmenin Kurulması ve İfası (KVKK m.5/2-c):** Yazılım lisansının tanımlanması, demo erişiminin sağlanması, aşevi yardım ve sıcak yemek dağıtım süreçlerinin yürütülmesi.
* **Hukuki Yükümlülüklerin Yerine Getirilmesi (KVKK m.5/2-ç):** Vakıf, dernek, belediye ve ilgili mevzuat kapsamındaki denetim, muhasebe, personel özlük ve sosyal yardım kayıt yükümlülüklerinin yerine getirilmesi.
* **İlgili Kişinin Temel Hak ve Özgürlüklerine Zarar Vermemek Kaydıyla Veri Sorumlusunun Meşru Menfaati (KVKK m.5/2-f):** Bilgi güvenliğinin sağlanması, yetkisiz erişimlerin önlenmesi, denetim izi tutulması ve teknik destek hizmetlerinin sunulması.

---

#### 4. Kişisel Verilerin Aktarılması
* Müşteri kurumun kendi yerel bilgisayarında/sunucusunda depolanan operasyonel kişisel veriler **yazılım sağlayıcıya veya yurt içi/yurt dışı üçüncü kişilere aktarılmaz**.
* Kişisel veriler yalnızca kanunen yetkili kamu kurum ve kuruluşlarının (mahkemeler, savcılıklar, mülki idare ve denetim mercileri) yasal talepleri halinde, ilgili veri sorumlusu kurum tarafından mevzuata uygun şekilde paylaşılabilir.

---

#### 5. Veri Toplama Yöntemi, Saklama Süresi ve Teknik Güvenlik Tedbirleri (KVKK m.12)
* **Toplama Yöntemi:** Veriler; sistem arayüzü formları, kurumsal içe aktarım dosyaları ve dijital iletişim kanalları üzerinden elektronik ortamda toplanır.
* **Teknik ve İdari Tedbirler:** Yerel veritabanında saklanan T.C. Kimlik/Hane No, telefon ve adres gibi hassas alanlar **Fernet (AES-128-CBC + HMAC-SHA256)** algoritması ile şifrelenir; rol tabanlı erişim denetimi, alan maskeleme ve geri alınabilir denetim izi uygulanır.
* **Saklama ve İmha:** Veriler, ilgili mevzuatta öngörülen zamanaşımı ve saklama süreleri boyunca yerel şifreli ortamda muhafaza edilir; sürenin dolması veya işleme amacının ortadan kalkması halinde ilgili veri sorumlusu tarafından silinir, yok edilir veya anonim hale getirilir.

---

#### 6. İlgili Kişinin KVKK Madde 11 Kapsamındaki Hakları ve Başvuru Usulü
KVKK'nın 11. maddesi uyarınca veri sahipleri; kişisel verilerinin işlenip işlenmediğini öğrenme, işlenmişse buna ilişkin bilgi talep etme, işlenme amacını ve amacına uygun kullanılıp kullanılmadığını öğrenme, aktarıldığı üçüncü kişileri bilme, eksik veya yanlış işlenmişse düzeltilmesini isteme, KVKK m.7 kapsamında silinmesini veya yok edilmesini isteme ve kanuna aykırı işleme nedeniyle zarara uğraması hâlinde zararın giderilmesini talep etme haklarına sahiptir.

**Veri Sorumlusuna Başvuru Usul ve Esasları Hakkında Tebliğ** uyarınca başvurularınızı:
* **Operasyonel Aşevi ve Sosyal Yardım Verileri İçin:** Doğrudan veriyi işleyen ilgili kurum/aşevi yönetimine yazılı olarak veya kurumun resmî iletişim kanalları üzerinden,
* **Yazılım Lisans ve Teknik Destek Kayıtları İçin:** `{YAZILIM_DESTEK_EPOSTA}` e-posta adresine kimliğinizi tevsik edici bilgilerle birlikte iletebilirsiniz.
        """
    )


def _gizlilik_dialog_goster(bilgi: dict) -> None:
    kurum_etiket = (
        f"**{bilgi['kurum_adi']}** (`{bilgi['kurum_kodu']}`)"
        if bilgi["oturum_acik"]
        else "lisanslı müşteri kurum"
    )
    st.markdown(
        f"""
### Gizlilik, Yerel Veri Egemenliği ve Bilgi Güvenliği Politikası

`sefaasevi` yazılımı **"Yerel Veri Egemenliği (Local-First Data Sovereignty)"** ve **"Tasarımla Gizlilik (Privacy by Design)"** ilkeleri doğrultusunda geliştirilmiştir.

---

#### 1. Yerel Bilgisayar / Sunucu Depolama Mimarisi
* **Tam Veri Sahipliği:** Aktif kurum ({kurum_etiket}) tarafından sisteme girilen tüm stok, fatura, yemek üretimi, ihtiyaç sahibi, personel ve dağıtım verileri **müşteri kurumun kendi yerel bilgisayarındaki/sunucusundaki SQLite veritabanında (`sefaasevi.sqlite`)** ve yerel yedek klasöründe tutulur.
* **Yazılım Sağlayıcı Erişimsizliği:** `{YAZILIM_SAGLAYICI_UNVAN}`, müşteri kurumun yerel veritabanı dosyasına veya yedeklerine uzaktan erişim yetkisine sahip değildir. Kurum dilerse sistemi tamamen yerel ağ/çevrimdışı ortamda çalıştırabilir.
* **Yedekleme ve Fiziksel Güvenlik Sorumluluğu:** Yerel veritabanı dosyasının ve şifreleme anahtarının (`FERNET_KEY`) fiziksel güvenliği, harici yedeklenmesi ve erişim kontrolü ilgili kurumun sistem yöneticisi sorumluluğundadır.

---

#### 2. Kriptografik Koruma ve Alan Maskeleme
* **Uçtan Uca Alan Şifreleme:** T.C. Kimlik / Hane Numarası, telefon numarası ve açık adres gibi hassas kişisel veriler, veritabanına yazılmadan önce kuruma özel üretilen **Fernet (AES-128-CBC + HMAC-SHA256)** anahtarı ile şifrelenir; anahtar olmadan veritabanı dosyası açılsa dahi okunamaz.
* **Rol Tabanlı Erişim ve Alan Maskeleme:** Kurum yöneticisi, personel hesapları için sayfa kısıtlamaları, salt okunur mod ve hassas sütun maskeleme (`🔒 Gizli`) kuralları tanımlayabilir.

---

#### 3. Oturum Güvenliği, Çerezler ve Denetim İzi
* **Zorunlu Oturum Belirteçleri:** Sistem yalnızca kullanıcı oturumunun doğrulanması, arayüz tercihi ve kaba kuvvet (brute-force) saldırılarına karşı hız sınırlama güvenliği amacıyla zorunlu teknik oturum belirteçleri kullanır; reklam veya üçüncü taraf izleme çerezi kullanmaz.
* **Biyometrik Veri Bulunmaması:** PDKS süreçleri QR kod, PIN ve isteğe bağlı personel kartı (RFID/NFC) yöntemleriyle yürütülür; hiçbir biyometrik veri (parmak izi, yüz tanıma vb.) toplanmaz.
* **Denetim İzi (Audit Log):** Kritik veri ekleme, güncelleme ve silme işlemleri kullanıcı, zaman damgası ve işlem detayıyla kayıt altına alınır.
* **Canlı Demo Ortamı:** Demo erişim kodu ile başlatılan tanıtım oturumlarında yapılan hiçbir işlem kalıcı veritabanına yazılmaz; oturum sonlandığında geçici bellek tamamen temizlenir.
        """
    )


def hukuk_buton_bari_goster(
    anahtar_oneki: str,
    kurum_adi: str = "",
    kurum_kodu: str = "",
    kurum_kaydi: dict | None = None,
) -> None:
    bilgi = _aktif_kurum_bilgilerini_al(
        kurum_adi=kurum_adi,
        kurum_kodu=kurum_kodu,
        kurum_kaydi=kurum_kaydi,
    )

    @st.dialog("✉️ Kurumsal İletişim & Teknik Destek", width="small")
    def _dlg_iletisim():
        _iletisim_dialog_goster(bilgi)

    @st.dialog("📜 6698 Sayılı KVKK Aydınlatma Metni", width="large")
    def _dlg_kvkk():
        _kvkk_dialog_goster(bilgi)

    @st.dialog("🛡️ Gizlilik ve Yerel Veri Güvenliği Politikası", width="large")
    def _dlg_gizlilik():
        _gizlilik_dialog_goster(bilgi)

    @st.dialog("📄 Yazılım Lisans ve Kullanım Koşulları (EULA)", width="large")
    def _dlg_kullanim():
        kurum_unvan = html.escape(bilgi["kurum_adi"]) if bilgi["oturum_acik"] else "Lisans Sahibi Kurum"
        st.markdown(
            f"""
### Kurumsal Yazılım Lisans ve Kullanım Koşulları

Bu kullanım koşulları, **{YAZILIM_SAGLAYICI_UNVAN}** ile **{kurum_unvan}** arasında `sefaasevi` yazılımının kullanımına ilişkin temel hak ve yükümlülükleri düzenler.

1. **Lisans Kapsamı ve Mülkiyet:** Yazılımın kaynak kodu, derlenmiş modülleri, arayüz tasarımı ve algoritmaları `{YAZILIM_SAGLAYICI_UNVAN}` mülkiyetindedir. Müşteri kuruma, lisans süresi ve kullanıcı/araç limitleri dahilinde münhasır olmayan kullanım hakkı tanınır.
2. **Kopyalama ve Tersine Mühendislik Yasağı:** Yazılım dosyalarının izinsiz çoğaltılması, başka kurumlara devredilmesi, lisans doğrulama mekanizmalarına müdahale edilmesi veya kaynak kodunun elde edilmeye çalışılması yasaktır.
3. **Veri Sorumluluğu ve Yedekleme:** Yerel veritabanında tutulan operasyonel kayıtların doğruluğu ve düzenli harici yedeklerinin alınması lisans sahibi kurumun sorumluluğundadır.
4. **Sürüm Güncellemeleri ve Teknik Destek:** Aktif lisans süresi boyunca kritik güvenlik güncellemeleri ve teknik destek `{YAZILIM_DESTEK_EPOSTA}` üzerinden sağlanır.
            """
        )

    st.markdown(
        """
        <style>
        /* Hukuk & Bilgi Kartları (2x2 Kurumsal Koyu Tema + Hover Efekti) */
        div[data-testid="stButton"] > button[kind="secondary"] {
            background: linear-gradient(145deg, rgba(11, 18, 34, 0.94), rgba(6, 10, 20, 0.98)) !important;
            border: 1px solid rgba(56, 189, 248, 0.22) !important;
            border-radius: 14px !important;
            padding: 14px 18px !important;
            min-height: 76px !important;
            height: auto !important;
            text-align: left !important;
            justify-content: flex-start !important;
            align-items: flex-start !important;
            box-shadow: 0 4px 16px rgba(0, 0, 0, 0.35) !important;
            transition: all 0.24s cubic-bezier(0.22, 1, 0.36, 1) !important;
            position: relative !important;
            overflow: hidden !important;
        }
        div[data-testid="stButton"] > button[kind="secondary"] p {
            font-size: 0.90rem !important;
            font-weight: 700 !important;
            color: #f1f5f9 !important;
            line-height: 1.45 !important;
            white-space: pre-line !important;
            text-align: left !important;
            margin: 0 !important;
        }
        div[data-testid="stButton"] > button[kind="secondary"]:hover {
            transform: translateY(-3px) !important;
            background: linear-gradient(145deg, rgba(16, 28, 52, 0.98), rgba(10, 18, 36, 0.99)) !important;
            border-color: rgba(251, 191, 36, 0.58) !important;
            box-shadow: 0 10px 26px rgba(2, 6, 23, 0.65), 0 0 18px rgba(251, 191, 36, 0.14) !important;
        }
        div[data-testid="stButton"] > button[kind="secondary"]:hover p {
            color: #fde68a !important;
        }
        div[data-testid="stButton"] > button[kind="secondary"]:active {
            transform: translateY(0px) scale(0.99) !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    ust_sol, ust_sag = st.columns(2, gap="medium")
    with ust_sol:
        if st.button(
            "📜 6698 Sayılı KVKK Aydınlatma Metni\nVeri sorumlusu kimliği, işleme amaçları ve yasal haklarınız →",
            use_container_width=True,
            type="secondary",
            key=f"{anahtar_oneki}_kvkk",
        ):
            _dlg_kvkk()
    with ust_sag:
        if st.button(
            "🛡️ Gizlilik & Yerel Veri Güvenliği\nFernet şifreleme, yerel veritabanı ve veri egemenliği →",
            use_container_width=True,
            type="secondary",
            key=f"{anahtar_oneki}_gizlilik",
        ):
            _dlg_gizlilik()

    alt_sol, alt_sag = st.columns(2, gap="medium")
    with alt_sol:
        if st.button(
            "📄 Yazılım Lisans & Kullanım Koşulları\nKurumsal EULA kapsamı, telif ve güncelleme şartları →",
            use_container_width=True,
            type="secondary",
            key=f"{anahtar_oneki}_kosullar",
        ):
            _dlg_kullanim()
    with alt_sag:
        if st.button(
            "✉️ İletişim & Teknik Destek Hattı\nKurulum, lisans yenileme ve KVKK başvuru kanalları →",
            use_container_width=True,
            type="secondary",
            key=f"{anahtar_oneki}_iletisim",
        ):
            _dlg_iletisim()            

def ana_ekran_hukuk_footer_goster(
    kurum_adi: str = "",
    kurum_kodu: str = "",
    kurum_kaydi: dict | None = None,
) -> None:
    bilgi = _aktif_kurum_bilgilerini_al(
        kurum_adi=kurum_adi,
        kurum_kodu=kurum_kodu,
        kurum_kaydi=kurum_kaydi,
    )
    st.markdown("<div style='margin-top: 32px;'></div>", unsafe_allow_html=True)
    footer_html = (
        '<div style="padding:12px 16px;border-radius:14px;background:rgba(15,23,42,0.55);'
        'border:1px solid rgba(148,163,184,0.18);display:flex;align-items:center;'
        'justify-content:space-between;flex-wrap:wrap;gap:8px;margin-bottom:10px;">'
        '<div style="font-size:0.78rem;color:#94a3b8;">'
        f'🔒 <strong style="color:#e2e8f0;">{html.escape(bilgi["kurum_adi"])}</strong> · '
        'Operasyonel veriler yerel ortamda şifreli olarak saklanır.'
        '</div>'
        '<div style="font-size:0.74rem;color:#64748b;">'
        '6698 Sayılı KVKK &amp; Yerel Veri Egemenliği Uyumlu'
        '</div>'
        '</div>'
    )
    st.markdown(footer_html, unsafe_allow_html=True)
    hukuk_buton_bari_goster(
        anahtar_oneki="ana_footer",
        kurum_adi=kurum_adi,
        kurum_kodu=kurum_kodu,
        kurum_kaydi=kurum_kaydi,
    )
