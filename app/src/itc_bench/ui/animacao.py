"""Animações curtas da interface (ADR-087). Nenhuma bloqueia clique nem atrasa ação; com "Efeitos
de animação" desligado no Windows, tudo aparece direto, como antes."""

import re
from collections.abc import Callable
from functools import cache

from PySide6.QtCore import (
    QEasingCurve,
    QElapsedTimer,
    QEvent,
    QObject,
    QPropertyAnimation,
    QRectF,
    Qt,
    QTimer,
    QVariantAnimation,
)
from PySide6.QtGui import QBrush, QColor, QMouseEvent, QPainter, QPaintEvent
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsOpacityEffect,
    QLabel,
    QPushButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)
from shiboken6 import isValid

from itc_bench.nucleo import efeitos
from itc_bench.ui import tema

TROCA_MS = 160  # troca de tela
VALOR_MS = 600  # anéis e barras do Início


@cache
def ligadas() -> bool:
    """Lido uma vez por execução: mudar a opção do Windows vale ao abrir o Bench de novo."""
    return efeitos.animacoes_ligadas()


def aparecer(widget: QWidget, ms: int = TROCA_MS) -> None:
    """Opacidade de 0 a 1. No fim tira o efeito: a tela volta a pintar como sempre."""
    if not ligadas():
        return
    efeito = QGraphicsOpacityEffect(widget)
    efeito.setOpacity(0.0)
    widget.setGraphicsEffect(efeito)
    anim = QPropertyAnimation(efeito, b"opacity", efeito)
    anim.setDuration(ms)
    anim.setStartValue(0.0)
    anim.setEndValue(1.0)
    anim.setEasingCurve(QEasingCurve.Type.OutCubic)

    def fim() -> None:
        if widget.graphicsEffect() is efeito:
            widget.setGraphicsEffect(None)  # type: ignore[arg-type]  # apaga efeito e animação

    anim.finished.connect(fim)
    anim.start()


def sumir(widget: QWidget, ms: int, depois: Callable[[], None]) -> None:
    """Opacidade de 1 a 0 e então `depois` (esconder, apagar). Sem animação, `depois` na hora."""
    if not ligadas():
        depois()
        return
    efeito = QGraphicsOpacityEffect(widget)
    widget.setGraphicsEffect(efeito)
    anim = QPropertyAnimation(efeito, b"opacity", efeito)
    anim.setDuration(ms)
    anim.setStartValue(1.0)
    anim.setEndValue(0.0)
    anim.setEasingCurve(QEasingCurve.Type.InCubic)

    def fim() -> None:
        depois()
        if isValid(widget) and widget.graphicsEffect() is efeito:
            widget.setGraphicsEffect(None)  # type: ignore[arg-type]

    anim.finished.connect(fim)
    anim.start()


_NUMERO = re.compile(r"\d+(?:[.,]\d+)?")


def _escala(numero: str, p: float) -> str:
    sep = "," if "," in numero else "."
    _, _, frac = numero.replace(",", ".").partition(".")
    v = float(numero.replace(",", ".")) * p
    return f"{v:.{len(frac)}f}".replace(".", sep) if frac else str(round(v))


def contar_texto(texto: str, p: float, *, so_primeiro: bool = False) -> str:
    """Os números do texto multiplicados por `p` (0 a 1), com as mesmas casas decimais."""
    if p >= 1.0:
        return texto
    return _NUMERO.sub(lambda m: _escala(m.group(), p), texto, count=1 if so_primeiro else 0)


def contar(rotulo: QLabel, texto: str, ms: int = VALOR_MS) -> None:
    """Põe `texto` no rótulo com os números contando de 0 até o valor (só quando o texto muda)."""
    antiga = rotulo.property("_contagem")
    if isinstance(antiga, QVariantAnimation):
        antiga.stop()
        antiga.deleteLater()
        rotulo.setProperty("_contagem", None)
    if not ligadas() or rotulo.text() == texto or not _NUMERO.search(texto):
        rotulo.setText(texto)
        return
    anim = QVariantAnimation(rotulo)
    anim.setDuration(ms)
    anim.setStartValue(0.0)
    anim.setEndValue(1.0)
    anim.setEasingCurve(QEasingCurve.Type.OutCubic)
    anim.valueChanged.connect(lambda v: rotulo.setText(contar_texto(texto, float(v))))
    anim.finished.connect(lambda: rotulo.setText(texto))
    rotulo.setProperty("_contagem", anim)
    anim.start()


class Valor:
    """Número que anda até o alvo (anéis e barras). `atual` é o que se pinta."""

    def __init__(self, dono: QWidget, mudou: Callable[[], None]) -> None:
        self.atual = 0.0
        self._mudou = mudou
        self._anim = QVariantAnimation(dono)
        self._anim.setDuration(VALOR_MS)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._passo)

    @property
    def proporcao(self) -> float:
        """Quanto do alvo já se pinta (0 a 1): os números do anel contam junto."""
        alvo = float(self._anim.endValue() or 0.0)
        if self._anim.state() != QVariantAnimation.State.Running or alvo <= 0:
            return 1.0
        return max(0.0, min(1.0, self.atual / alvo))

    def ir(self, alvo: float) -> None:
        self._anim.stop()
        if not ligadas() or abs(alvo - self.atual) < 1e-6:
            self.atual = alvo
            self._mudou()
            return
        self._anim.setStartValue(float(self.atual))
        self._anim.setEndValue(float(alvo))
        self._anim.start()

    def _passo(self, v: object) -> None:
        self.atual = float(v)  # type: ignore[arg-type]
        self._mudou()


