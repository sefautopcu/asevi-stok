# setup_derle.py
from setuptools import Extension, setup
from Cython.Build import cythonize

moduller = [
    "src/cekirdek.py",
    "src/imza_ed25519.py",
    "src/offline_lisans.py",
    "src/lisans_yonetimi.py",
    "src/lisans_bekcisi.py",
    "src/lisans_db.py",
    "src/lisans_sayac.py",
    "src/auth_session.py",
    "src/kullanici_yonetimi.py",
    "src/guncelleme_yoneticisi.py",
    "src/yerel_db.py",
    "src/supabase_db.py",
    "src/supabase_store.py",
    "src/veri_yonetimi.py",
]

ext_modules = [
    Extension(
        name=dosya[:-3].replace("/", ".").replace("\\", "."),
        sources=[dosya],
    )
    for dosya in moduller
]

setup(
    name="sefaasevi_cekirdek",
    ext_modules=cythonize(ext_modules, compiler_directives={"language_level": "3"}),
)
