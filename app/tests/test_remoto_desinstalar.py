"""Desinstalar do Acesso remoto (ADR-090): mesmo plano seguro, limpeza só dos caminhos fixos."""

from pathlib import Path

from test_remoto_tela import painel, sit

from itc_bench.servicos import desinstalar, executor, remoto
from itc_bench.servicos.programas import Instalado

GUID = "{11111111-2222-3333-4444-555555555555}"


def _msi(nome: str = "RustDesk") -> Instalado:
    return Instalado(GUID, nome, "1.4", False, {"WindowsInstaller": "1"})


def _rodou(codigo: int = 0):  # type: ignore[no-untyped-def]
    comandos: list[list[str]] = []

    def executar(comando, **_k):  # type: ignore[no-untyped-def]
        comandos.append(list(comando))
        return executor.Resultado(codigo, "", "", 0.1, False)

    return comandos, executar


def test_em_remover_programas_continua_protegido() -> None:
    assert desinstalar.plano(_msi()).modo == "protegido"


def test_desinstala_pelo_msi_e_limpa() -> None:
    comandos, executar = _rodou()
    limpos: list[str] = []
    f = desinstalar.remover_remoto(
        "RustDesk",
        ler_registro=lambda: [_msi("Outro"), _msi("RustDesk")],
        executar=executar,
        limpar_config=lambda p: limpos.append(p) or [],
    )
    assert f.ok and f.mensagem == "RustDesk desinstalado. Configuração apagada."
    assert comandos[0][1:3] == ["/x", GUID]
    assert limpos == ["RustDesk"]


def test_falha_nao_limpa() -> None:
    _c, executar = _rodou(1603)
    limpos: list[str] = []
    f = desinstalar.remover_remoto(
        "AnyDesk",
        ler_registro=lambda: [_msi("AnyDesk")],
        executar=executar,
        limpar_config=lambda p: limpos.append(p) or [],
    )
    assert not f.ok and limpos == []


def test_nao_instalado() -> None:
    f = desinstalar.remover_remoto("GLPI Agent", ler_registro=list)
    assert not f.ok and "não está instalado" in f.mensagem


def test_limpeza_do_rustdesk_apaga_so_os_dois_arquivos(tmp_path: Path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    pasta = tmp_path / "ServiceProfiles" / "config"
    pasta.mkdir(parents=True)
    for nome in ("RustDesk2.toml", "RustDesk.toml", "outro.txt"):
        (pasta / nome).write_text("x", encoding="utf-8")
    monkeypatch.setattr(remoto, "pasta_config_rustdesk", lambda: pasta)
    monkeypatch.setattr(remoto, "windows", lambda: tmp_path)
    assert remoto.limpar_config("RustDesk") == []
    assert sorted(p.name for p in pasta.iterdir()) == ["outro.txt"]


def test_limpeza_do_anydesk_apaga_a_pasta(tmp_path: Path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    (tmp_path / "AnyDesk").mkdir()
    (tmp_path / "AnyDesk" / "service.conf").write_text("x", encoding="utf-8")
    monkeypatch.setattr(remoto.caminhos, "programdata", lambda: tmp_path)
    assert remoto.limpar_config("AnyDesk") == []
    assert not (tmp_path / "AnyDesk").exists()


def test_botao_so_com_admin_e_instalado(qtbot, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    p = painel(qtbot, monkeypatch)
    p._recebeu(
        {x: sit(x, "nova", instalada="1.0") if x == "AnyDesk" else sit(x) for x in remoto.PROGRAMAS}
    )
    assert p.cartoes["AnyDesk"].desinstalar.isEnabled()
    assert not p.cartoes["RustDesk"].desinstalar.isEnabled()
    sem = painel(qtbot, monkeypatch, admin=False)
    sem._recebeu({x: sit(x, "nova", instalada="1.0") for x in remoto.PROGRAMAS})
    assert not sem.cartoes["AnyDesk"].desinstalar.isEnabled()


def test_cancelar_nao_desinstala(qtbot, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    p = painel(qtbot, monkeypatch)
    iniciadas: list[object] = []
    monkeypatch.setattr(p.__class__, "_ocupar", lambda *_a: None)
    monkeypatch.setattr("itc_bench.ui.remoto.tarefa.iniciar", lambda *a: iniciadas.append(a))
    monkeypatch.setattr("itc_bench.ui.remoto.mensagens.escolher", lambda *_a, **_k: False)
    p._desinstalar("AnyDesk")
    assert iniciadas == []
    monkeypatch.setattr("itc_bench.ui.remoto.mensagens.escolher", lambda *_a, **_k: True)
    p._desinstalar("AnyDesk")
    assert len(iniciadas) == 1
