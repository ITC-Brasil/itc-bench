"""Chave desenhada, Aparência e Sincronizar automaticamente (ADR-092)."""

from PySide6.QtWidgets import QApplication

from itc_bench.servicos import preferencias
from itc_bench.ui import tema
from itc_bench.ui.chave import Chave
from itc_bench.ui.janela import Janela
from itc_bench.ui.log_qt import HandlerTela


def test_chave_alterna_e_desenha(qtbot):
    c = Chave()
    qtbot.addWidget(c)
    mudou = []
    c.toggled.connect(mudou.append)
    c.click()
    assert c.isChecked() and mudou == [True]
    c.setChecked(False)  # do código: não avisa
    assert not c.isChecked() and mudou == [True]
    assert not c.grab().isNull()


def test_botoes_de_aparencia_gravam_o_modo(qtbot, monkeypatch):
    gravados = []
    monkeypatch.setattr(preferencias, "gravar_modo", gravados.append)
    tema.aplicar(QApplication.instance(), "claro")
    j = Janela(HandlerTela())
    qtbot.addWidget(j)
    assert not hasattr(j, "chave_modo")
    j.configuracoes.botoes_modo["escuro"].click()
    assert gravados == ["escuro"]
    assert j.configuracoes.botoes_modo["escuro"].isChecked()
    tema.trocar(QApplication.instance(), "claro")


def test_preferencias_sistema_e_auto(tmp_path, monkeypatch):
    preferencias.gravar_modo("sistema", tmp_path)
    assert preferencias.modo(tmp_path) == "sistema"
    monkeypatch.setattr(preferencias, "modo_do_windows", lambda: "escuro")
    assert preferencias.efetivo("sistema") == "escuro"
    assert preferencias.efetivo("claro") == "claro"
    assert preferencias.auto_sincronizar(tmp_path) is True
    preferencias.gravar_auto_sincronizar(False, tmp_path)
    assert preferencias.auto_sincronizar(tmp_path) is False
    assert preferencias.modo(tmp_path) == "sistema"


def test_auto_desligado_nao_sincroniza_e_abrir_volta(qtbot, monkeypatch):
    monkeypatch.setattr(preferencias, "gravar_auto_sincronizar", lambda v: None)
    j = Janela(HandlerTela())
    qtbot.addWidget(j)
    chamadas = []
    monkeypatch.setattr(j, "sincronizar", lambda: chamadas.append(1))
    j.configuracoes.chave_auto.click()
    ligado = j.configuracoes.chave_auto.isChecked()
    j._sincronia_auto()
    assert chamadas == ([1] if ligado else [])
    p = j.configuracoes
    p.abrir_cadastro.click()
    assert p.paginas.currentIndex() == 1
    p.voltar.click()
    assert p.paginas.currentIndex() == 0
