<div align="center">

# 🍲 Aziziye Aşevi (`sefaasevi`) | Kurumsal Yönetim & Analiz Sistemi

**Aşevi operasyonlarını tek bir merkezden; uçtan uca şifreli, hızlı, analitik ve modern bir koyu arayüzle yönetin.**

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.40%2B-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://streamlit.io/)
[![Supabase](https://img.shields.io/badge/Supabase-PostgreSQL-3ECF8E?style=for-the-badge&logo=supabase&logoColor=white)](https://supabase.com/)
[![Security](https://img.shields.io/badge/Encryption-Fernet%20AES--128-0F172A?style=for-the-badge&logo=shield&logoColor=38BDF8)]()
[![License](https://img.shields.io/badge/License-Apache%202.0-F59E0B?style=for-the-badge)]()

[Proje Hakkında](#-proje-hakkında) • [Öne Çıkan Özellikler](#-öne-çıkan-özellikler) • [Sayfa Haritası](#-uygulama-sayfa-haritası-24-yerleşik-modül) • [Kurulum & Test](#-kurulum-ve-çalıştırma) • [Mimari](#-proje-mimarisi-dosya-yapısı)

<br/>

<img src="assets/dashboard.png" alt="Kurumsal Dashboard Ekranı" width="840"/>
<p><i>Kurumsal Dashboard &amp; Operasyonel Özet (Koyu Tema #040711)</i></p>

<table>
  <tr>
    <td align="center"><img src="assets/giris.png" alt="Güvenli Giriş Ekranı" width="400"/><br/><sub><b>Güvenli Giriş &amp; Kurtarma Paneli</b></sub></td>
    <td align="center"><img src="assets/stok.png" alt="Stok ve Envanter Yönetimi" width="400"/><br/><sub><b>Canlı Stok &amp; Maliyet Takibi</b></sub></td>
  </tr>
</table>

</div>

---

## 🌟 Proje Hakkında

**Aziziye Aşevi (`sefaasevi`)**, bir aşevinin uçtan uca tüm operasyonel süreçlerini—mal alımı ve depo yönetiminden reçete ölçeklemeye, günlük yemek üretimi ve kalori analizinden araç sefer/mahalle teslimat takibine, uç değer istatistiklerinden personel yönetimine kadar—tek bir dijital merkezde birleştiren kurumsal yönetim platformudur.

Sistem yalnızca bir veri giriş arayüzü değildir; arka planda **Fernet (AES-128) uçtan uca şifreleme, Optimistic Concurrency Control (CAS) çakışma koruması, geri alınabilir Denetim İzi (Audit Log) ve kapsamlı `pytest` otomasyonu** üzerine inşa edilmiştir[cite: 33].

---

## ✨ Öne Çıkan Özellikler

* 📊 **Operasyonel Analiz ve Uç Değer Raporları (Yeni):** Reçete, günlük üretim, depo/stok, dağıtım ve personel modüllerindeki en yüksek/en düşük performans uçlarını (en maliyetli/en ekonomik menü, 1.000 kcal maliyet verimliliği, SKT riski, fire yoğunluğu, rota dağılımı) ve **Aylık / Yıllık Karşılaştırma** trendlerini nokta-matris grafiklerle analiz eder.
* 📦 **Akıllı Depo & Stok Yönetimi:** Fatura ve bağış bazlı giriş, ağırlıklı ortalama ve parti bazlı birim maliyet hesabı, SKT/STT geri sayım uyarıları, kritik seviye takibi, çoklu depo ve demirbaş zimmet yönetimi[cite: 33].
* 📱 **QR Kod ile Hızlı Sarfiyat:** Paketli ürünler için yazdırılabilir QR etiketleri üretme ve kamera/okuyucu ile saniyeler içinde stoktan düşüm yapma[cite: 33].
* 🍲 **Günlük Yemek Üretimi, Kalori & Yazdırılabilir Çıktılar:** Porsiyon başı maliyet ve kalori/besin değeri hesabı, geçmiş ortalamalara göre akıllı sapma uyarıları, **Üretim Fişi** ve **Kap Etiketi** yazdırma desteği[cite: 33].
* 📖 **Hazır Yemek Reçeteleri & Haftalık Menü Planlama:** Standart reçeteleri kişi sayısına göre otomatik ölçekleme, alerjen tespiti, fire/net gramaj hesabı ve haftalık menüden depodaki stoğu düşerek otomatik satın alma ihtiyaç listesi oluşturma[cite: 32, 33].
* 🚐 **Araç Sefer & Rota Teslimat Takibi:** Sıcak yemek dağıtım araçlarının çıkış/dönüş kilometre, yakıt ve belge (muayene/sigorta) takibi ile mahalle/hanehalkı bazlı teslimat teyit fişleri[cite: 33].
* 🗑️ **Fire, Zayiat & İade Analizi:** Fatura ve birim fiyat bazlı, neden analizli detaylı fire ve tedarikçi iade takibi[cite: 33].
* 🏢 **Tedarikçi ve Firma Rehberi:** Firma kartları, tedarikçi bazlı alım hacmi ve dönemlik birim fiyat değişim analizleri[cite: 33].
* 👥 **Personel ve İhtiyaç Sahibi Takibi:** Resmi tatil ve hafta sonlarını otomatik düşen net fiili çalışma günü raporu ile ihtiyaç sahiplerinin hassas kimlik/iletişim verilerinin **uçtan uca şifrelenerek** saklanması[cite: 33].
* 🛡️ **Denetim İzi (Audit Log) & Sabah Brifingi:** Tüm veri değişikliklerini önceki/sonraki değerleriyle izleme, tek tıkla geri alma ve kritik stok/SKT/belge uyarılarını tarayan otomatik Sabah Brifingi merkezi[cite: 33].
* 🧩 **Kod Yazmadan Sayfa Düzenleyici & Otomatik Raporlama:** Admin panelinden menü sıralama, başlık özelleştirme, özel bilgilendirme sayfası oluşturma, test kayıtlarını stoğa iade ederek temizleme, Excel/PDF dışa aktarım ve zamanlanmış SMTP e-posta raporları[cite: 33].

---

## 🧭 Uygulama Sayfa Haritası (24 Yerleşik Modül)

| Menü Grubu | Yerleşik Sayfalar | Temel İşlev |
| :--- | :--- | :--- |
| **🏠 Genel Bakış** | Kurumsal Dashboard & Özet | Anlık stok değeri, kritik/SKT uyarıları, üretim maliyetleri ve dağıtım grafikleri. |
| **📦 Depo & Stok Yönetimi** | Güncel Stok Durumu, Yeni Mal Alımı / Fatura Ekle, QR Kod ile Hızlı Sarfiyat, Ürün Sil / Düzenle, Fire / Zayiat Girişi, Toplu Stok Düşümü & Sarfiyat, Ürün Birim Fiyatları & Ay Analizi, Depo Yönetimi, Demirbaş Yönetimi, Tedarikçi ve Firma Rehberi | Stok giriş-çıkış, parti/ağırlıklı maliyet, QR etiketleme, fire/iade, çoklu depo, demirbaş ve tedarikçi yönetimi. |
| **🍲 Üretim & Mutfak** | Günlük Yemek Üretimi & Maliyet Raporu, Hazır Yemek Reçeteleri, Haftalık Menü Planlama, Kalori Hesaplama Aracı | Reçete ölçekleme, haftalık menüden otomatik satın alma listesi, üretim fişi & kap etiketi, sapma kontrolü ve kalori analizi. |
| **👥 Sosyal & İnsan Kaynakları** | İhtiyaç Sahibi & Yemek Dağıtım Takibi, Sıcak Yemek Dağıtım Araç ve Sefer Takibi, Rota & Teslimat Takibi, Personel & Çalışma Süresi Takibi | Şifreli vatandaş kayıtları, toplu dağıtım sayaçları, araç sefer/km kayıtları, mahalle rota teslimatı ve net iş günü hesabı. |
| **📈 Raporlama & Analiz** | **Operasyonel Analiz ve Uç Değer Raporları**, Kullanım Takibi, Denetim İzi (Audit Log), Kritik Uyarı Merkezi & Sabah Brifingi, Kapsamlı Envanter ve Hareket Raporu | Modüller arası en yüksek/en düşük uç değerler, aylık/yıllık karşılaştırmalar, geri alınabilir audit log, sabah brifingi ve resmi envanter cetveli. |
| **⚙️ Sistem Ayarları** | Kullanıcı Ayarları *(Yalnızca Admin)* | Rol/sayfa maskeleme, giriş kayıtları, tam JSON yedekleme, manuel/zamanlanmış mail raporu, test verisi temizliği ve sayfa düzenleyici.[cite: 33] |

---

## 🔒 Güvenlik ve Veri Bütünlüğü

* **Uçtan Uca Şifreleme (`Fernet`):** TC Kimlik No, telefon ve adres gibi hassas veriler veritabanına yazılmadan önce simetrik anahtarla şifrelenir[cite: 33].
* **Optimistic Concurrency Control (CAS):** Aynı anda birden fazla kullanıcının stok veya üretim kaydı girmesi durumunda veri ezilmesini önleyen versiyon tabanlı Compare-And-Swap mekanizması[cite: 33].
* **Geri Alınabilir Denetim İzi:** Kritik tablolardaki ekleme, güncelleme ve silme işlemleri eski/yeni veri anlık görüntüsüyle kaydedilir[cite: 33].
* **Giriş Güvenliği & Kurtarma Anahtarı:** Brute-force denemelerine karşı IP/kullanıcı bazlı otomatik kilitleme (Rate Limiting) ve yönetici şifresi unutulduğunda `secrets.toml` üzerinden Master Key kurtarma[cite: 33].

---

## 🚀 Kurulum ve Çalıştırma

1. Depoyu Klonlayın ve Bağımlılıkları Kurun
```bash
git clone [https://github.com/sefaunaltpc/sefaasevi.git](https://github.com/sefaunaltpc/sefaasevi.git)
cd sefaasevi
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux / macOS:
source .venv/bin/activate

pip install -r requirements.txt

2. Ortam Değişkenlerini Yapılandırın

SUPABASE_URL = "https://PROJE_ID.supabase.co"
SUPABASE_KEY = "SUPABASE_ANON_VEYA_SERVICE_KEY"
FERNET_KEY = "URETILEN_32_BYTE_URLSAFE_BASE64_ANAHTAR"
MASTER_RECOVERY_KEY = "GUVENLI_KURTARMA_ANAHTARI"

3. Uygulamayı Başlatın ve Testleri Çalıştırın

# Birim testlerini çalıştır
pytest -q

# Uygulamayı başlat
streamlit run app.py


🏗️ Proje Mimarisi (Dosya Yapısı)

sefaasevi/
├── app.py                          # Streamlit ana giriş noktası
├── requirements.txt                # Uygulama ve test bağımlılıkları
├── .streamlit/
│   ├── config.toml                 # Koyu tema (#040711) ve sunucu ayarları
│   └── secrets.toml                # Gizli anahtarlar (Git hariç)
├── assets/                         # README ekran görüntüleri
│   ├── dashboard.png
│   ├── giris.png
│   └── stok.png
├── src/
│   ├── app_runtime.py              # Ana orkestra şefi (Sayfa yönlendirmeleri ve yetki kontrolü)
│   ├── supabase_db.py              # Supabase REST/Client bağlantısı ve CAS işlemleri
│   ├── auth_session.py             # Oturum yönetimi, rate-limiting ve giriş güvenliği
│   ├── cekirdek.py                 # Fernet şifreleme ve temel iş kuralları
│   ├── veri_yonetimi.py            # Standart veri okuma/yazma ve audit işlemleri
│   ├── kullanici_yonetimi.py       # Şifreli kullanıcı ve personel işlemleri
│   ├── yemek_utils.py              # Fire, QR ve kalori hesaplama yardımcıları
│   ├── sistem_yardimcilari.py      # E-posta raporlama, görsel işleme ve tarih araçları
│   ├── ui_styles.py & tema_ui.py   # Koyu tema CSS, Türkçe para/sayı biçimlendirme ve kart bileşenleri
│   ├── *_sql.py                    # Supabase tablo ve sorgu katmanları
│   └── *_ui.py                     # Sayfalara özel modüler arayüz dosyaları (operasyonel_analiz_ui.py vb.)
└── tests/                          # Otomatik birim testleri (pytest)


📄 Lisans

Bu proje Apache License 2.0 ile lisanslanmıştır.

Copyright © 2026 Sefa Ünal Topcu (Aziziye Aşevi adına)[cite: 33]
