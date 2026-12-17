# src/veri_erisim.py
"""
Alt modüllerin app_runtime.py dosyasını döngüsel olarak import etmesini önleyen
hafif veri erişim köprüsü.
"""

import importlib
import sys
from typing import Any


def _runtime_modulu_al(gerekli_oznitelik: str | None = None):
    if "__main__" in sys.modules:
        main_mod = sys.modules["__main__"]
        if not gerekli_oznitelik or hasattr(main_mod, gerekli_oznitelik):
            return main_mod

    if "src.app_runtime" in sys.modules:
        rt_mod = sys.modules["src.app_runtime"]
        if gerekli_oznitelik and not hasattr(rt_mod, gerekli_oznitelik):
            try:
                rt_mod = importlib.reload(rt_mod)
            except Exception:
                pass
        return rt_mod

    return importlib.import_module("src.app_runtime")


def supabase_veri_oku(*args: Any, **kwargs: Any) -> Any:
    varsayilan = kwargs.get("varsayilan", args[1] if len(args) > 1 else [])
    try:
        mod = _runtime_modulu_al("supabase_veri_oku")
        if hasattr(mod, "supabase_veri_oku"):
            return mod.supabase_veri_oku(*args, **kwargs)
    except Exception:
        pass
    return varsayilan


def supabase_veri_kaydet(*args: Any, **kwargs: Any) -> Any:
    mod = _runtime_modulu_al("supabase_veri_kaydet")
    return mod.supabase_veri_kaydet(*args, **kwargs)


def otomatik_yedek_al(*args: Any, **kwargs: Any) -> Any:
    mod = _runtime_modulu_al("otomatik_yedek_al")
    return mod.otomatik_yedek_al(*args, **kwargs)
