"""Telas de Aparência e periféricos (ADR-022): Tela e papel de parede, Mouse e teclado, Energia.

Regras em `servicos/papel_de_parede.py`, `servicos/aparencia.py` e `servicos/energia.py`; aqui só
tela. O nome da conta aparece só na tela; os serviços trabalham por SID e não logam nome.
"""

import threading
from collections.abc import Callable, Sequence
from dataclasses import replace
from pathlib import Path
from typing import Any

from PySide6.QtCore import QObject, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QImage, QImageReader, QPainter, QPaintEvent, QShowEvent
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPlainTextEdit,
    QPushButton,
    QSizePolicy,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from itc_bench.nucleo.log import log
from itc_bench.servicos import aparencia as ap
from itc_bench.servicos import contas, energia, executor, hive
from itc_bench.servicos import papel_de_parede as pp
from itc_bench.servicos.cadastros import Cadastros, Instalador
from itc_bench.ui import marcar, mensagens, tarefa, tema
from itc_bench.ui import texto as txt
from itc_bench.ui.contas import _rotulo, confirmar
from itc_bench.ui.ponteiro import SeletorPonteiro

_ALVOS = (
    "Alvos\n"
    "Contas futuras: o perfil padrão do Windows, copiado para contas criadas depois. Contas: só "
    "a conta marcada; perfil fechado é aberto, alterado e fechado pelo Bench. O Administrador "
    "nativo, a conta Suporte e a conta que está rodando o Bench são recusados.\n\n"
    "Quando vale\n"
    "No próximo logon da conta. Se a conta estiver aberta, saia e entre de novo.\n\n"
    "Cancelar vale entre contas: a conta em andamento termina.\n\n"
    "Sem administrador (modo de teste), a tela só mostra a situação."
)

AJUDA_TELA = (
    "Papel de parede\n"
    "Põe o papel de parede do Grupo nas contas e impede o aluno de trocar.\n\n"
    "Aplicar\n"
    "1. Escolha a imagem (vem do cadastro em Instaladores, tipo papel) e o estilo. Cada "
    "imagem mostra o projeto dela; vem marcada a do projeto da unidade desta máquina.\n"
    "2. Marque as contas (Marcar todas e Desmarcar todas, abaixo da lista, mudam todas de "
    "uma vez; a sua aparece como “(você)”; Ler perfis fechados mostra também a "
    "situação das contas que não estão abertas). Aplicar baixa a imagem (ou use Escolher "
    "arquivo… sem rede: o Bench "
    "copia e confere o SHA-256 com o cadastro, quando houver) e grava a política de papel de "
    "parede.\n"
    "3. Desfazer apaga a política; a conta volta ao papel de parede dela.\n"
    "Conta que recebeu o papel de parede antes da versão atual: aplique de novo para o estilo "
    "seguir a escala da política do Windows.\n\n"
    "A imagem fica numa pasta do Bench que o aluno lê, mas não altera. Aceita JPG e PNG, até "
    "20 MB, de 640x480 a 7680x4320.\n\n"
    "Prévia\n"
    "Os estilos são os mesmos das Configurações do Windows, na mesma ordem. O monitor da tela "
    "mostra a imagem no estilo escolhido: Preencher corta as sobras, Ajustar mostra a imagem "
    "inteira com faixas pretas, Ampliar deforma para caber, Lado a lado repete a imagem no "
    "tamanho real, Centralizar usa o tamanho real no meio e Estender passa uma imagem só por "
    "todos os monitores (com um monitor, fica igual a Preencher). Se a imagem ainda não foi "
    "baixada, use Baixar e ver a imagem: o "
    "Bench baixa e confere, sem aplicar em nenhuma conta. Com Escolher arquivo…, a prévia mostra "
    "o arquivo escolhido.\n\n"
    "Trocou a imagem no cadastro?\n"
    "Reaplique o papel de parede nas contas. O Bench apaga a imagem antiga quando ela sai do "
    "cadastro, e as contas que apontavam para ela ficam sem papel de parede até reaplicar.\n\n"
    "Resolução e escala\n"
    "Ficam na aba Monitores desta tela.\n\n"
    "Modo do Windows\n"
    "Escolha Claro ou Escuro em Modo do Windows antes de Aplicar: o Bench grava o modo nas "
    "mesmas contas marcadas, junto com o papel de parede, e vale no próximo logon. É uma "
    "preferência: o aluno pode trocar depois. Na conta que está rodando o Bench, o modo não muda; "
    "mude pelo próprio Windows. Desfazer devolve só o papel de parede.\n\n"
    + _ALVOS.replace(
        "O Administrador nativo, a conta Suporte e a conta que está rodando o Bench são recusados.",
        "O Administrador nativo e a conta Suporte são recusados. A conta que está rodando o Bench "
        "(você) é aceita, com aviso: o papel de parede vale para ela no próximo logon, e Desfazer "
        "devolve o dela.",
    )
)

AJUDA_MOUSE = (
    "Ajusta mouse e teclado por conta, com valores fixos do Bench.\n\n"
    "1. Marque as contas e os ajustes, e escolha o valor de cada um (Marcar todas e Marcar "
    "todos, abaixo de cada lista, marcam a lista inteira). O valor do Windows aparece "
    "com “(padrão)”; a coluna Situação mostra como cada conta está.\n"
    "2. Aplicar mostra o que muda e pede confirmação.\n"
    "3. Desfazer volta os ajustes marcados ao padrão do Windows.\n\n"
    "Ajustes\n"
    "Ponteiro do mouse, velocidade do ponteiro, velocidade do duplo clique, botões do mouse "
    "(normais ou invertidos, para canhoto), atraso e velocidade da repetição do teclado, e o "
    "atalho Shift 5x.\n\n"
    "Ponteiro\n"
    "Clique num dos quadradinhos, como nas Configurações do Windows; o ajuste fica marcado. "
    "Branco, preto ou "
    "invertido usam os arquivos do próprio Windows. Personalizado mostra as cores (verde-limão, "
    "amarelo, ciano, rosa, laranja e roxo): o Bench gera o ponteiro colorido a partir dos "
    "cursores do Windows e guarda numa pasta protegida do Bench; os ponteiros de ocupado e "
    "trabalhando continuam os do Windows. O tamanho vai de 1 a 15, como no Windows, e vale "
    "para todos os estilos. O aluno pode mudar depois; para travar o ponteiro, use a política "
    "em Segurança › Políticas.\n\n"
    "Atalho Shift 5x\n"
    "Desligado tira a janela das Teclas de aderência na conta. Na tela de login, use Proteção "
    "do login.\n\n" + _ALVOS
)

