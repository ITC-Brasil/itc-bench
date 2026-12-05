"""Um jeito só de falar com o técnico (ADR-088): sucesso, aviso, erro e confirmação.

- **sucesso**: no canto de baixo da janela, some sozinho (4,5 s; 7 s com mais linhas).
- **aviso**: no canto, fica 10 s, com "Ver detalhes".
- **erro**: no canto, **não some sozinho**; "Ver detalhes" e "Fechar".
- **confirmar** / **escolher**: caixa do Bench, com a ação nomeada no botão; o padrão é não fazer.

Texto sempre puro (nunca rich text, Módulo 14). Sem janela visível (antes de abrir, tela Entrar),
sucesso, aviso e erro abrem a caixa de detalhes, que espera o "Fechar".
"""

from typing import Literal

from PySide6.QtCore import QEvent, QObject, Qt, QTimer
from PySide6.QtGui import QGuiApplication, QMouseEvent
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)
from shiboken6 import isValid

from itc_bench.nucleo import erros
from itc_bench.ui import animacao, tema

Tipo = Literal["sucesso", "aviso", "erro"]

ICONE: dict[Tipo, str] = {"sucesso": "✓", "aviso": "!", "erro": "✕"}
TEMPO_MS: dict[Tipo, int | None] = {"sucesso": 4500, "aviso": 10000, "erro": None}
LINHAS_VISIVEIS = 3
MAXIMO_NA_TELA = 4
PERIGOSAS = (
    "excluir",
    "remover",
    "reiniciar",
    "desfazer",
    "encerrar",
    "limpar",
    "apagar",
    "desinstalar",
    "zerar",
)


def _cor(tipo: Tipo) -> str:
    p = tema.atual()
    return {"sucesso": p.ok, "aviso": p.warn, "erro": p.err}[tipo]


def _rotulo(texto: str, objeto: str) -> QLabel:
    r = QLabel(texto)
    r.setObjectName(objeto)
    r.setTextFormat(Qt.TextFormat.PlainText)
    r.setWordWrap(True)
    return r


def _partes(titulo: str | None, texto: str) -> tuple[str, list[str]]:
    """Título (o dado ou a 1ª linha do texto) e as linhas do corpo, sem vazias."""
    linhas = [linha for linha in texto.strip().splitlines() if linha.strip()]
    if titulo:
        return titulo, linhas
    if not linhas:
        return "", []
    return linhas[0], linhas[1:]


# ---------------------------------------------------------------- caixa de detalhes


def detalhes(pai: QWidget | None, titulo: str, texto: str, tipo: Tipo = "aviso") -> None:
    """O texto completo, para ler e copiar. Espera o Fechar."""
    caixa = QDialog(pai)
    caixa.setObjectName("mensagem")
    caixa.setWindowTitle(titulo or "ITC Bench")
    caixa.setMinimumWidth(460)
    v = QVBoxLayout(caixa)
    v.setContentsMargins(22, 20, 22, 18)
    v.setSpacing(12)
    cab = QHBoxLayout()
    icone = _rotulo(ICONE[tipo], "mensagemIcone")
    icone.setProperty("tipo", tipo)
    icone.setFixedSize(26, 26)
    icone.setAlignment(Qt.AlignmentFlag.AlignCenter)
    cab.addWidget(icone, 0, Qt.AlignmentFlag.AlignTop)
    cab.addWidget(_rotulo(titulo, "mensagemTitulo"), 1)
    v.addLayout(cab)
    corpo = QPlainTextEdit(texto)
    corpo.setObjectName("mensagemCorpo")
    corpo.setReadOnly(True)
    corpo.setMinimumHeight(min(320, 40 + 20 * len(texto.splitlines())))
    v.addWidget(corpo)
    botoes = QHBoxLayout()
    copiar = QPushButton("Copiar")
    copiar.clicked.connect(lambda: QGuiApplication.clipboard().setText(texto))
    fechar = QPushButton("Fechar")
    fechar.setObjectName("primario")
    fechar.setDefault(True)
    fechar.clicked.connect(caixa.accept)
    botoes.addWidget(copiar)
    botoes.addStretch()
    botoes.addWidget(fechar)
    v.addLayout(botoes)
    caixa.exec()


# ---------------------------------------------------------------- confirmação


def _acao(titulo: str) -> str:
    """O título vira o nome do botão quando é curto e não é pergunta ("Aplicar", "Reiniciar")."""
    t = titulo.strip()
    return t if t and len(t) <= 24 and not t.endswith("?") else "Confirmar"


