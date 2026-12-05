"""Opção "Efeitos de animação" do Windows (Acessibilidade › Efeitos visuais), por ctypes (ADR-087).

`SystemParametersInfoW(SPI_GETCLIENTAREAANIMATION)` só lê a opção da conta em uso: sem processo,
sem registro, sem gravar nada. Falha na leitura conta como ligada (o padrão do Windows).
"""

import ctypes
import sys
from ctypes import wintypes

SPI_GETCLIENTAREAANIMATION = 0x1042


def animacoes_ligadas() -> bool:
    if sys.platform != "win32":
        return True
    valor = wintypes.BOOL(True)
    ok = ctypes.WinDLL("user32", use_last_error=True).SystemParametersInfoW(
        SPI_GETCLIENTAREAANIMATION, 0, ctypes.byref(valor), 0
    )
    return bool(valor.value) if ok else True