AJUDA_ENERGIA = (
    "Ajusta quando a tela desliga, quando o notebook suspende ou hiberna e quando o disco "
    "desliga, na tomada e na bateria, no plano de energia ativo (o Bench não troca o plano).\n\n"
    "A tela segue “Editar configurações do plano” do Windows: uma coluna para a bateria e outra "
    "para a tomada. Todo campo começa em “Nunca”; embaixo de cada um aparece o valor de agora e "
    "o padrão do plano. O campo que vai mudar ao Aplicar fica com a borda colorida.\n\n"
    "1. Ajuste os tempos, se não quiser “Nunca”.\n"
    "2. Aplicar grava só o que é diferente de agora e reativa o plano; vale na hora.\n"
    "3. Restaurar padrão do plano volta ao padrão do próprio plano tudo o que estiver diferente "
    "dele.\n\n"
    "Hibernação\n"
    "O selo ao lado mostra se está Ligada ou Desligada. Desligar hibernação apaga o arquivo de "
    "hibernação e desliga a Inicialização rápida. O mesmo "
    "botão vira Ligar hibernação para voltar.\n\n"
    "O Bench não usa “restaurar planos padrão”: isso apaga os planos do fabricante.\n\n"
    "Sem administrador (modo de teste), a tela só mostra a situação."
)


def abrir_configuracoes_video() -> None:
    explorer = str(Path(executor.sistema32("explorer.exe")).parent.parent / "explorer.exe")
    executor.executar([explorer, "ms-settings:display"], timeout=15)


class _Sinais(QObject):
    texto = Signal(str)


def _aviso(pai: QWidget, titulo: str, texto: str, *, erro: bool = True) -> None:
    """Resultado (ADR-088): sucesso some sozinho; erro fica até Fechar."""
    mensagens.resultado(pai, texto, ok=not erro, titulo=titulo if erro else None)


# ---------------------------------------------------------------- base com alvos


class _PainelAlvos(QWidget):
    """Lista de alvos (Contas futuras e contas), aplicar/desfazer com cancelamento e registro."""

    titulo = ""

    def __init__(self, admin: bool, obter_cadastros: Callable[[], Cadastros | None]) -> None:
        super().__init__()
        self.admin, self.obter_cadastros = admin, obter_cadastros
        self.todos: list[hive.Alvo] = []
        self.ocupado = self.lido = False
        self.cancelar_evento: threading.Event | None = None
        self.sinais = _Sinais()
        self.sinais.texto.connect(self._registrar)

        self.v = QVBoxLayout(self)
        topo = QHBoxLayout()
        self.estado = _rotulo("")
        self.atualizar = QPushButton("Atualizar")
        self.atualizar.clicked.connect(lambda: self.carregar(False))
        self.ler_fechados = QPushButton("Ler perfis fechados")
        self.ler_fechados.clicked.connect(lambda: self.carregar(True))
        topo.addWidget(self.estado, 1)
        topo.addWidget(self.ler_fechados)
        topo.addWidget(self.atualizar)
        self.v.addLayout(topo)
        if not admin:
            self.v.addWidget(_rotulo("Sem administrador: só leitura."))
        self.meio = QHBoxLayout()
        self.lista_alvos = QListWidget()
        self.lista_alvos.setMaximumWidth(280)
        self.lista_alvos.itemChanged.connect(lambda _: self._mostrar())
        coluna_alvos = QVBoxLayout()
        coluna_alvos.addWidget(self.lista_alvos, 1)
        coluna_alvos.addWidget(
            marcar.botoes(lambda: marcar.da_lista(self.lista_alvos), plural="todas")
        )
        self.meio.addLayout(coluna_alvos)
        self.v.addLayout(self.meio, 2)

        self.acoes = QHBoxLayout()
        self.b_aplicar = QPushButton("Aplicar")
        self.b_aplicar.setObjectName("primario")
        self.b_aplicar.clicked.connect(lambda: self._executar("aplicar"))
        self.b_desfazer = QPushButton("Desfazer")
        self.b_desfazer.clicked.connect(lambda: self._executar("desfazer"))
        self.b_cancelar = QPushButton("Cancelar")
        self.b_cancelar.clicked.connect(self._cancelar)
        self.b_cancelar.hide()
        for b in (self.b_aplicar, self.b_desfazer, self.b_cancelar):
            self.acoes.addWidget(b)
        self.acoes.addStretch()
        self.registro = QPlainTextEdit()
        self.registro.setReadOnly(True)
        self.registro.setMaximumBlockCount(500)

    def _fechar_layout(self) -> None:
        """As subclasses põem o conteúdo no `meio` e chamam isto no fim do __init__."""
        self.v.addLayout(self.acoes)
        self.v.addWidget(self.registro, 1)
        self._ocupar(False)

    def showEvent(self, evento: QShowEvent) -> None:
        super().showEvent(evento)
        if not self.lido and not self.ocupado:
            self.carregar(False)

    def carregar(self, fechados: bool) -> None:
        self._ocupar(True)
        self.estado.setText("Lendo…")
        fechados = fechados and self.admin
        ler = self._ler

        def tudo() -> tuple[list[hive.Alvo], Any]:
            alvos_ = [a for a in hive.alvos(contas.listar()) if a.tipo != "maquina"]
            return alvos_, ler(alvos_, fechados)

        tarefa.iniciar(tudo, self._recebeu, self._falhou)

    def _ler(self, alvos_: list[hive.Alvo], fechados: bool) -> Any:
        raise NotImplementedError

    def _recebeu(self, dados: tuple[list[hive.Alvo], Any]) -> None:
        marcados = {a.chave for a in self.alvos_marcados()}
        self.todos, leitura = dados
        self._guardar(leitura)
        self.lido = True
        self.lista_alvos.blockSignals(True)
        self.lista_alvos.clear()
        for a in self.todos:
            item = QListWidgetItem(self._rotulo_alvo(a))
            item.setData(Qt.ItemDataRole.UserRole, a.chave)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(
                Qt.CheckState.Checked if a.chave in marcados else Qt.CheckState.Unchecked
            )
            self.lista_alvos.addItem(item)
        self.lista_alvos.blockSignals(False)
        self.estado.setText("Vale no próximo logon da conta.")
        self._mostrar()
        self._ocupar(False)

    def _guardar(self, leitura: Any) -> None:
        raise NotImplementedError

    def _rotulo_alvo(self, a: hive.Alvo) -> str:
        return a.rotulo

    def _mostrar(self) -> None:
        """Atualiza o conteúdo pela seleção; padrão: nada."""

    def alvos_marcados(self) -> list[hive.Alvo]:
        chaves = {
            self.lista_alvos.item(i).data(Qt.ItemDataRole.UserRole)
            for i in range(self.lista_alvos.count())
            if self.lista_alvos.item(i).checkState() == Qt.CheckState.Checked
        }
        return [a for a in self.todos if a.chave in chaves]

    def _falhou(self, motivo: str) -> None:
        self.estado.setText(mensagens.falha(self, motivo))
        self._fim()
        self._ocupar(False)

    def _registrar(self, texto: str) -> None:
        self.registro.appendPlainText(texto)

    def _botoes(self) -> list[QPushButton]:
        return [self.b_aplicar, self.b_desfazer, self.ler_fechados]

    def _ocupar(self, ocupado: bool) -> None:
        self.ocupado = ocupado
        pode = self.admin and not ocupado and self.lido
        for b in self._botoes():
            b.setEnabled(pode)
            if not self.admin:
                b.setToolTip("Precisa de administrador.")
        self.atualizar.setEnabled(not ocupado)

    def _cancelar(self) -> None:
        if self.cancelar_evento is not None:
            self.cancelar_evento.set()
            self.b_cancelar.setText("Cancelando depois deste passo…")

    def _fim(self) -> None:
        self.cancelar_evento = None
        self.b_cancelar.hide()
        self.b_cancelar.setText("Cancelar")

    def confirmacao(self, acao: hive.Acao, alvos_: Sequence[hive.Alvo]) -> str | None:
        """Texto da confirmação, ou None com o motivo já mostrado."""
        raise NotImplementedError

    def _tarefa(
        self,
        acao: hive.Acao,
        alvos_: list[hive.Alvo],
        prot: frozenset[str],
        cancelar: threading.Event,
        avisar: Callable[[str], None],
    ) -> Callable[[], list[hive.Feito]]:
        raise NotImplementedError

    def _executar(self, acao: hive.Acao) -> None:
        alvos_ = self.alvos_marcados()
        if not alvos_:
            _aviso(self, self.titulo, "Marque pelo menos uma conta.")
            return
        texto = self.confirmacao(acao, alvos_)
        if texto is None or not confirmar(self, f"{self.titulo} — {acao}", texto):
            return
        self.cancelar_evento = evento = threading.Event()
        self.b_cancelar.show()
        self._ocupar(True)
        prot = contas.protegidas(self.obter_cadastros())
        funcao = self._tarefa(acao, alvos_, prot, evento, self.sinais.texto.emit)
        tarefa.iniciar(funcao, self._feito, self._falhou)

    def _feito(self, feitos: list[hive.Feito]) -> None:
        self._fim()
        linhas = []
        for f in feitos:
            linhas.append(f"{f.alvo.rotulo}: {f.mensagem}")
            linhas += [f"  Aviso: {a}" for a in f.avisos]
        texto = "\n".join(linhas) or "Nada a fazer."
        self._registrar(texto)
        _aviso(self, self.titulo, texto, erro=not all(f.ok for f in feitos))
        self.carregar(False)