def escolher(
    pai: QWidget | None,
    titulo: str,
    texto: str,
    sim: str,
    nao: str,
    *,
    perigo: bool | None = None,
) -> bool:
    """Pergunta com dois botões nomeados. O padrão (Enter, Esc, fechar) é o `nao`."""
    caixa = QDialog(pai)
    caixa.setObjectName("mensagem")
    caixa.setWindowTitle(titulo or "ITC Bench")
    caixa.setMinimumWidth(420)
    v = QVBoxLayout(caixa)
    v.setContentsMargins(24, 22, 24, 18)
    v.setSpacing(10)
    v.addWidget(_rotulo(titulo, "mensagemTitulo"))
    corpo = _rotulo(texto, "mensagemTexto")
    corpo.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    v.addWidget(corpo)
    v.addSpacing(6)
    botoes = QHBoxLayout()
    botoes.addStretch()
    b_nao = QPushButton(nao)
    b_sim = QPushButton(sim)
    if perigo is None:
        perigo = sim.lower().startswith(PERIGOSAS) or titulo.lower().startswith(PERIGOSAS)
    # Nome próprio: o #perigo das telas é contorno vermelho com texto vermelho.
    b_sim.setObjectName("confirmarPerigo" if perigo else "primario")
    b_nao.setDefault(True)
    b_nao.setAutoDefault(True)
    b_sim.setAutoDefault(False)
    b_nao.clicked.connect(caixa.reject)
    b_sim.clicked.connect(caixa.accept)
    botoes.addWidget(b_nao)
    botoes.addWidget(b_sim)
    v.addLayout(botoes)
    b_nao.setFocus()
    return caixa.exec() == QDialog.DialogCode.Accepted


def confirmar(pai: QWidget | None, titulo: str, texto: str) -> bool:
    """Sim ou não, com a ação nomeada no botão (o título curto) e Cancelar como padrão."""
    return escolher(pai, titulo, texto, _acao(titulo), "Cancelar")


# ---------------------------------------------------------------- avisos no canto


class Notificacao(QFrame):
    """Um aviso no canto de baixo da janela. Clique fecha (menos no erro, que tem Fechar)."""

    def __init__(
        self, pilha: "_Pilha", tipo: Tipo, titulo: str, texto: str, detalhe: str | None = None
    ) -> None:
        super().__init__(pilha.janela)
        self.pilha = pilha
        self.tipo = tipo
        self.setObjectName("notificacao")
        self.setProperty("tipo", tipo)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.setFixedWidth(380)
        cab, corpo_linhas = _partes(titulo, texto)
        h = QHBoxLayout(self)
        h.setContentsMargins(14, 12, 14, 12)
        h.setSpacing(12)
        icone = _rotulo(ICONE[tipo], "notificacaoIcone")
        icone.setProperty("tipo", tipo)
        icone.setFixedSize(24, 24)
        icone.setAlignment(Qt.AlignmentFlag.AlignCenter)
        h.addWidget(icone, 0, Qt.AlignmentFlag.AlignTop)
        v = QVBoxLayout()
        v.setSpacing(3)
        v.addWidget(_rotulo(cab, "notificacaoTitulo"))
        mostradas = corpo_linhas[:LINHAS_VISIVEIS]
        if mostradas:
            v.addWidget(_rotulo("\n".join(mostradas), "notificacaoTexto"))
        links = QHBoxLayout()
        links.setSpacing(14)
        sobra = len(corpo_linhas) - len(mostradas)
        completo = _com_detalhe(texto, detalhe)
        if tipo != "sucesso" or sobra > 0 or detalhe:
            ver = QPushButton(f"Ver detalhes (+{sobra})" if sobra > 0 else "Ver detalhes")
            ver.setObjectName("link")
            ver.setCursor(Qt.CursorShape.PointingHandCursor)
            ver.clicked.connect(lambda: detalhes(self.window(), cab, completo, tipo))
            links.addWidget(ver)
        if tipo == "erro":
            fechar = QPushButton("Fechar")
            fechar.setObjectName("link")
            fechar.setCursor(Qt.CursorShape.PointingHandCursor)
            fechar.clicked.connect(self.fechar)
            links.addWidget(fechar)
        if links.count():
            links.addStretch()
            v.addLayout(links)
        h.addLayout(v, 1)
        if tipo != "erro":
            self.setCursor(Qt.CursorShape.PointingHandCursor)
            self.setToolTip("Clique para fechar")
        self.ajustar()
        tempo = TEMPO_MS[tipo]
        if tempo is not None:
            QTimer.singleShot(tempo if len(corpo_linhas) <= 1 else tempo + 2500, self, self.fechar)

    def ajustar(self) -> None:
        """Altura certa para a largura fixa: o `adjustSize` mede o texto quebrado mais estreito
        e deixava o cartão alto, com o título longe do texto."""
        layout = self.layout()
        if layout is not None:
            self.setFixedHeight(layout.totalHeightForWidth(self.width()))

    def mousePressEvent(self, _evento: QMouseEvent) -> None:
        if self.tipo != "erro":
            self.fechar()

    def fechar(self) -> None:
        if self.isVisible() and not self.property("saindo"):
            self.setProperty("saindo", True)
            animacao.sumir(self, 180, self._apagar)

    def _apagar(self) -> None:
        self.hide()
        self.pilha.tirar(self)
        self.deleteLater()


