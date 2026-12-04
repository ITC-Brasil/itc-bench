"""Animações (ADR-087): chegam ao fim sozinhas e somem com a opção do Windows desligada."""

import pytest
from PySide6.QtWidgets import QWidget

from itc_bench.ui import animacao
from itc_bench.ui.indicadores import Anel, Barra


@pytest.fixture
def ligadas(monkeypatch):
    def definir(valor: bool) -> None:
        monkeypatch.setattr(animacao, "ligadas", lambda: valor)

    return definir


def test_sem_animacao_o_valor_vai_direto(qtbot, ligadas):
    ligadas(False)
    anel = Anel()
    qtbot.addWidget(anel)
    anel.definir(0.4, "40%")
    assert anel._valor.atual == pytest.approx(0.4)


def test_com_animacao_o_valor_anda_ate_o_alvo(qtbot, ligadas):
    ligadas(True)
    barra = Barra()
    qtbot.addWidget(barra)
    barra.definir(0.8)
    assert barra.fracao == pytest.approx(0.8)  # o alvo vale na hora; só a pintura anda
    assert barra._valor.atual < 0.8
    qtbot.waitUntil(lambda: barra._valor.atual == pytest.approx(0.8), timeout=3000)


def test_aparecer_tira_o_efeito_no_fim(qtbot, ligadas):
    ligadas(True)
    w = QWidget()
    qtbot.addWidget(w)
    animacao.aparecer(w, ms=50)
    assert w.graphicsEffect() is not None
    qtbot.waitUntil(lambda: w.graphicsEffect() is None, timeout=3000)


def test_aparecer_desligado_nao_mexe(qtbot, ligadas):
    ligadas(False)
    w = QWidget()
    qtbot.addWidget(w)
    animacao.aparecer(w)
    assert w.graphicsEffect() is None


def test_barra_de_atividade_segue_as_tarefas(qtbot, ligadas):
    ligadas(True)
    barra = animacao.BarraAtividade()
    qtbot.addWidget(barra)
    barra.definir(2)
    assert barra.ativa
    barra.definir(0)
    assert not barra.ativa


def test_aviso_some_sozinho_e_um_novo_troca_o_anterior(qtbot, ligadas):
    ligadas(False)
    janela = QWidget()
    janela.resize(800, 600)
    qtbot.addWidget(janela)
    janela.show()
    animacao.avisar(janela, "Conta A: aplicado")
    primeiro = animacao._ultimo
    assert primeiro is not None and primeiro.isVisible()
    animacao.avisar(janela, "\n".join(f"linha {i}" for i in range(6)))
    assert not primeiro.isVisible() and animacao._ultimo is not primeiro
    animacao._ultimo.fechar()
    assert not animacao._ultimo.isVisible()


def test_hover_suave_acende_e_apaga(qtbot, ligadas):
    from PySide6.QtCore import QEvent
    from PySide6.QtWidgets import QApplication, QPushButton

    ligadas(True)
    b = QPushButton("Início")
    qtbot.addWidget(b)
    h = animacao.HoverSuave(b, "#242424", ms=30)
    QApplication.sendEvent(b, QEvent(QEvent.Type.Enter))
    qtbot.waitUntil(lambda: h._alfa == 255, timeout=2000)
    assert "rgba(36, 36, 36, 255)" in b.styleSheet()
    QApplication.sendEvent(b, QEvent(QEvent.Type.Leave))
    qtbot.waitUntil(lambda: h._alfa == 0, timeout=2000)


def test_contar_texto_mantem_casas_e_separador():
    assert animacao.contar_texto("45%", 0.5) == "22%" or animacao.contar_texto("45%", 0.5) == "23%"
    assert (
        animacao.contar_texto("120,5 GB", 0.5) == "60,2 GB"
        or animacao.contar_texto("120,5 GB", 0.5) == "60,3 GB"
    )
    assert animacao.contar_texto("3/12", 0.0, so_primeiro=True) == "0/12"
    assert animacao.contar_texto("3/12", 1.0) == "3/12"


def test_contar_chega_no_texto_final(qtbot, ligadas):
    from PySide6.QtWidgets import QLabel

    ligadas(True)
    r = QLabel("—")
    qtbot.addWidget(r)
    animacao.contar(r, "16 GB", ms=50)
    qtbot.waitUntil(lambda: r.text() == "16 GB", timeout=2000)
    ligadas(False)
    animacao.contar(r, "32 GB")
    assert r.text() == "32 GB"


def test_sumir_chama_depois(qtbot, ligadas):
    ligadas(True)
    w = QWidget()
    qtbot.addWidget(w)
    w.show()
    feito: list[int] = []
    animacao.sumir(w, 30, lambda: feito.append(1))
    qtbot.waitUntil(lambda: feito == [1], timeout=2000)
    assert w.graphicsEffect() is None


def test_botao_ocupado_anima_e_devolve_o_texto(qtbot, ligadas):
    from PySide6.QtWidgets import QPushButton

    ligadas(True)
    b = QPushButton("Aplicar")
    qtbot.addWidget(b)
    o = animacao.BotaoOcupado()
    o.focou(None, b)
    o.ativas(1)
    assert b.text().startswith("Aplicar .")
    o.ativas(0)
    assert b.text() == "Aplicar"


def test_botao_ocupado_larga_se_a_tela_trocar_o_texto(qtbot, ligadas):
    from PySide6.QtWidgets import QPushButton

    ligadas(True)
    b = QPushButton("Instalar")
    qtbot.addWidget(b)
    o = animacao.BotaoOcupado()
    o.focou(None, b)
    o.ativas(1)
    b.setText("Cancelar")
    o._girar()
    o.ativas(0)
    assert b.text() == "Cancelar"


def test_pulsar_volta_ao_tema(qtbot, ligadas):
    from PySide6.QtWidgets import QPushButton

    ligadas(True)
    b = QPushButton("Início")
    qtbot.addWidget(b)
    animacao.pulsar(b, "#C0392B", vezes=1, ms=60)
    qtbot.waitUntil(lambda: "rgba(192, 57, 43" in b.styleSheet(), timeout=2000)
    qtbot.waitUntil(lambda: b.styleSheet() == "", timeout=2000)


def test_trocar_suave_troca_na_hora_e_a_foto_some(qtbot, ligadas):
    from PySide6.QtWidgets import QLabel

    ligadas(True)
    janela = QWidget()
    janela.resize(300, 200)
    qtbot.addWidget(janela)
    janela.show()
    qtbot.waitExposed(janela)
    trocou: list[int] = []
    animacao.trocar_suave(janela, lambda: trocou.append(1), ms=40)
    assert trocou == [1]
    assert janela.findChildren(QLabel)
    qtbot.waitUntil(lambda: not janela.findChildren(QLabel), timeout=2000)
