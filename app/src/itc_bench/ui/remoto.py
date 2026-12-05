"""Tela Acesso remoto (ADR-019). Regras em `servicos/remoto.py`; aqui só tela.

Senhas e a chave do RustDesk nunca chegam a widget. Texto do cadastro só em texto puro.
"""

import threading
from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtGui import QShowEvent
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from itc_bench.servicos import desinstalar, instaladores, remoto
from itc_bench.servicos.cadastros import Cadastros
from itc_bench.ui import mensagens, tarefa, tema
from itc_bench.ui.contas import _rotulo, confirmar

AJUDA = (
    "Instala e configura o acesso remoto: GLPI Agent (inventário), RustDesk e AnyDesk. "
    "Servidores, chave e senhas vêm do cadastro (Configurações › Servidores); os instaladores, "
    "de Configurações › Instaladores. Senhas nunca aparecem na tela.\n\n"
    "Instalar\n"
    "1. Confira em cada cartão o selo ao lado do nome (Em dia, Desatualizado, Não instalado, "
    "Serviço parado, Cadastro incompleto, Configuração diferente ou Mais novo que o cadastro), "
    "a versão instalada e a do cadastro, o serviço e a configuração. O ID do RustDesk e do "
    "AnyDesk fica à direita, em destaque, e dá para selecionar e copiar. Avisos aparecem numa "
    "lista embaixo; Últimas ações só aparece depois da primeira ação.\n"
    "2. Clique em Instalar, Atualizar ou Reconfigurar. A confirmação mostra o servidor (e a tag, "
    "no GLPI); ao instalar ou atualizar, também o arquivo, o SHA-256 e o comando. O Bench baixa "
    "o instalador, confere o SHA-256 e só então executa.\n"
    "3. Anote o ID do RustDesk e do AnyDesk que aparece no cartão.\n\n"
    "Versões\n"
    "Igual à do cadastro: só Reconfigurar (servidor, chave, senha). Mais nova que o cadastro: o "
    "Bench não rebaixa; atualize o cadastro. Mais velha: Atualizar instala por cima.\n\n"
    "RustDesk\n"
    "Se o serviço do RustDesk não existir depois do instalador, o Bench o cria; se ele não subir "
    "no tempo, o Bench para e inicia de novo uma vez. A senha permanente é definida pelo próprio "
    "RustDesk (--password) com o serviço rodando, e o Bench confere que ela ficou cifrada. "
    "Para saber se a senha bate, conecte de outro computador com a senha do cadastro.\n\n"
    "Download recusado\n"
    "“Recusou o pedido (HTTP 403/404…)” quer dizer que o servidor do download respondeu, mas "
    "não entregou o arquivo: confira o Link em Instaladores (tem que ser o arquivo, não uma "
    "página) ou use Escolher arquivo….\n\n"
    "Sem internet\n"
    "Use Escolher arquivo… e aponte o instalador num pendrive. O Bench copia e confere o SHA-256 "
    "do cadastro; arquivo diferente é recusado. Linha sem SHA-256 no cadastro aceita o arquivo "
    "escolhido (a confirmação mostra “SHA-256: não cadastrado”).\n\n"
    "Cancelar\n"
    "Vale entre passos, no download e nas esperas. O instalador do Windows não é interrompido no "
    "meio: o cancelamento acontece depois dele.\n\n"
    "Desinstalar\n"
    "O botão Desinstalar (à direita, em vermelho) aparece em cada cartão com o programa "
    "instalado. Depois de confirmar, o Bench roda o desinstalador do próprio programa e apaga a "
    "configuração que gravou: no GLPI Agent, o servidor e a tag no registro; no RustDesk, o "
    "servidor, a chave e a senha do serviço; no AnyDesk, a pasta de configuração do serviço em "
    "ProgramData. Sem ele, a máquina sai do inventário ou do acesso remoto. Para voltar, use "
    "Instalar. Em Remover programas estes três continuam protegidos.\n\n"
    "Forçar inventário\n"
    "Pede ao GLPI Agent desta máquina que envie o inventário agora.\n\n"
    "Cadastro incompleto\n"
    "O cartão diz qual linha falta em Servidores ou Instaladores e a instalação não começa. O "
    "GLPI Agent é instalado sem tag. O Servidor da API do RustDesk é opcional "
    "(Servidores › RustDesk / api, https://): sem ele, o Bench não mexe nesse campo.\n\n"
    "Sem administrador (modo de teste), a tela só mostra a situação."
)

