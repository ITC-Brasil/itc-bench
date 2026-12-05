"""Erro do Windows em português de técnico (ADR-089)."""

import pytest

from itc_bench.nucleo import erros


@pytest.mark.parametrize(
    ("cru", "esperado"),
    [
        (
            "Não foi possível criar a conta: The account already exists.",
            "Não consegui criar a conta: o nome já existe neste computador. Escolha outro nome.",
        ),
        (
            "Não foi possível criar a conta: A senha não atende aos requisitos de complexidade.",
            "Não consegui criar a conta: a senha não atende às regras de senha do Windows. Use "
            "uma senha mais longa, com maiúsculas, minúsculas e números.",
        ),
        (
            "Acesso negado.",
            "O Windows negou acesso. Abra o Bench como administrador e tente de novo.",
        ),
        (
            "Falha do PowerShell (código 1).",
            "O PowerShell parou com erro. Tente de novo. Se repetir, abra Registro e envie o log "
            "ao suporte.",
        ),
        (
            "O nome da conta não pode ser igual ao nome do computador.",
            "O nome da conta é igual ao nome do computador. Escolha outro nome para a conta, ou "
            "mude antes o nome do computador em Identificação.",
        ),
    ],
)
def test_traduz_e_guarda_o_original(cru: str, esperado: str) -> None:
    assert erros.amigavel(cru) == (esperado, cru)


def test_desconhecido_fica_como_veio() -> None:
    assert erros.amigavel("Algo inesperado.") == ("Algo inesperado.", None)


def test_mensagem_ja_clara_do_bench_nao_vira_outra() -> None:
    # As mensagens próprias do Bench que já dizem o que fazer não devem perder o sentido.
    texto, _ = erros.amigavel("A conta não existe mais. Atualize a lista.")
    assert "Atualize" in texto


def test_mensagem_que_ja_orienta_fica_igual() -> None:
    texto = "É o último administrador ativo: crie ou promova outro antes."
    assert erros.amigavel(texto) == (texto, None)