class BarraAtividade(QWidget):
    """Linha de 3 px sob o topo enquanto há tarefa em segundo plano (leitura ou ação).
    Animada: um trecho ciano corre da esquerda para a direita; sem animação, fica cheia."""

    def __init__(self) -> None:
        super().__init__()
        self.setFixedHeight(3)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._pos = 0.0
        self._anim = QVariantAnimation(self)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.setDuration(1100)
        self._anim.setLoopCount(-1)
        self._anim.valueChanged.connect(self._passo)
        self.ativa = False

    def definir(self, ativas: int) -> None:
        self.ativa = ativas > 0
        if self.ativa and ligadas():
            if self._anim.state() != QVariantAnimation.State.Running:
                self._anim.start()
        else:
            self._anim.stop()
        self.update()

    def _passo(self, v: object) -> None:
        self._pos = float(v)  # type: ignore[arg-type]
        self.update()

    def paintEvent(self, _evento: QPaintEvent) -> None:
        if not self.ativa:
            return
        pintor = QPainter(self)
        cor = QColor(tema.atual().destaque)
        if not ligadas():
            pintor.fillRect(self.rect(), cor)
        else:
            largura = self.width() * 0.3
            x = -largura + (self.width() + largura) * self._pos
            pintor.fillRect(QRectF(x, 0, largura, self.height()), cor)
        pintor.end()


class Aviso(QFrame):
    """Resultado de sucesso no canto de baixo da janela; some sozinho ou com um clique."""

    def __init__(self, janela: QWidget, texto: str) -> None:
        super().__init__(janela)
        self.setObjectName("avisoRapido")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("Clique para fechar")
        linhas = texto.strip().splitlines() or [""]
        if len(linhas) > 4:
            linhas = [*linhas[:4], f"… e mais {len(linhas) - 4} linha(s) no registro da tela"]
        rotulo = QLabel("✔ " + "\n".join(linhas))
        rotulo.setObjectName("avisoRapidoTexto")
        rotulo.setTextFormat(Qt.TextFormat.PlainText)
        rotulo.setWordWrap(True)
        rotulo.setMaximumWidth(420)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 12, 16, 12)
        lay.addWidget(rotulo)
        self.adjustSize()
        janela.installEventFilter(self)
        self._posicionar()
        self.show()
        self.raise_()
        aparecer(self, 200)
        QTimer.singleShot(4500 if len(linhas) <= 2 else 7000, self.fechar)

    def _posicionar(self) -> None:
        pai = self.parentWidget()
        if pai is not None:
            self.move(pai.width() - self.width() - 24, pai.height() - self.height() - 24)

    def eventFilter(self, objeto: QObject, evento: QEvent) -> bool:
        if evento.type() == QEvent.Type.Resize:
            self._posicionar()
        return False

    def mousePressEvent(self, _evento: QMouseEvent) -> None:
        self.fechar()

    def fechar(self) -> None:
        if self.isVisible() and not self.property("saindo"):
            self.setProperty("saindo", True)
            sumir(self, 180, self._apagar)

    def _apagar(self) -> None:
        self.hide()
        self.deleteLater()


_ultimo: Aviso | None = None


def avisar(pai: QWidget, texto: str) -> None:
    """Mostra o aviso de sucesso na janela de `pai`; um novo substitui o anterior."""
    global _ultimo
    if _ultimo is not None and isValid(_ultimo):  # o Qt pode já ter apagado o anterior
        _ultimo.fechar()
    _ultimo = Aviso(pai.window(), texto)


def destacar_linha(arvore: QTreeWidget, item: QTreeWidgetItem, cor: str, ms: int = 1200) -> None:
    """Fundo da linha acende na `cor` e apaga devagar (etapa que acabou de ficar feita)."""
    if not ligadas():
        return
    colunas = arvore.columnCount()
    base = QColor(cor)
    anim = QVariantAnimation(arvore)
    anim.setDuration(ms)
    anim.setStartValue(255)
    anim.setEndValue(0)
    anim.setEasingCurve(QEasingCurve.Type.InQuad)

    def passo(v: object) -> None:
        c = QColor(base)
        c.setAlpha(int(v))  # type: ignore[call-overload]
        for col in range(colunas):
            item.setBackground(col, c)

    def fim() -> None:
        for col in range(colunas):
            item.setBackground(col, QBrush())
        anim.deleteLater()

    anim.valueChanged.connect(passo)
    anim.finished.connect(fim)
    anim.start()


