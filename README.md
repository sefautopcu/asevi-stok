<div align="center">

# 🍲 sefaasevi | Kurumsal Aşevi & Mutfak Yönetim Sistemi (SaaS)

**Aşevi ve toplu yemek operasyonlarını tek bir merkezden; çoklu kurum lisanslaması, uçtan uca şifreleme, canlı bildirim merkezi ve koyu arayüzle yönetin.**

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.40%2B-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://streamlit.io/)
[![Supabase](https://img.shields.io/badge/Supabase-PostgreSQL-3ECF8E?style=for-the-badge&logo=supabase&logoColor=white)](https://supabase.com/)
[![Security](https://img.shields.io/badge/Encryption-Fernet%20AES--128-0F172A?style=for-the-badge&logo=shield&logoColor=38BDF8)]()
[![License](https://img.shields.io/badge/License-Proprietary%20SaaS-F59E0B?style=for-the-badge)]()

[Proje Hakkında](#-proje-hakkında) • [Öne Çıkan Özellikler](#-öne-çıkan-özellikler) • [Sayfa Haritası](#-uygulama-sayfa-haritası-25-yerleşik-modül) • [Kurulum & Test](#-kurulum-ve-çalıştırma) • [Mimari](#-proje-mimarisi-dosya-yapısı)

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

**sefaasevi**, belediyeler, sosyal yardımlaşma vakıfları, dernekler ve kurumsal yemekhanelerin uçtan uca tüm operasyonel süreçlerini—mal alımı ve depo yönetiminden reçete ölçeklemeye, günlük yemek üretimi ve kalori analizinden araç sefer/mahalle teslimat takibine, SaaS abonelik lisanslamasından personel yönetimine kadar—tek bir dijital merkezde birleştiren kurumsal yönetim platformudur.

Sistem arka planda **HMAC-SHA256 kriptografik lisans doğrulama, Fernet (AES-128) uçtan uca şifreleme, Yerel SQLite / Supabase PostgreSQL hibrit veritabanı mimarisi, Optimistic Concurrency Control (CAS) çakışma koruması, geri alınabilir Denetim İzi (Audit Log) ve kapsamlı `pytest` otomasyonu** üzerine inşa edilmiştir.

---

## ✨ Öne Çıkan Özellikler

* 🔐 **SaaS Lisanslama & Çoklu Kurum Yönetimi (v2.1.0):** Aylık ve yıllık abonelik planları (`Başlangıç`, `Profesyonel`, `Kurumsal`), HMAC-SHA256 imzalı lisans anahtarı üretimi, dinamik paket/fiyat düzenleme, süre uzatma ve paket bazlı otomatik modül yetkilendirme.
* 💾 **Yerel SQLite & Bulut Hibrit Mimari:** Tamamen çevrimdışı yerel SQLite veritabanı (`YEREL_VERITABANI_AKTIF = true`) veya Supabase PostgreSQL bulut senkronizasyonu; kesinti anında otomatik yerel moda geçiş ve tek tıkla buluta eşitleme desteği.
* 🔔 **Üst Bar Güvenlik Rozetleri & Canlı Bildirim Merkezi:** Fernet şifreleme durumu, veritabanı modu, kalan oturum süresi ve kritik stok/SKT/üretim uyarılarını anlık gösteren bildirim merkezi.
* 📊 **Operasyonel Analiz ve Uç Değer Raporları:** Reçete, günlük üretim, depo/stok, dağıtım ve personel modüllerindeki en yüksek/en düşük performans uçlarını ve **Aylık / Yıllık Karşılaştırma** trendlerini nokta-matris grafiklerle analiz eder.
* 📦 **Akıllı Depo & Stok Yönetimi:** Fatura ve bağış bazlı giriş, ağırlıklı ortalama ve parti bazlı birim maliyet hesabı, SKT/STT geri sayım uyarıları, kritik seviye takibi, çoklu depo ve demirbaş zimmet yönetimi.
* 📱 **QR Kod ile Hızlı Sarfiyat:** Paketli ürünler için yazdırılabilir QR etiketleri üretme ve kamera/okuyucu ile saniyeler içinde stoktan düşüm yapma.
* 🍲 **Günlük Yemek Üretimi, Kalori & Yazdırılabilir Çıktılar:** Porsiyon başı maliyet ve kalori/besin değeri hesabı, geçmiş ortalamalara göre akıllı sapma uyarıları, **Üretim Fişi** ve **Kap Etiketi** yazdırma desteği.
* 📖 **Hazır Yemek Reçeteleri & Haftalık Menü Planlama:** Standart reçeteleri kişi sayısına göre otomatik ölçekleme, alerjen tespiti, fire/net gramaj hesabı ve haftalık menüden depodaki stoğu düşerek otomatik satın alma ihtiyaç listesi oluşturma.
* 🚐 **Araç Sefer & Rota Teslimat Takibi:** Sıcak yemek dağıtım araçlarının çıkış/dönüş kilometre, yakıt ve belge (muayene/sigorta) takibi ile mahalle/hanehalkı bazlı teslimat teyit fişleri.
* 👥 **Personel ve İhtiyaç Sahibi Takibi:** Resmi tatil ve hafta sonlarını otomatik düşen net fiili çalışma günü raporu ile ihtiyaç sahiplerinin hassas kimlik/iletişim verilerinin **uçtan uca şifrelenerek** saklanması.
* 🛡️ **Denetim İzi (Audit Log) & Sabah Brifingi:** Tüm veri değişikliklerini önceki/sonraki değerleriyle izleme, tek tıkla geri alma ve kritik stok/SKT/belge uyarılarını tarayan otomatik Sabah Brifingi merkezi.

---

## 🧭 Uygulama Sayfa Haritası (25 Yerleşik Modül)

| Menü Grubu | Yerleşik Sayfalar | Temel İşlev |
| :--- | :--- | :--- |
| **🏠 Genel Bakış** | Kurumsal Dashboard & Özet | Anlık stok değeri, kritik/SKT uyarıları, üretim maliyetleri ve dağıtım grafikleri. |
| **📦 Depo & Stok Yönetimi** | Güncel Stok Durumu, Yeni Mal Alımı / Fatura Ekle, QR Kod ile Hızlı Sarfiyat, Ürün Sil / Düzenle, Fire / Zayiat Girişi, Toplu Stok Düşümü & Sarfiyat, Ürün Birim Fiyatları & Ay Analizi, Depo Yönetimi, Demirbaş Yönetimi, Tedarikçi ve Firma Rehberi | Stok giriş-çıkış, parti/ağırlıklı maliyet, QR etiketleme, fire/iade, çoklu depo, demirbaş ve tedarikçi yönetimi. |
| **🍲 Üretim & Mutfak** | Günlük Yemek Üretimi & Maliyet Raporu, Hazır Yemek Reçeteleri, Haftalık Menü Planlama, Kalori Hesaplama Aracı | Reçete ölçekleme, haftalık menüden otomatik satın alma listesi, üretim fişi & kap etiketi, sapma kontrolü ve kalori analizi. |
| **👥 Sosyal & İnsan Kaynakları** | İhtiyaç Sahibi & Yemek Dağıtım Takibi, Sıcak Yemek Dağıtım Araç ve Sefer Takibi, Rota & Teslimat Takibi, Personel & Çalışma Süresi Takibi | Şifreli vatandaş kayıtları, toplu dağıtım sayaçları, araç sefer/km kayıtları, mahalle rota teslimatı ve net iş günü hesabı. |
| **📈 Raporlama & Analiz** | Operasyonel Analiz ve Uç Değer Raporları, Kullanım Takibi, Denetim İzi (Audit Log), Kritik Uyarı Merkezi & Sabah Brifingi, Kapsamlı Envanter ve Hareket Raporu | Modüller arası en yüksek/en düşük uç değerler, aylık/yıllık karşılaştırmalar, geri alınabilir audit log, sabah brifingi ve resmi envanter cetveli. |
| **⚙️ Sistem Ayarları** | Kullanıcı Ayarları, **SaaS Lisans & Müşteri Yönetimi** *(Yalnızca Admin)* | Rol/sayfa maskeleme, giriş kayıtları, tam JSON yedekleme, mail raporu, sayfa düzenleyici ve kurumsal SaaS abonelik yönetimi. |

---

## 🚀 Kurulum ve Çalıştırma

### 1. Depoyu Klonlayın ve Bağımlılıkları Kurun

```bash
git clone [https://github.com/sefaunaltpc/sefaasevi.git](https://github.com/sefaunaltpc/sefaasevi.git)
cd sefaasevi
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux / macOS:
source .venv/bin/activate

pip install -r requirements.txt


🏗️ Proje Mimarisi (Dosya Yapısı)

sefaasevi/
├── app.py                          # Streamlit ana giriş noktası (runpy başlatıcı)
├── requirements.txt                # Uygulama ve test bağımlılıkları
├── LICENSE                         # Ticari yazılım lisansı
├── .gitignore                      # Gizli anahtar, veritabanı ve paket hariç tutma kuralları
├── .streamlit/
│   ├── config.toml                 # Koyu tema (#040711) ve sunucu ayarları
│   └── secrets.toml                # Gizli anahtarlar (Git hariç)
├── assets/                         # README ekran görüntüleri
├── src/
│   ├── app_runtime.py              # Ana orkestra şefi (Sayfa yönlendirmeleri ve yetki kontrolü)
│   ├── lisans_yonetimi.py          # HMAC-SHA256 lisans anahtarı üretici ve doğrulayıcı
│   ├── lisans_db.py                # Kurum, abonelik ve dinamik paket veritabanı katmanı
│   ├── lisans_bekcisi.py           # Süre dolumu kilidi ve paket bazlı modül filtresi
│   ├── lisans_ui.py                # Süper Admin SaaS Lisans, Paket ve ZIP Paket Üretici Merkezi
│   ├── demo_ortami.py              # Süreli demo talepleri ve erişim kodu yönetimi
│   ├── yerel_db.py                 # Yerel SQLite motoru, yedekleme ve secrets koruma katmanı
│   ├── supabase_db.py              # Supabase REST bağlantısı, CAS ve bulut senkronizasyonu
│   ├── auth_session.py             # Oturum yönetimi, rate-limiting ve giriş güvenliği
│   ├── cekirdek.py                 # Fernet şifreleme ve temel iş kuralları
│   ├── veri_yonetimi.py            # Standart veri okuma/yazma ve audit işlemleri
│   ├── ui_kartlar.py               # Kurumsal üst bar, güvenlik rozetleri ve KPI kartları
│   └── *_ui.py                     # Sayfalara özel modüler arayüz dosyaları
└── tests/                          # Otomatik birim testleri (pytest - 168 test)

Bu yazılım tescilli ticari lisans altındadır. İzinsiz kopyalanamaz, çoğaltılamaz veya dağıtılamaz. Detaylar için LICENSE dosyasına bakınız.

Copyright © 2026 Sefa Ünal Topcu. Tüm Hakları Saklıdır.