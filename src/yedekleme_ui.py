import json
from src.yemek_utils import gecmis_kayitlari_fifo_ile_guncelle
from src.veri_yonetimi import loglari_kaydet, yemek_uretim_arsivini_kaydet


def yedekleme_sekmesini_goster(
    sekme_y,
    st,
    SUPABASE_URL,
    SUPABASE_KEY,
    yedek_paketi_olustur,
    simdi_tr_str,
    giris_logla,
    yedek_geri_yukle,
    _supabase_ham_oku,
    anahtar_oneki: str = "ayar",
):
    from src.yerel_db import (
        yerel_db_aktif_mi,
        yerel_ham_oku,
        yerel_yedek_dosyasi_yaz,
        yerel_yedek_durumu_getir,
    )

    yerel_aktif = yerel_db_aktif_mi()
    vt_hazir = yerel_aktif or bool(SUPABASE_URL and SUPABASE_KEY)

    with sekme_y:
        st.subheader("💾 Yedekleme ve Geri Yükleme")
        if st.session_state.get("yedek_mesaj"):
            st.success(st.session_state.pop("yedek_mesaj"))
        if not vt_hazir:
            st.info("Yedekleme için veritabanı bağlantısı gerekir.")
        else:
            if yerel_aktif:
                ydk_durum = yerel_yedek_durumu_getir()
                st.caption(
                    f"Yerel SQLite veritabanı aktif. Yedek klasörü: `{ydk_durum.get('klasor_yolu', '-')}` "
                    f"({ydk_durum.get('yedek_sayisi', 0)} adet yerel yedek). "
                    "T.C./telefon/adres alanları şifreli kalır; kullanıcı şifreleri yedeğe GİRMEZ."
                )
            else:
                st.caption(
                    "Yedek dosyası kayıtlı kişilere ait bilgiler (ad-soyad, personel, stok vb.) içerir; "
                    "T.C./telefon/adres alanları şifreli kalır. Kullanıcı şifreleri yedeğe GİRMEZ. "
                    "Dosyayı güvenli bir yerde saklayın."
                )

            if st.button("📦 Tüm Veriyi Yedekle", key=f"{anahtar_oneki}_yedek_hazirla_btn"):
                paket = yedek_paketi_olustur()
                if paket is None:
                    st.error("Yedek alınamadı: veritabanına ulaşılamadı.")
                else:
                    dosya_adi = f"sefaasevi_yedek_{simdi_tr_str('%Y%m%d_%H%M')}.json"
                    st.session_state["yedek_bytes"] = json.dumps(
                        paket, ensure_ascii=False, indent=1
                    ).encode("utf-8")
                    st.session_state["yedek_adi"] = dosya_adi
                    if yerel_aktif:
                        yaz_ok, yaz_yol = yerel_yedek_dosyasi_yaz(paket, dosya_adi=dosya_adi)
                        if yaz_ok:
                            st.success(f"✅ Yerel yedek klasörüne kaydedildi: `{yaz_yol}`")
                        else:
                            st.warning(f"⚠️ Yerel klasöre yazılamadı ({yaz_yol}), yine de aşağıdan indirebilirsiniz.")
                    giris_logla("admin", "yedek alındı")
            if st.session_state.get("yedek_bytes"):
                st.download_button(
                    "⬇️ Yedek Dosyasını İndir",
                    data=st.session_state["yedek_bytes"],
                    file_name=st.session_state.get("yedek_adi", "sefaasevi_yedek.json"),
                    mime="application/json",
                    key=f"{anahtar_oneki}_yedek_indir_btn",
                )

            st.markdown("---")
            st.markdown(
                "**♻️ Yedekten Geri Yükle** – Mevcut veriler yedekteki verilerle DEĞİŞTİRİLİR. "
                "İşlemden önce otomatik bir yedek alınır."
            )
            yuklenen_yedek = st.file_uploader(
                "Yedek dosyası (.json)", type=["json"], key=f"{anahtar_oneki}_yedek_yukle_dosya"
            )
            geri_yukle_onay = st.checkbox(
                "⚠️ Mevcut verilerin yedekle değiştirileceğini anlıyorum, onaylıyorum.",
                key=f"{anahtar_oneki}_yedek_onay_chk",
            )
            if st.button("Yedeği Geri Yükle", type="primary", key=f"{anahtar_oneki}_yedek_geri_yukle_btn"):
                if yuklenen_yedek is None:
                    st.error("Önce bir yedek dosyası seçin.")
                elif not geri_yukle_onay:
                    st.error("Geri yüklemek için onay kutusunu işaretleyin.")
                elif yuklenen_yedek.size > 25 * 1024 * 1024:
                    st.error("Dosya çok büyük (en fazla 25 MB).")
                else:
                    try:
                        paket = json.loads(yuklenen_yedek.getvalue().decode("utf-8"))
                    except Exception:
                        paket = None
                    basarili, mesaj = yedek_geri_yukle(paket)
                    if basarili:
                        giris_logla("admin", "yedekten geri yüklendi")
                        st.session_state["yedek_mesaj"] = mesaj
                        st.rerun()
                    else:
                        st.error(mesaj)

            st.markdown("---")
            st.markdown(
                "**⏪ Son Otomatik Yedek** – Silme ve geri yükleme işlemlerinden hemen önce "
                "otomatik alınır."
            )
            if yerel_aktif:
                oto_durum, oto_paket = yerel_ham_oku("otomatik_yedek")
            else:
                oto_durum, oto_paket = _supabase_ham_oku("otomatik_yedek")

            if oto_durum == "ok" and isinstance(oto_paket, dict):
                _meta = oto_paket.get("_meta", {})
                st.info(
                    f"Zaman: {_meta.get('zaman', '-')} | Neden: {_meta.get('neden', '-')}"
                )
                oto_onay = st.checkbox(
                    "⚠️ Otomatik yedeğe dönmeyi onaylıyorum.", key=f"{anahtar_oneki}_oto_yedek_onay_chk"
                )
                if st.button("Son Otomatik Yedeğe Dön", key=f"{anahtar_oneki}_oto_yedek_geri_btn"):
                    if not oto_onay:
                        st.error("Onay kutusunu işaretleyin.")
                    else:
                        basarili, mesaj = yedek_geri_yukle(oto_paket)
                        if basarili:
                            giris_logla("admin", "otomatik yedeğe dönüldü")
                            st.session_state["yedek_mesaj"] = mesaj
                            st.rerun()
                        else:
                            st.error(mesaj)
            elif oto_durum == "hata":
                st.error("Otomatik yedek bilgisi okunamadı.")
            else:
                st.caption("Henüz otomatik yedek alınmadı.")

        st.markdown("---")
        st.subheader("🧮 FIFO Maliyet Bakımı ve Geçmiş Kayıt Yenileme")
        st.caption(
            "Geçmişteki kullanım, fire/zayiat, iade ve yemek üretim arşivi tutarlarını "
            "ilgili fatura/FIFO parti birim fiyatlarına göre yeniden hesaplar."
        )

        girisler = st.session_state.get("girisler", [])
        kullanim_loglari = st.session_state.get("kullanim_loglari", [])
        uretim_arsivi = st.session_state.get("yemek_uretim_arsivi", [])

        if st.button("🔍 FIFO Maliyet Farklarını Önizle", key=f"{anahtar_oneki}_fifo_onizle_btn"):
            sonuc = gecmis_kayitlari_fifo_ile_guncelle(
                girisler=girisler,
                kullanim_loglari=kullanim_loglari,
                uretim_arsivi=uretim_arsivi,
            )
            st.session_state["fifo_onizleme_sonucu"] = sonuc

        onizleme = st.session_state.get("fifo_onizleme_sonucu")
        if isinstance(onizleme, dict):
            c_f1, c_f2 = st.columns(2)
            with c_f1:
                st.metric(
                    "Güncellenecek Kullanım/Fire Kaydı",
                    f"{onizleme.get('guncellenen_log_sayisi', 0)} adet",
                )
            with c_f2:
                st.metric(
                    "Güncellenecek Yemek Üretim Kaydı",
                    f"{onizleme.get('guncellenen_arsiv_sayisi', 0)} adet",
                )

            fifo_onay = st.checkbox(
                "⚠️ Geçmiş tutarların FIFO parti birim fiyatlarıyla güncellenmesini onaylıyorum.",
                key=f"{anahtar_oneki}_fifo_guncelle_onay_chk",
            )
            if st.button(
                "✅ Geçmiş Kayıtları FIFO ile Güncelle ve Kaydet",
                type="primary",
                key=f"{anahtar_oneki}_fifo_uygula_btn",
            ):
                if not fifo_onay:
                    st.error("Devam etmek için onay kutusunu işaretleyin.")
                else:
                    yeni_loglar = onizleme["kullanim_loglari"]
                    yeni_arsiv = onizleme["yemek_uretim_arsivi"]
                    st.session_state["kullanim_loglari"] = yeni_loglar
                    st.session_state["yemek_uretim_arsivi"] = yeni_arsiv
                    loglari_kaydet(yeni_loglar)
                    yemek_uretim_arsivini_kaydet(yeni_arsiv)
                    giris_logla(
                        "admin",
                        f"FIFO maliyet güncellemesi ({onizleme.get('guncellenen_log_sayisi', 0)} log, "
                        f"{onizleme.get('guncellenen_arsiv_sayisi', 0)} üretim)",
                    )
                    st.session_state.pop("fifo_onizleme_sonucu", None)
                    st.session_state["yedek_mesaj"] = (
                        f"FIFO maliyet güncellemesi tamamlandı: "
                        f"{onizleme.get('guncellenen_log_sayisi', 0)} log ve "
                        f"{onizleme.get('guncellenen_arsiv_sayisi', 0)} üretim kaydı güncellendi."
                    )
                    st.rerun()
