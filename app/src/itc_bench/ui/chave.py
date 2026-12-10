"""Chave liga/desliga desenhada (ADR-092): trilho arredondado e bolinha que desliza."""

from PySide6.QtCore import Property, QEasingCurve, QPropertyAnimation, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QPainter, QPaintEvent
from PySide6.QtWidgets import QAbstractButton, QWidget

from itc_bench.ui import animacao


class Chave(QAbstractButton):
    """Botão marcável no formato de chave. Teclado: espaço alterna (é um QAbstractButton)."""

    LARGURA, ALTURA = 40, 22

    def __init__(
        self,
        pai: QWidget | None = None,
        *,
        ligada: str = "#30A5AB",
        desligada: str = "#5A5A5A",
        bolinha: str = "#FFFFFF",
    ) -> None:
        super().__init__(pai)
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.cores = (QColor(ligada), QColor(desligada), QColor(bolinha))
        self._pos = 0.0  # 0 = desligada, 1 = ligada
        self._anim = QPropertyAnimation(self, b"deslize", self)
        self._anim.setDuration(160)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.toggled.connect(self._mexer)

    def sizeHint(self) -> QSize:
        return QSize(self.LARGURA, self.ALTURA)

    def _ler_pos(self) -> float:
        return self._pos

    def _gravar_pos(self, valor: float) -> None:
        self._pos = valor
        self.update()

    deslize = Property(float, _ler_pos, _gravar_pos)

    def _mexer(self, ligada: bool) -> None:
        alvo = 1.0 if ligada else 0.0
        self._anim.stop()
        if animacao.ligadas() and self.isVisible():
            self._anim.setStartValue(self._pos)
            self._anim.setEndValue(alvo)
            self._anim.start()
        else:
            self._gravar_pos(alvo)

    def setChecked(self, ligada: bool) -> None:
        """Sem animação quando vem do código (sincronizar com outra tela)."""
        self.blockSignals(True)
        super().setChecked(ligada)
        self.blockSignals(False)
        self._anim.stop()
        self._gravar_pos(1.0 if ligada else 0.0)

    def paintEvent(self, _evento: QPaintEvent) -> None:
        ligada, desligada, bolinha = self.cores
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(0, 0, self.LARGURA, self.ALTURA).translated(
            (self.width() - self.LARGURA) / 2, (self.height() - self.ALTURA) / 2
        )
        trilho = QColor(
            round(desligada.red() + (ligada.red() - desligada.red()) * self._pos),
            round(desligada.green() + (ligada.green() - desligada.green()) * self._pos),
            round(desligada.blue() + (ligada.blue() - desligada.blue()) * self._pos),
        )
        if not self.isEnabled():
            trilho.setAlpha(110)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(trilho)
        p.drawRoundedRect(r, r.height() / 2, r.height() / 2)
        if self.hasFocus():
            p.setPen(ligada.lighter(140))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(r.adjusted(-1.5, -1.5, 1.5, 1.5), r.height() / 2, r.height() / 2)
            p.setPen(Qt.PenStyle.NoPen)
        d = r.height() - 6
        x = r.left() + 3 + (r.width() - d - 6) * self._pos
        p.setBrush(bolinha)
        p.drawEllipse(QRectF(x, r.top() + 3, d, d))
        p.end()
