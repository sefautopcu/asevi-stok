"""Pure normalization for persisted user permission records."""


def kullanicilari_normallestir(
    data,
    misafir_yasaklar=None,
    misafir_maskeler=None,
    varsayilan_misafir=None,
    sifre_hashle_yeni=None,
):
    """Apply legacy permission and password migrations in place, removing legacy guest account."""
    if isinstance(data, dict) and "misafir" in data:
        data.pop("misafir", None)

    for kullanici, kayit in data.items():
        if not isinstance(kayit, dict):
            continue
        if "yasakli_menuler" not in kayit:
            kayit["yasakli_menuler"] = []
        if "maskeli_alanlar" not in kayit:
            kayit["maskeli_alanlar"] = []
        if "salt_okunur" not in kayit:
            kayit["salt_okunur"] = kullanici == "yonetim"
        elif kullanici == "yonetim":
            kayit["salt_okunur"] = True

        sifre = kayit.get("sifre", "")
        if (
            sifre
            and sifre_hashle_yeni
            and not str(sifre).startswith("s1$")
            and len(str(sifre)) != 64
        ):
            kayit["sifre"] = sifre_hashle_yeni(sifre)

    return data
