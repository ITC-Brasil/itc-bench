"""Tela Configurações (ADR-014): os cadastros do cache, só leitura, e a unidade da máquina.

Editar é no NocoDB. Segredo (`Sensivel`) aparece sempre como `••••••••`, sem botão de revelar.
"""

import platform
import re
from typing import Any

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QButtonGroup,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from itc_bench.servicos import perfis
from itc_bench.servicos.cadastros import Cadastros
from itc_bench.servicos.executor import Sensivel
from itc_bench.ui import tema
from itc_bench.ui import texto as txt
from itc_bench.ui.chave import Chave

MASCARA = "••••••••"
HEX = re.compile(r"[0-9a-f]{64}")
SEM_UNIDADE = "— bancada (todas as unidades)"
MODOS = (("Escuro", "escuro"), ("Claro", "claro"), ("Sistema", "sistema"))

AJUDA = (
    "Mostra os cadastros centrais que este Bench usa: servidores, redes Wi-Fi, instaladores, "
    "unidades, projetos e perfis (uma aba para cada). Eles vêm do cadastro central (NocoDB) "
    "pela API, depois do login online.\n\n"
    "• Projetos: cada unidade aponta para o projeto dela pela sigla (coluna Projeto em "
    "Unidades). A aba Projetos mostra as unidades de cada um; unidade sem projeto aparece com "
    "—. O papel de parede e as redes Wi-Fi da Configuração são os do projeto da unidade.\n\n"
    "• Wi-Fi: cada rede diz o projeto (coluna Projeto) e, se quiser, os perfis que a recebem "
    "(coluna Perfis, pelo código; todos = qualquer perfil). Rede antiga, sem projeto, vale só "
    "na unidade dela.\n\n"
    "• Perfis: os perfis da Configuração (tabela Perfis). Cada um diz quais etapas rodam, "
    "pelos números de 1 a 12; Projeto diz em que unidades ele aparece (todos = em todas). O que "
    "cada etapa faz não vem do cadastro.\n\n"
    "• Para mudar um cadastro, edite no NocoDB; aqui é só leitura. A mudança chega na próxima "
    "sincronização (a cada 30 min ou em Sincronizar agora, que só funciona depois do login "
    "online).\n"
    "• Senhas e chaves aparecem como ••••••••, sempre.\n"
    "• Sem internet, o Bench usa a última cópia, guardada protegida nesta máquina, por até 7 "
    "dias. Depois disso, conecte e sincronize.\n"
    "• Quando o aviso diz que o servidor está sem acesso aos cadastros: a API está no ar, mas "
    "não conseguiu ler o NocoDB; o "
    "Bench usa a última cópia. Entre parênteses vem a tabela e a causa: coluna que falta ou com "
    "nome diferente (corrija a coluna no NocoDB), tabela não encontrada (id errado no api/.env "
    "do servidor), token sem acesso, ou NocoDB lento ou fora do ar. O mesmo motivo vai para o "
    "log do Bench.\n"
    "• Quando o aviso diz que linhas do cadastro central foram ignoradas: são linhas ativas com "
    "erro no NocoDB (campo principal vazio, unidade, projeto ou perfil que não existe, papel de "
    "parede sem link, valor fora da lista). Entre parênteses vêm a tabela e o Id de cada uma "
    "(WiFi: Id 12, 37): no NocoDB, mostre o campo Id da tabela para achar a linha. Corrija ou "
    "desmarque Ativo. O motivo de cada linha fica no log da API; a tabela e os Ids vão também "
    "para o log do Bench.\n"
    "• Unidade desta máquina: escolha a unidade para onde o notebook vai. A cópia passa a guardar "
    "só o Wi-Fi dela. Sem unidade (bancada), guarda o Wi-Fi de todas.\n"
    "• Unidade pelo nome do computador: se a máquina ainda não tem unidade e o nome começa pelo "
    "código de uma unidade do cadastro, antes do primeiro hífen (BSBIA01-EST94 → BSBIA01; "
    "unidades sem número, como MOBILITY-EST01 → MOBILITY ou INESQ-EST03 → INESQ), o "
    "Bench escolhe essa unidade sozinho e avisa aqui. Se você escolher outra (ou bancada), vale a "
    "sua escolha. Se a unidade gravada for diferente da do nome, o cartão amarelo Confira a "
    "unidade desta máquina pergunta: Usar troca para a unidade do nome; Manter deixa como está "
    "e não pergunta mais até fechar o Bench.\n"
    "• Aparência: botões Escuro, Claro e Sistema (segue o tema do Windows). Muda só o Bench, "
    "não o Windows, e vale para o seu usuário nesta máquina.\n"
    "• Esta máquina: Unidade escolhe de qual unidade os dados são carregados; Nome do "
    "computador é só leitura.\n"
    "• Sincronização: mostra de onde veio o cadastro e tem o botão Sincronizar agora. "
    "Sincronizar automaticamente liga ou desliga a atualização a cada 30 min; o login sempre "
    "sincroniza.\n"
    "• Cadastro central: Abrir mostra as tabelas (somente leitura); ← Configurações volta."
)


