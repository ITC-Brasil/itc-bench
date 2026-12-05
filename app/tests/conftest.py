import os

# Widgets sem abrir janela (ADR-010).
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


import pytest

from itc_bench.nucleo import log as _log


@pytest.fixture(autouse=True)
def _apaga_janelas_do_teste():
    """Cada teste termina sem janela viva e sem tarefa de fundo rodando.

    Sem isto, as janelas fechadas ficavam vivas até o fim da suíte (5.020 widgets depois dos 4
    testes de `test_janela.py`): cada troca de tema repintava todas (30 a 50 s por troca na
    suíte inteira), e destruí-las no encerramento do processo deu código 1 com tudo passando
    no CI.
    """
    yield
    from PySide6.QtCore import QCoreApplication, QEvent, QThreadPool
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance()
    if not isinstance(app, QApplication):
        return
    QThreadPool.globalInstance().waitForDone(60_000)
    app.processEvents()  # sinais das tarefas que acabaram de terminar
    for janela in QApplication.topLevelWidgets():
        janela.close()
        janela.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    app.processEvents()


@pytest.fixture(autouse=True)
def _sem_tecnico():
    """O técnico do log é global (ADR-013): cada teste começa e termina sem ele."""
    _log.definir_tecnico(None)
    yield
    _log.definir_tecnico(None)


@pytest.fixture(autouse=True)
def _sem_rede_nem_registro(request, monkeypatch):
    """Cadastros (ADR-014): nenhum teste fala com a API real nem mexe na Unidade do registro."""
    from itc_bench.servicos import api, cadastros

    monkeypatch.setattr(cadastros, "unidade_da_maquina", lambda: None)
    monkeypatch.setattr(cadastros, "gravar_unidade", lambda codigo: None)
    # ADR-048: o nome desta máquina não decide a unidade nos testes.
    monkeypatch.setattr(cadastros, "nome_do_computador", lambda: "PC-DE-TESTE")
    if request.module.__name__ == "test_api_cliente":
        return  # testa o cliente real contra o servidor local roteirizado

    def sem_conexao(*_args: object) -> None:
        raise api.SemConexao("teste")

    monkeypatch.setattr(api, "cadastros", sem_conexao)


@pytest.fixture(autouse=True)
def _sem_mudar_monitor(monkeypatch):
    """Monitores (ADR-041): nenhum teste muda a resolução ou a escala da máquina."""
    from itc_bench.nucleo import video

    def proibido(*_args: object) -> int:
        raise AssertionError("teste tentou mudar o monitor de verdade")

    monkeypatch.setattr(video, "mudar_modo", proibido)
    monkeypatch.setattr(video, "mudar_escala", proibido)


@pytest.fixture(autouse=True)
def _sem_encerrar_sessao(monkeypatch):
    """Encerrar sessões (ADR-049): nenhum teste encerra uma sessão real do Windows."""
    from itc_bench.nucleo import sessoes

    def proibido(*_args: object) -> int:
        raise AssertionError("teste tentou encerrar uma sessão de verdade")

    monkeypatch.setattr(sessoes, "encerrar", proibido)


@pytest.fixture(autouse=True)
def _sem_criar_perfil(monkeypatch):
    """Perfil sem entrar (ADR-050): nenhum teste cria perfil de verdade no Windows."""
    from itc_bench.nucleo import perfil_conta

    def proibido(*_args: object) -> int:
        raise AssertionError("teste tentou criar um perfil de verdade")

    monkeypatch.setattr(perfil_conta, "criar", proibido)


@pytest.fixture(autouse=True)
def _telas13_sem_leitura_real(request, monkeypatch):
    """Telas do Módulo 13 leem o Windows ao aparecer; nos testes da janela, não leem."""
    if request.module.__name__ == "test_modulo13_tela":
        return
    from itc_bench.ui import inicializacao, inicio, limpeza, preparacao, registro

    monkeypatch.setattr(inicio.PainelInicio, "carregar", lambda self, forcar=False: None)
    monkeypatch.setattr(limpeza.PainelLimpeza, "calcular", lambda self: None)
    monkeypatch.setattr(inicializacao.PainelInicializacao, "ler", lambda self: None)
    from itc_bench.servicos import modelo

    monkeypatch.setattr(modelo, "da_pasta", lambda: None)  # nunca a pasta real (ADR-076)
    monkeypatch.setattr(modelo, "na_pasta", lambda: [])
    from itc_bench.nucleo import sessoes

    monkeypatch.setattr(sessoes, "usuario_da_sessao", lambda sessao=None: "")  # ADR-081
    monkeypatch.setattr(registro.PainelRegistro, "carregar", lambda self: None)
    monkeypatch.setattr(
        preparacao.PainelPreparacao, "_carregar_alunos", lambda self, marcar=None: None
    )
    monkeypatch.setattr(preparacao.PainelPreparacao, "_ver_guardado", lambda self: None)


@pytest.fixture(autouse=True)
def _sem_animacao(monkeypatch):
    """Animações (ADR-087) desligadas: o teste lê o texto e o valor finais na hora. Os testes de
    `test_animacao.py` ligam de novo com a fixture `ligadas`."""
    from itc_bench.ui import animacao

    monkeypatch.setattr(animacao, "ligadas", lambda: False)


@pytest.fixture(autouse=True)
def _sem_leitura_ao_abrir(monkeypatch):
    """A janela de teste não lê a máquina em fila ao entrar (ADR-088)."""
    from itc_bench.ui import leitura

    monkeypatch.setattr(leitura, "LER_AO_ABRIR", False)


@pytest.fixture(autouse=True)
def caixas_abertas(monkeypatch):
    """Tela de teste não está visível: a mensagem (ADR-088) cairia na caixa modal e travaria.
    Aqui a caixa só é anotada; o teste que quiser confere a lista."""
    from itc_bench.ui import mensagens

    abertas: list[tuple[str, str, str]] = []
    monkeypatch.setattr(
        mensagens,
        "detalhes",
        lambda _p, titulo, texto, tipo="aviso": abertas.append((tipo, titulo, texto)),
    )
    return abertas


@pytest.fixture(autouse=True)
def _quadro_temporario(tmp_path_factory, monkeypatch):
    """Quadro de pendências (ADR-091) nunca grava no ProgramData de verdade nos testes."""
    from itc_bench.servicos import quadro

    arquivo = tmp_path_factory.mktemp("quadro") / "quadro.json"
    original = quadro.Quadro.__init__

    def _init(self, arq=None):
        original(self, arq if arq is not None else arquivo)

    monkeypatch.setattr(quadro.Quadro, "__init__", _init)
