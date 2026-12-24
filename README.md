<div align="center">

# 🍲 sefaasevi | Kurumsal Aşevi & Mutfak Yönetim Sistemi (SaaS)

**Aşevi ve toplu yemek operasyonlarını tek bir merkezden; çoklu kurum lisanslaması, uçtan uca şifreleme, canlı bildirim merkezi ve koyu arayüzle yönetin.**

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.40%2B-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://streamlit.io/)
[![Supabase](https://img.shields.io/badge/Supabase-PostgreSQL-3ECF8E?style=for-the-badge&logo=supabase&logoColor=white)](https://supabase.com/)
[![Security](https://img.shields.io/badge/Security-Ed25519%20%2B%20Fernet-0F172A?style=for-the-badge&logo=shield&logoColor=38BDF8)]()
[![License](https://img.shields.io/badge/License-Proprietary%20SaaS-F59E0B?style=for-the-badge)]()

[Proje Hakkında](#-proje-hakkında) • [Öne Çıkan Özellikler](#-öne-çıkan-özellikler) • [Sayfa Haritası](#-uygulama-sayfa-haritası-25-yerleşik-modül) • [Kurulum & Kontrol](#-kurulum-kontrol-ve-çalıştırma) • [Mimari](#-proje-mimarisi-dosya-yapısı)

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

Sistem arka planda **Ed25519 asimetrik imza doğrulama, donanım kilidi (MachineGuid), HMAC-SHA256 lisanslama, Fernet (AES-128) uçtan uca şifreleme, Yerel SQLite / Supabase PostgreSQL hibrit veritabanı mimarisi, Optimistic Concurrency Control (CAS) çakışma koruması, geri alınabilir Denetim İzi (Audit Log) ve kapsamlı `pytest` otomasyonu** üzerine inşa edilmiştir.

---

## ✨ Öne Çıkan Özellikler

* 🔐 **SaaS Lisanslama & Çoklu Kurum Yönetimi (v2.1.0):** Aylık ve yıllık abonelik planları (`Başlangıç`, `Profesyonel`, `Kurumsal`), Ed25519 & HMAC-SHA256 imzalı lisans üretimi, donanım kilidi, dinamik paket/fiyat düzenleme, süre uzatma ve paket bazlı otomatik modül yetkilendirme.
* 💾 **Yerel SQLite & Bulut Hibrit Mimari:** Tamamen çevrimdışı yerel SQLite veritabanı (`YEREL_VERITABANI_AKTIF = true`) veya Supabase PostgreSQL bulut senkronizasyonu; kesinti anında otomatik yerel moda geçiş ve tek tıkla buluta eşitleme desteği.
* 🔔 **Üst Bar Güvenlik Rozetleri & Canlı Bildirim Merkezi:** Fernet şifreleme durumu, veritabanı modu, kalan oturum süresi ve kritik stok/SKT/üretim uyarılarını anlık gösteren bildirim merkezi.
* 📊 **Operasyonel Analiz ve Uç Değer Raporları:** Reçete, günlük üretim, depo/stok, dağıtım ve personel modüllerindeki en yüksek/en düşük performans uçlarını ve **Aylık / Yıllık Karşılaştırma** trendlerini nokta-matris grafiklerle analiz eder.
* 📦 **Akıllı Depo & Stok Yönetimi:** Fatura ve bağış bazlı giriş, ağırlıklı ortalama ve parti bazlı birim maliyet hesabı, SKT/STT geri sayım uyarıları, kritik seviye takibi, çoklu depo ve demirbaş zimmet yönetimi.
* 📱 **QR Kod ile Hızlı Sarfiyat:** Paketli ürünler için yazdırılabilir QR etiketleri üretme ve kamera/okuyucu ile saniyeler içinde stoktan düşüm yapma.
* 🍲 **Günlük Yemek Üretimi, Kalori & Yazdırılabilir Çıktılar:** Porsiyon başı maliyet ve kalori/besin değeri hesabı, geçmiş ortalamalara göre akıllı sapma uyarıları, **Üretim Fişi** ve **Kap Etiketi** yazdırma desteği.
* 📖 **Hazır Yemek Reçeteleri & Haftalık Menü Planlama:** Standart reçeteleri kişi sayısına göre otomatik ölçekleme, alerjen tespiti, fire/net gramaj hesabı ve haftalık menüden depodaki stoğu düşerek otomatik satın alma ihtiyaç listesi oluşturma.
* 🚐 **Araç Sefer & Rota Teslimat Takibi:** Sıcak yemek dağıtım araçlarının çıkış/dönüş kilometre, yakıt ve belge (muayene/sigorta) takibi ile mahalle/hanehalkı bazlı teslimat teyit fişleri.
* 👥 **Personel, PDKS & İhtiyaç Sahibi Takibi:** Resmi tatil ve hafta sonlarını otomatik düşen net fiili çalışma günü raporu, QR tabanlı PDKS takibi ve ihtiyaç sahiplerinin hassas kimlik/iletişim verilerinin **uçtan uca şifrelenerek** saklanması.
* 🛡️ **Denetim İzi (Audit Log) & Sabah Brifingi:** Tüm veri değişikliklerini önceki/sonraki değerleriyle izleme, tek tıkla geri alma ve kritik stok/SKT/belge uyarılarını tarayan otomatik Sabah Brifingi merkezi.

---

## 🧭 Uygulama Sayfa Haritası (25 Yerleşik Modül)

| Menü Grubu | Yerleşik Sayfalar | Temel İşlev |
| :--- | :--- | :--- |
| **🏠 Genel Bakış** | Kurumsal Dashboard & Özet | Anlık stok değeri, kritik/SKT uyarıları, üretim maliyetleri ve dağıtım grafikleri. |
| **📦 Depo & Stok Yönetimi** | Güncel Stok Durumu, Yeni Mal Alımı / Fatura Ekle, Ürün Sil / Düzenle, Fire / Zayiat Girişi, Depo Yönetimi | Stok giriş-çıkış, parti/ağırlıklı maliyet, fire/iade ve çoklu depo yönetimi. |
| **🛠️ Demirbaş & Tedarikçi** | Demirbaş Yönetimi, Tedarikçi ve Firma Rehberi | Demirbaş zimmet takibi ve firma/tedarikçi kayıtları. |
| **🍲 Üretim & Mutfak** | Günlük Yemek Üretimi, Hazır Yemek Reçeteleri, Haftalık Menü Planlama, Gıda Güvenliği, QR Sarfiyat, Toplu Sarfiyat | Reçete ölçekleme, haftalık menüden satın alma listesi, şahit numune, üretim fişi ve hızlı sarfiyat. |
| **🔥 Kalori Hesaplama Aracı** | Kalori & Besin Değeri Analizi | Porsiyon ve yemek bazlı kalori/besin değeri hesaplama. |
| **👥 Sosyal & İnsan Kaynakları** | İhtiyaç Sahibi & Yemek Dağıtım Takibi | Şifreli vatandaş kayıtları ve toplu dağıtım sayaçları. |
| **🏷️ Barkod & Etiket Merkezi** | Barkod & QR Etiket Üretici | Yazdırılabilir ürün ve kap etiketleri. |
| **🪪 Personel ve PDKS Yönetimi** | Personel & Çalışma Süresi Takibi, PDKS (QR) | Net iş günü hesabı ve QR giriş/çıkış takibi. |
| **🚐 Araç ve Rota Takibi** | Araç & Sefer Takibi, Rota & Teslimat Takibi | Araç km/yakıt/belge takibi ve mahalle rota teslimatı. |
| **📈 Raporlama & Analiz** | Gün Sonu Özeti, Operasyonel Analiz, Kullanım Takibi, Denetim İzi (Audit Log), Kapsamlı Envanter, Birim Fiyat Analizi | Modüller arası uç değerler, aylık/yıllık karşılaştırmalar, geri alınabilir audit log ve resmi envanter cetveli. |
| **🌅 Sabah Brifingi** | Kritik Uyarı Merkezi & Sabah Brifingi | Günlük kritik stok, SKT, belge ve operasyon taraması. |
| **⚙️ Sistem Ayarları** | Kullanıcı Ayarları, **SaaS Lisans & Müşteri Yönetimi** *(Yalnızca Admin)* | Menü/alan maskeleme, giriş kayıtları, tam JSON yedekleme, mail raporu ve kurumsal SaaS abonelik yönetimi. |

---

## 🚀 Kurulum, Kontrol ve Çalıştırma

### 1. Depoyu Klonlayın ve Bağımlılıkları Kurun

```bash
git clone https://github.com/sefautopcu/asevi-stok.git
cd asevi-stok
python -m venv .venv

# Windows:
.venv\Scripts\activate
# Linux / macOS:
source .venv/bin/activate

pip install -r requirements.txt
```

### 2. Kurulum ve Yapılandırma Kontrolünü Çalıştırın

Uygulamayı başlatmadan önce `.streamlit/secrets.toml` dosyasındaki zorunlu güvenlik anahtarlarını (`FERNET_KEY`, `MASTER_KEY`, `LISANS_IMZA_ANAHTARI`, `KURUM_ID`), isteğe bağlı ayrılmış güvenlik anahtarlarını (`KURTARMA_ANAHTARI`, `DONANIM_KILIDI_ANAHTARI`, `PAKET_SIFRE_ANAHTARI`), Ed25519 anahtarlarını, veritabanı modunu ve SMTP ayarlarını doğrulayın:

```bash
python kurulum_kontrol.py
```

### 3. Uygulamayı Başlatın

```bash
streamlit run app.py
```

### 4. Otomatik Testleri Çalıştırın

```bash
python -m pytest
```

## 🏗️ Proje Mimarisi (Dosya Yapısı)

```text
asevi-stok/
├── app.py                          # Streamlit ana giriş noktası (runpy başlatıcı)
├── kurulum_kontrol.py              # Kurulum öncesi secrets, güvenlik ve ortam doğrulama aracı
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
│   ├── offline_lisans.py           # Çevrimdışı Ed25519 lisans ve donanım kilidi doğrulayıcı
│   ├── lisans_db.py                # Kurum, abonelik ve dinamik paket veritabanı katmanı
│   ├── lisans_bekcisi.py           # Süre dolumu kilidi ve paket bazlı modül filtresi
│   ├── lisans_ui.py                # Süper Admin SaaS Lisans & Müşteri Yönetim Merkezi
│   ├── paketleme_araclari.py       # .zip / .exe paketleme ve kaynak şifreleme yardımcıları
│   ├── super_admin_mail.py         # Süper Admin HTML rapor ve e-posta bildirim modülü
│   ├── secrets_uretici.py          # Müşteri, Demo ve Admin secrets.toml / imza üreticisi
│   ├── demo_ortami.py              # Süreli demo talepleri ve erişim kodu yönetimi
│   ├── yerel_db.py                 # Yerel SQLite motoru, yedekleme ve secrets koruma katmanı
│   ├── supabase_db.py              # Supabase REST bağlantısı, CAS ve bulut senkronizasyonu
│   ├── auth_session.py             # Oturum yönetimi, rate-limiting ve giriş güvenliği
│   ├── cekirdek.py                 # Fernet şifreleme ve temel iş kuralları
│   ├── veri_yonetimi.py            # Standart veri okuma/yazma ve audit işlemleri
│   ├── ui_kartlar.py               # Kurumsal üst bar, güvenlik rozetleri ve KPI kartları
│   └── *_ui.py                     # Sayfalara özel modüler arayüz dosyaları
└── tests/                          # Otomatik birim testleri (pytest)
```

Bu yazılım tescilli ticari lisans altındadır. İzinsiz kopyalanamaz, çoğaltılamaz veya dağıtılamaz. Detaylar için LICENSE dosyasına bakınız.

Copyright © 2026 Sefa Ünal Topcu. Tüm Hakları Saklıdır.