def _texto(valor: Any) -> str:
    return MASCARA if isinstance(valor, Sensivel) else str(valor)


class PainelConfiguracoes(QWidget):
    """ADR-092: coluna de cartões (aviso da unidade, Esta máquina, Aparência, Sincronização,
    Cadastro central); o Cadastro central abre numa página própria, com as abas."""

    sincronizar = Signal()
    unidade_escolhida = Signal(object)  # código ou None (bancada)
    modo_escolhido = Signal(str)  # "claro", "escuro" ou "sistema" (ADR-037, ADR-092)
    manter_unidade = Signal()  # "Manter" no aviso: não perguntar de novo nesta sessão
    auto_sincronizar = Signal(bool)

    def __init__(self) -> None:
        super().__init__()
        self.paginas = QStackedWidget()
        self.origem = QLabel()
        self.origem.setObjectName("dica")
        self.origem.setTextFormat(Qt.TextFormat.PlainText)
        self.ponto = QLabel()
        self.ponto.setObjectName("pontoSinc")
        self.ponto.setFixedSize(8, 8)
        self.botao_sincronizar = QPushButton("Sincronizar agora")
        self.botao_sincronizar.setObjectName("suave")
        self.botao_sincronizar.clicked.connect(self.sincronizar.emit)
        self.unidade = QComboBox()
        self.unidade.setMinimumWidth(240)
        self.unidade.activated.connect(
            lambda indice: self.unidade_escolhida.emit(self.unidade.itemData(indice))
        )
        self.modos = QButtonGroup(self)
        self.modos.setExclusive(True)
        self.botoes_modo: dict[str, QPushButton] = {}
        for rotulo, valor in MODOS:
            b = QPushButton(rotulo)
            b.setObjectName("segmento")
            b.setCheckable(True)
            b.clicked.connect(lambda _c=False, v=valor: self.modo_escolhido.emit(v))
            self.modos.addButton(b)
            self.botoes_modo[valor] = b

        coluna = QWidget()
        coluna.setMaximumWidth(880)
        v = QVBoxLayout(coluna)
        v.setContentsMargins(0, 0, 0, 12)
        v.setSpacing(14)
        intro = QLabel(
            "Preferências desta máquina e do app. Dados vindos do servidor ficam no Cadastro "
            "central."
        )
        intro.setObjectName("dica")
        intro.setWordWrap(True)
        v.addWidget(intro)

        # Aviso da unidade pelo nome do computador (ADR-048), com as duas saídas em botão.
        self.conflito = QFrame()
        self.conflito.setObjectName("avisoUnidade")
        hc = QHBoxLayout(self.conflito)
        hc.setContentsMargins(18, 14, 18, 14)
        hc.setSpacing(14)
        icone = QLabel("⚠")
        icone.setObjectName("avisoIcone")
        hc.addWidget(icone, 0, Qt.AlignmentFlag.AlignTop)
        textos = QVBoxLayout()
        textos.setSpacing(2)
        titulo = QLabel("Confira a unidade desta máquina")
        titulo.setObjectName("avisoTitulo")
        self.conflito_texto = QLabel()
        self.conflito_texto.setObjectName("avisoTexto")
        self.conflito_texto.setWordWrap(True)
        self.conflito_texto.setTextFormat(Qt.TextFormat.PlainText)
        textos.addWidget(titulo)
        textos.addWidget(self.conflito_texto)
        hc.addLayout(textos, 1)
        self.usar = QPushButton("Usar")
        self.usar.setObjectName("avisoPrimario")
        self.manter = QPushButton("Manter")
        self.manter.setObjectName("avisoSecundario")
        self._sugerida: str | None = None
        self.usar.clicked.connect(lambda: self.unidade_escolhida.emit(self._sugerida))
        self.manter.clicked.connect(self.manter_unidade.emit)
        hc.addWidget(self.usar, 0, Qt.AlignmentFlag.AlignVCenter)
        hc.addWidget(self.manter, 0, Qt.AlignmentFlag.AlignVCenter)
        self.conflito.hide()
        v.addWidget(self.conflito)

        self.aviso = QLabel()
        self.aviso.setObjectName("cartaoAviso")
        self.aviso.setWordWrap(True)
        self.aviso.setTextFormat(Qt.TextFormat.PlainText)
        v.addWidget(self.aviso)

        maquina, vm = _cartao("Esta máquina", "Define de qual unidade os dados são carregados.")
        campos = QHBoxLayout()
        campos.setSpacing(16)
        col_u = QVBoxLayout()
        col_u.setSpacing(6)
        col_u.addWidget(_rotulo_campo("Unidade"))
        col_u.addWidget(self.unidade)
        col_n = QVBoxLayout()
        col_n.setSpacing(6)
        col_n.addWidget(_rotulo_campo("Nome do computador"))
        self.nome_pc = QLineEdit(platform.node())
        self.nome_pc.setReadOnly(True)
        self.nome_pc.setObjectName("somenteLeitura")
        col_n.addWidget(self.nome_pc)
        campos.addLayout(col_u, 1)
        campos.addLayout(col_n, 1)
        vm.addSpacing(4)
        vm.addLayout(campos)
        v.addWidget(maquina)

        aparencia, va = _cartao("Aparência", "Tema do Bench neste computador.")
        linha_modo = QHBoxLayout()
        linha_modo.setSpacing(8)
        for b in self.botoes_modo.values():
            linha_modo.addWidget(b)
        linha_modo.addStretch()
        va.addSpacing(4)
        va.addLayout(linha_modo)
        v.addWidget(aparencia)

        sinc = QFrame()
        sinc.setObjectName("cartao")
        vs = QVBoxLayout(sinc)
        vs.setContentsMargins(22, 18, 22, 18)
        vs.setSpacing(12)
        topo = QHBoxLayout()
        esq = QVBoxLayout()
        esq.setSpacing(4)
        nome_sinc = QLabel("Sincronização")
        nome_sinc.setObjectName("cartaoTitulo")
        estado = QHBoxLayout()
        estado.setSpacing(8)
        estado.addWidget(self.ponto, 0, Qt.AlignmentFlag.AlignVCenter)
        estado.addWidget(self.origem, 1)
        esq.addWidget(nome_sinc)
        esq.addLayout(estado)
        topo.addLayout(esq, 1)
        topo.addWidget(self.botao_sincronizar, 0, Qt.AlignmentFlag.AlignVCenter)
        vs.addLayout(topo)
        sep = QFrame()
        sep.setObjectName("separador")
        sep.setFixedHeight(1)
        vs.addWidget(sep)
        auto = QHBoxLayout()
        txt_auto = QVBoxLayout()
        txt_auto.setSpacing(2)
        nome_auto = QLabel("Sincronizar automaticamente")
        nome_auto.setObjectName("subtitulo")
        sub_auto = QLabel("Atualiza o cadastro em segundo plano.")
        sub_auto.setObjectName("dica")
        txt_auto.addWidget(nome_auto)
        txt_auto.addWidget(sub_auto)
        auto.addLayout(txt_auto, 1)
        p = tema.atual()
        self.chave_auto = Chave(ligada=p.destaque, desligada=p.borda_controle)
        self.chave_auto.setAccessibleName("Sincronizar automaticamente")
        self.chave_auto.setChecked(True)
        self.chave_auto.toggled.connect(self.auto_sincronizar.emit)
        auto.addWidget(self.chave_auto, 0, Qt.AlignmentFlag.AlignVCenter)
        vs.addLayout(auto)
        v.addWidget(sinc)

        cad = QFrame()
        cad.setObjectName("cartao")
        hcad = QHBoxLayout(cad)
        hcad.setContentsMargins(22, 18, 22, 18)
        tc = QVBoxLayout()
        tc.setSpacing(4)
        nome_cad = QLabel("Cadastro central")
        nome_cad.setObjectName("cartaoTitulo")
        sub_cad = QLabel(
            "Servidores, Wi-Fi, instaladores, unidades, projetos e perfis (somente leitura)."
        )
        sub_cad.setObjectName("dica")
        sub_cad.setWordWrap(True)
        tc.addWidget(nome_cad)
        tc.addWidget(sub_cad)
        hcad.addLayout(tc, 1)
        self.abrir_cadastro = QPushButton("Abrir →")
        self.abrir_cadastro.setObjectName("link")
        self.abrir_cadastro.clicked.connect(lambda: self.paginas.setCurrentIndex(1))
        hcad.addWidget(self.abrir_cadastro, 0, Qt.AlignmentFlag.AlignVCenter)
        v.addWidget(cad)
        v.addStretch()

        centro = QWidget()
        hcentro = QHBoxLayout(centro)
        hcentro.setContentsMargins(0, 0, 0, 0)
        hcentro.addStretch(1)
        hcentro.addWidget(coluna, 10)
        hcentro.addStretch(1)
        rolagem = QScrollArea()
        rolagem.setWidget(centro)
        rolagem.setWidgetResizable(True)
        rolagem.setFrameShape(QFrame.Shape.NoFrame)
        rolagem.setObjectName("rolagemLimpa")

        # Página 2: Cadastro central, com as abas de sempre.
        self.abas = QTabWidget()
        self.servidores = self._tabela(["Serviço", "Papel", "Valor", "Versão", "Observação"])
        self.wifi = self._tabela(
            ["SSID", "Unidade", "Categoria", "Senha", "Atualizado em", "Projeto", "Perfis"]
        )
        self.instaladores = self._tabela(["Programa", "Versão", "Arquivo", "SHA-256", "Link"])
        self.unidades = self._tabela(
            ["Código", "Nome", "Projeto", "UF", "Perfil padrão"]  # ADR-059, ADR-067
        )
        self.projetos = self._tabela(["Sigla", "Nome", "Unidades"])
        self.perfis = self._tabela(["Código", "Nome", "Etapas", "Projeto"])
        self.abas.addTab(self.servidores, "Servidores")
        self.abas.addTab(self.wifi, "Wi-Fi")
        self.abas.addTab(self.instaladores, "Instaladores")
        self.abas.addTab(self.unidades, "Unidades")
        self.abas.addTab(self.projetos, "Projetos")
        self.abas.addTab(self.perfis, "Perfis")
        pagina_cad = QWidget()
        vc = QVBoxLayout(pagina_cad)
        vc.setContentsMargins(0, 0, 0, 0)
        vc.setSpacing(8)
        self.voltar = QPushButton("← Configurações")
        self.voltar.setObjectName("link")
        self.voltar.clicked.connect(lambda: self.paginas.setCurrentIndex(0))
        cab = QHBoxLayout()
        tit = QVBoxLayout()
        tit.setSpacing(2)
        nome2 = QLabel("Cadastro central")
        nome2.setObjectName("remotoNome")
        sub2 = QLabel("Dados mantidos no servidor. Para alterar, use o painel de administração.")
        sub2.setObjectName("dica")
        tit.addWidget(self.voltar, 0, Qt.AlignmentFlag.AlignLeft)
        tit.addWidget(nome2)
        tit.addWidget(sub2)
        cab.addLayout(tit, 1)
        self.selo_sinc = QLabel()
        self.selo_sinc.setObjectName("seloEnergia")
        self.selo_sinc.setProperty("estado", "ok")
        selo_leitura = QLabel("Somente leitura")
        selo_leitura.setObjectName("seloEnergia")
        cab.addWidget(self.selo_sinc, 0, Qt.AlignmentFlag.AlignBottom)
        cab.addWidget(selo_leitura, 0, Qt.AlignmentFlag.AlignBottom)
        vc.addLayout(cab)
        vc.addWidget(self.abas, 1)

        self.paginas.addWidget(rolagem)
        self.paginas.addWidget(pagina_cad)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.paginas)

    def marcar_modo(self, modo: str) -> None:
        botao = self.botoes_modo.get(modo)
        if botao is not None:
            botao.setChecked(True)

    def marcar_auto(self, ligado: bool) -> None:
        self.chave_auto.setChecked(ligado)

    def mostrar_conflito(self, conflito: tuple[str, str, str] | None) -> None:
        """(nome do computador, unidade pelo nome, unidade atual) ou None para esconder."""
        if conflito is None:
            self._sugerida = None
            self.conflito.hide()
            return
        nome, sugerida, atual = conflito
        self._sugerida = sugerida
        self.conflito_texto.setText(
            f"O nome do computador ({nome}) indica a unidade {sugerida}, mas esta máquina "
            f"está em {atual}."
        )
        self.usar.setText(f"Usar {sugerida}")
        self.manter.setText(f"Manter {atual}")
        self.conflito.show()

    @staticmethod
    def _tabela(cabecalhos: list[str]) -> QTableWidget:
        tabela = QTableWidget(0, len(cabecalhos))
        tabela.setHorizontalHeaderLabels(cabecalhos)
        tabela.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        tabela.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        tabela.verticalHeader().setVisible(False)
        tabela.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        return tabela

    @staticmethod
    def _preencher(tabela: QTableWidget, linhas: list[list[Any]], dicas: dict[int, int]) -> None:
        """dicas: coluna → coluna cujo texto completo vai na dica (SHA-256 encurtado)."""
        tabela.setRowCount(len(linhas))
        for i, linha in enumerate(linhas):
            for j, valor in enumerate(linha[: tabela.columnCount()]):
                item = QTableWidgetItem(_texto(valor))
                # Dica do Qt é rich text: só vai se for hex (dado do NocoDB, validado na API).
                if j in dicas and HEX.fullmatch(dica := _texto(linha[dicas[j]])):
                    item.setToolTip(txt.dica(dica))
                tabela.setItem(i, j, item)

    def mostrar(
        self,
        cadastros: Cadastros | None,
        rotulo: str,
        avisos: list[str],
        unidade: str | None,
        online: bool,
    ) -> None:
        self.origem.setText(f"Cadastro central · {rotulo}")
        self.ponto.setProperty("estado", "ok" if cadastros is not None else "off")
        self.ponto.style().polish(self.ponto)
        self.selo_sinc.setText(rotulo)
        self.aviso.setText("\n".join(avisos))
        self.aviso.setVisible(bool(avisos))
        self.botao_sincronizar.setEnabled(online)
        self.botao_sincronizar.setToolTip("" if online else "Precisa de login online.")

        self.unidade.blockSignals(True)
        self.unidade.clear()
        self.unidade.addItem(SEM_UNIDADE, None)
        for u in cadastros.unidades if cadastros else ():
            self.unidade.addItem(f"{u.codigo} · {u.nome}" if u.nome else u.codigo, u.codigo)
        indice = self.unidade.findData(unidade)
        self.unidade.setCurrentIndex(max(0, indice))
        self.unidade.blockSignals(False)

        c = cadastros
        self._preencher(
            self.servidores,
            [[s.servico, s.papel, s.valor, s.versao, s.observacao] for s in c.servidores]
            if c
            else [],
            {},
        )
        self._preencher(
            self.wifi,
            [
                [
                    r.ssid,
                    r.unidade,
                    r.categoria,
                    r.senha,
                    r.atualizado_em,
                    r.projeto or "—",
                    ", ".join(r.perfis) or "todos",
                ]
                for r in c.redes
            ]
            if c
            else [],
            {},
        )
        self._preencher(
            self.instaladores,
            [
                [i.programa, i.versao, i.arquivo, i.sha256[:12] or "—", i.link, i.sha256]
                for i in c.instaladores
            ]
            if c
            else [],
            {3: 5},
        )
        self._preencher(
            self.unidades,
            [
                [
                    u.codigo,
                    u.nome,
                    u.projeto or "—",
                    u.uf,
                    u.perfil_padrao,
                ]
                for u in c.unidades
            ]
            if c
            else [],
            {},
        )
        self._preencher(
            self.projetos,
            [
                [
                    p.sigla,
                    p.nome,
                    ", ".join(u.codigo for u in c.unidades if u.projeto == p.sigla) or "—",
                ]
                for p in c.projetos
            ]
            if c
            else [],
            {},
        )
        self._preencher(
            self.perfis,
            [
                [
                    p.id,
                    p.nome,
                    ", ".join(str(perfis.NUMERO[e]) for e in p.etapas),
                    p.projeto or "todos",
                ]
                for p in c.perfis
            ]
            if c
            else [],
            {},
        )


def _cartao(titulo: str, subtitulo: str) -> tuple[QFrame, QVBoxLayout]:
    """Cartão com título e frase curta, como os blocos do design (ADR-092)."""
    quadro = QFrame()
    quadro.setObjectName("cartao")
    v = QVBoxLayout(quadro)
    v.setContentsMargins(18, 14, 18, 14)
    v.setSpacing(8)
    nome = QLabel(titulo)
    nome.setObjectName("cartaoTitulo")
    v.addWidget(nome)
    if subtitulo:
        sub = QLabel(subtitulo)
        sub.setObjectName("dica")
        sub.setWordWrap(True)
        v.addWidget(sub)
    return quadro, v


def _rotulo_campo(texto: str) -> QLabel:
    r = QLabel(texto)
    r.setObjectName("dica")
    return r
