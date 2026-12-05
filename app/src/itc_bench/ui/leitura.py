"""Leitura padrão das telas (ADR-088).

- **Topo igual em toda tela que lê a máquina**: "Lido às HH:MM" e Atualizar, antes do "?".
- **"Lendo…"** no topo enquanto lê; na primeira leitura, o esqueleto cobre o conteúdo (blocos
  cinza no formato da lista, com um brilho passando quando o Windows mostra animações).
- **Ler ao abrir**: depois de entrar, o Bench lê em fila, uma tela por vez, as que ainda não foram
  lidas. Ao entrar na tela, ela já está pronta. A tela continua lendo sozinha só na primeira vez,
  depois de uma ação e pelo Atualizar (como antes).

Sem mexer em cada tela: a janela registra a tela com o nome do método que lê e como saber se já
leu; aqui o método e o `_ocupar` da tela são envolvidos para saber quando a leitura começa e acaba.
"""

import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from PySide6.QtCore import QEvent, QObject, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPaintEvent
from PySide6.QtWidgets import QLabel, QPushButton, QWidget

from itc_bench.nucleo.log import log
from itc_bench.ui import animacao, tema

LER_AO_ABRIR = True  # os testes desligam (conftest): nada de PowerShell real ao montar a janela
ESPERA_INICIAL_MS = 2500  # o Início lê primeiro
ENTRE_TELAS_MS = 300


class Esqueleto(QWidget):
    """Blocos cinza no formato de uma lista, com brilho correndo. Cobre o painel da tela."""

    LINHAS = 6

    def __init__(self, painel: QWidget) -> None:
        super().__init__(painel)
        self.setObjectName("esqueleto")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self._fase = 0.0
        self._timer = QTimer(self)
        self._timer.setInterval(40)
        self._timer.timeout.connect(self._passo)
        painel.installEventFilter(self)
        self.hide()

    def eventFilter(self, objeto: QObject, evento: QEvent) -> bool:
        if evento.type() == QEvent.Type.Resize and isinstance(objeto, QWidget):
            self.setGeometry(objeto.rect())
        return False

    def mostrar(self) -> None:
        pai = self.parentWidget()
        if pai is not None:
            self.setGeometry(pai.rect())
        self.show()
        self.raise_()
        if animacao.ligadas():
            self._timer.start()

    def esconder(self) -> None:
        """Sai na hora: o fade dependia de uma animação que podia não terminar com a tela ainda
        aparecendo (efeito no pai e no filho), e o esqueleto ficava por cima da lista."""
        self._timer.stop()
        self.hide()

    def _passo(self) -> None:
        self._fase = (self._fase + 0.025) % 1.6
        self.update()

    def paintEvent(self, _evento: QPaintEvent) -> None:
        p = tema.atual()
        pintor = QPainter(self)
        pintor.setRenderHint(QPainter.RenderHint.Antialiasing)
        pintor.fillRect(self.rect(), QColor(p.superficie))
        base = QColor(p.linha2)
        largura = max(0, self.width() - 40)
        # barra de ações, título da lista e as linhas
        blocos = [(20, 20, largura * 0.35, 14), (20, 50, largura * 0.6, 10)]
        y = 86
        for i in range(self.LINHAS):
            blocos.append((20, y, 18, 18))
            blocos.append((48, y + 2, largura * (0.55 if i % 2 else 0.7) - 28, 14))
            y += 38
        for x, by, w, h in blocos:
            pintor.setPen(Qt.PenStyle.NoPen)
            pintor.setBrush(base)
            pintor.drawRoundedRect(QRectF(x, by, max(0.0, w), h), 4, 4)
        if self._timer.isActive():
            centro = self.width() * (self._fase - 0.3)
            brilho = QLinearGradient(centro - 120, 0, centro + 120, 0)
            claro = QColor(p.superficie)
            claro.setAlpha(0)
            brilho.setColorAt(0, claro)
            claro.setAlpha(150)
            brilho.setColorAt(0.5, claro)
            claro.setAlpha(0)
            brilho.setColorAt(1, claro)
            pintor.fillRect(self.rect(), brilho)
        pintor.end()


