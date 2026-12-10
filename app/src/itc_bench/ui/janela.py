"""Janela principal: barra lateral com os 7 grupos e uma tela vazia por item."""

import getpass
import html
import os
import socket
import threading
from datetime import UTC, datetime

from PySide6.QtCore import QEvent, QObject, QSize, Qt, QTimer
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from itc_bench import __version__
from itc_bench.nucleo import instalacao
from itc_bench.nucleo.log import definir_tecnico, log
from itc_bench.servicos import (
    api,
    atualizacao,
    cadastros,
    coleta,
    contas,
    diagnostico,
    perfis,
    preferencias,
)
from itc_bench.servicos import modelo as modelo_svc
from itc_bench.servicos import preparacao as prep
from itc_bench.servicos import quadro as qd
from itc_bench.servicos.cadastros import Armazem, Cadastros, Sincronizacao
from itc_bench.servicos.executor import Sensivel
from itc_bench.servicos.fila import Fila, Reenvio, reenviar
from itc_bench.servicos.login import Entrada
from itc_bench.servicos.offline import Cofre
from itc_bench.ui import animacao, tarefa, tema
from itc_bench.ui import texto as txt
from itc_bench.ui.ajuda import TEXTOS, PainelAjuda
from itc_bench.ui.aparencia import (
    AJUDA_ENERGIA,
    AJUDA_MOUSE,
    AJUDA_TELA,
    PainelEnergia,
    PainelMouse,
    PainelPapel,
)
from itc_bench.ui.atualizacao import FaixaAtualizacao
from itc_bench.ui.configuracoes import AJUDA as AJUDA_CONFIGURACOES
from itc_bench.ui.configuracoes import PainelConfiguracoes
from itc_bench.ui.contas import AJUDA as AJUDA_CONTAS
from itc_bench.ui.contas import PainelContas
from itc_bench.ui.diagnostico import AJUDA_COLETA, AJUDA_HISTORICO, PainelColeta, PainelHistorico
from itc_bench.ui.entrar import Ocioso, TelaEntrar
from itc_bench.ui.identificacao import AJUDA as AJUDA_IDENTIFICACAO
from itc_bench.ui.identificacao import PainelIdentificacao
from itc_bench.ui.inicializacao import PainelInicializacao
from itc_bench.ui.inicio import PainelInicio
from itc_bench.ui.leitura import Fonte, Leitura
from itc_bench.ui.limpeza import PainelLimpeza
from itc_bench.ui.log_qt import HandlerTela
from itc_bench.ui.modelo import PainelModelo
from itc_bench.ui.monitores import AJUDA_MONITORES, PainelMonitores
from itc_bench.ui.navegacao import GRUPOS, Item
from itc_bench.ui.politicas import AJUDA as AJUDA_POLITICAS
from itc_bench.ui.politicas import AJUDA_USB, PainelPoliticas
from itc_bench.ui.preparacao import PainelPreparacao
from itc_bench.ui.programas import AJUDA as AJUDA_PROGRAMAS
from itc_bench.ui.programas import AJUDA_REMOVER, PainelProgramas, PainelRemover
from itc_bench.ui.protecao import AJUDA as AJUDA_PROTECAO
from itc_bench.ui.protecao import PainelProtecao
from itc_bench.ui.quadro import PainelQuadro
from itc_bench.ui.registro import PainelRegistro
from itc_bench.ui.remoto import AJUDA as AJUDA_REMOTO
from itc_bench.ui.remoto import PainelRemoto
from itc_bench.ui.wifi import AJUDA as AJUDA_WIFI
from itc_bench.ui.wifi import PainelWifi

TEXTO_AJUDA = "Instruções desta tela em breve"
SINCRONIA_MS = 30 * 60 * 1000  # ADR-014: a cada 30 min com sessão online


class PopupAjuda(QWidget):
    """Véu escuro sobre a tela com o cartão de ajuda no canto superior direito, como no design."""

    def __init__(self, pai: QWidget, titulo: str) -> None:
        super().__init__(pai)
        self._pai = pai
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.setStyleSheet("PopupAjuda { background: rgba(26, 32, 32, 97); }")
        cartao = QFrame(self)
        cartao.setObjectName("painel")
        cartao.setFixedWidth(420)
        nome = QLabel(f"Ajuda · {titulo}")
        nome.setObjectName("ajudaTitulo")
        self.fechar = QPushButton("✕")
        self.fechar.setObjectName("ajudaFechar")
        self.fechar.setFixedSize(24, 24)
        self.fechar.clicked.connect(self.hide)
        cab = QHBoxLayout()
        cab.addWidget(nome)
        cab.addStretch()
        cab.addWidget(self.fechar)
        self.texto = QLabel(TEXTO_AJUDA)
        self.texto.setObjectName("vazio")
        self.texto.setWordWrap(True)
        corpo = QVBoxLayout(cartao)
        corpo.setContentsMargins(18, 14, 18, 18)
        corpo.setSpacing(12)
        self.ver_tudo = QPushButton("Ver toda a ajuda")
        self.ver_tudo.setObjectName("link")
        corpo.addLayout(cab)
        corpo.addWidget(self.texto)
        corpo.addWidget(self.ver_tudo, 0, Qt.AlignmentFlag.AlignLeft)
        fora = QVBoxLayout(self)
        fora.setContentsMargins(28, 88, 28, 0)  # logo abaixo do topo (80 px)
        fora.addWidget(cartao, 0, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)
        pai.installEventFilter(self)
        self.hide()

    def eventFilter(self, objeto: QObject, evento: QEvent) -> bool:
        if evento.type() == QEvent.Type.Resize:
            self.setGeometry(self._pai.rect())
        return False

    def mostrar(self) -> None:
        self.setGeometry(self._pai.rect())
        self.show()
        self.raise_()
        animacao.aparecer(self, 140)  # ADR-087


