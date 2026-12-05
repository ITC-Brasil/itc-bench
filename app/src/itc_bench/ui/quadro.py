"""Tela Notas (ADR-091): quadro Pendente, Fazendo, Feito. Regras em `servicos/quadro.py`."""

from collections.abc import Callable
from datetime import datetime

from PySide6.QtCore import QModelIndex, QPersistentModelIndex, QRect, QRectF, QSize, Qt, Signal
from PySide6.QtGui import (
    QBrush,
    QColor,
    QDragEnterEvent,
    QDragLeaveEvent,
    QDragMoveEvent,
    QDropEvent,
    QFont,
    QFontMetrics,
    QIcon,
    QPainter,
    QPen,
    QPixmap,
)
from PySide6.QtWidgets import (
    QAbstractButton,
    QAbstractItemView,
    QButtonGroup,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPlainTextEdit,
    QPushButton,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QVBoxLayout,
    QWidget,
)

from itc_bench.nucleo.log import log
from itc_bench.servicos import quadro as qd
from itc_bench.ui import mensagens, tema
from itc_bench.ui import texto as txt
from itc_bench.ui.contas import _bloco, _rotulo

AJUDA = (
    "Quadro do que falta fazer neste notebook, para quem pegar a máquina depois saber onde "
    "parou. Fica gravado só neste PC e vale para todas as contas que abrirem o Bench nele.\n\n"
    "Colunas\n"
    "Pendente, Fazendo e Feito. Arraste o cartão com o mouse até outra coluna (a coluna de "
    "destino ganha uma borda tracejada), ou escolha o cartão e use Voltar coluna ou Avançar "
    "coluna. Para trocar a ordem, arraste o cartão para cima ou para baixo na mesma coluna: ele "
    "fica onde for solto. Cartão novo entra no fim da coluna.\n\n"
    "Notas do técnico\n"
    "1. Escreva em O que está pendente? e clique em Adicionar: o cartão entra em Pendente com o "
    "seu login. Para escrever também uma nota (detalhes, peça, contato), use Adicionar com "
    "nota…: abre a caixa com o texto, a nota e a cor.\n"
    "2. As bolinhas ao lado do campo mudam a cor na hora do cartão escolhido; sem cartão "
    "escolhido, valem para o próximo cartão. São cores de bloco de notas "
    "(amarelo, verde, azul, rosa, laranja ou roxo). Os automáticos ficam cinza.\n"
    "3. Editar (ou dois cliques no cartão) muda o texto, a nota e a cor. Apagar tira o cartão.\n\n"
    "Cartões automáticos\n"
    "O Bench cria sozinho, marcados com ⚙, quando acha: alertas do Início, etapas da "
    "Configuração pendentes ou com falha, reinício pendente, e programas de Acesso remoto ou de "
    "Programas que faltam ou estão desatualizados. Quando a tela de onde ele veio é lida de novo "
    "e o problema sumiu, o cartão vai sozinho para Feito; se o problema voltar, volta para "
    "Pendente. Ir para a tela abre a tela que resolve.\n\n"
    "Limpar Feitos apaga todos os cartões de Feito (pede confirmação). O quadro guarda os 50 "
    "Feitos mais recentes."
)

_PAPEL = Qt.ItemDataRole.UserRole

# Tons de bloco de notas, claros nos dois temas, com texto escuro (ADR-091).
TOM: dict[str, str] = {
    "amarelo": "#FFF1A8",
    "verde": "#CDEFC6",
    "azul": "#C9E2FF",
    "rosa": "#FFD3E2",
    "laranja": "#FFDAB3",
    "roxo": "#E3D7FF",
    "": "#E4E6EA",  # automático
}
NOME_COR: dict[str, str] = {c: c.capitalize() for c in qd.CORES}
QUEBRA = chr(10)
TEXTO_NOTA = "#1F1F1F"