# ---------------------------------------------------------------- Tela e papel de parede

# Tela de referência da prévia: o estilo Centralizar depende do tamanho real da imagem.
TELA_REFERENCIA = (1920, 1080)


def carregar_previa(
    arquivo: Path, ext: str, largura: int = 960
) -> tuple[QImage, tuple[int, int]] | None:
    """(imagem reduzida, tamanho original) para a prévia, depois da mesma conferência do aplicar
    (extensão, tamanho, bytes, dimensões). None se a imagem for recusada ou não abrir."""
    if ext not in pp.EXTENSOES or pp.conferir_imagem(arquivo, ext):
        return None
    leitor = QImageReader(str(arquivo))
    # Decodificador fixo pelo tipo já conferido (PNG ou JPEG), nunca escolhido pelo conteúdo.
    leitor.setFormat(b"png" if ext == ".png" else b"jpeg")
    leitor.setDecideFormatFromContent(False)
    leitor.setAutoTransform(True)
    tamanho = leitor.size()
    if not tamanho.isValid():
        return None
    original = (tamanho.width(), tamanho.height())
    if tamanho.width() > largura:
        leitor.setScaledSize(tamanho.scaled(largura, largura, Qt.AspectRatioMode.KeepAspectRatio))
    imagem = leitor.read()
    return None if imagem.isNull() else (imagem, original)


class PreviaPapel(QWidget):
    """Monitor 16:9 com a imagem desenhada no estilo escolhido (como o Windows vai mostrar)."""

    def __init__(self) -> None:
        super().__init__()
        self.imagem: QImage | None = None
        self.original: tuple[int, int] | None = None
        self.estilo = "preencher"
        self.aviso = "Sem imagem para mostrar."
        # Mínimo pequeno: com a tela baixa (aba dentro de abas), a prévia encolhe em vez de
        # passar por cima da legenda; o desenho segue 16:9 no espaço que sobrar.
        self.setMinimumSize(280, 170)

    def mostrar(self, imagem: QImage | None, original: tuple[int, int] | None, aviso: str) -> None:
        self.imagem, self.original, self.aviso = imagem, original, aviso
        self.update()

    def definir_estilo(self, estilo: str) -> None:
        self.estilo = estilo
        self.update()

    def tela(self) -> QRectF:
        """Área da "tela" do monitor, 16:9, centrada no widget."""
        margem = 10.0
        largura = self.width() - 2 * margem
        altura = min(self.height() - 2 * margem, largura * 9 / 16)
        largura = altura * 16 / 9
        return QRectF((self.width() - largura) / 2, (self.height() - altura) / 2, largura, altura)

    def destino(self, tela: QRectF, imagem: QImage) -> QRectF:
        """Onde a imagem cai dentro da tela, por estilo (preencher corta, ajustar cabe inteira).

        Estender (Span) atravessa os monitores; num monitor só, o Windows mostra como Preencher.
        Lado a lado devolve a primeira cópia, no canto de cima à esquerda; o resto repete dela.
        """
        iw, ih = imagem.width(), imagem.height()
        if self.estilo == "ampliar":
            return QRectF(tela)
        if self.estilo in ("centralizar", "lado_a_lado"):
            ow, oh = self.original or (iw, ih)
            escala = tela.width() / TELA_REFERENCIA[0]
            w, h = ow * escala, oh * escala
            if self.estilo == "lado_a_lado":
                return QRectF(tela.left(), tela.top(), w, h)
        else:
            fator = (max if self.estilo in ("preencher", "estender") else min)(
                tela.width() / iw, tela.height() / ih
            )
            w, h = iw * fator, ih * fator
        return QRectF(tela.center().x() - w / 2, tela.center().y() - h / 2, w, h)

    def paintEvent(self, _evento: QPaintEvent) -> None:
        p = tema.atual()
        pintor = QPainter(self)
        pintor.setRenderHint(QPainter.RenderHint.Antialiasing)
        pintor.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        tela = self.tela()
        moldura = tela.adjusted(-6, -6, 6, 6)
        pintor.setPen(QColor(p.linha))  # contorno: a moldura não some no modo escuro
        pintor.setBrush(QColor(tema.INK))
        pintor.drawRoundedRect(moldura, 8, 8)
        pintor.setPen(Qt.PenStyle.NoPen)
        pintor.setBrush(QColor("#000000"))
        pintor.drawRect(tela)
        if self.imagem is None:
            pintor.setPen(QColor(p.trilha))
            pintor.drawText(
                tela.adjusted(16, 0, -16, 0),
                Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap,
                self.aviso,
            )
        else:
            pintor.save()
            pintor.setClipRect(tela)
            alvo = self.destino(tela, self.imagem)
            if self.estilo == "lado_a_lado" and alvo.width() >= 1 and alvo.height() >= 1:
                y = alvo.top()
                while y < tela.bottom():
                    x = alvo.left()
                    while x < tela.right():
                        pintor.drawImage(QRectF(x, y, alvo.width(), alvo.height()), self.imagem)
                        x += alvo.width()
                    y += alvo.height()
            else:
                pintor.drawImage(alvo, self.imagem)
            pintor.restore()
        pintor.end()