class _Pilha(QObject):
    """Os avisos de uma janela, empilhados de baixo para cima no canto direito."""

    def __init__(self, janela: QWidget) -> None:
        super().__init__(janela)
        self.janela = janela
        self.itens: list[Notificacao] = []
        janela.installEventFilter(self)

    def eventFilter(self, objeto: QObject, evento: QEvent) -> bool:
        if evento.type() == QEvent.Type.Resize:
            self.posicionar()
        return False

    def por(self, n: Notificacao) -> None:
        self.itens.append(n)
        while len(self.itens) > MAXIMO_NA_TELA:  # o mais antigo sai (erro só sai pelo Fechar)
            antigo = next((i for i in self.itens if i.tipo != "erro"), self.itens[0])
            self.itens.remove(antigo)
            antigo.fechar()
        self.posicionar()
        n.show()
        n.raise_()
        animacao.aparecer(n, 200)

    def tirar(self, n: Notificacao) -> None:
        if n in self.itens:
            self.itens.remove(n)
        self.posicionar()

    def posicionar(self) -> None:
        y = self.janela.height() - 24
        for n in reversed(self.itens):
            if not isValid(n):
                continue
            n.ajustar()
            y -= n.height()
            n.move(self.janela.width() - n.width() - 24, y)
            y -= 10


def _pilha(pai: QWidget) -> _Pilha:
    janela = pai.window()
    achada = janela.findChild(_Pilha, options=Qt.FindChildOption.FindDirectChildrenOnly)
    return achada if isinstance(achada, _Pilha) else _Pilha(janela)


def traduzir(texto: str) -> tuple[str, str | None]:
    """Cada linha com erro do Windows conhecido vira "o que houve. O que fazer." (ADR-089); as
    linhas originais vão juntas para o detalhe técnico."""
    linhas, cruas = [], []
    for linha in texto.splitlines():
        amigo, cru = erros.amigavel(linha) if linha.strip() else (linha, None)
        linhas.append(amigo)
        if cru:
            cruas.append(cru)
    return "\n".join(linhas), ("\n".join(cruas) or None)


def _com_detalhe(texto: str, detalhe: str | None) -> str:
    return f"{texto}\n\nDetalhe técnico:\n{detalhe}" if detalhe else texto


def _notificar(pai: QWidget | None, tipo: Tipo, titulo: str | None, texto: str) -> None:
    detalhe = None
    if tipo != "sucesso":
        texto, detalhe = traduzir(texto)
    if pai is None or not pai.window().isVisible():
        cab, _ = _partes(titulo, texto)
        detalhes(pai, cab, _com_detalhe(texto, detalhe), tipo)
        return
    pilha = _pilha(pai)
    pilha.por(Notificacao(pilha, tipo, titulo or "", texto, detalhe))


def sucesso(pai: QWidget | None, texto: str, titulo: str | None = None) -> None:
    _notificar(pai, "sucesso", titulo, texto)


def aviso(pai: QWidget | None, texto: str, titulo: str | None = None) -> None:
    _notificar(pai, "aviso", titulo, texto)


def erro(pai: QWidget | None, texto: str, titulo: str | None = None) -> None:
    _notificar(pai, "erro", titulo, texto)


def resultado(pai: QWidget | None, texto: str, *, ok: bool, titulo: str | None = None) -> None:
    """Atalho do fim de uma ação: sucesso se `ok`, erro se não."""
    (sucesso if ok else erro)(pai, texto, titulo)


def falha(pai: QWidget | None, motivo: str, titulo: str | None = None) -> str:
    """Leitura ou ação que falhou: erro no canto (com o que fazer e o detalhe técnico) e o texto
    curto para o rótulo de estado da tela."""
    erro(pai, motivo, titulo)
    amigo, _ = traduzir(motivo)
    return f"Falhou: {amigo}"