def amostra(cor: str, lado: int = 16) -> QIcon:
    """Bolinha da cor, para a lista de cores do Editar."""
    imagem = QPixmap(lado, lado)
    imagem.fill(Qt.GlobalColor.transparent)
    pintor = QPainter(imagem)
    pintor.setRenderHint(QPainter.RenderHint.Antialiasing)
    fundo = QColor(TOM.get(cor, TOM[""]))
    pintor.setBrush(fundo)
    pintor.setPen(QPen(fundo.darker(135), 1))
    pintor.drawEllipse(1, 1, lado - 2, lado - 2)
    pintor.end()
    return QIcon(imagem)


def _quando(iso: str) -> str:
    try:
        return datetime.fromisoformat(iso).strftime("%d/%m %H:%M")
    except ValueError:
        return ""


def texto_cartao(c: qd.Cartao) -> str:
    cabeca = ("⚙ " if c.automatico else "") + c.titulo
    rodape = " · ".join(p for p in (c.autor, _quando(c.mudado)) if p)
    partes = [cabeca]
    if c.nota:
        partes.append(c.nota)
    if rodape:
        partes.append(rodape)
    return "\n".join(partes)


class Edicao(QDialog):
    def __init__(
        self, pai: QWidget | None, titulo: str, nota: str, cor: str, nome: str = "Editar cartão"
    ) -> None:
        super().__init__(pai)
        self.setWindowTitle(nome)
        v = QVBoxLayout(self)
        v.addWidget(_rotulo("O que está pendente"))
        self.titulo = QLineEdit(titulo)
        v.addWidget(self.titulo)
        v.addWidget(_rotulo("Nota"))
        self.nota = QPlainTextEdit(nota)
        v.addWidget(self.nota)
        v.addWidget(_rotulo("Cor"))
        self.cor = QComboBox()
        for c in qd.CORES:
            self.cor.addItem(amostra(c), NOME_COR[c], c)
        self.cor.setCurrentIndex(max(0, self.cor.findData(cor)))
        v.addWidget(self.cor)
        botoes = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        botoes.accepted.connect(self.accept)
        botoes.rejected.connect(self.reject)
        v.addWidget(botoes)


class Nota(QStyledItemDelegate):
    """Desenha o cartão como nota adesiva: canto arredondado, cor do cartão, borda na seleção."""

    MARGEM = 10

    def _largura(self, opcao: QStyleOptionViewItem) -> int:
        # Largura da coluna, não a do `opcao.rect`: no cálculo da altura ele pode vir velho ou
        # vazio, e o cartão de baixo ficava por cima do de cima.
        lista = self.parent()
        largura = opcao.rect.width()
        if isinstance(lista, QListWidget) and lista.viewport().width() > 0:
            largura = lista.viewport().width() - 2 * lista.spacing()
        return max(60, largura - 2 * self.MARGEM - 4)

    ESPACO = 4  # entre o título e o resto

    @staticmethod
    def _partes(indice: QModelIndex | QPersistentModelIndex) -> tuple[str, str]:
        """Primeira linha é o título (em negrito); o resto é nota e rodapé."""
        titulo, _, resto = str(indice.data(Qt.ItemDataRole.DisplayRole) or "").partition(QUEBRA)
        return titulo, resto

    @staticmethod
    def _negrito(fonte: QFont) -> QFont:
        f = QFont(fonte)
        f.setBold(True)
        return f

    def _alturas(self, opcao: QStyleOptionViewItem, titulo: str, resto: str) -> tuple[int, int]:
        largura = self._largura(opcao)
        caixa = QRect(0, 0, largura, 10_000)
        quebra = int(Qt.TextFlag.TextWordWrap)
        a1 = QFontMetrics(self._negrito(opcao.font)).boundingRect(caixa, quebra, titulo).height()
        a2 = opcao.fontMetrics.boundingRect(caixa, quebra, resto).height() if resto else 0
        return a1, a2

    def sizeHint(
        self, opcao: QStyleOptionViewItem, indice: QModelIndex | QPersistentModelIndex
    ) -> QSize:
        titulo, resto = self._partes(indice)
        a1, a2 = self._alturas(opcao, titulo, resto)
        extra = self.ESPACO if resto else 0
        return QSize(self._largura(opcao), a1 + extra + a2 + 2 * self.MARGEM + 4)

    def paint(
        self,
        pintor: QPainter,
        opcao: QStyleOptionViewItem,
        indice: QModelIndex | QPersistentModelIndex,
    ) -> None:
        p = tema.atual()
        cor = indice.data(Qt.ItemDataRole.BackgroundRole)
        fundo = cor.color() if isinstance(cor, QBrush) else QColor(TOM[""])
        escolhido = bool(opcao.state & QStyle.StateFlag.State_Selected)
        r = QRectF(opcao.rect).adjusted(2, 2, -2, -2)
        pintor.save()
        pintor.setRenderHint(QPainter.RenderHint.Antialiasing)
        pintor.setBrush(fundo)
        pintor.setPen(QPen(QColor(p.destaque), 2.5) if escolhido else QPen(fundo.darker(115), 1))
        pintor.drawRoundedRect(r, 8, 8)
        titulo, resto = self._partes(indice)
        a1, _ = self._alturas(opcao, titulo, resto)
        area = r.adjusted(self.MARGEM, self.MARGEM, -self.MARGEM, -self.MARGEM)
        quebra = int(Qt.TextFlag.TextWordWrap)
        pintor.setPen(QColor(TEXTO_NOTA))
        pintor.setFont(self._negrito(opcao.font))
        pintor.drawText(area, quebra, titulo)
        if resto:
            pintor.setFont(opcao.font)
            pintor.drawText(area.adjusted(0, a1 + self.ESPACO, 0, 0), quebra, resto)
        pintor.restore()


