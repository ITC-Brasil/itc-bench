"""Quadro de pendências (ADR-091): serviço sem Qt e tela."""

import json
from types import SimpleNamespace

import pytest

from itc_bench.servicos import quadro as qd
from itc_bench.servicos.preparacao import Andamento, Leitura


@pytest.fixture
def q(tmp_path):
    return qd.Quadro(tmp_path / "quadro.json")


def test_adicionar_mover_editar_apagar(q):
    c = q.adicionar("  Trocar teclado ", "tecla A solta", autor="tecnico1")
    assert (c.titulo, c.coluna, c.autor) == ("Trocar teclado", "pendente", "tecnico1")
    q.mover(c.id, "fazendo")
    q.editar(c.id, "Trocar teclado inteiro", "pedido feito")
    [lido] = q.cartoes()
    assert (lido.coluna, lido.titulo, lido.nota) == (
        "fazendo",
        "Trocar teclado inteiro",
        "pedido feito",
    )
    q.apagar(c.id)
    assert q.cartoes() == []


def test_titulo_vazio_e_cartao_sumido(q):
    with pytest.raises(ValueError):
        q.adicionar("   ")
    with pytest.raises(KeyError):
        q.mover("nao-existe", "feito")


def test_arquivo_ilegivel_avisa(q):
    q.arquivo.write_text("{quebrado", "utf-8")
    with pytest.raises(RuntimeError, match="quadro"):
        q.cartoes()


def test_sem_tmp_para_tras(q):
    q.adicionar("x")
    assert [p.name for p in q.arquivo.parent.iterdir()] == ["quadro.json"]
    assert json.loads(q.arquivo.read_text("utf-8"))["versao"] == 1


def test_sincronizar_cria_fecha_e_reabre(q):
    a = qd.Achado("falta:RustDesk", "Instalar RustDesk", "remoto")
    assert q.sincronizar("remoto", [a])
    [c] = q.cartoes()
    assert c.automatico and c.coluna == "pendente" and c.tela == "remoto"
    assert not q.sincronizar("remoto", [a])  # nada mudou: não regrava
    q.sincronizar("remoto", [])
    [c] = q.cartoes()
    assert c.coluna == "feito" and c.nota == qd.RESOLVIDO
    q.sincronizar("remoto", [a])
    [c] = q.cartoes()
    assert c.coluna == "pendente" and c.nota == ""


def test_sincronizar_so_mexe_na_propria_origem(q):
    manual = q.adicionar("nota minha")
    q.sincronizar("prog", [qd.Achado("falta:7-Zip", "Instalar 7-Zip", "prog")])
    q.sincronizar("remoto", [])
    por_id = {c.id: c for c in q.cartoes()}
    assert por_id[manual.id].coluna == "pendente"
    assert sum(c.coluna == "pendente" for c in por_id.values()) == 2


def test_fazendo_continua_fazendo_enquanto_o_problema_existe(q):
    a = qd.Achado("reinicio", "Reiniciar", "prep")
    q.sincronizar("prep", [a])
    [c] = q.cartoes()
    q.mover(c.id, "fazendo")
    q.sincronizar("prep", [a])
    assert q.cartoes()[0].coluna == "fazendo"


def test_limite_de_feitos(q):
    q.sincronizar("x", [qd.Achado(str(i), f"t{i}") for i in range(qd.LIMITE_FEITOS + 5)])
    q.sincronizar("x", [])
    assert len(q.cartoes()) == qd.LIMITE_FEITOS
    assert q.limpar_feitos() == qd.LIMITE_FEITOS


def test_chave_ignora_numeros():
    assert qd.chave_de("Disco com 92% ocupado") == qd.chave_de("Disco com 93% ocupado")


def test_de_preparacao():
    and_ = Andamento("p", ["wifi", "contas", "remoto"], reinicio=True)
    and_.situacao = {
        "wifi": Leitura("feito"),
        "contas": Leitura("pendente"),
        "remoto": Leitura("falhou"),
    }
    achados = qd.de_preparacao(and_)
    chaves = [a.chave for a in achados]
    assert chaves == ["etapa:contas", "etapa:remoto", "reinicio"]
    assert "falhou" in achados[1].titulo
    assert qd.de_preparacao(None) == []