@dataclass
class Fonte:
    """Uma tela que lê a máquina."""

    chave: str
    painel: QWidget
    metodo: str  # o que lê ("carregar", "ler"…)
    lido: Callable[[], bool]
    args: tuple[Any, ...] = ()
    ao_abrir: bool = True  # entra na fila de leitura ao abrir o Bench
    lendo: bool = False
    rotulo: QLabel = field(default_factory=QLabel)
    esqueleto: Esqueleto | None = None


class Leitura(QObject):
    def __init__(self, pai: QObject) -> None:
        super().__init__(pai)
        self.fontes: list[Fonte] = []
        self._fila: list[Fonte] = []
        self._na_fila: Fonte | None = None
        self.comecou = False

    def registrar(self, fonte: Fonte, tela: Any) -> None:
        """`tela` é a `Tela` da janela: topo com "Lido às" e Atualizar, esqueleto no painel."""
        painel = fonte.painel
        fonte.rotulo.setObjectName("lidoAs")
        fonte.rotulo.setTextFormat(Qt.TextFormat.PlainText)
        botao = getattr(painel, "atualizar", None) or getattr(painel, "b_atualizar", None)
        widgets: list[QWidget] = [fonte.rotulo]
        if isinstance(botao, QPushButton):
            botao.clicked.connect(lambda _c=False, f=fonte: self._comecou(f))
            widgets.append(botao)
        tela.acoes_topo(*widgets)
        fonte.esqueleto = Esqueleto(tela.painel)

        ler = getattr(painel, fonte.metodo)
        ocupar = getattr(painel, "_ocupar")  # noqa: B009 — toda tela registrada tem _ocupar

        def ler_e_marcar(*a: Any, **k: Any) -> Any:
            self._comecou(fonte)
            return ler(*a, **k)

        def ocupar_e_marcar(ocupado: bool) -> None:
            ocupar(ocupado)
            if not ocupado:
                self._acabou(fonte)

        setattr(painel, fonte.metodo, ler_e_marcar)
        painel._ocupar = ocupar_e_marcar  # type: ignore[attr-defined]
        self.fontes.append(fonte)
        if fonte.lido():
            fonte.rotulo.setText(f"Lido às {time.strftime('%H:%M')}")

    # ------------------------------------------------------------ estados

    def _comecou(self, fonte: Fonte) -> None:
        fonte.lendo = True
        fonte.rotulo.setText("Lendo…")
        if not fonte.lido() and fonte.esqueleto is not None:
            fonte.esqueleto.mostrar()

    def _acabou(self, fonte: Fonte) -> None:
        if fonte.esqueleto is not None:
            fonte.esqueleto.esconder()  # tela livre: nunca fica coberta
        if not fonte.lendo:
            return  # fim de uma ação que não relê: o "Lido às" continua valendo
        fonte.lendo = False
        fonte.rotulo.setText(f"Lido às {time.strftime('%H:%M')}" if fonte.lido() else "Não lido")
        if fonte is self._na_fila:
            self._na_fila = None
            QTimer.singleShot(ENTRE_TELAS_MS, self, self._proxima)

    # ------------------------------------------------------------ ler ao abrir

    def ler_ao_abrir(self) -> None:
        """Uma vez por sessão do Bench, depois de entrar."""
        if self.comecou or not LER_AO_ABRIR:
            return
        self.comecou = True
        self._fila = [f for f in self.fontes if f.ao_abrir]
        QTimer.singleShot(ESPERA_INICIAL_MS, self, self._proxima)

    def _proxima(self) -> None:
        while self._fila:
            fonte = self._fila.pop(0)
            if fonte.lido() or fonte.lendo or getattr(fonte.painel, "ocupado", False):
                continue
            log.info("Leitura ao abrir: %s.", fonte.chave)
            self._na_fila = fonte
            getattr(fonte.painel, fonte.metodo)(*fonte.args)
            if not fonte.lendo:  # a tela recusou ler (sem cadastro, por exemplo)
                self._na_fila = None
                continue
            return
        log.info("Leitura ao abrir: concluída.")
