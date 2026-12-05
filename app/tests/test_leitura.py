"""Leitura padrão (ADR-088): topo com Lido às, Lendo… com esqueleto, fila ao abrir."""

from PySide6.QtWidgets import QPushButton, QVBoxLayout, QWidget

from itc_bench.ui import leitura
from itc_bench.ui.leitura import Fonte, Leitura


class _Tela(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.painel = QWidget(self)
        self.no_topo: list[QWidget] = []

    def acoes_topo(self, *widgets: QWidget) -> None:
        self.no_topo.extend(widgets)


class _Painel(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.ocupado = self.lido = False
        self.leituras = 0
        self.atualizar = QPushButton("Atualizar")
        QVBoxLayout(self).addWidget(self.atualizar)

    def carregar(self) -> None:
        self.leituras += 1
        self._ocupar(True)

    def terminar(self) -> None:
        self.lido = True
        self._ocupar(False)

    def _ocupar(self, ocupado: bool) -> None:
        self.ocupado = ocupado


def _montar(qtbot, ao_abrir=True):  # type: ignore[no-untyped-def]
    tela, painel = _Tela(), _Painel()
    qtbot.addWidget(tela)
    qtbot.addWidget(painel)
    lei = Leitura(tela)
    fonte = Fonte("x", painel, "carregar", lambda: painel.lido, ao_abrir=ao_abrir)
    lei.registrar(fonte, tela)
    return lei, fonte, tela, painel


def test_topo_recebe_lido_as_e_atualizar(qtbot) -> None:  # type: ignore[no-untyped-def]
    _lei, fonte, tela, painel = _montar(qtbot)
    assert tela.no_topo == [fonte.rotulo, painel.atualizar]


def test_lendo_com_esqueleto_e_depois_lido_as(qtbot) -> None:  # type: ignore[no-untyped-def]
    _lei, fonte, tela, painel = _montar(qtbot)
    tela.show()
    painel.carregar()
    assert fonte.rotulo.text() == "Lendo…"
    assert fonte.esqueleto is not None and fonte.esqueleto.isVisible()
    painel.terminar()
    assert fonte.rotulo.text().startswith("Lido às ")
    assert not fonte.esqueleto.isVisible()


def test_releitura_nao_cobre_com_esqueleto(qtbot) -> None:  # type: ignore[no-untyped-def]
    _lei, fonte, tela, painel = _montar(qtbot)
    tela.show()
    painel.carregar()
    painel.terminar()
    painel.carregar()
    assert fonte.rotulo.text() == "Lendo…"
    assert fonte.esqueleto is not None and not fonte.esqueleto.isVisible()


def test_acao_sem_leitura_mantem_lido_as(qtbot) -> None:  # type: ignore[no-untyped-def]
    _lei, fonte, _tela, painel = _montar(qtbot)
    painel.carregar()
    painel.terminar()
    lido = fonte.rotulo.text()
    painel._ocupar(True)
    painel._ocupar(False)
    assert fonte.rotulo.text() == lido


def test_fila_ao_abrir_le_so_o_que_falta(qtbot, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setattr(leitura, "LER_AO_ABRIR", True)
    monkeypatch.setattr(leitura, "ESPERA_INICIAL_MS", 0)
    lei, _f, _t, painel = _montar(qtbot)
    _l2, _f2, _t2, fora = _montar(qtbot, ao_abrir=False)
    lei.fontes.append(_f2)
    lei.ler_ao_abrir()
    qtbot.waitUntil(lambda: painel.leituras == 1, timeout=2000)
    painel.terminar()
    qtbot.wait(leitura.ENTRE_TELAS_MS + 100)
    assert fora.leituras == 0
    lei.ler_ao_abrir()  # uma vez só
    qtbot.wait(50)
    assert painel.leituras == 1