def test_de_remoto_e_programas():
    s = {
        "RustDesk": SimpleNamespace(instalada=None, comparacao="ausente"),
        "AnyDesk": SimpleNamespace(instalada="9", comparacao="velha"),
        "GLPI Agent": SimpleNamespace(instalada="1", comparacao="igual"),
    }
    assert [a.titulo for a in qd.de_remoto(s)] == ["Instalar RustDesk", "Atualizar AnyDesk"]

    def linha(nome, sit):
        return SimpleNamespace(
            item=SimpleNamespace(linha=SimpleNamespace(programa=nome)), situacao=sit
        )

    ls = [
        linha("7-Zip", "nao_instalado"),
        linha("Chrome", "desatualizado"),
        linha("VLC", "instalado"),
    ]
    assert [a.titulo for a in qd.de_programas(ls)] == ["Instalar 7-Zip", "Atualizar Chrome"]


def test_de_alertas():
    a = SimpleNamespace(texto="Reinício pendente há 3 dias", tela="manut")
    [achado] = qd.de_alertas([a])
    assert achado.tela == "manut" and achado.titulo == a.texto


# ---------------------------------------------------------------- tela


def test_tela_adicionar_e_mover(qtbot, q):
    from itc_bench.ui.quadro import PainelQuadro

    tela = PainelQuadro(lambda: "tecnico1", q)
    qtbot.addWidget(tela)
    contagens = []
    tela.pendentes.connect(contagens.append)
    tela.campo.setText("Trocar bateria")
    tela.adicionar.click()
    assert tela.listas["pendente"].count() == 1
    assert "tecnico1" in tela.listas["pendente"].item(0).text()
    assert contagens[-1] == 1
    tela.listas["pendente"].item(0).setSelected(True)
    tela.listas["pendente"].setCurrentRow(0)
    assert tela.avancar.isEnabled() and not tela.voltar.isEnabled()
    tela.avancar.click()
    tela.listas["fazendo"].setCurrentRow(0)
    tela.avancar.click()
    assert tela.listas["feito"].count() == 1
    assert contagens[-1] == 0
    assert tela.limpar.isEnabled()


def test_tela_sincronizar_e_ir(qtbot, q):
    from itc_bench.ui.quadro import PainelQuadro

    tela = PainelQuadro(lambda: "", q)
    qtbot.addWidget(tela)
    tela.sincronizar("remoto", [qd.Achado("falta:AnyDesk", "Instalar AnyDesk", "remoto")])
    item = tela.listas["pendente"].item(0)
    assert item.text().startswith("⚙ Instalar AnyDesk")
    tela.listas["pendente"].setCurrentRow(0)
    abertas = []
    tela.abrir.connect(abertas.append)
    tela.ir.click()
    assert abertas == ["remoto"]


def test_cor_do_cartao(q):
    c = q.adicionar("azulzinho", cor="azul")
    assert c.cor == "azul"
    assert q.adicionar("cor estranha", cor="neon").cor == qd.COR_PADRAO
    q.editar(c.id, "azulzinho", "", cor="rosa")
    assert next(x for x in q.cartoes() if x.id == c.id).cor == "rosa"
    q.editar(c.id, "só o texto", "")  # sem cor: mantém
    assert next(x for x in q.cartoes() if x.id == c.id).cor == "rosa"
    q.sincronizar("remoto", [qd.Achado("a", "Instalar A")])
    assert next(x for x in q.cartoes() if x.automatico).cor == ""


def test_tela_pinta_o_cartao(qtbot, q):
    from itc_bench.ui.quadro import TOM, PainelQuadro

    tela = PainelQuadro(lambda: "", q)
    qtbot.addWidget(tela)
    verde = next(b for b in tela.cores.buttons() if b.property("cor") == "verde")
    verde.click()
    tela.campo.setText("nota verde")
    tela.adicionar.click()
    tela.sincronizar("prep", [qd.Achado("reinicio", "Reiniciar")])
    cores = {
        tela.listas["pendente"].item(i).text().split("\n")[0]: tela.listas["pendente"]
        .item(i)
        .background()
        .color()
        .name()
        for i in range(2)
    }
    assert cores["nota verde"] == TOM["verde"].lower()
    assert cores["⚙ Reiniciar"] == TOM[""].lower()