SERVICO_ROTULO = {"Running": "rodando", "Stopped": "parado", None: "ausente"}
CONFIG_ROTULO = {
    "conferida": "conferida",
    "diferente": "diferente do cadastro",
    "nao_conferida": "não conferida",
    "": "",
}


class _Sinais(QObject):
    texto = Signal(str)


ICONE: dict[remoto.Programa, str] = {
    "GLPI Agent": "inventario",
    "RustDesk": "remoto",
    "AnyDesk": "remoto",
}
NL = chr(10)


def selo(s: remoto.Situacao) -> tuple[str, str]:
    """(texto, estado) do selo no topo do cartão: o mais grave primeiro."""
    if not s.instalada:
        return "Não instalado", "err"
    if s.servico != "Running":
        return "Serviço parado", "err"
    if s.falta:
        return "Cadastro incompleto", "warn"
    if s.comparacao == "velha":
        return "Desatualizado", "warn"
    if s.config == "diferente":
        return "Configuração diferente", "warn"
    if s.comparacao == "nova":
        return "Mais novo que o cadastro", "warn"
    return "Em dia", "ok"


class _Dado(QWidget):
    """Rótulo pequeno em cima, valor embaixo."""

    def __init__(self, nome: str) -> None:
        super().__init__()
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(1)
        r = QLabel(nome)
        r.setObjectName("dica")
        self.valor = QLabel("—")
        self.valor.setObjectName("remotoValor")
        self.valor.setTextFormat(Qt.TextFormat.PlainText)
        self.valor.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        v.addWidget(r)
        v.addWidget(self.valor)


class Cartao(QFrame):
    def __init__(self, programa: remoto.Programa) -> None:
        super().__init__()
        self.setObjectName("cartao")
        self.programa = programa
        v = QVBoxLayout(self)
        v.setContentsMargins(18, 14, 18, 14)
        v.setSpacing(10)

        topo = QHBoxLayout()
        topo.setSpacing(10)
        icone = QLabel()
        icone.setPixmap(
            tema.pixmap(tema.svg(f"icones/{ICONE[programa]}.svg", tema.atual().destaque), 24)
        )
        icone.setFixedSize(26, 26)
        nome = QLabel(programa)
        nome.setObjectName("remotoNome")
        self.selo = QLabel("Lendo…")
        self.selo.setObjectName("seloEnergia")
        self.id_remoto = QLabel("")
        self.id_remoto.setObjectName("remotoId")
        self.id_remoto.setTextFormat(Qt.TextFormat.PlainText)
        self.id_remoto.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        topo.addWidget(icone)
        topo.addWidget(nome)
        topo.addWidget(self.selo, 0, Qt.AlignmentFlag.AlignVCenter)
        topo.addStretch()
        topo.addWidget(self.id_remoto)
        v.addLayout(topo)

        dados = QHBoxLayout()
        dados.setSpacing(32)
        self.versao, self.cadastro = _Dado("Instalado"), _Dado("Cadastro")
        self.servico, self.config = _Dado("Serviço"), _Dado("Configuração")
        for d in (self.versao, self.cadastro, self.servico, self.config):
            dados.addWidget(d)
        dados.addStretch()
        v.addLayout(dados)

        self.info = _rotulo("")  # avisos e detalhes, um por linha
        self.info.setObjectName("remotoAvisos")
        self.info.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.info.hide()
        v.addWidget(self.info)

        linha = QHBoxLayout()
        self.principal = QPushButton("Instalar")
        self.principal.setObjectName("primario")
        self.arquivo = QPushButton("Escolher arquivo…")
        linha.addWidget(self.principal)
        linha.addWidget(self.arquivo)
        self.inventario: QPushButton | None = None
        if programa == "GLPI Agent":
            self.inventario = QPushButton("Forçar inventário")
            linha.addWidget(self.inventario)
        linha.addStretch()
        # ADR-090: desinstala e apaga a configuração; à direita, longe do Instalar.
        self.desinstalar = QPushButton("Desinstalar")
        self.desinstalar.setObjectName("perigo")
        linha.addWidget(self.desinstalar)
        v.addLayout(linha)
        self.situacao: remoto.Situacao | None = None

    def mostrar(self, s: remoto.Situacao) -> None:
        self.situacao = s
        texto, estado = selo(s)
        self.selo.setText(texto)
        self.selo.setProperty("estado", estado)
        self.selo.style().polish(self.selo)
        self.versao.valor.setText(s.instalada or "não")
        self.cadastro.valor.setText(s.cadastro or "—")
        self.servico.valor.setText(SERVICO_ROTULO.get(s.servico, s.servico or "ausente"))
        self.config.valor.setText(CONFIG_ROTULO[s.config] or "—")
        self.config.setVisible(bool(s.config))
        self.id_remoto.setText(f"ID: {s.id_remoto}" if s.id_remoto else "")
        avisos = []
        if s.comparacao == "nova":
            avisos.append("Versão instalada mais nova que o cadastro: atualize o cadastro.")
        avisos += list(s.detalhes)
        if s.falta:
            avisos.append(f"Falta: {s.falta}")
        self.info.setText(NL.join(f"• {a}" for a in avisos))
        self.info.setVisible(bool(avisos))
        self.principal.setText(acao_rotulo(s.comparacao))

    def texto(self) -> str:
        """Tudo o que o cartão mostra, para teste e leitura."""
        partes = [self.selo.text(), self.id_remoto.text(), self.info.text()]
        for d in (self.versao, self.cadastro, self.servico, self.config):
            partes.append(d.valor.text())
        return NL.join(partes)


