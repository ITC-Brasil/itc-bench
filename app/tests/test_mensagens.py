"""Mensagens do Bench (ADR-088): sucesso some, erro fica, confirmação nomeia a ação."""

from PySide6.QtWidgets import QDialog, QPushButton, QWidget

from itc_bench.ui import mensagens


def _janela(qtbot) -> QWidget:  # type: ignore[no-untyped-def]
    j = QWidget()
    j.resize(900, 600)
    qtbot.addWidget(j)
    j.show()
    return j


def _avisos(j: QWidget) -> list[mensagens.Notificacao]:
    return [n for n in j.findChildren(mensagens.Notificacao) if n.isVisible()]


def test_sucesso_aparece_no_canto_e_some_sozinho(qtbot, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setitem(mensagens.TEMPO_MS, "sucesso", 50)
    j = _janela(qtbot)
    mensagens.sucesso(j, "Conta criada.")
    (n,) = _avisos(j)
    assert n.x() + n.width() <= j.width()
    qtbot.waitUntil(lambda: not _avisos(j), timeout=2000)


def test_erro_fica_ate_fechar(qtbot, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    j = _janela(qtbot)
    mensagens.erro(j, "Falhou.\nlinha 2", "Contas")
    qtbot.wait(100)
    (n,) = _avisos(j)
    fechar = next(b for b in n.findChildren(QPushButton) if b.text() == "Fechar")
    fechar.click()
    qtbot.waitUntil(lambda: not _avisos(j), timeout=2000)


def test_pilha_nao_passa_do_maximo(qtbot) -> None:  # type: ignore[no-untyped-def]
    j = _janela(qtbot)
    for i in range(mensagens.MAXIMO_NA_TELA + 2):
        mensagens.aviso(j, f"aviso {i}")
    qtbot.waitUntil(lambda: len(_avisos(j)) <= mensagens.MAXIMO_NA_TELA, timeout=2000)


def test_mais_linhas_que_cabem_mostram_ver_detalhes(qtbot) -> None:  # type: ignore[no-untyped-def]
    j = _janela(qtbot)
    mensagens.sucesso(j, "\n".join(f"l{i}" for i in range(7)))
    (n,) = _avisos(j)
    assert any(b.text() == "Ver detalhes (+3)" for b in n.findChildren(QPushButton))


def test_confirmar_nomeia_a_acao_e_cancelar_e_o_padrao(qtbot, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    vistos: list[tuple[str, str, bool]] = []

    def exec_(caixa: QDialog) -> int:
        botoes = caixa.findChildren(QPushButton)
        padrao = next(b for b in botoes if b.isDefault())
        sim = next(b for b in botoes if not b.isDefault())
        vistos.append((sim.text(), sim.objectName(), padrao.text() == "Cancelar"))
        return int(QDialog.DialogCode.Rejected)

    monkeypatch.setattr(QDialog, "exec", exec_)
    assert mensagens.confirmar(None, "Excluir", "Excluir a conta?") is False
    assert mensagens.confirmar(None, "Aplicar mudanças?", "...") is False
    assert vistos == [("Excluir", "confirmarPerigo", True), ("Confirmar", "primario", True)]


def test_sem_janela_visivel_abre_a_caixa(monkeypatch) -> None:
    abertas: list[str] = []
    monkeypatch.setattr(
        mensagens, "detalhes", lambda _p, t, _x, tipo: abertas.append(f"{tipo}:{t}")
    )
    mensagens.erro(None, "Sem rede.", "Entrar")
    assert abertas == ["erro:Entrar"]


def test_erro_do_windows_vira_texto_claro_com_detalhe(qtbot) -> None:  # type: ignore[no-untyped-def]
    j = _janela(qtbot)
    mensagens.erro(j, "Não foi possível criar a conta: The account already exists.", "Contas")
    (n,) = _avisos(j)
    textos = [r.text() for r in n.findChildren(type(n.findChild(QWidget, "notificacaoTexto")))]
    assert any("Escolha outro nome." in t for t in textos)


def test_falha_devolve_o_texto_curto(qtbot, caixas_abertas) -> None:  # type: ignore[no-untyped-def]
    texto = mensagens.falha(None, "Acesso negado.")
    assert texto.startswith("Falhou: O Windows negou acesso.")
    assert caixas_abertas and "Detalhe técnico:\nAcesso negado." in caixas_abertas[0][2]