class ColunaLista(QListWidget):
    """Coluna do quadro que aceita cartão arrastado de outra coluna.

    O Qt não move o item sozinho: a coluna só avisa (id, coluna) e o painel grava e relê.
    """

    soltou = Signal(str, str, object)  # id do cartão, coluna de destino, id de antes (ou None)

    def __init__(self, coluna: qd.Coluna) -> None:
        super().__init__()
        self.coluna = coluna
        self.setObjectName("quadroLista")
        self.setProperty("coluna", coluna)
        self.setWordWrap(True)
        self.setSpacing(2)
        self.setItemDelegate(Nota(self))
        self.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.setDragEnabled(True)
        self.setAcceptDrops(True)
        self.setDropIndicatorShown(False)
        self.setDragDropMode(QAbstractItemView.DragDropMode.DragDrop)
        self.setDefaultDropAction(Qt.DropAction.MoveAction)
        self.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)

    def _origem(self, evento: QDropEvent | QDragMoveEvent) -> "ColunaLista | None":
        """Coluna de onde veio o cartão (esta mesma, para trocar de lugar)."""
        origem = evento.source()
        return origem if isinstance(origem, ColunaLista) else None

    def antes_de(self, y: int) -> str | None:
        """Id do cartão que fica logo depois do ponto solto; None = fim da coluna."""
        for i in range(self.count()):
            r = self.visualItemRect(self.item(i))
            if y < r.center().y():
                return str(self.item(i).data(_PAPEL))
        return None

    def dragEnterEvent(self, evento: QDragEnterEvent) -> None:
        if self._origem(evento) is not None:
            self.setProperty("alvo", True)
            self.style().polish(self)
            evento.acceptProposedAction()
        else:
            evento.ignore()

    def dragMoveEvent(self, evento: QDragMoveEvent) -> None:
        if self._origem(evento) is not None:
            evento.acceptProposedAction()
        else:
            evento.ignore()

    def dragLeaveEvent(self, evento: QDragLeaveEvent) -> None:
        self._sem_alvo()
        super().dragLeaveEvent(evento)

    def _sem_alvo(self) -> None:
        self.setProperty("alvo", False)
        self.style().polish(self)

    def dropEvent(self, evento: QDropEvent) -> None:
        self._sem_alvo()
        origem = self._origem(evento)
        itens = origem.selectedItems() if origem is not None else []
        if not itens:
            evento.ignore()
            return
        # CopyAction: o Qt não apaga o item da origem; quem refaz as listas é o painel.
        evento.setDropAction(Qt.DropAction.CopyAction)
        evento.accept()
        id_ = str(itens[0].data(_PAPEL))
        antes = self.antes_de(evento.position().toPoint().y())
        self.soltou.emit(id_, self.coluna, antes if antes != id_ else self._depois(id_))

    def _depois(self, id_: str) -> str | None:
        """Soltou em cima de si mesmo: fica onde está (antes do cartão seguinte)."""
        for i in range(self.count() - 1):
            if self.item(i).data(_PAPEL) == id_:
                return str(self.item(i + 1).data(_PAPEL))
        return None


