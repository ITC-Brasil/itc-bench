"""Botões Marcar todos e Desmarcar todos (ADR-085), no padrão da tela Preparação.

Só mexem na tela: marcam ou desmarcam os itens que o técnico poderia marcar com o mouse
(visíveis, ativos e com caixa de marcar). Nada é aplicado no Windows. Os sinais normais de cada
lista (`itemChanged`, `toggled`) continuam saindo, então a tela reage como a um clique.
"""

from collections.abc import Callable, Iterable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QHBoxLayout,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTreeWidget,
    QTreeWidgetItem,
    QWidget,
)

Marcavel = QListWidgetItem | QTreeWidgetItem | QTableWidgetItem | QCheckBox


def _pode(flags: Qt.ItemFlag, caixa: object) -> bool:
    """Ativo, marcável e já com caixa: linha sem caixa (conta recusada, título) fica de fora."""
    return (
        caixa is not None
        and bool(flags & Qt.ItemFlag.ItemIsUserCheckable)
        and bool(flags & Qt.ItemFlag.ItemIsEnabled)
    )


def da_lista(lista: QListWidget) -> list[QListWidgetItem]:
    itens = (lista.item(i) for i in range(lista.count()))
    return [
        i
        for i in itens
        if i is not None
        and not i.isHidden()
        and _pode(i.flags(), i.data(Qt.ItemDataRole.CheckStateRole))
    ]


def da_arvore(arvore: QTreeWidget) -> list[QTreeWidgetItem]:
    """Itens marcáveis da árvore, em qualquer nível (coluna 0)."""
    saida: list[QTreeWidgetItem] = []

    def visitar(item: QTreeWidgetItem) -> None:
        if item.isHidden():
            return
        caixa = item.data(0, Qt.ItemDataRole.CheckStateRole)
        if item.childCount() == 0 and _pode(item.flags(), caixa):
            saida.append(item)
        for i in range(item.childCount()):
            filho = item.child(i)
            if filho is not None:
                visitar(filho)

    for i in range(arvore.topLevelItemCount()):
        topo = arvore.topLevelItem(i)
        if topo is not None:
            visitar(topo)
    return saida


def da_tabela(tabela: QTableWidget, coluna: int = 0) -> list[QTableWidgetItem]:
    saida: list[QTableWidgetItem] = []
    for linha in range(tabela.rowCount()):
        if tabela.isRowHidden(linha):
            continue
        celula = tabela.item(linha, coluna)
        if celula is not None and _pode(
            celula.flags(), celula.data(Qt.ItemDataRole.CheckStateRole)
        ):
            saida.append(celula)
    return saida


def das_caixas(caixas: Iterable[QCheckBox]) -> list[QCheckBox]:
    return [c for c in caixas if c.isEnabled() and not c.isHidden()]


def definir(itens: Iterable[Marcavel], sim: bool) -> None:
    estado = Qt.CheckState.Checked if sim else Qt.CheckState.Unchecked
    for item in itens:
        if isinstance(item, QCheckBox):
            item.setChecked(sim)
        elif isinstance(item, QTreeWidgetItem):
            item.setCheckState(0, estado)
        else:
            item.setCheckState(estado)


class Botoes(QWidget):
    """Linha padrão (ADR-085): Marcar e Desmarcar, à esquerda, logo abaixo da lista.

    `plural="todas"` para nome feminino. `setEnabled(False)` desativa os dois enquanto a tela
    trabalha. `depois` roda depois de mudar, por exemplo para recontar. `de` diz a que lista os
    botões pertencem quando a tela tem duas ("Marcar todas as contas").
    """

    def __init__(
        self,
        itens: Callable[[], Iterable[Marcavel]],
        *,
        plural: str = "todos",
        depois: Callable[[], None] | None = None,
        de: str = "",
    ) -> None:
        super().__init__()
        plural = f"{plural} {de}".strip()
        self._itens, self._depois = itens, depois
        linha = QHBoxLayout(self)
        linha.setContentsMargins(0, 0, 0, 0)
        self.sim = QPushButton(f"Marcar {plural}")
        self.sim.setObjectName("marcar_sim")
        self.sim.clicked.connect(lambda: self._definir(True))
        self.nao = QPushButton(f"Desmarcar {plural}")
        self.nao.setObjectName("marcar_nao")
        self.nao.clicked.connect(lambda: self._definir(False))
        linha.addWidget(self.sim)
        linha.addWidget(self.nao)
        linha.addStretch()

    def _definir(self, sim: bool) -> None:
        definir(self._itens(), sim)
        if self._depois is not None:
            self._depois()


def botoes(
    itens: Callable[[], Iterable[Marcavel]],
    *,
    plural: str = "todos",
    depois: Callable[[], None] | None = None,
    de: str = "",
) -> Botoes:
    return Botoes(itens, plural=plural, depois=depois, de=de)