class Tela(QWidget):
    def __init__(self, grupo: str, item: Item) -> None:
        super().__init__()
        self.setObjectName("principal")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)

        trilha = QLabel(grupo if grupo == item.titulo else f"{grupo} › {item.titulo}")
        trilha.setObjectName("trilha")
        self.titulo = QLabel(item.titulo)
        self.titulo.setObjectName("titulo")
        # "?" redondo do design, no canto direito do topo (ADR-040; o ADR-007 só exige o botão).
        self.botao_ajuda = QPushButton("?")
        self.botao_ajuda.setObjectName("ajudaBotao")
        self.botao_ajuda.setFixedSize(20, 20)
        self.botao_ajuda.setCheckable(True)
        self.botao_ajuda.setToolTip("Ajuda desta tela")
        textos = QVBoxLayout()
        textos.setSpacing(10)  # 6 deixava o caminho colado no título
        textos.addStretch()
        textos.addWidget(trilha)
        textos.addWidget(self.titulo)
        textos.addStretch()
        topo = self.topo = QFrame()
        topo.setObjectName("topo")
        topo.setFixedHeight(80)  # 64 deixava o título encostado na linha de baixo
        lt = self._linha_topo = QHBoxLayout(topo)
        lt.setContentsMargins(24, 12, 24, 12)
        lt.addLayout(textos)
        lt.addStretch()
        lt.addWidget(self.botao_ajuda, 0, Qt.AlignmentFlag.AlignVCenter)

        painel = self.painel = QFrame()
        painel.setObjectName("painel")
        self.corpo = QVBoxLayout(painel)
        self.corpo.setContentsMargins(20, 20, 20, 20)
        self.corpo.setSpacing(10)
        vazio = QLabel("Esta tela ainda não tem conteúdo.")
        vazio.setObjectName("vazio")
        self.modulo = QLabel(f"Módulo {item.modulo}")
        self.modulo.setObjectName("modulo")
        self.corpo.addWidget(vazio)
        self.corpo.addWidget(self.modulo, 0, Qt.AlignmentFlag.AlignLeft)
        self.corpo.addStretch()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(topo)
        self.atividade = animacao.BarraAtividade()  # ADR-087
        tarefa.monitor.ativas.connect(self.atividade.definir)
        layout.addWidget(self.atividade)
        # O conteúdo rola quando não cabe (768p, VM, escala alta): sem isso o Qt espreme os
        # controles abaixo do mínimo e eles se sobrepõem. Com espaço, ocupa a área toda, como antes.
        conteudo = QWidget()
        conteudo.setObjectName("conteudoTela")
        area = QVBoxLayout(conteudo)
        area.setContentsMargins(24, 20, 24, 20)
        area.addWidget(painel)
        self.rolagem = QScrollArea()
        self.rolagem.setObjectName("rolagemTela")
        self.rolagem.setWidget(conteudo)
        self.rolagem.setWidgetResizable(True)
        self.rolagem.setFrameShape(QFrame.Shape.NoFrame)
        self.rolagem.viewport().setAutoFillBackground(False)
        layout.addWidget(self.rolagem, 1)

        self.ajuda = PopupAjuda(self, item.titulo)
        self.ajuda.installEventFilter(self)
        self.botao_ajuda.toggled.connect(self._alternar_ajuda)

    def acoes_topo(self, *widgets: QWidget) -> None:
        """Põe widgets no topo, à direita, antes do "?" (que fica por último, ADR-040)."""
        lt = self._linha_topo
        for w in widgets:
            lt.insertWidget(lt.count() - 1, w, 0, Qt.AlignmentFlag.AlignVCenter)

    def cabecalho_proprio(self) -> None:
        """A tela desenha os próprios cartões (Início, ADR-073), sem a moldura do painel. O topo
        (trilha, título e "?") é o mesmo das outras telas (ADR-086)."""
        self.painel.setObjectName("painelLivre")
        self.corpo.setContentsMargins(0, 0, 0, 0)
        self.painel.style().unpolish(self.painel)
        self.painel.style().polish(self.painel)

    def _alternar_ajuda(self, ligado: bool) -> None:
        if ligado:
            self.ajuda.mostrar()
        elif self.ajuda.isVisible():
            animacao.sumir(self.ajuda, 120, self.ajuda.hide)  # ADR-087

    def eventFilter(self, objeto: QObject, evento: QEvent) -> bool:
        if objeto is self.ajuda and evento.type() == QEvent.Type.Hide:
            self.botao_ajuda.setChecked(False)
        return False