class PainelPapel(_PainelAlvos):
    titulo = "Papel de parede"

    def __init__(self, admin: bool, obter_cadastros: Callable[[], Cadastros | None]) -> None:
        super().__init__(admin, obter_cadastros)
        self.situacao: dict[str, pp.Situacao] = {}
        self.dono: str | None = None  # SID da conta que roda o Bench (ADR-039)
        self.origem: Path | None = None
        lado = QVBoxLayout()
        self.imagem = QComboBox()
        self.imagem.currentIndexChanged.connect(lambda _: self._trocou_imagem())
        # Modo do Windows (ADR-044): vai junto com o Aplicar do papel de parede.
        self.modo = QComboBox()
        self.modo.addItem("Não mudar", None)
        for chave, rotulo in ap.MODO_WINDOWS.opcoes.items():
            self.modo.addItem(rotulo, chave)
        self.estilo = QComboBox()
        for chave, rotulo in pp.ROTULO_ESTILO.items():
            self.estilo.addItem(rotulo, chave)
        self.previa = PreviaPapel()
        self.estilo.currentIndexChanged.connect(
            lambda _: self.previa.definir_estilo(str(self.estilo.currentData()))
        )
        self.detalhe = _rotulo("")
        self.b_escolher = QPushButton("Escolher arquivo…")
        self.b_escolher.clicked.connect(self._escolher)
        self.legenda = _rotulo("")
        self.legenda.setObjectName("dica")
        # Sem isto, com pouca altura, o rótulo quebrado em duas linhas invade a prévia.
        self.legenda.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Minimum)
        self.b_baixar = QPushButton("Baixar e ver a imagem")
        self.b_baixar.setToolTip("Baixa e confere a imagem do cadastro, sem aplicar em ninguém.")
        self.b_baixar.clicked.connect(self._baixar_previa)
        self.b_baixar.hide()
        lado.addWidget(_rotulo("Imagem (cadastro):"))
        lado.addWidget(self.imagem)
        # Estilo e modo lado a lado: sobra altura para a prévia.
        opcoes = QHBoxLayout()
        for titulo, campo in (
            ("Estilo:", self.estilo),
            ("Modo do Windows (claro ou escuro):", self.modo),
        ):
            coluna = QVBoxLayout()
            coluna.addWidget(_rotulo(titulo))
            coluna.addWidget(campo)
            opcoes.addLayout(coluna, 1)
        lado.addLayout(opcoes)
        lado.addWidget(self.detalhe)
        lado.addWidget(self.b_escolher)
        lado.addWidget(self.previa, 1)
        lado.addWidget(self.legenda)
        lado.addWidget(self.b_baixar, 0, Qt.AlignmentFlag.AlignLeft)
        # Resolução, escala e "Abrir configurações de vídeo" ficam na aba Monitores (ADR-041).
        self.meio.addLayout(lado, 1)
        self._fechar_layout()
        # A prévia fica com a altura; o registro desta aba é curto (as mensagens são poucas).
        self.registro.setMaximumHeight(90)
        self.v.setStretchFactor(self.meio, 1)

    def _botoes(self) -> list[QPushButton]:
        return [*super()._botoes(), self.b_escolher, self.b_baixar]

    def linha(self) -> Instalador | None:
        indice = self.imagem.currentData()
        return next((i for i in pp.linhas(self.obter_cadastros()) if i.id == indice), None)

    def _ler(self, alvos_: list[hive.Alvo], fechados: bool) -> Any:
        return pp.ler_com_dono(alvos_, self.linha(), descarregados=fechados)

    def _guardar(self, leitura: Any) -> None:
        self.dono, self.situacao = leitura
        atual = self.imagem.currentData()
        cad = self.obter_cadastros()
        self.imagem.blockSignals(True)
        self.imagem.clear()
        for i in pp.linhas(cad):
            motivo = pp.validar(i)
            self.imagem.addItem(
                f"{i.programa} — {pp.dono(i)}" + (f" (inválida: {motivo})" if motivo else ""),
                i.id,
            )
        if atual is None:  # primeira leitura: vem marcado o papel da unidade (ADR-057)
            proprio = pp.da_unidade(cad, cad.unidade if cad else None)
            atual = proprio[0].id if proprio else None
        if atual is not None and (n := self.imagem.findData(atual)) >= 0:
            self.imagem.setCurrentIndex(n)
        self.imagem.blockSignals(False)
        self._trocou_imagem()

    def _trocou_imagem(self) -> None:
        self.origem = None
        linha = self.linha()
        if linha is None:
            self.detalhe.setText("Sem imagem no cadastro (Instaladores, tipo papel).")
            self._previa(None, "Sem imagem no cadastro.")
            return
        guardada = pp.caminho(linha) if self.admin else None
        sha = linha.sha256.strip().lower()
        self.detalhe.setText(
            (f"SHA-256 {sha[:12]}… — " if sha else "SHA-256: não cadastrado — ")
            + ("conferida nesta máquina." if guardada else "será baixada ao aplicar.")
        )
        if guardada is not None:
            self._previa(guardada, "")
        elif pp.validar(linha):
            self._previa(None, "Imagem inválida no cadastro.")
        else:
            self._previa(None, "A imagem ainda não foi baixada nesta máquina.", baixar=True)

    def _previa(self, arquivo: Path | None, aviso: str, *, baixar: bool = False) -> None:
        """Mostra o arquivo (já conferido ou escolhido) no monitor da prévia."""
        imagem = original = None
        if arquivo is not None:
            ext = arquivo.suffix.lower()
            try:
                lida = carregar_previa(arquivo, ext)
                if lida is not None:
                    imagem, original = lida
            except OSError as erro:
                log.warning("Papel de parede: prévia não abriu (%s)", type(erro).__name__)
            if imagem is None:
                aviso = "Não foi possível mostrar a imagem."
        self.previa.mostrar(imagem, original, aviso)
        legenda = ""
        if arquivo is not None and imagem is not None and original is not None:
            mb = f"{arquivo.stat().st_size / 1024 / 1024:.1f}".replace(".", ",")
            legenda = (
                f"{original[0]}x{original[1]} · {arquivo.suffix.upper().lstrip('.')} · {mb} MB. "
                "Prévia numa tela 16:9; no notebook, segue a resolução dele."
            )
        self.legenda.setText(legenda)
        self.b_baixar.setVisible(baixar and self.admin)

    def _baixar_previa(self) -> None:
        linha = self.linha()
        if linha is None or self.ocupado:
            return
        self._ocupar(True)
        self.estado.setText("Baixando e conferindo a imagem…")

        def feito(_arquivo: Path) -> None:
            self._ocupar(False)
            self.estado.setText("Imagem conferida. Nada foi aplicado.")
            self._trocou_imagem()

        def falhou(motivo: str) -> None:
            self._ocupar(False)
            self.estado.setText(f"A imagem não baixou: {motivo}")

        tarefa.iniciar(lambda: pp.obter(linha), feito, falhou)

    def _rotulo_alvo(self, a: hive.Alvo) -> str:
        s = self.situacao.get(a.chave)
        voce = " (você)" if self.dono and a.chave == self.dono else ""
        return a.rotulo + voce + (f" — {pp.ROTULO_ESTADO[s.estado]}" if s else "")

    def _escolher(self) -> None:
        linha = self.linha()
        if linha is None:
            return
        caminho, _ = QFileDialog.getOpenFileName(
            self, "Papel de parede", "", "Imagem (*.jpg *.jpeg *.png)"
        )
        if caminho:
            self.origem = Path(caminho)
            self.detalhe.setText(f"Arquivo escolhido ({self.origem.name}); conferido ao aplicar.")
            self._previa(self.origem, "")

    def _video(self) -> None:
        try:
            abrir_configuracoes_video()
        except OSError as erro:
            log.warning("Aparência: configurações de vídeo não abriram (%s)", type(erro).__name__)
            _aviso(self, self.titulo, "Não foi possível abrir as configurações de vídeo.")

    def confirmacao(self, acao: hive.Acao, alvos_: Sequence[hive.Alvo]) -> str | None:
        linha = self.linha()
        if acao == "aplicar" and (linha is None or pp.validar(linha)):
            _aviso(self, self.titulo, "Escolha uma imagem válida do cadastro.")
            return None
        destino = "papel de parede do Grupo" if acao == "aplicar" else "papel de parede da conta"
        linhas = []
        for a in alvos_:
            s = self.situacao.get(a.chave)
            de = pp.ROTULO_ESTADO[s.estado] if s else "?"
            linhas.append(f"{a.rotulo}: {de} → {destino}")
        if acao == "aplicar":
            linhas += ["", f"Estilo: {self.estilo.currentText()}. Vale no próximo logon."]
            if self.modo.currentData() is not None:
                linhas.append(
                    f"Modo do Windows: {self.modo.currentText()}, nas mesmas contas, no próximo "
                    "logon. Na conta que está rodando o Bench, o modo não muda (mude pelo "
                    "Windows)."
                )
        if any(a.tipo == "padrao" for a in alvos_):
            linhas.append("Contas futuras: só contas criadas depois recebem.")
        if self.dono and any(a.chave == self.dono for a in alvos_):
            linhas.append(
                "A conta que está rodando o Bench (você) está marcada: o papel de parede vale "
                "para ela no próximo logon, e ela não consegue trocar. Para voltar, use Desfazer "
                "nela."
            )
        return "\n".join(linhas)

    def _tarefa(
        self,
        acao: hive.Acao,
        alvos_: list[hive.Alvo],
        prot: frozenset[str],
        cancelar: threading.Event,
        avisar: Callable[[str], None],
    ) -> Callable[[], list[hive.Feito]]:
        linha, origem, estilo = self.linha(), self.origem, str(self.estilo.currentData())
        modo, dono = self.modo.currentData(), self.dono

        def rodar() -> list[hive.Feito]:
            if acao == "aplicar" and linha is not None:
                avisar("Conferindo a imagem…")
                try:
                    pp.obter(linha, origem, cancelar=cancelar)
                except pp.ErroPapel as erro:
                    return [hive.Feito(hive.PADRAO, False, str(erro))]
            feitos = pp.aplicar(
                acao,
                alvos_,
                linha=linha,
                estilo=estilo,
                protegidas_=prot,
                cancelar=cancelar,
                avisar=avisar,
                permitir_dono=True,  # ADR-039: a conta que roda o Bench também recebe
            )
            if acao == "aplicar" and modo is not None:
                # ADR-044: mesmas contas, menos a que roda o Bench (o trecho recusaria).
                alvos_modo = [a for a in alvos_ if a.chave != dono]
                if alvos_modo:
                    avisar(f"Modo do Windows: {ap.MODO_WINDOWS.opcoes[modo]}…")
                    feitos += [
                        replace(f, mensagem=f"modo do Windows: {f.mensagem}")
                        for f in ap.aplicar(
                            "aplicar",
                            {ap.MODO_WINDOWS.id: modo},
                            alvos_modo,
                            protegidas_=prot,
                            cancelar=cancelar,
                            avisar=avisar,
                            rotulo="Modo do Windows",
                        )
                    ]
            return feitos

        return rodar