def test_tela_soltar_em_outra_coluna(qtbot, q):
    from itc_bench.ui.quadro import PainelQuadro

    tela = PainelQuadro(lambda: "", q)
    qtbot.addWidget(tela)
    c = q.adicionar("arrastar")
    tela.recarregar()
    tela.listas["feito"].soltou.emit(c.id, "feito", None)
    assert tela.listas["feito"].count() == 1 and tela.listas["pendente"].count() == 0
    assert tela.escolhido() is not None and tela.escolhido().id == c.id
    assert tela.listas["pendente"].dragEnabled() and tela.listas["feito"].acceptDrops()


def test_foto_do_quadro(qtbot, q, tmp_path):
    from itc_bench.ui.quadro import PainelQuadro

    q.adicionar("Trocar bateria", "pedido aberto", autor="tecnico1", cor="rosa")
    q.adicionar("Conferir teclado", cor="verde")
    q.sincronizar("remoto", [qd.Achado("falta:AnyDesk", "Instalar AnyDesk", "remoto")])
    tela = PainelQuadro(lambda: "", q)
    qtbot.addWidget(tela)
    tela.resize(900, 500)
    tela.show()
    tela.listas["pendente"].setCurrentRow(0)
    import os

    destino = os.environ.get("FOTO_QUADRO")
    if destino:
        tela.grab().save(destino)


def test_editar_mostra_amostra_da_cor(qtbot):
    from itc_bench.ui.quadro import Edicao

    d = Edicao(None, "t", "", "rosa")
    qtbot.addWidget(d)
    assert d.cor.currentData() == "rosa"
    assert all(not d.cor.itemIcon(i).isNull() for i in range(d.cor.count()))


def test_adicionar_com_nota(qtbot, q, monkeypatch):
    from itc_bench.ui import quadro as ui_quadro

    tela = ui_quadro.PainelQuadro(lambda: "tecnico1", q)
    qtbot.addWidget(tela)
    tela.campo.setText("Trocar tela")

    def _exec(dialogo):
        assert dialogo.titulo.text() == "Trocar tela"
        dialogo.nota.setPlainText("pedido 123")
        return ui_quadro.QDialog.DialogCode.Accepted

    monkeypatch.setattr(ui_quadro.Edicao, "exec", _exec)
    tela.com_nota.click()
    [c] = q.cartoes()
    assert (c.titulo, c.nota, c.autor) == ("Trocar tela", "pedido 123", "tecnico1")
    assert tela.campo.text() == ""


def test_bolinha_pinta_o_cartao_escolhido(qtbot, q):
    from itc_bench.ui.quadro import PainelQuadro

    primeiro = q.adicionar("primeiro")
    q.adicionar("segundo")
    tela = PainelQuadro(lambda: "", q)
    qtbot.addWidget(tela)
    tela.listas["pendente"].setCurrentRow(0)
    roxo = next(b for b in tela.cores.buttons() if b.property("cor") == "roxo")
    roxo.click()
    c = next(x for x in q.cartoes() if x.id == primeiro.id)
    assert c.cor == "roxo"
    assert tela.listas["pendente"].item(0).text().startswith("primeiro")  # não sai do lugar
    assert tela.escolhido().id == primeiro.id


def test_posicionar_troca_de_lugar(q):
    a, _b, c = (q.adicionar(t) for t in "abc")
    q.posicionar(c.id, "pendente", antes=a.id)
    assert [x.titulo for x in q.cartoes()] == ["c", "a", "b"]
    q.posicionar(c.id, "pendente")  # fim
    assert [x.titulo for x in q.cartoes()] == ["a", "b", "c"]
    q.posicionar(a.id, "fazendo", antes=None)
    assert [(x.titulo, x.coluna) for x in q.cartoes()][-1] == ("a", "fazendo")


def test_tela_soltar_na_mesma_coluna(qtbot, q):
    from itc_bench.ui.quadro import PainelQuadro

    a, b = q.adicionar("a"), q.adicionar("b")
    tela = PainelQuadro(lambda: "", q)
    qtbot.addWidget(tela)
    tela.listas["pendente"].soltou.emit(b.id, "pendente", a.id)
    lista = tela.listas["pendente"]
    assert [lista.item(i).text().split("\n")[0] for i in range(2)] == ["b", "a"]
    assert tela.escolhido().id == b.id