class Janela(QMainWindow):
    def __init__(
        self,
        handler_tela: HandlerTela,
        base: str | None = None,
        cofre: Cofre | None = None,
        maquina: str | None = None,
        armazem: Armazem | None = None,
        admin: bool = False,
        fila: Fila | None = None,
        atualizar: bool = False,
        mutex_alheio: bool = False,
    ) -> None:
        super().__init__()
        self.mutex_alheio = mutex_alheio
        # Atualização (ADR-026): só elevado, fora de --dev e --teste (que não alteram a máquina).
        self.atualizar = atualizar and admin
        self.fila = fila or Fila(None)
        self.base = base
        self.admin = admin
        self.entrada: Entrada | None = None
        # Cache dos cadastros (ADR-014): sem administrador, só em memória.
        self.armazem = armazem or Armazem(None)
        self.cadastros: Cadastros | None = self.armazem.carregar()
        self._criticos_antes = 0  # alertas críticos da leitura anterior (pulso, ADR-087)
        self.cadastros_offline = False
        self.sem_central = False  # última sincronização: API no ar, NocoDB fora (503)
        self.motivo_central = ""  # TA-ADR-040: tabela e erro do 503, para o aviso
        try:
            self.unidade = cadastros.unidade_da_maquina()
        except OSError as erro:
            log.error("Unidade da máquina ilegível no registro: %s", erro)
            self.unidade = None
        self.unidade_manual = False  # o técnico escolheu nesta sessão (ADR-048)
        self.manter_conflito = False  # "Manter" no aviso da unidade (ADR-092)
        self.unidade_pelo_nome: str | None = None  # código identificado pelo nome
        self.setWindowTitle("ITC Bench")
        self.setWindowIcon(tema.icone_janela())
        self.resize(1180, 720)
        self.pilha = QStackedWidget()
        self.botoes = QButtonGroup(self)
        self.telas: dict[str, Tela] = {}
        self.nav: dict[str, QPushButton] = {}

        lateral = QFrame()
        lateral.setObjectName("lateral")
        lateral.setFixedWidth(232)
        lat = QVBoxLayout(lateral)
        lat.setContentsMargins(10, 16, 10, 12)
        lat.setSpacing(2)
        lat.addWidget(self._marca())
        for indice, (grupo, itens) in enumerate(GRUPOS):
            if indice > 0:
                secao = QLabel(grupo.upper())
                secao.setObjectName("secao")
                lat.addWidget(secao)
            for item in itens:
                lat.addWidget(self._item(grupo, item))
        lat.addStretch()
        self.rodape = QLabel()
        self.rodape.setObjectName("rodape")
        lat.addWidget(self.rodape)
        self.botao_sair = QPushButton("Sair")
        self.botao_sair.setObjectName("nav")
        self.botao_sair.clicked.connect(self.sair)
        lat.addWidget(self.botao_sair)
        self._atualizar_rodape()

        self._log_na_tela(handler_tela)
        self._configuracoes()
        self._diagnostico()
        self._contas()
        self._preparar()
        self._modulo13()
        self.abrir("inicio")

        centro = QWidget()
        h = QHBoxLayout(centro)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(0)
        # Com 20 itens a barra passa de 720 px; rola em telas de 768p em vez de esticar a janela.
        rolagem = QScrollArea()
        rolagem.setObjectName("lateral")
        rolagem.setWidget(lateral)
        rolagem.setWidgetResizable(True)
        rolagem.setFixedWidth(232)
        rolagem.setFrameShape(QFrame.Shape.NoFrame)
        rolagem.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        h.addWidget(rolagem)
        # Faixa da atualização (ADR-026) acima de todas as telas.
        self.faixa = FaixaAtualizacao()
        self.faixa.fechar_agora.connect(self.close)
        self.oferta: atualizacao.Oferta | None = None
        direita = QVBoxLayout()
        direita.setContentsMargins(0, 0, 0, 0)
        direita.setSpacing(0)
        direita.addWidget(self.faixa)
        direita.addWidget(self.pilha, 1)
        h.addLayout(direita, 1)
        self._atualizacao_guardada()

        # Entrar cobre tudo antes do login e no bloqueio; o conteúdo (e as tarefas) seguem vivos.
        self.entrar = TelaEntrar(base, cofre, maquina or socket.gethostname())
        self.entrar.entrou.connect(self._entrou)
        self.entrar.destravou.connect(self._destravou)
        self.raiz = QStackedWidget()
        self.raiz.addWidget(self.entrar)
        self.raiz.addWidget(centro)
        self.setCentralWidget(self.raiz)
        self.conteudo = centro

        self.ocioso = Ocioso()
        self.ocioso.venceu.connect(self.bloquear)
        app = QApplication.instance()
        if app is not None:
            app.installEventFilter(self.ocioso)
        self.validade = QTimer(self)
        self.validade.setSingleShot(True)
        self.validade.timeout.connect(self.sessao_expirada)
        self.sincronia = QTimer(self)
        self.sincronia.setInterval(SINCRONIA_MS)
        self.sincronia.timeout.connect(self._sincronia_auto)
        self.sincronia.timeout.connect(self.reenviar_fila)
        self._atualizar_rodape()
        self.entrar.verificar_api()

    def _identificar_unidade(self) -> None:
        """ADR-048: sem unidade escolhida, usa a do código no começo do nome do computador."""
        if self.unidade is not None or self.unidade_manual or self.cadastros is None:
            return
        nome = cadastros.nome_do_computador()
        u = cadastros.unidade_pelo_nome(self.cadastros, nome)
        if u is None:
            return
        log.info("Unidade identificada pelo nome do computador: %s.", u.codigo)
        self.unidade_pelo_nome = u.codigo
        self.escolher_unidade(u.codigo, manual=False)

    def _atualizar_rodape(self) -> None:
        self._identificar_unidade()
        quem = self.entrada.rotulo_log if self.entrada else getpass.getuser()
        # Rich text por causa do <br>: login e hostname escapados.
        nome = html.escape(f"{socket.gethostname()} · {quem}")
        cad = html.escape(
            f"Unidade {self.codigo_unidade()} · "
            f"{cadastros.rotulo(self.cadastros, self.cadastros_offline)}"
        )
        self.rodape.setText(f"{nome}<br>{cad}<br>Bench {__version__}")
        if hasattr(self, "entrar"):
            self.entrar.definir_unidade(self.codigo_unidade())
        if hasattr(self, "configuracoes"):
            self.configuracoes.mostrar(
                self.cadastros,
                cadastros.rotulo(self.cadastros, self.cadastros_offline),
                self._avisos_cadastros(),
                self.unidade,
                self.entrada is not None and self.entrada.sessao is not None and bool(self.base),
            )
            self.configuracoes.mostrar_conflito(self.conflito_unidade())

    def conflito_unidade(self) -> tuple[str, str, str] | None:
        """ADR-048/092: nome do computador indica outra unidade e o técnico ainda não decidiu."""
        if self.manter_conflito or not self.unidade:
            return None
        nome = cadastros.nome_do_computador()
        pelo_nome = cadastros.unidade_pelo_nome(self.cadastros, nome)
        if pelo_nome is None or pelo_nome.codigo == self.unidade:
            return None
        return nome, pelo_nome.codigo, self.unidade

    def _avisos_cadastros(self) -> list[str]:
        avisos = []
        nome = cadastros.nome_do_computador()
        if self.unidade_pelo_nome and self.unidade == self.unidade_pelo_nome:
            avisos.append(
                f"Unidade identificada pelo nome do computador ({nome}). Para trocar, escolha "
                "outra em Unidade, abaixo."
            )
        # O nome indicando outra unidade vai no cartão com Usar/Manter (conflito_unidade).
        if self.cadastros is None:
            if self.armazem.aviso == "vencido":
                avisos.append(
                    "Cadastros vencidos (mais de 7 dias): conecte a máquina e sincronize."
                )
            elif self.armazem.aviso == "corrompido":
                avisos.append("A cópia dos cadastros estava danificada e foi apagada. Sincronize.")
            else:
                avisos.append("Sem cadastros nesta máquina. Entre online para sincronizar.")
        else:
            if self.sem_central:
                quando = self.cadastros.sincronizado_em.astimezone()
                causa = cadastros.explicar_motivo(self.motivo_central)
                avisos.append(
                    "Servidor sem acesso aos cadastros"
                    + (f" ({causa})" if causa else "")
                    + f"; usando a cópia de {quando:%d/%m %H:%M}."
                )
            elif self.cadastros.defasado:
                avisos.append("O cadastro central está fora do ar; a API mandou a última cópia.")
            if resumo := cadastros.resumo_descartados(self.cadastros.descartados):
                descartados = sum(
                    len(v) for v in self.cadastros.descartados.values() if isinstance(v, list)
                )
                avisos.append(
                    f"{descartados} linha(s) do cadastro central ignoradas por erro no NocoDB "
                    f"({resumo}). Corrija essas linhas no NocoDB; o motivo de cada uma está "
                    "no log da API."
                )
        if self.armazem.arquivo is None:
            avisos.append("Sem administrador: os cadastros ficam só em memória nesta sessão.")
        return avisos

    def escolher_modo(self, modo: str) -> None:
        """Claro, escuro ou sistema (ADR-037, ADR-092): troca na hora e grava a escolha."""
        efetivo = preferencias.efetivo(modo)
        self.configuracoes.marcar_modo(modo)
        app = QApplication.instance()
        if isinstance(app, QApplication) and efetivo != tema.atual().nome:
            animacao.trocar_suave(self, lambda: tema.trocar(app, efetivo))  # ADR-087
        try:
            preferencias.gravar_modo(modo)
        except (OSError, ValueError) as erro:
            # Sem str(erro): o OSError traz o caminho, com a pasta do perfil (ADR-023).
            motivo = erro.strerror if isinstance(erro, OSError) and erro.strerror else "erro"
            log.error("Aparência não gravada (%s)", type(erro).__name__)
            txt.aviso(self, "Aparência", f"O modo foi trocado só até fechar o Bench.\n\n{motivo}")

    def _escolher_auto(self, ligado: bool) -> None:
        """Sincronizar automaticamente (ADR-092): o login sempre sincroniza; isto é o de 30 min."""
        log.info("Sincronizar automaticamente: %s.", "ligado" if ligado else "desligado")
        try:
            preferencias.gravar_auto_sincronizar(ligado)
        except OSError as erro:
            motivo = erro.strerror or "erro"
            log.error("Preferência de sincronização não gravada (%s)", type(erro).__name__)
            txt.aviso(self, "Sincronização", f"Vale só até fechar o Bench.\n\n{motivo}")
        self._auto = ligado

    def _sincronia_auto(self) -> None:
        if getattr(self, "_auto", preferencias.auto_sincronizar()):
            self.sincronizar()

    def _manter_unidade(self) -> None:
        """ "Manter" no aviso da unidade: o técnico conferiu; não pergunta mais nesta sessão."""
        self.manter_conflito = True
        log.info("Unidade mantida apesar do nome do computador: %s.", self.unidade)
        self._atualizar_rodape()

    def escolher_unidade(self, codigo: str | None, *, manual: bool = True) -> None:
        """Grava em HKLM (com admin) e ressincroniza filtrado; sem rede, filtra o cache."""
        if manual:
            # Escolha do técnico vale mais que o nome do computador nesta sessão (ADR-048).
            self.unidade_manual = True
            self.unidade_pelo_nome = None
        if codigo == self.unidade:
            return
        self.unidade = codigo
        log.info("Unidade desta máquina: %s.", codigo or "nenhuma (bancada)")
        if self.admin:
            try:
                cadastros.gravar_unidade(codigo)
            except OSError as erro:
                log.error("Não foi possível gravar a unidade no registro: %s", erro)
        else:
            log.info("Sem administrador: a unidade vale só nesta sessão.")
        if self.entrada is not None and self.entrada.sessao is not None and self.base:
            self.sincronizar()
        else:
            self.cadastros = self.armazem.filtrar(codigo)
            self.cadastros_offline = True
        self._atualizar_rodape()

    def _configuracoes(self) -> None:
        tela = self.telas["config"]
        while tela.corpo.count():
            item = tela.corpo.takeAt(0)
            widget = item.widget() if item is not None else None
            if widget is not None:
                widget.deleteLater()
        self.configuracoes = PainelConfiguracoes()
        self.configuracoes.sincronizar.connect(self.sincronizar)
        self.configuracoes.unidade_escolhida.connect(self.escolher_unidade)
        self.configuracoes.modo_escolhido.connect(self.escolher_modo)
        self.configuracoes.manter_unidade.connect(self._manter_unidade)
        self.configuracoes.auto_sincronizar.connect(self._escolher_auto)
        self.configuracoes.marcar_modo(preferencias.modo())
        self.configuracoes.marcar_auto(preferencias.auto_sincronizar())
        tela.corpo.addWidget(self.configuracoes, 1)
        tela.ajuda.texto.setText(AJUDA_CONFIGURACOES)

    def _contas(self) -> None:
        """Contas (ADR-017): a lista é lida ao abrir; ações só com administrador."""
        tela = self.telas["contas"]
        while tela.corpo.count():
            item = tela.corpo.takeAt(0)
            widget = item.widget() if item is not None else None
            if widget is not None:
                widget.deleteLater()
        self.contas = PainelContas(self.admin, lambda: self.cadastros)
        tela.corpo.addWidget(self.contas, 1)
        tela.ajuda.texto.setText(AJUDA_CONTAS)

    def _preparar(self) -> None:
        """Identificação, Wi-Fi e Acesso remoto (ADR-018, ADR-019): leem ao abrir; ação só admin."""
        self.identificacao = PainelIdentificacao(self.admin, lambda: self.cadastros)
        self.wifi = PainelWifi(self.admin, lambda: self.cadastros, lambda: self.unidade)
        self.remoto = PainelRemoto(self.admin, lambda: self.cadastros, lambda: self.unidade)
        # Software (ADR-020): mesmo padrão, leem ao abrir; ação só admin.
        self.programas = PainelProgramas(self.admin, lambda: self.cadastros, lambda: self.unidade)
        self.remover = PainelRemover(self.admin, lambda: self.cadastros)
        # Segurança (ADR-021): Políticas e USB pelo mesmo serviço; leem ao abrir; ação só admin.
        self.politicas = PainelPoliticas(self.admin, lambda: self.cadastros)
        self.usb = PainelPoliticas(self.admin, lambda: self.cadastros, usb=True)
        # Proteção do login e Aparência (ADR-022): leem ao abrir; ação só admin.
        self.protecao = PainelProtecao(self.admin)
        self.papel = PainelPapel(self.admin, lambda: self.cadastros)
        # Monitores (ADR-041): aba ao lado do papel de parede, na mesma tela.
        self.monitores = PainelMonitores(self.admin, self.papel._video)
        self.tela_video = QTabWidget()
        self.tela_video.addTab(self.monitores, "Monitores")
        self.tela_video.addTab(self.papel, "Papel de parede")
        self.mouse = PainelMouse(self.admin, lambda: self.cadastros)
        self.energia = PainelEnergia(self.admin)
        paineis: tuple[tuple[str, QWidget, str], ...] = (
            ("id", self.identificacao, AJUDA_IDENTIFICACAO),
            ("wifi", self.wifi, AJUDA_WIFI),
            ("remoto", self.remoto, AJUDA_REMOTO),
            ("prog", self.programas, AJUDA_PROGRAMAS),
            ("remover", self.remover, AJUDA_REMOVER),
            ("gpo", self.politicas, AJUDA_POLITICAS),
            ("usb", self.usb, AJUDA_USB),
            ("protecao", self.protecao, AJUDA_PROTECAO),
            ("aparencia", self.tela_video, AJUDA_MONITORES + "\n\n" + AJUDA_TELA),
            ("mouse", self.mouse, AJUDA_MOUSE),
            ("energia", self.energia, AJUDA_ENERGIA),
        )
        for chave, painel, ajuda in paineis:
            tela = self.telas[chave]
            while tela.corpo.count():
                item = tela.corpo.takeAt(0)
                widget = item.widget() if item is not None else None
                if widget is not None:
                    widget.deleteLater()
            tela.corpo.addWidget(painel, 1)
            tela.ajuda.texto.setText(ajuda)

    def sessao_online(self) -> tuple[str, Sensivel, str] | None:
        if self.entrada is None or self.entrada.sessao is None or not self.base:
            return None
        return self.base, self.entrada.sessao.token, self.entrada.login

    def _diagnostico(self) -> None:
        """Coleta e laudo, Histórico (ADR-015): os painéis trocam o conteúdo vazio das telas."""
        self.coleta = PainelColeta(self.sessao_online, self.fila, self.admin, lambda: self.unidade)
        self.historico = PainelHistorico(self.sessao_online, self.fila)
        paineis: list[tuple[str, PainelColeta | PainelHistorico, str]] = [
            ("diag", self.coleta, AJUDA_COLETA),
            ("hist", self.historico, AJUDA_HISTORICO),
        ]
        for chave, painel, ajuda in paineis:
            tela = self.telas[chave]
            while tela.corpo.count():
                item = tela.corpo.takeAt(0)
                widget = item.widget() if item is not None else None
                if widget is not None:
                    widget.deleteLater()
            tela.corpo.addWidget(painel, 1)
            tela.ajuda.texto.setText(ajuda)
            painel.sessao_expirada.connect(self.sessao_expirada)
        self.coleta.fila_mudou.connect(lambda: self.historico.mostrar([], ""))

    def reenviar_fila(self) -> None:
        """Depois do login online e a cada 30 min: um pendente por vez (ADR-015)."""
        sessao = self.sessao_online()
        if sessao is None or not self.fila.itens():
            return
        base, token, _ = sessao
        fila = self.fila
        tarefa.iniciar(lambda: reenviar(fila, base, token), self._reenviou, lambda _m: None)

    def _reenviou(self, resultado: Reenvio) -> None:
        log.info(
            "Fila de diagnósticos: %d enviado(s), %d pendente(s).",
            resultado.enviados,
            resultado.pendentes,
        )
        if resultado.sessao_expirada:
            self.sessao_expirada()
            return
        self.coleta.atualizar_estado()
        self.historico.atualizar()

    def codigo_unidade(self) -> str:
        """A unidade gravada só aparece se for uma Unidade ativa do cache; senão, "—"."""
        if self.cadastros is not None and self.cadastros.unidade_por_codigo(self.unidade):
            return str(self.unidade)
        return "—"

    def sincronizar(self) -> None:
        """Em segundo plano, com If-None-Match. Só com sessão online (login offline não tenta)."""
        sessao = self.entrada.sessao if self.entrada else None
        if sessao is None or not self.base or self.entrada is None:
            return
        base, token, por, unidade = self.base, sessao.token, self.entrada.login, self.unidade
        armazem = self.armazem
        # ponytail: o arquivo do cache não tem lock; sincronização e troca de unidade raramente
        # se cruzam, e a escrita é atômica (o pior caso é a última gravação vencer).
        tarefa.iniciar(
            lambda: cadastros.sincronizar(base, token, armazem, por, unidade),
            self._sincronizou,
            self._sincronizacao_falhou,
        )

    def _sincronizou(self, resultado: Sincronizacao) -> None:
        if resultado.estado == "sessao":
            self.sessao_expirada()
            return
        self.cadastros = resultado.cadastros
        self.cadastros_offline = resultado.estado not in ("ok", "igual")
        self.sem_central = resultado.estado == "sem_central"
        self.motivo_central = resultado.motivo if self.sem_central else ""
        if self.armazem.aviso:
            log.info("Cache dos cadastros: %s.", self.armazem.aviso)
        self._atualizar_rodape()

    def _sincronizacao_falhou(self, _motivo: str) -> None:
        self.cadastros_offline = True
        self._atualizar_rodape()

    def _entrou(self, entrada: Entrada) -> None:
        anterior = self.entrada
        if anterior is not None and anterior.login != entrada.login:
            log.info("Troca de técnico: %s → %s.", anterior.login, entrada.login)
        self.entrada = entrada
        definir_tecnico(entrada.rotulo_log)
        log.info("Técnico %s entrou%s.", entrada.login, " offline" if entrada.offline else "")
        self._atualizar_rodape()
        self.validade.stop()
        if entrada.sessao is not None:
            restante = datetime.fromisoformat(entrada.sessao.expira_em) - datetime.now(UTC)
            # QTimer aceita int32 (~24 dias); a sessão é de 12 h, o teto só evita OverflowError.
            ms = int(restante.total_seconds() * 1000)
            self.validade.start(min(max(0, ms), 2**31 - 1))
            self.sincronia.start()
            self.sincronizar()
            self.reenviar_fila()
            self.procurar_atualizacao()
        else:
            self.sincronia.stop()
            self.cadastros_offline = True
            self._atualizar_rodape()
        self.coleta.atualizar_estado()
        self.historico.atualizar()
        self._mostrar_conteudo()

    def _atualizacao_guardada(self) -> None:
        """Ao abrir: só elevado (a pasta é protegida). Vale offline (assinatura local)."""
        if not self.atualizar:
            return
        try:
            if aviso := atualizacao.situacao_no_inicio():
                log.warning("%s", aviso)
                self.faixa.aviso(aviso)
            self.oferta = atualizacao.guardada()
        except OSError as erro:
            log.error("Atualização: pasta ilegível (%s).", erro)
            return
        if self.oferta is not None:
            self.faixa.mostrar(self.oferta)

    def procurar_atualizacao(self) -> None:
        """Depois do login online: consulta e baixa em segundo plano (decisão 5)."""
        sessao = self.sessao_online()
        if not self.atualizar or sessao is None:
            return
        base, token, _ = sessao

        def trabalho() -> atualizacao.Oferta | None:
            oferta = atualizacao.consultar(base, token)
            atualizacao.limpar(manter=oferta)
            if oferta is not None:
                atualizacao.baixar(base, token, oferta)
            return oferta

        tarefa.iniciar(trabalho, self._atualizacao_pronta, self._atualizacao_falhou)

    def _atualizacao_pronta(self, oferta: atualizacao.Oferta | None) -> None:
        if oferta is None:
            return
        self.oferta = oferta
        self.faixa.mostrar(oferta)

    def _atualizacao_falhou(self, motivo: str) -> None:
        log.warning("Atualização não oferecida: %s", motivo)

    def closeEvent(self, evento: QCloseEvent) -> None:
        oferta = self.oferta
        if oferta is not None and (self.faixa.confirmada or oferta.obrigatoria):
            preparando = any(
                bool(getattr(p, "ocupado", False)) for p in (self.preparacao, self.manutencao)
            )
            motivo = atualizacao.motivo_para_nao_instalar(preparando)
            if motivo:
                txt.aviso(self, "ITC Bench", f"{motivo}\n\nO Bench fecha sem atualizar.")
            else:
                try:
                    atualizacao.instalar_ao_fechar(
                        oferta, os.getpid(), preparando, soltar_mutex=instalacao.soltar_mutex
                    )
                except (OSError, ValueError) as erro:
                    log.error("Atualização não disparada: %s", erro)
                    txt.aviso(self, "ITC Bench", f"A atualização não foi iniciada.\n\n{erro}")
        super().closeEvent(evento)

    def _destravou(self) -> None:
        log.info("Bench destravado por %s.", self.entrada.login if self.entrada else "-")
        self._mostrar_conteudo()

    def _mostrar_conteudo(self) -> None:
        self.raiz.setCurrentWidget(self.conteudo)
        self.ocioso.relogio.start()
        self.leitura.ler_ao_abrir()  # ADR-088: uma vez, depois de entrar

    def bloquear(self) -> None:
        """15 minutos sem uso: Entrar cobre a janela; sessão e tarefas continuam (ADR-013)."""
        if self.entrada is None or self.raiz.currentWidget() is self.entrar:
            return
        log.info("Bloqueado após 15 minutos sem uso.")
        self.entrar.bloquear(self.entrada)
        self.raiz.setCurrentWidget(self.entrar)

    def sessao_expirada(self) -> None:
        """Sessão de 12 h vencida (ou 401 da API em uso): login completo; tarefas continuam."""
        log.info("Sessão expirou; login de novo.")
        self._encerrar("Sessão expirada. Entre de novo.")

    def sair(self) -> None:
        sessao, base = (self.entrada.sessao if self.entrada else None), self.base
        log.info("Logout.")
        if sessao is not None and base:
            token = sessao.token
            tarefa.iniciar(lambda: api.sair(base, token), lambda _: None, lambda _: None)
        self._encerrar("")

    def _encerrar(self, motivo: str) -> None:
        # O cache dos cadastros fica: é da máquina, não do técnico (ADR-014).
        self.entrada = None
        self.validade.stop()
        self.sincronia.stop()
        self.ocioso.relogio.stop()
        definir_tecnico(None)
        self._atualizar_rodape()
        self.coleta.atualizar_estado()
        self.entrar.reiniciar(motivo)
        self.raiz.setCurrentWidget(self.entrar)

    def abrir(self, chave: str) -> None:
        self.nav[chave].setChecked(True)
        tela = self.telas[chave]
        if self.pilha.currentWidget() is not tela:
            self.pilha.setCurrentWidget(tela)
            animacao.aparecer(tela)  # ADR-087

    def _item(self, grupo: str, item: Item) -> QPushButton:
        tela = Tela(grupo, item)
        self.telas[item.chave] = tela
        self.pilha.addWidget(tela)
        botao = QPushButton(item.titulo)
        botao.setObjectName("nav")
        animacao.HoverSuave(botao, "#242424")  # ADR-087; mesma cor do #nav:hover do tema
        botao.setCheckable(True)
        botao.setIconSize(QSize(16, 16))
        botao.setIcon(tema.icone_nav(item.chave))
        botao.setCursor(Qt.CursorShape.PointingHandCursor)
        botao.clicked.connect(lambda: self.abrir(item.chave))
        self.botoes.addButton(botao)
        self.nav[item.chave] = botao
        return botao

    def _marca(self) -> QWidget:
        simbolo = QLabel()
        simbolo.setPixmap(tema.simbolo("escuro", 28))
        itc = QLabel("ITC")
        itc.setObjectName("marcaItc")
        bench = QLabel("Bench")
        bench.setObjectName("marcaBench")
        nome = QVBoxLayout()
        nome.setSpacing(1)
        nome.addWidget(itc)
        nome.addWidget(bench)
        marca = QWidget()
        h = QHBoxLayout(marca)
        h.setContentsMargins(8, 2, 8, 16)
        h.setSpacing(6)
        h.addWidget(simbolo)
        h.addLayout(nome)
        h.addStretch()
        return marca

    def _log_na_tela(self, handler: HandlerTela) -> None:
        """Registro (ADR-023): o arquivo com filtro e exportação; linhas novas chegam ao vivo."""
        self.registro = PainelRegistro(handler, contas=self._nomes_contas)
        self.log: QPlainTextEdit = self.registro.texto
        self._trocar("registro", self.registro)

    @staticmethod
    def _nomes_contas() -> list[str]:
        """Para a máscara do Exportar; sem a lista, exporta só com computador e perfil."""
        try:
            return [c.nome for c in contas.listar().contas]
        except (contas.ErroContas, OSError) as erro:
            log.warning("Registro: contas não lidas para a máscara: %s", type(erro).__name__)
            return []

    def _trocar(self, chave: str, painel: QWidget) -> None:
        tela = self.telas[chave]
        while tela.corpo.count():
            item = tela.corpo.takeAt(0)
            widget = item.widget() if item is not None else None
            if widget is not None:
                widget.deleteLater()
        tela.corpo.addWidget(painel, 1)

    def _modulo13(self) -> None:
        """Início, Configuração, Manutenção, Limpeza e Ajuda (ADR-023, ADR-062); ajuda de todas
        as telas."""
        self.preparacao = PainelPreparacao(
            self.admin, lambda: self.cadastros, lambda: self.unidade, self._diagnosticar
        )
        self.preparacao.selo.connect(self._selo_preparacao)
        self.preparacao.selo.connect(lambda _s: self.reenviar_fila())
        self.manutencao = PainelPreparacao(
            self.admin,
            lambda: self.cadastros,
            lambda: self.unidade,
            self._diagnosticar,
            manutencao=True,
        )
        self.manutencao.selo.connect(lambda _s: self.reenviar_fila())
        self.inicio = PainelInicio(
            self.admin,
            lambda: self.cadastros,
            self.codigo_unidade,
            lambda: len(self.fila.itens()),
            lambda: self.preparacao.perfil_da_unidade()[0],
            lambda: self.preparacao.andamento,
            mutex_alheio=self.mutex_alheio,
            obter_tecnico=lambda: self.entrada.login if self.entrada is not None else "",
            ler_preparacao=lambda: self.preparacao.ler_automatico(),
            obter_lendo=lambda: self.preparacao.lendo,
        )
        self.preparacao.leitura.connect(self.inicio.mostrar_preparacao)
        self.inicio.abrir.connect(self._abrir_do_inicio)
        self.inicio.criticos.connect(self._selo_alertas)
        self.quadro = PainelQuadro(lambda: self.entrada.login if self.entrada is not None else "")
        self._ligar_quadro()
        self.limpeza = PainelLimpeza(self.admin, lambda: self.cadastros)
        self.inicializacao = PainelInicializacao(self.admin)
        # Etapa Inicialização da Manutenção (ADR-080): mantém o que a tela ou o modelo mantêm.
        self.manutencao.obter_manter = lambda: frozenset(self.inicializacao.marcacoes())
        self.modelo = PainelModelo(self._coletar_modelo, self._aplicar_modelo)
        self.ajuda_geral = PainelAjuda()
        self.ajuda_geral.abrir_tela.connect(self.abrir)
        for chave, painel in (
            ("inicio", self.inicio),
            ("quadro", self.quadro),
            ("prep", self.preparacao),
            ("manut", self.manutencao),
            ("limpeza", self.limpeza),
            ("inicializacao", self.inicializacao),
            ("modelo", self.modelo),
            ("ajuda", self.ajuda_geral),
        ):
            self._trocar(chave, painel)
        self.telas["inicio"].cabecalho_proprio()
        # ADR-087: o botão clicado mostra "…" enquanto a tarefa dele roda.
        self.botao_ocupado = animacao.BotaoOcupado()
        self.botao_ocupado.setParent(self)  # some junto com a janela
        app = QApplication.instance()
        if isinstance(app, QApplication):
            app.focusChanged.connect(self.botao_ocupado.focou)
        tarefa.monitor.ativas.connect(self.botao_ocupado.ativas)
        self.telas["inicio"].acoes_topo(self.inicio.estado, self.inicio.atualizar)
        for chave, tela in self.telas.items():
            tela.ajuda.texto.setText(TEXTOS.get(chave, TEXTO_AJUDA))
            tela.ajuda.ver_tudo.clicked.connect(lambda _c=False, k=chave: self._ver_ajuda(k))

        self._padronizar_leitura()

        achado = modelo_svc.da_pasta()  # pasta indicada (ADR-076)
        if achado is not None:
            self.modelo.carregar(*achado)

    def _ligar_quadro(self) -> None:
        """ADR-091: cada leitura completa das fontes cria, reabre ou fecha cartões automáticos."""
        q = self.quadro
        q.abrir.connect(self.abrir)
        q.pendentes.connect(self._selo_quadro)
        self.inicio.painel_lido.connect(lambda p: q.sincronizar("inicio", qd.de_alertas(p.alertas)))
        self.remoto.situacoes.connect(lambda s: q.sincronizar("remoto", qd.de_remoto(s)))
        self.programas.linhas_lidas.connect(lambda ls: q.sincronizar("prog", qd.de_programas(ls)))
        self.preparacao.leitura.connect(self._quadro_preparacao)
        q.recarregar()

    def _quadro_preparacao(self) -> None:
        # `leitura` é emitido no começo e no fim: só a leitura terminada vale.
        if self.preparacao.lendo or self.preparacao.andamento is None:
            return
        self.quadro.sincronizar("prep", qd.de_preparacao(self.preparacao.andamento))

    def _selo_quadro(self, pendentes: int) -> None:
        self.nav["quadro"].setText(f"Notas  {pendentes}" if pendentes else "Notas")

    def _padronizar_leitura(self) -> None:
        """ADR-088: "Lido às" e Atualizar no topo, "Lendo…" com esqueleto e leitura ao abrir."""
        self.leitura = Leitura(self)
        fontes = (
            Fonte("contas", self.contas, "carregar", lambda: self.contas.lista is not None),
            Fonte(
                "id", self.identificacao, "carregar", lambda: self.identificacao.estado is not None
            ),
            Fonte("wifi", self.wifi, "carregar", lambda: self.wifi.leitura is not None),
            Fonte("remoto", self.remoto, "carregar", lambda: self.remoto.lido),
            # Programas depende do perfil escolhido na tela (ADR-074): lê ao entrar.
            Fonte("prog", self.programas, "carregar", lambda: self.programas.lido, ao_abrir=False),
            Fonte("remover", self.remover, "carregar", lambda: self.remover.lido),
            Fonte("gpo", self.politicas, "carregar", lambda: self.politicas.lido, (False,)),
            Fonte("usb", self.usb, "carregar", lambda: self.usb.lido, (False,)),
            Fonte("protecao", self.protecao, "carregar", lambda: self.protecao.lido),
            Fonte("mouse", self.mouse, "carregar", lambda: self.mouse.lido, (False,)),
            Fonte("energia", self.energia, "carregar", lambda: self.energia.lido),
            Fonte("inicializacao", self.inicializacao, "ler", lambda: self.inicializacao.lido),
            # Limpeza calcula o tamanho de pastas (minutos): só ao entrar.
            Fonte("limpeza", self.limpeza, "calcular", lambda: self.limpeza.lido, ao_abrir=False),
        )
        for fonte in fontes:
            self.leitura.registrar(fonte, self.telas[fonte.chave])

    def _coletar_modelo(self) -> modelo_svc.Modelo:
        """Marcações atuais das telas (ADR-076); só o que vale em outra máquina."""
        perfil, desmarcadas = self.preparacao.marcacoes()
        turnos, sufixo, com_sufixo = self.identificacao.marcacoes()
        unidade = self.codigo_unidade()
        return modelo_svc.Modelo(
            perfil=perfil,
            etapas_desmarcadas=desmarcadas,
            turnos=turnos,
            sufixo=sufixo,
            com_sufixo=com_sufixo,
            redes=self.wifi.marcacoes(),
            perfil_wifi=self.wifi.perfil_escolhido(),
            programas=self.programas.marcacoes(),
            perfil_programas=self.programas.perfil_escolhido(),
            remover=self.remover.marcacoes(),
            politicas=self.politicas.marcacoes(),
            manter_inicializacao=self.inicializacao.marcacoes(),
            unidade="" if unidade == "—" else unidade,
        )

    def _aplicar_modelo(self, m: modelo_svc.Modelo) -> list[str]:
        """Marca as telas como no modelo; devolve o que não deu para marcar."""
        avisos = []
        if m.perfil and not self.preparacao.aplicar_modelo(m.perfil, m.etapas_desmarcadas):
            avisos.append(f"perfil {m.perfil} não está no cadastro desta unidade")
        if "identificacao" in m.secoes:
            self.identificacao.aplicar_modelo(m.turnos, m.sufixo, m.com_sufixo)
        if "wifi" in m.secoes:
            self.wifi.aplicar_modelo(m.redes, m.perfil_wifi)
        if "programas" in m.secoes:
            self.programas.aplicar_modelo(m.programas, m.perfil_programas)
        if "remover" in m.secoes:
            self.remover.aplicar_modelo(m.remover)
        if "politicas" in m.secoes:
            self.politicas.aplicar_modelo(m.politicas)
        if "inicializacao" in m.secoes:
            self.inicializacao.aplicar_modelo(m.manter_inicializacao)
        log.info("Modelo: aplicado nas telas (%s aviso(s))", len(avisos))
        return avisos

    def _ver_ajuda(self, chave: str) -> None:
        self.telas[chave].ajuda.hide()
        self.abrir("ajuda")
        self.ajuda_geral.ir_para(chave)

    def _abrir_do_inicio(self, chave: str) -> None:
        if chave == "limpeza":
            self.limpeza.marcar(perfis.LIMPEZA[:2])  # atalho "Limpar temporários"
        self.abrir(chave)

    def _selo_preparacao(self, selo: str) -> None:
        self.nav["prep"].setText(f"Configuração  {selo}")

    def _selo_alertas(self, criticos: int) -> None:
        if criticos and not self._criticos_antes:  # alerta novo: o item pulsa (ADR-087)
            animacao.pulsar(self.nav["inicio"], tema.atual().err)
        self._criticos_antes = criticos
        self.nav["inicio"].setText(f"Início  ⛔ {criticos}" if criticos else "Início")
        self.nav["inicio"].setToolTip(
            txt.dica(f"{criticos} alerta(s) crítico(s)" if criticos else "")
        )

    def _diagnosticar(self, cancelar: threading.Event) -> prep.Resultado:
        """Etapa Diagnóstico: coleta e põe na fila; o envio segue pela fila (ADR-015)."""
        c = coleta.coletar(elevado=self.admin, cancelar=cancelar)
        login = self.entrada.login if self.entrada else "-"
        corpo = diagnostico.montar(c, login, diagnostico.novo_envio_id(), self.unidade)
        self.fila.guardar(corpo, login)
        return prep.Resultado("ok", "Coleta guardada na fila de envio.")