class HoverSuave(QObject):
    """Fundo do botão acende e apaga devagar ao passar o mouse (menu lateral). Sem animação,
    vale o `:hover` do tema, que troca na hora."""

    def __init__(self, botao: QWidget, cor: str, ms: int = 140) -> None:
        super().__init__(botao)
        self._botao = botao
        self._cor = QColor(cor)
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(ms)
        self._anim.valueChanged.connect(self._pintar)
        self._alfa = 0
        botao.installEventFilter(self)

    def eventFilter(self, objeto: QObject, evento: QEvent) -> bool:
        if ligadas() and evento.type() in (QEvent.Type.Enter, QEvent.Type.Leave):
            self._anim.stop()
            self._anim.setStartValue(self._alfa)
            self._anim.setEndValue(255 if evento.type() == QEvent.Type.Enter else 0)
            self._anim.start()
        return False

    def _pintar(self, v: object) -> None:
        self._alfa = int(v)  # type: ignore[call-overload]
        c = self._cor
        # Só fora do estado marcado: o item ativo continua com a cor dele, do tema.
        self._botao.setStyleSheet(
            f"QPushButton:!checked {{ background: rgba({c.red()}, {c.green()}, {c.blue()}, "
            f"{self._alfa}); }}"
        )


class BotaoOcupado(QObject):
    """O botão clicado mostra "…" correndo enquanto a tarefa que ele começou roda.

    Liga sozinho: guarda o último botão que recebeu foco (o clique dá foco) e, se uma tarefa
    começa logo depois (até 400 ms), anima o texto dele até não haver mais tarefa. Se a tela trocar o texto do botão nesse meio
    tempo, o Bench não mexe mais nele.
    """

    JANELA_MS = 400

    def __init__(self) -> None:
        super().__init__()
        self._clicado: QPushButton | None = None
        self._clicado_em = QElapsedTimer()
        self._botao: QPushButton | None = None
        self._original = ""
        self._mostrado = ""
        self._passo = 0
        self._timer = QTimer(self)
        self._timer.setInterval(350)
        self._timer.timeout.connect(self._girar)

    def focou(self, _antigo: QWidget | None, novo: QWidget | None) -> None:
        """Ligado ao `focusChanged` do app: o clique dá foco ao botão. Barato: sem filtro de
        eventos no app inteiro."""
        if isinstance(novo, QPushButton) and novo.objectName() not in ("nav", "ajudaBotao"):
            self._clicado = novo
            self._clicado_em.start()

    def ativas(self, n: int) -> None:
        if n > 0 and self._botao is None:
            b = self._clicado
            if (
                b is not None
                and isValid(b)
                and self._clicado_em.isValid()
                and self._clicado_em.elapsed() <= self.JANELA_MS
                and ligadas()
            ):
                self._botao, self._original, self._passo = b, b.text(), 0
                self._clicado = None
                self._girar()
                self._timer.start()
        elif n == 0:
            self._parar()

    def _girar(self) -> None:
        b = self._botao
        if b is None or not isValid(b) or b.text() != (self._mostrado or self._original):
            self._timer.stop()
            self._botao = None  # a tela mudou o texto: não mexe mais
            self._mostrado = ""
            return
        self._passo = (self._passo + 1) % 3
        pontos = "." * (self._passo + 1)
        self._mostrado = f"{self._original} {pontos:<3}"
        b.setText(self._mostrado)

    def _parar(self) -> None:
        self._timer.stop()
        b = self._botao
        if b is not None and isValid(b) and b.text() == self._mostrado:
            b.setText(self._original)
        self._botao = None
        self._mostrado = ""


def pulsar(botao: QWidget, cor: str, vezes: int = 3, ms: int = 700) -> None:
    """Fundo do botão pulsa na `cor` algumas vezes e volta ao normal (alerta novo no menu)."""
    if not ligadas():
        return
    base = QColor(cor)
    anim = QVariantAnimation(botao)
    anim.setDuration(ms)
    anim.setStartValue(0)
    anim.setKeyValueAt(0.5, 150)
    anim.setEndValue(0)
    anim.setLoopCount(vezes)
    anim.setEasingCurve(QEasingCurve.Type.InOutSine)

    def passo(v: object) -> None:
        botao.setStyleSheet(
            f"QPushButton {{ background: rgba({base.red()}, {base.green()}, {base.blue()}, "
            f"{int(v)}); }}"  # type: ignore[call-overload]
        )

    def fim() -> None:
        botao.setStyleSheet("")  # volta ao tema (e ao hover suave)
        anim.deleteLater()

    anim.valueChanged.connect(passo)
    anim.finished.connect(fim)
    anim.start()


def trocar_suave(janela: QWidget, trocar: Callable[[], None], ms: int = 260) -> None:
    """Foto da janela por cima, troca embaixo (modo claro/escuro) e a foto some devagar."""
    if not ligadas() or not janela.isVisible():
        trocar()
        return
    foto = QLabel(janela)
    foto.setPixmap(janela.grab())
    foto.setGeometry(janela.rect())
    foto.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
    foto.show()
    foto.raise_()
    trocar()
    sumir(foto, ms, foto.deleteLater)
