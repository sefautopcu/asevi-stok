# src/veri_erisim.py
"""
Alt modüllerin app_runtime.py dosyasını döngüsel olarak import etmesini önleyen
hafif veri erişim köprüsü.
"""
from typing import Any


def _runtime_modulu_al():
    import sys
    if "src.app_runtime" in sys.modules:
        return sys.modules["src.app_runtime"]
    if "__main__" in sys.modules and hasattr(sys.modules["__main__"], "supabase_veri_oku"):
        return sys.modules["__main__"]
    import importlib
    return importlib.import_module("src.app_runtime")


def supabase_veri_oku(kayit_id: str, varsayilan: Any = None, **kwargs: Any) -> Any:
    return _runtime_modulu_al().supabase_veri_oku(kayit_id, varsayilan=varsayilan, **kwargs)


def supabase_veri_kaydet(kayit_id: str, veri: Any, **kwargs: Any) -> Any:
    return _runtime_modulu_al().supabase_veri_kaydet(kayit_id, veri, **kwargs)


def otomatik_yedek_al(*args: Any, **kwargs: Any) -> Any:
    return _runtime_modulu_al().otomatik_yedek_al(*args, **kwargs)
