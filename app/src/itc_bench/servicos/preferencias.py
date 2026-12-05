r"""Preferências de UI do usuário em %LOCALAPPDATA%\ITC\Bench\preferencias.json.

Só preferência visual (ADR-037). Nunca senha, token ou dado de cadastro.
"""

import json
import logging
import winreg
from pathlib import Path

from itc_bench.nucleo import caminhos

log = logging.getLogger("itc_bench.preferencias")

ARQUIVO = "preferencias.json"
MODOS = ("claro", "escuro", "sistema")  # sistema: segue o Windows (ADR-092)
PADRAO = "claro"


def _arquivo(pasta: Path | None) -> Path:
    return (pasta or caminhos.preferencias()) / ARQUIVO


def _ler(pasta: Path | None) -> dict[str, object]:
    arq = _arquivo(pasta)
    if not arq.exists():
        return {}
    try:
        dados = json.loads(arq.read_text(encoding="utf-8"))
    except (OSError, ValueError) as erro:
        # Sem caminho nem mensagem do erro no log: o caminho tem a pasta do perfil (ADR-023).
        log.warning("Preferências ilegíveis; usando o padrão (%s)", type(erro).__name__)
        return {}
    return dados if isinstance(dados, dict) else {}


def modo(pasta: Path | None = None) -> str:
    """Modo claro ou escuro guardado; claro se não houver ou se o valor não for conhecido."""
    valor = _ler(pasta).get("modo")
    return valor if isinstance(valor, str) and valor in MODOS else PADRAO


def _gravar(chave: str, valor: object, pasta: Path | None) -> None:
    dados = _ler(pasta)
    dados[chave] = valor
    arq = _arquivo(pasta)
    arq.parent.mkdir(parents=True, exist_ok=True)
    temporario = arq.with_suffix(".tmp")
    temporario.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
    temporario.replace(arq)


def gravar_modo(valor: str, pasta: Path | None = None) -> None:
    """Grava o modo. Levanta ValueError para modo desconhecido e OSError se não gravar."""
    if valor not in MODOS:
        raise ValueError(f"Modo desconhecido: {valor!r}")
    _gravar("modo", valor, pasta)


CHAVE_TEMA = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"


def modo_do_windows() -> str:
    """Claro ou escuro dos apps no Windows (AppsUseLightTheme); claro se não der para ler."""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, CHAVE_TEMA) as chave:
            valor, _ = winreg.QueryValueEx(chave, "AppsUseLightTheme")
    except OSError:
        return PADRAO
    return "escuro" if valor == 0 else "claro"


def efetivo(modo: str) -> str:
    """O modo que a tela usa: "sistema" vira o claro ou escuro do Windows."""
    return modo_do_windows() if modo == "sistema" else modo


def auto_sincronizar(pasta: Path | None = None) -> bool:
    """Sincronizar o cadastro sozinho em segundo plano; ligado se não houver escolha."""
    valor = _ler(pasta).get("auto_sincronizar")
    return valor if isinstance(valor, bool) else True


def gravar_auto_sincronizar(valor: bool, pasta: Path | None = None) -> None:
    _gravar("auto_sincronizar", bool(valor), pasta)