# ---------------------------------------------------------------- Mouse e teclado


class PainelMouse(_PainelAlvos):
    titulo = "Mouse e teclado"

    def __init__(self, admin: bool, obter_cadastros: Callable[[], Cadastros | None]) -> None:
        super().__init__(admin, obter_cadastros)
        self.situacao: dict[tuple[str, str], ap.Situacao] = {}
        self.arvore = QTreeWidget()
        self.arvore.setHeaderLabels(["Ajuste", "Valor", "Situação"])
        self.arvore.setColumnWidth(0, 260)
        self.arvore.setColumnWidth(1, 200)
        self.arvore.setRootIsDecorated(False)
        self.itens: dict[str, QTreeWidgetItem] = {}
        self.valores: dict[str, QComboBox] = {}
        for a in ap.CATALOGO:
            item = QTreeWidgetItem([a.nome, "", ""])
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(0, Qt.CheckState.Unchecked)
            self.arvore.addTopLevelItem(item)
            combo = QComboBox()
            for valor, rotulo in a.opcoes.items():
                combo.addItem(rotulo + (" (padrão)" if valor == a.padrao else ""), valor)
            combo.setCurrentIndex(combo.findData(a.padrao))
            self.arvore.setItemWidget(item, 1, combo)
            self.itens[a.id], self.valores[a.id] = item, combo
        # ADR-045: quadradinhos do ponteiro como no Windows, ligados à linha "Ponteiro do mouse".
        self.seletor = SeletorPonteiro()
        self.seletor.mudou.connect(self._ponteiro_escolhido)
        self.valores["ponteiro"].currentIndexChanged.connect(
            lambda _: self.seletor.definir(str(self.valores["ponteiro"].currentData()))
        )
        coluna = QVBoxLayout()
        coluna.addWidget(self.seletor)
        coluna.addWidget(self.arvore, 1)
        coluna.addWidget(marcar.botoes(lambda: marcar.da_arvore(self.arvore)))
        self.meio.addLayout(coluna, 1)
        self._fechar_layout()

    def _ponteiro_escolhido(self, valor: str) -> None:
        combo = self.valores["ponteiro"]
        combo.blockSignals(True)
        combo.setCurrentIndex(combo.findData(valor))
        combo.blockSignals(False)
        self.itens["ponteiro"].setCheckState(0, Qt.CheckState.Checked)

    def _ler(self, alvos_: list[hive.Alvo], fechados: bool) -> Any:
        return ap.ler(alvos_, descarregados=fechados)

    def _guardar(self, leitura: Any) -> None:
        self.situacao = leitura

    def escolhas(self) -> dict[str, str]:
        return {
            aid: str(self.valores[aid].currentData())
            for aid, item in self.itens.items()
            if item.checkState(0) == Qt.CheckState.Checked
        }

    def _texto(self, aid: str, alvos_: Sequence[hive.Alvo]) -> str:
        partes = []
        ajuste = ap.POR_ID[aid]
        for a in alvos_:
            s = self.situacao.get((aid, a.chave))
            if s is None:
                continue
            texto = ap.ROTULO_ESTADO[s.estado]
            if s.estado == "ajustado" and s.valor is not None:
                texto = ajuste.opcoes[s.valor]
            partes.append(f"{a.rotulo}: {texto}")
        return " · ".join(partes)

    def _mostrar(self) -> None:
        alvos_ = self.alvos_marcados() or self.todos
        for aid, item in self.itens.items():
            texto = self._texto(aid, alvos_)
            item.setText(2, texto)
            item.setToolTip(2, txt.dica(texto))

    def confirmacao(self, acao: hive.Acao, alvos_: Sequence[hive.Alvo]) -> str | None:
        escolhas = self.escolhas()
        if not escolhas:
            _aviso(self, self.titulo, "Marque pelo menos um ajuste.")
            return None
        linhas = []
        for a in alvos_:
            for aid, valor in escolhas.items():
                ajuste = ap.POR_ID[aid]
                s = self.situacao.get((aid, a.chave))
                de = ap.ROTULO_ESTADO[s.estado] if s else "?"
                if s and s.estado in ("ajustado", "padrao") and s.valor is not None:
                    de = ajuste.opcoes[s.valor]
                para = ajuste.opcoes[valor if acao == "aplicar" else ajuste.padrao]
                linhas.append(f"{ajuste.nome} — {a.rotulo}: {de} → {para}")
        if any(a.tipo == "padrao" for a in alvos_):
            linhas += ["", "Contas futuras: só contas criadas depois recebem."]
        return "\n".join(linhas)

    def _tarefa(
        self,
        acao: hive.Acao,
        alvos_: list[hive.Alvo],
        prot: frozenset[str],
        cancelar: threading.Event,
        avisar: Callable[[str], None],
    ) -> Callable[[], list[hive.Feito]]:
        escolhas = self.escolhas()
        return lambda: ap.aplicar(
            acao, escolhas, alvos_, protegidas_=prot, cancelar=cancelar, avisar=avisar
        )


