"""Erro do Windows em português de técnico (ADR-089): o que houve e o que fazer.

A mensagem crua (do Windows, do PowerShell, da rede) não some: vai para o "Ver detalhes" e para o
log. Aqui só se reconhece o tipo da falha por padrões conhecidos, em português e em inglês (o
Windows da máquina pode estar em qualquer um). Sem padrão conhecido, a mensagem fica como veio.
"""

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Explicacao:
    oque: str  # "o nome já existe neste computador"
    fazer: str  # "Escolha outro nome."


# Ordem importa: o mais específico primeiro.
_REGRAS: tuple[tuple[re.Pattern[str], Explicacao], ...] = tuple(
    (re.compile(padrao, re.IGNORECASE), Explicacao(oque, fazer))
    for padrao, oque, fazer in (
        (
            r"nome do computador",
            "o nome da conta é igual ao nome do computador",
            "Escolha outro nome para a conta, ou mude antes o nome do computador em Identificação.",
        ),
        (
            r"já existe|already exists|NameInUse|\b1316\b|\b2224\b",
            "o nome já existe neste computador",
            "Escolha outro nome.",
        ),
        (
            r"senha.*(requisit|complexidade|histórico|mínimo)|password does not meet|\b2245\b",
            "a senha não atende às regras de senha do Windows",
            "Use uma senha mais longa, com maiúsculas, minúsculas e números.",
        ),
        (
            r"\b1326\b|nome de usuário ou senha incorret|logon failure|user name or password",
            "usuário ou senha incorretos",
            "Confira o usuário e a senha e tente de novo.",
        ),
        (
            r"sessão aberta|is logged on|is currently logged|usuário conectado",
            "a conta está com a sessão aberta",
            "Encerre a sessão dela (Contas › Encerrar sessões…) ou reinicie e tente de novo.",
        ),
        (
            r"acesso negado|access is denied|access denied|0x80070005|UnauthorizedAccess|"
            r"requer elevação|requires elevation|\b740\b",
            "o Windows negou acesso",
            "Abra o Bench como administrador e tente de novo.",
        ),
        (
            r"sendo usad[oa] por outro processo|being used by another process|"
            r"arquivo em uso|file in use",
            "um arquivo está em uso por outro programa",
            "Feche os programas da conta (ou encerre a sessão dela) e tente de novo.",
        ),
        (
            r"espaço (em disco )?insuficiente|not enough space|disk (is )?full|0x80070070",
            "falta espaço no disco",
            "Libere espaço (tela Limpeza) e tente de novo.",
        ),
        (
            r"tempo esgotado|timed? ?out|tempo limite",
            "o Windows demorou demais para responder",
            "Clique em Atualizar e tente de novo. Se repetir, reinicie a máquina.",
        ),
        (
            r"getaddrinfo|ConnectError|ConnectTimeout|conex[aã]o recusada|connection refused|"
            r"rede inacess[ií]vel|network is unreachable|Name or service not known|"
            r"não foi possível conectar|could not connect|resolver o nome",
            "não consegui falar com o servidor",
            "Confira a rede (Wi-Fi ou cabo) e tente de novo.",
        ),
        (
            r"não (foi possível )?encontr|cannot find|could not find|"
            r"not found|0x80070002",
            "o Windows não encontrou o item",
            "Clique em Atualizar: a lista pode estar desatualizada.",
        ),
        (
            r"falha do powershell|powershell_\d+|saída inválida",
            "o PowerShell parou com erro",
            "Tente de novo. Se repetir, abra Registro e envie o log ao suporte.",
        ),
    )
)


# Mensagem que já diz o que fazer (as do próprio Bench) fica como está.
_JA_ORIENTA = re.compile(
    r"\b(Atualize|Escolha|Crie|crie|Saia|saia|Rode|Corrija|Confira|Clique|Abra|Feche|Encerre|"
    r"Libere|Reinicie|reinicie|Conecte|conecte|sincronize|Tente)\b"
)


def explicar(texto: str) -> Explicacao | None:
    """O tipo da falha, se for um conhecido."""
    for padrao, explicacao in _REGRAS:
        if padrao.search(texto):
            return explicacao
    return None


def amigavel(texto: str) -> tuple[str, str | None]:
    """(texto para a tela, detalhe técnico ou None).

    "Não foi possível criar a conta: The account already exists." vira
    "Não consegui criar a conta: o nome já existe neste computador. Escolha outro nome." e a
    frase do Windows vai para o detalhe. Sem padrão conhecido, nada muda.
    """
    texto = texto.strip()
    if _JA_ORIENTA.search(texto):
        return texto, None
    e = explicar(texto)
    if e is None:
        return texto, None
    acao, sep, _resto = texto.partition(":")
    acao = acao.strip().rstrip(".")
    if sep and 0 < len(acao) <= 60:
        acao = re.sub(r"^Não foi possível ", "Não consegui ", acao)
        frase = f"{acao}: {e.oque}."
    else:
        frase = e.oque[0].upper() + e.oque[1:] + "."
    return f"{frase} {e.fazer}", texto
