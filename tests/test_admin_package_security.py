import io
import zipfile

import streamlit as st

from src.lisans_ui import _admin_paketi_zip_uret, _admin_secrets_toml_olustur


def test_admin_package_does_not_reuse_host_encryption_secrets(monkeypatch):
    monkeypatch.setitem(st.secrets, "FERNET_KEY", "host-fernet-secret")
    monkeypatch.setitem(st.secrets, "MASTER_KEY", "host-master-secret")

    admin_secrets = _admin_secrets_toml_olustur()

    assert "host-fernet-secret" not in admin_secrets
    assert "host-master-secret" not in admin_secrets
    assert 'FERNET_KEY = ""' not in admin_secrets
    assert 'MASTER_KEY = ""' not in admin_secrets


def test_admin_zip_redacts_signing_and_service_secrets():
    admin_secrets = _admin_secrets_toml_olustur()
    admin_secrets += (
        '\nSEFAASEVI_LISANS_IMZALAMA_OZEL_ANAHTAR = "private-license-key"\n'
        'SEFAASEVI_UPDATE_IMZALAMA_OZEL_ANAHTAR = "private-update-key"\n'
        'SUPABASE_SERVICE_ROLE_KEY = "service-role-secret"\n'
        'MAIL_PASSWORD = "mail-password-secret"\n'
    )

    package = _admin_paketi_zip_uret(admin_secrets)

    with zipfile.ZipFile(io.BytesIO(package)) as archive:
        packaged_secrets = archive.read(
            "Admin_Dosyasi/.streamlit/secrets.toml"
        ).decode("utf-8")
    assert "private-license-key" not in packaged_secrets
    assert "private-update-key" not in packaged_secrets
    assert "service-role-secret" not in packaged_secrets
    assert "mail-password-secret" not in packaged_secrets
    assert 'SEFAASEVI_LISANS_IMZALAMA_OZEL_ANAHTAR = ""' in packaged_secrets
    assert 'SUPABASE_SERVICE_ROLE_KEY = ""' in packaged_secrets