# ---------------------------------------------------------------- Energia


# Energia (ADR-053): ordem e frases como em "Editar configurações do plano" do Windows.
_ORDEM_FONTES: tuple[energia.Fonte, ...] = ("dc", "ac")
_PERGUNTA = {
    "tela": "Desligar a tela após",
    "suspensao": "Suspender o computador após",
    "hibernar_apos": "Hibernar após",
    "disco": "Desligar o disco rígido após",
}
_EXPLICA = {
    "tela": "A tela apaga; o notebook continua ligado.",
    "suspensao": "Dorme gastando pouca bateria e volta em segundos.",
    "hibernar_apos": "Grava a sessão no disco e desliga de vez.",
    "disco": "Para o disco parado, para poupar energia.",
}
_ICONE_AJUSTE = {
    "tela": "notebook",
    "suspensao": "lua",
    "hibernar_apos": "desligar",
    "disco": "disco",
}


def _icone(nome: str, cor: str, tamanho: int) -> QLabel:
    r = QLabel()
    r.setPixmap(tema.pixmap(tema.svg(f"icones/{nome}.svg", cor), tamanho))
    r.setFixedSize(tamanho + 2, tamanho + 2)
    return r


class PainelEnergia(QWidget):
    """Grade como "Editar configurações do plano" do Windows (ADR-053): bateria e tomada lado a
    lado, todo campo começa em "Nunca"; Aplicar grava só o que difere do valor atual."""

    titulo = "Energia"

    def __init__(self, admin: bool) -> None:
        super().__init__()
        self.admin = admin
        self.situacao: energia.Situacao | None = None
        self.ocupado = self.lido = False
        self.cancelar_evento: threading.Event | None = None

        v = QVBoxLayout(self)
        v.setSpacing(12)
        topo = QHBoxLayout()
        self.estado = _rotulo("")
        self.atualizar = QPushButton("Atualizar")
        self.atualizar.clicked.connect(self.carregar)
        topo.addWidget(self.estado, 1)
        topo.addWidget(self.atualizar)
        v.addLayout(topo)
        if not admin:
            v.addWidget(_rotulo("Sem administrador: só leitura."))

        cor_icone = tema.atual().destaque
        cartao = QFrame()
        cartao.setObjectName("cartao")
        cartao.setMaximumWidth(1000)
        grade = QGridLayout(cartao)
        grade.setContentsMargins(18, 14, 18, 14)
        grade.setHorizontalSpacing(18)
        grade.setVerticalSpacing(10)
        grade.setColumnStretch(1, 1)
        for col, f in enumerate(_ORDEM_FONTES, start=2):
            cab = QLabel(energia.ROTULO_FONTE[f])
            cab.setObjectName("cartaoTitulo")
            caixa = QHBoxLayout()
            caixa.setSpacing(6)
            caixa.addWidget(_icone("bateria" if f == "dc" else "raio", cor_icone, 18))
            caixa.addWidget(cab)
            caixa.addStretch()
            grade.addLayout(caixa, 0, col)
            grade.setColumnMinimumWidth(col, 230)
        self.valores: dict[tuple[str, energia.Fonte], QComboBox] = {}
        self.dicas: dict[tuple[str, energia.Fonte], QLabel] = {}
        linha = 1
        for aid, (nome, _, _) in energia.AJUSTES.items():
            linha_sep = QFrame()
            linha_sep.setObjectName("separador")
            linha_sep.setFixedHeight(1)
            grade.addWidget(linha_sep, linha, 0, 1, 4)
            linha += 1
            grade.addWidget(
                _icone(_ICONE_AJUSTE.get(aid, "energia"), cor_icone, 22),
                linha,
                0,
                2,
                1,
                Qt.AlignmentFlag.AlignTop,
            )
            rotulo = QLabel(_PERGUNTA.get(aid, nome))
            rotulo.setObjectName("subtitulo")
            explica = QLabel(_EXPLICA.get(aid, ""))
            explica.setObjectName("dica")
            explica.setWordWrap(True)
            grade.addWidget(rotulo, linha, 1)
            grade.addWidget(explica, linha + 1, 1, Qt.AlignmentFlag.AlignTop)
            for col, f in enumerate(_ORDEM_FONTES, start=2):
                combo = QComboBox()
                combo.setObjectName("tempoEnergia")
                combo.setAccessibleName(f"{nome} — {energia.ROTULO_FONTE[f].lower()}")
                for seg, texto in energia.TEMPOS.items():
                    combo.addItem(texto, seg)
                combo.setCurrentIndex(combo.findData(0))  # "Nunca" por padrão
                combo.currentIndexChanged.connect(self._marcar_mudancas)
                dica = QLabel("")
                dica.setObjectName("dica")
                dica.setTextFormat(Qt.TextFormat.PlainText)
                grade.addWidget(combo, linha, col)
                grade.addWidget(dica, linha + 1, col, Qt.AlignmentFlag.AlignTop)
                self.valores[(aid, f)], self.dicas[(aid, f)] = combo, dica
            linha += 2
        v.addWidget(cartao)

        hib_cartao = QFrame()
        hib_cartao.setObjectName("cartao")
        hib_cartao.setMaximumWidth(1000)
        hib = QHBoxLayout(hib_cartao)
        hib.setContentsMargins(18, 14, 18, 14)
        hib.setSpacing(14)
        hib.addWidget(_icone("desligar", cor_icone, 22), 0, Qt.AlignmentFlag.AlignTop)
        textos = QVBoxLayout()
        textos.setSpacing(2)
        nome_hib = QLabel("Hibernação")
        nome_hib.setObjectName("subtitulo")
        explica_hib = QLabel(
            "Guarda a sessão no disco quando a bateria acaba. Desligar apaga o arquivo de "
            "hibernação e a Inicialização rápida."
        )
        explica_hib.setObjectName("dica")
        explica_hib.setWordWrap(True)
        textos.addWidget(nome_hib)
        textos.addWidget(explica_hib)
        hib.addLayout(textos, 1)
        self.hibernacao = QLabel("")
        self.hibernacao.setObjectName("seloEnergia")
        self.hibernacao.setTextFormat(Qt.TextFormat.PlainText)
        self.b_hib = QPushButton("Desligar hibernação")
        self.b_hib.clicked.connect(self._alternar_hibernacao)
        hib.addWidget(self.hibernacao, 0, Qt.AlignmentFlag.AlignVCenter)
        hib.addWidget(self.b_hib, 0, Qt.AlignmentFlag.AlignVCenter)
        v.addWidget(hib_cartao)

        acoes = QHBoxLayout()
        self.b_aplicar = QPushButton("Aplicar")
        self.b_aplicar.setObjectName("primario")
        self.b_aplicar.clicked.connect(lambda: self._executar("aplicar"))
        self.b_desfazer = QPushButton("Restaurar padrão do plano")
        self.b_desfazer.clicked.connect(lambda: self._executar("desfazer"))
        self.b_cancelar = QPushButton("Cancelar")
        self.b_cancelar.clicked.connect(self._cancelar)
        self.b_cancelar.hide()
        self.mudancas = _rotulo("")
        self.mudancas.setObjectName("dica")
        for b in (self.b_aplicar, self.b_desfazer, self.b_cancelar):
            acoes.addWidget(b)
        acoes.addWidget(self.mudancas, 1)
        v.addLayout(acoes)

        self.registro_titulo = QLabel("Últimas ações")
        self.registro_titulo.setObjectName("rotulo")
        self.registro = QPlainTextEdit()
        self.registro.setObjectName("log")
        self.registro.setReadOnly(True)
        self.registro.setMaximumBlockCount(500)
        self.registro.setFixedHeight(110)
        self.registro_titulo.hide()
        self.registro.hide()
        v.addWidget(self.registro_titulo)
        v.addWidget(self.registro)
        v.addStretch()
        self._ocupar(False)

    def showEvent(self, evento: QShowEvent) -> None:
        super().showEvent(evento)
        if not self.lido and not self.ocupado:
            self.carregar()

    def carregar(self) -> None:
        self._ocupar(True)
        self.estado.setText("Lendo…")
        tarefa.iniciar(energia.situacao, self._recebeu, self._falhou)

    def _recebeu(self, s: energia.Situacao) -> None:
        self.situacao, self.lido = s, True
        for k, dica in self.dicas.items():
            valor = s.valores.get(k)
            atual = energia.rotulo_tempo(valor.atual if valor else None)
            padrao = energia.rotulo_tempo(valor.padrao if valor else None)
            dica.setText(f"Agora: {atual} · padrão do plano: {padrao}")
        hib = {True: "Ligada", False: "Desligada", None: "Não lida"}[s.hibernacao]
        self.hibernacao.setText(hib)
        estado = "ok" if s.hibernacao else ("off" if s.hibernacao is False else "")
        self.hibernacao.setProperty("estado", estado)
        self.hibernacao.style().polish(self.hibernacao)
        self.b_hib.setText("Ligar hibernação" if s.hibernacao is False else "Desligar hibernação")
        self.estado.setText("Plano de energia ativo. Vale na hora.")
        self._marcar_mudancas()
        self._ocupar(False)

    def _falhou(self, motivo: str) -> None:
        self.estado.setText(mensagens.falha(self, motivo))
        self._fim()
        self._ocupar(False)

    def _ocupar(self, ocupado: bool) -> None:
        self.ocupado = ocupado
        pode = self.admin and not ocupado and self.situacao is not None
        for b in (self.b_aplicar, self.b_desfazer, self.b_hib):
            b.setEnabled(pode)
            if not self.admin:
                b.setToolTip("Precisa de administrador.")
        self.atualizar.setEnabled(not ocupado)

    def _cancelar(self) -> None:
        if self.cancelar_evento is not None:
            self.cancelar_evento.set()
            self.b_cancelar.setText("Cancelando depois deste passo…")

    def _fim(self) -> None:
        self.cancelar_evento = None
        self.b_cancelar.hide()
        self.b_cancelar.setText("Cancelar")

    @staticmethod
    def nome(k: tuple[str, energia.Fonte]) -> str:
        return f"{energia.AJUSTES[k[0]][0]} — {energia.ROTULO_FONTE[k[1]].lower()}"

    def alterados(self) -> dict[tuple[str, energia.Fonte], int]:
        """Escolhas diferentes do valor atual (sem leitura, todas)."""
        saida = {}
        for k, combo in self.valores.items():
            seg = int(combo.currentData())
            v = self.situacao.valores.get(k) if self.situacao else None
            if v is None or v.atual != seg:
                saida[k] = seg
        return saida

    def fora_do_padrao(self) -> list[tuple[str, energia.Fonte]]:
        if self.situacao is None:
            return []
        return [
            k
            for k, v in self.situacao.valores.items()
            if v.padrao is not None and v.atual != v.padrao
        ]

    def _marcar_mudancas(self) -> None:
        alterados = self.alterados() if self.situacao else {}
        for k, combo in self.valores.items():  # campo que vai mudar ganha borda de destaque
            combo.setProperty("mudou", k in alterados)
            combo.style().polish(combo)
        n = len(alterados)
        self.mudancas.setText(
            "Nada a gravar: já está como escolhido."
            if self.situacao and not n
            else f"{n} ajuste(s) a gravar."
            if n
            else ""
        )

    def confirmacao(self, acao: str) -> str:
        linhas = []
        if acao == "aplicar":
            for k, seg in self.alterados().items():
                v = self.situacao.valores.get(k) if self.situacao else None
                de = energia.rotulo_tempo(v.atual if v else None)
                linhas.append(f"{self.nome(k)}: {de} → {energia.TEMPOS[seg]}")
        else:
            for k in self.fora_do_padrao():
                v = self.situacao.valores[k] if self.situacao else None
                de = energia.rotulo_tempo(v.atual if v else None)
                para = energia.rotulo_tempo(v.padrao if v else None)
                linhas.append(f"{self.nome(k)}: {de} → {para} (padrão do plano)")
        return "\n".join(linhas)

    def _executar(self, acao: str) -> None:
        if acao == "aplicar":
            escolhas = self.alterados()
            if not escolhas:
                _aviso(self, self.titulo, "Nada a gravar: já está como escolhido.", erro=False)
                return
        else:
            itens = self.fora_do_padrao()
            if not itens:
                _aviso(self, self.titulo, "Tudo já está no padrão do plano.", erro=False)
                return
        if not confirmar(self, f"{self.titulo} — {acao}", self.confirmacao(acao)):
            return
        self.cancelar_evento = evento = threading.Event()
        self.b_cancelar.show()
        self._ocupar(True)
        if acao == "aplicar":
            tarefa.iniciar(
                lambda: energia.tempos(escolhas, cancelar=evento), self._feito, self._falhou
            )
        else:
            tarefa.iniciar(
                lambda: energia.desfazer(itens, cancelar=evento), self._feito, self._falhou
            )

    def _feito(self, feitos: list[energia.Feito]) -> None:
        self._fim()
        nomes = {f"{a}_{f}": self.nome((a, f)) for a in energia.AJUSTES for f in energia.FONTES}
        nomes["hibernacao"] = "Hibernação"
        texto = (
            "\n".join(f"{nomes.get(f.item, f.item)}: {f.mensagem}" for f in feitos)
            or "Nada a fazer."
        )
        self.registro_titulo.show()
        self.registro.show()
        self.registro.appendPlainText(texto)
        _aviso(self, self.titulo, texto, erro=not all(f.ok for f in feitos))
        self.carregar()

    def confirmacao_hibernacao(self, ligar: bool) -> str:
        atual = {True: "ligada", False: "desligada", None: "não lida"}[
            self.situacao.hibernacao if self.situacao else None
        ]
        if ligar:
            return f"Hibernação agora: {atual}. Ligar (padrão do Windows)?"
        return (
            f"Hibernação agora: {atual}. Desligar? Apaga o arquivo de hibernação e desliga a "
            "Inicialização rápida. Para voltar, use Ligar hibernação."
        )

    def _alternar_hibernacao(self) -> None:
        self._hibernacao(self.situacao is not None and self.situacao.hibernacao is False)

    def _hibernacao(self, ligar: bool) -> None:
        if not confirmar(self, self.titulo, self.confirmacao_hibernacao(ligar)):
            return
        self._ocupar(True)
        tarefa.iniciar(lambda: [energia.hibernacao(ligar)], self._feito, self._falhou)