PERDE: dict[remoto.Programa, str] = {
    "GLPI Agent": "A máquina para de mandar inventário ao GLPI.",
    "RustDesk": "O suporte deixa de acessar a máquina pelo RustDesk.",
    "AnyDesk": "O suporte deixa de acessar a máquina pelo AnyDesk.",
}


def acao_rotulo(comparacao: remoto.Comparacao | None) -> str:
    return {"ausente": "Instalar", "velha": "Atualizar"}.get(comparacao or "", "Reconfigurar")


class PainelRemoto(QWidget):
    situacoes = Signal(object)  # dict[Programa, Situacao] lido, para o quadro (ADR-091)

    def __init__(
        self,
        admin: bool,
        obter_cadastros: Callable[[], Cadastros | None],
        obter_unidade: Callable[[], str | None],
    ) -> None:
        super().__init__()
        self.admin, self.obter_cadastros, self.obter_unidade = admin, obter_cadastros, obter_unidade
        self.ocupado = False
        self.lido = False
        self.cancelar_evento: threading.Event | None = None
        self.sinais = _Sinais()
        self.sinais.texto.connect(self._registrar)

        v = QVBoxLayout(self)
        topo = QHBoxLayout()
        self.estado = _rotulo("")
        self.atualizar = QPushButton("Atualizar")
        self.atualizar.clicked.connect(self.carregar)
        topo.addWidget(self.estado, 1)
        topo.addWidget(self.atualizar)
        v.addLayout(topo)
        if not admin:
            v.addWidget(_rotulo("Sem administrador: só leitura."))
        self.cartoes: dict[remoto.Programa, Cartao] = {}
        for programa in remoto.PROGRAMAS:
            c = Cartao(programa)
            c.principal.clicked.connect(lambda _=False, p=programa: self._executar(p, None))
            c.arquivo.clicked.connect(lambda _=False, p=programa: self._escolher(p))
            c.desinstalar.clicked.connect(lambda _=False, p=programa: self._desinstalar(p))
            if c.inventario is not None:
                c.inventario.clicked.connect(self._inventario)
            self.cartoes[programa] = c
            v.addWidget(c)
        # Últimas ações: só aparece depois da primeira; até lá os cartões ficam no topo.
        self.registro_titulo = QLabel("Últimas ações")
        self.registro_titulo.setObjectName("rotulo")
        self.registro = QPlainTextEdit()
        self.registro.setObjectName("log")
        self.registro.setReadOnly(True)
        self.registro.setMaximumBlockCount(500)
        self.registro_titulo.hide()
        self.registro.hide()
        v.addWidget(self.registro_titulo)
        v.addWidget(self.registro, 1)
        v.addStretch(1)
        baixo = QHBoxLayout()
        self.b_cancelar = QPushButton("Cancelar")
        self.b_cancelar.clicked.connect(self._cancelar)
        self.b_cancelar.hide()
        baixo.addWidget(self.b_cancelar)
        baixo.addStretch()
        v.addLayout(baixo)
        self._ocupar(False)

    def showEvent(self, evento: QShowEvent) -> None:
        super().showEvent(evento)
        if not self.lido and not self.ocupado:
            self.carregar()

    # ------------------------------------------------------------ leitura

    def carregar(self) -> None:
        self._ocupar(True)
        self.estado.setText("Lendo…")
        cadastros, unidade, admin = self.obter_cadastros(), self.obter_unidade(), self.admin
        tarefa.iniciar(
            lambda: remoto.situacao(cadastros, unidade, admin=admin), self._recebeu, self._falhou
        )

    def _recebeu(self, situacoes: dict[remoto.Programa, remoto.Situacao]) -> None:
        self.lido = True
        for programa, s in situacoes.items():
            self.cartoes[programa].mostrar(s)
        self.situacoes.emit(situacoes)
        sem = self.obter_cadastros() is None
        self.estado.setText("Sem cadastros: conecte, entre e sincronize." if sem else "")
        self._ocupar(False)

    def _falhou(self, motivo: str) -> None:
        self.estado.setText(mensagens.falha(self, motivo))
        self._fim()
        self._ocupar(False)

    def _registrar(self, texto: str) -> None:
        if self.registro.isHidden():
            self.registro_titulo.show()
            self.registro.show()
        self.registro.appendPlainText(texto)

    # ------------------------------------------------------------ botões

    def _ocupar(self, ocupado: bool) -> None:
        self.ocupado = ocupado
        self.atualizar.setEnabled(not ocupado)
        for c in self.cartoes.values():
            pronto = self.admin and not ocupado and c.situacao is not None and not c.situacao.falta
            c.principal.setEnabled(pronto)
            c.arquivo.setEnabled(
                pronto
                and acao_rotulo(c.situacao.comparacao if c.situacao else None) != "Reconfigurar"
            )
            c.desinstalar.setEnabled(
                self.admin and not ocupado and c.situacao is not None and bool(c.situacao.instalada)
            )
            if c.inventario is not None:
                c.inventario.setEnabled(
                    self.admin
                    and not ocupado
                    and c.situacao is not None
                    and bool(c.situacao.instalada)
                )

    def _cancelar(self) -> None:
        if self.cancelar_evento is not None:
            self.cancelar_evento.set()
            self.b_cancelar.setText("Cancelando depois deste passo…")

    def _fim(self) -> None:
        self.cancelar_evento = None
        self.b_cancelar.hide()
        self.b_cancelar.setText("Cancelar")

    # ------------------------------------------------------------ ações

    def _escolher(self, programa: remoto.Programa) -> None:
        caminho, _ = QFileDialog.getOpenFileName(
            self, f"Instalador de {programa}", "", f"Instalador (*{remoto.EXTENSAO[programa]})"
        )
        if caminho:
            self._executar(programa, Path(caminho))

    def confirmacao(self, d: remoto.Dados, acao: str, origem: Path | None) -> str:
        inst = d.instalador
        guardado = instaladores.guardado(inst, remoto.EXTENSAO[d.programa]) if self.admin else None
        sha = (
            "conferido (já guardado)"
            if guardado
            else ("será conferido sobre a cópia" if origem else "será conferido após o download")
        )
        linhas = [f"{acao} {d.programa} {inst.versao}?", ""]
        if d.servidor:
            linhas.append(f"Servidor: {d.servidor}")
        if d.api:
            linhas.append(f"Servidor da API: {d.api}")
        if d.programa == "GLPI Agent":
            linhas.append(f"Tag: {d.tag or 'sem tag'}")
        if acao != "Reconfigurar":
            linhas += [
                f"Instalador: {inst.arquivo} (cadastro Id {inst.id})",
                f"Origem: {origem.name if origem else 'download do cadastro'}",
                f"SHA-256: {instaladores.cadastrado(inst) or 'não cadastrado'} ({sha})",
                "",
                "Comando:",
                remoto.comando(d, inst.arquivo),
            ]
        linhas += [*d.avisos]
        return "\n".join(linhas)

    def _executar(self, programa: remoto.Programa, origem: Path | None) -> None:
        cartao = self.cartoes[programa]
        cadastros = self.obter_cadastros()
        d = remoto.dados(cadastros, programa, self.obter_unidade())
        if isinstance(d, str):
            self._aviso(d)
            return
        comp = cartao.situacao.comparacao if cartao.situacao else "ausente"
        acao = acao_rotulo(comp) if origem is None else "Instalar"
        if not confirmar(self, f"Acesso remoto — {programa}", self.confirmacao(d, acao, origem)):
            return
        self.cancelar_evento = evento = threading.Event()
        self.b_cancelar.show()
        self._ocupar(True)
        emitir = self.sinais.texto.emit
        emitir(f"— {programa}: {acao.lower()}")

        def rodar() -> remoto.Feito:
            if acao == "Reconfigurar":
                return remoto.reconfigurar(d, avisar=emitir, cancelar=evento)
            instaladores.limpar(cadastros)

            dezenas: set[int] = set()

            def progresso(lidos: int, total: int | None) -> None:
                if total and (d10 := lidos * 10 // total) not in dezenas:
                    dezenas.add(d10)
                    emitir(f"Baixando… {d10 * 10}%")

            try:
                emitir("Obtendo o instalador e conferindo o SHA-256…")
                arquivo = remoto.preparar_arquivo(
                    d, origem=origem, cancelar=evento, progresso=progresso
                )
            except instaladores.Cancelado:
                return remoto.Feito(False, "Cancelado pelo técnico.")
            except instaladores.ErroInstalador as erro:
                return remoto.Feito(False, str(erro))
            emitir("SHA-256 conferido.")
            return remoto.instalar(d, arquivo, avisar=emitir, cancelar=evento)

        tarefa.iniciar(rodar, self._feito, self._falhou)

    def _desinstalar(self, programa: remoto.Programa) -> None:
        if not mensagens.escolher(
            self,
            f"Desinstalar {programa}",
            f"{programa} sai desta máquina e a configuração gravada pelo Bench é apagada. "
            f"{PERDE[programa]}\n\nPara voltar, use Instalar neste cartão.",
            "Desinstalar",
            "Cancelar",
            perigo=True,
        ):
            return
        self._ocupar(True)
        self._registrar(f"— {programa}: desinstalar")
        tarefa.iniciar(lambda: desinstalar.remover_remoto(programa), self._feito, self._falhou)

    def _inventario(self) -> None:
        self._ocupar(True)
        tarefa.iniciar(remoto.forcar_inventario, self._feito, self._falhou)

    def _feito(self, feito: remoto.Feito) -> None:
        self._fim()
        self._registrar(feito.mensagem)
        for aviso in feito.avisos:
            self._registrar(f"Aviso: {aviso}")
        texto = "\n".join([feito.mensagem, *feito.avisos])
        self._aviso(texto, erro=not feito.ok)
        self.carregar()

    def _aviso(self, texto: str, *, erro: bool = True) -> None:
        """Resultado (ADR-088): sucesso some sozinho; erro fica até Fechar."""
        mensagens.resultado(self, texto, ok=not erro, titulo="Acesso remoto" if erro else None)
