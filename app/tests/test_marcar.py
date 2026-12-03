"""Marcar todos e Desmarcar todos (ADR-085): só o que o técnico poderia marcar com o mouse."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTreeWidget,
    QTreeWidgetItem,
    QWidget,
)

from itc_bench.ui import marcar

SIM, NAO = Qt.CheckState.Checked, Qt.CheckState.Unchecked


def _item_lista(lista: QListWidget, texto: str, *, caixa: bool = True, ativo: bool = True) -> None:
    item = QListWidgetItem(texto)
    if caixa:
        item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
        item.setCheckState(NAO)
    if not ativo:
        item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEnabled)
    lista.addItem(item)


def test_lista_pula_desativado_oculto_e_sem_caixa(qtbot):
    lista = QListWidget()
    qtbot.addWidget(lista)
    _item_lista(lista, "a")
    _item_lista(lista, "bloqueada", ativo=False)
    _item_lista(lista, "sem caixa", caixa=False)
    _item_lista(lista, "oculta")
    lista.item(3).setHidden(True)
    marcar.definir(marcar.da_lista(lista), True)
    assert lista.item(0).checkState() == SIM
    assert lista.item(1).checkState() == NAO
    assert lista.item(2).data(Qt.ItemDataRole.CheckStateRole) is None  # não ganhou caixa
    assert lista.item(3).checkState() == NAO


def test_arvore_so_as_folhas_com_caixa(qtbot):
    arvore = QTreeWidget()
    qtbot.addWidget(arvore)
    com = QTreeWidgetItem(["com caixa"])
    com.setCheckState(0, NAO)
    sem = QTreeWidgetItem(["conta recusada"])  # flag padrão marcável, mas sem caixa
    arvore.addTopLevelItems([com, sem])
    assert marcar.da_arvore(arvore) == [com]
    marcar.definir(marcar.da_arvore(arvore), True)
    assert com.checkState(0) == SIM
    assert sem.data(0, Qt.ItemDataRole.CheckStateRole) is None
    marcar.definir(marcar.da_arvore(arvore), False)
    assert com.checkState(0) == NAO


def test_tabela_respeita_o_filtro(qtbot):
    tabela = QTableWidget(3, 2)
    qtbot.addWidget(tabela)
    for r in range(3):
        c = QTableWidgetItem(f"p{r}")
        c.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsUserCheckable)
        c.setCheckState(NAO)
        tabela.setItem(r, 0, c)
    tabela.setRowHidden(1, True)  # escondida pela busca
    marcar.definir(marcar.da_tabela(tabela), True)
    assert [tabela.item(r, 0).checkState() for r in range(3)] == [SIM, NAO, SIM]


def test_botoes_marcam_desmarcam_e_avisam(qtbot):
    pai = QWidget()
    qtbot.addWidget(pai)
    caixas = [QCheckBox("Manhã", pai), QCheckBox("Tarde", pai), QCheckBox("Noite", pai)]
    caixas[2].setEnabled(False)
    chamadas: list[int] = []
    linha = marcar.botoes(
        lambda: marcar.das_caixas(caixas), plural="todas", depois=lambda: chamadas.append(1)
    )
    qtbot.addWidget(linha)
    sim = linha.findChild(QPushButton, "marcar_sim")
    nao = linha.findChild(QPushButton, "marcar_nao")
    assert (sim, nao) == (linha.sim, linha.nao)
    assert (sim.text(), nao.text()) == ("Marcar todas", "Desmarcar todas")
    sim.click()
    assert [c.isChecked() for c in caixas] == [True, True, False]
    nao.click()
    assert [c.isChecked() for c in caixas] == [False, False, False]
    assert chamadas == [1, 1]
    linha.setEnabled(False)  # a tela desativa a linha inteira enquanto trabalha
    assert not sim.isEnabled() and not nao.isEnabled()