class PainelQuadro(QWidget):
    pendentes = Signal(int)  # Pendente + Fazendo, para o selo do menu
    abrir = Signal(str)  # chave da tela que resolve

    def __init__(self, obter_tecnico: Callable[[], str], servico: qd.Quadro | None = None) -> None:
        super().__init__()
        self.obter_tecnico = obter_tecnico
        self.servico = servico if servico is not None else qd.Quadro()
        self.cartoes: dict[str, qd.Cartao] = {}
        v = QVBoxLayout(self)

        nova = QHBoxLayout()
        self.campo = QLineEdit()
        self.campo.setPlaceholderText("O que está pendente?")
        self.campo.setMaxLength(200)
        self.campo.returnPressed.connect(lambda: self._adicionar())
        self.adicionar = QPushButton("Adicionar")
        self.adicionar.setObjectName("primario")
        self.adicionar.clicked.connect(lambda: self._adicionar())
        nova.addWidget(self.campo, 1)
        self.cores = QButtonGroup(self)
        self.cores.buttonClicked.connect(self._pintar)
        for c in qd.CORES:
            b = QPushButton()
            b.setCheckable(True)
            b.setFixedSize(22, 22)
            b.setToolTip(
                txt.dica(f"{NOME_COR[c]}: muda a cor do cartão escolhido, ou do próximo cartão")
            )
            b.setAccessibleName(f"Cor {NOME_COR[c]}")
            b.setStyleSheet(
                f"QPushButton {{ background: {TOM[c]}; border: 1px solid #888;"
                " border-radius: 11px; min-width: 0; padding: 0; }"
                "QPushButton:checked { border: 3px solid #333; }"
                "QPushButton:focus { border: 2px solid #333; }"
            )
            b.setProperty("cor", c)
            b.setChecked(c == qd.COR_PADRAO)
            self.cores.addButton(b)
            nova.addWidget(b)
        nova.addWidget(self.adicionar)
        self.com_nota = QPushButton("Adicionar com nota…")
        self.com_nota.clicked.connect(self._adicionar_com_nota)
        nova.addWidget(self.com_nota)
        v.addLayout(nova)

        colunas = QHBoxLayout()
        self.listas: dict[qd.Coluna, ColunaLista] = {}
        self.titulos: dict[qd.Coluna, QLabel] = {}
        for coluna in qd.COLUNAS:
            bloco, vb = _bloco(qd.TITULO_COLUNA[coluna])
            self.titulos[coluna] = vb.itemAt(0).widget()  # type: ignore[assignment, union-attr]
            lista = ColunaLista(coluna)
            lista.soltou.connect(self._soltou)
            lista.itemSelectionChanged.connect(lambda c=coluna: self._escolheu(c))
            lista.itemDoubleClicked.connect(lambda _i: self._editar())
            vb.addWidget(lista, 1)
            self.listas[coluna] = lista
            colunas.addWidget(bloco, 1)
        v.addLayout(colunas, 1)

        acoes = QHBoxLayout()
        self.voltar = QPushButton("Voltar coluna")
        self.avancar = QPushButton("Avançar coluna")
        self.editar = QPushButton("Editar")
        self.ir = QPushButton("Ir para a tela")
        self.apagar = QPushButton("Apagar")
        self.limpar = QPushButton("Limpar Feitos")
        self.voltar.clicked.connect(lambda: self._mover(-1))
        self.avancar.clicked.connect(lambda: self._mover(1))
        self.editar.clicked.connect(self._editar)
        self.ir.clicked.connect(self._ir)
        self.apagar.clicked.connect(self._apagar)
        self.limpar.clicked.connect(self._limpar)
        for b in (self.voltar, self.avancar, self.editar, self.ir, self.apagar):
            acoes.addWidget(b)
        acoes.addStretch(1)
        acoes.addWidget(self.limpar)
        v.addLayout(acoes)
        self.estado = _rotulo("")
        v.addWidget(self.estado)
        self.recarregar()

    # ------------------------------------------------------------ leitura

    def recarregar(self) -> None:
        escolhido = self.escolhido()
        try:
            todos = self.servico.cartoes()
        except RuntimeError as e:
            self.estado.setText(mensagens.falha(self, str(e)))
            return
        self.cartoes = {c.id: c for c in todos}
        for coluna, lista in self.listas.items():
            lista.blockSignals(True)
            lista.clear()
            dela = [c for c in todos if c.coluna == coluna]
            # Ordem do arquivo: o técnico arrasta para trocar de lugar; cartão novo vai para o
            # fim. Mudar cor ou texto não tira o cartão do lugar.
            for c in dela:
                item = QListWidgetItem(texto_cartao(c))
                item.setData(_PAPEL, c.id)
                item.setBackground(QColor(TOM.get(c.cor, TOM[""])))
                item.setForeground(QColor(TEXTO_NOTA))
                item.setToolTip(txt.dica(c.nota or c.titulo))
                lista.addItem(item)
                if escolhido is not None and c.id == escolhido.id:
                    item.setSelected(True)
                    lista.setCurrentItem(item)
            lista.blockSignals(False)
            self.titulos[coluna].setText(f"{qd.TITULO_COLUNA[coluna]} ({len(dela)})")
        self._botoes()
        self.pendentes.emit(sum(1 for c in todos if c.coluna != "feito"))

    def _pintar(self, botao: QAbstractButton) -> None:
        """Com um cartão escolhido, a bolinha muda a cor dele na hora; sem, vale para o próximo."""
        c = self.escolhido()
        cor = str(botao.property("cor"))
        if c is None or c.cor == cor:
            return
        try:
            self.servico.editar(c.id, c.titulo, c.nota, cor)
        except (KeyError, OSError, ValueError) as e:
            self._falhou(e)
            return
        self.recarregar()

    def cor_nova(self) -> str:
        b = self.cores.checkedButton()
        return str(b.property("cor")) if b is not None else qd.COR_PADRAO

    def escolhido(self) -> qd.Cartao | None:
        for lista in self.listas.values():
            escolhidos = lista.selectedItems()
            if escolhidos:
                return self.cartoes.get(escolhidos[0].data(_PAPEL))
        return None

    def _escolheu(self, coluna: qd.Coluna) -> None:
        lista = self.listas[coluna]
        if lista.selectedItems():  # uma seleção por vez no quadro todo
            for outra, l2 in self.listas.items():
                if outra != coluna:
                    l2.blockSignals(True)
                    l2.clearSelection()
                    l2.blockSignals(False)
        self._botoes()

    def _botoes(self) -> None:
        c = self.escolhido()
        self.voltar.setEnabled(c is not None and c.coluna != "pendente")
        self.avancar.setEnabled(c is not None and c.coluna != "feito")
        self.editar.setEnabled(c is not None)
        self.apagar.setEnabled(c is not None)
        self.ir.setEnabled(c is not None and bool(c.tela))
        self.limpar.setEnabled(self.listas["feito"].count() > 0)

    # ------------------------------------------------------------ ações

    def _falhou(self, e: Exception) -> None:
        log.error("Quadro: %s", e)
        self.estado.setText(mensagens.falha(self, str(e)))
        self.recarregar()

    def _adicionar_com_nota(self) -> None:
        """Abre a caixa do cartão com texto, nota e cor; o que estava no campo vem junto."""
        dialogo = Edicao(self, self.campo.text(), "", self.cor_nova(), "Novo cartão")
        if dialogo.exec() != QDialog.DialogCode.Accepted:
            return
        self._adicionar(
            dialogo.titulo.text(), dialogo.nota.toPlainText(), str(dialogo.cor.currentData())
        )

    def _adicionar(self, titulo: str | None = None, nota: str = "", cor: str | None = None) -> None:
        try:
            self.servico.adicionar(
                self.campo.text() if titulo is None else titulo,
                nota,
                autor=self.obter_tecnico(),
                cor=self.cor_nova() if cor is None else cor,
            )
        except ValueError as e:
            mensagens.aviso(self, str(e))
            return
        except OSError as e:
            self._falhou(e)
            return
        self.campo.clear()
        self.estado.setText("")
        self.recarregar()

    def _soltou(self, id_: str, coluna: str, antes: object = None) -> None:
        """Cartão arrastado: para outra coluna ou para outro lugar na mesma."""
        if coluna not in qd.COLUNAS:
            return
        try:
            self.servico.posicionar(id_, coluna, antes if isinstance(antes, str) else None)
        except (KeyError, OSError) as e:
            self._falhou(e)
            return
        self.recarregar()
        lista = self.listas[coluna]
        for i in range(lista.count()):
            if lista.item(i).data(_PAPEL) == id_:
                lista.setCurrentRow(i)  # continua escolhido no lugar novo
                break

    def _mover(self, passo: int) -> None:
        c = self.escolhido()
        if c is None:
            return
        i = qd.COLUNAS.index(c.coluna) + passo
        if not 0 <= i < len(qd.COLUNAS):
            return
        try:
            self.servico.mover(c.id, qd.COLUNAS[i])
        except (KeyError, OSError) as e:
            self._falhou(e)
            return
        self.recarregar()

    def _editar(self) -> None:
        c = self.escolhido()
        if c is None:
            return
        dialogo = Edicao(self, c.titulo, c.nota, c.cor)
        if dialogo.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            self.servico.editar(
                c.id, dialogo.titulo.text(), dialogo.nota.toPlainText(), dialogo.cor.currentData()
            )
        except ValueError as e:
            mensagens.aviso(self, str(e))
            return
        except (KeyError, OSError) as e:
            self._falhou(e)
            return
        self.recarregar()

    def _apagar(self) -> None:
        c = self.escolhido()
        if c is None or not mensagens.confirmar(
            self, "Apagar cartão", f"Apagar o cartão “{c.titulo}”?"
        ):
            return
        try:
            self.servico.apagar(c.id)
        except OSError as e:
            self._falhou(e)
            return
        self.recarregar()

    def _limpar(self) -> None:
        if not mensagens.confirmar(
            self, "Limpar Feitos", "Apagar todos os cartões da coluna Feito?"
        ):
            return
        try:
            n = self.servico.limpar_feitos()
        except (OSError, RuntimeError) as e:
            self._falhou(e)
            return
        mensagens.sucesso(self, f"{n} cartão(ões) apagado(s) de Feito.")
        self.recarregar()

    def _ir(self) -> None:
        c = self.escolhido()
        if c is not None and c.tela:
            self.abrir.emit(c.tela)

    # ------------------------------------------------------------ automáticos

    def sincronizar(self, origem: str, achados: list[qd.Achado]) -> None:
        """Chamado pela janela depois de cada leitura completa de uma fonte."""
        try:
            mudou = self.servico.sincronizar(origem, achados)
        except (OSError, RuntimeError) as e:
            log.error("Quadro: não sincronizei %s: %s", origem, e)
            return
        if mudou:
            self.recarregar()
