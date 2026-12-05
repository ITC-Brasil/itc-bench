r"""Quadro de pendências da máquina (ADR-091). Sem Qt.

Um JSON em `%ProgramData%\ITC\Bench\quadro.json`, comum a todas as contas deste PC: quem abrir
o Bench depois vê o que ficou pendente. Cartões manuais (notas do técnico) e automáticos (o
Bench cria quando acha um problema e passa para Feito quando o problema some).
"""

import json
import re
import uuid
from collections.abc import Iterable, Mapping
from dataclasses import asdict, dataclass, replace
from datetime import datetime
from pathlib import Path
from typing import Literal

from itc_bench.nucleo import caminhos
from itc_bench.nucleo.log import log
from itc_bench.servicos import inicio, perfis, preparacao, programas, remoto

Coluna = Literal["pendente", "fazendo", "feito"]
COLUNAS: tuple[Coluna, ...] = ("pendente", "fazendo", "feito")
TITULO_COLUNA: dict[Coluna, str] = {"pendente": "Pendente", "fazendo": "Fazendo", "feito": "Feito"}
RESOLVIDO = "Resolvido sozinho: o Bench não achou mais o problema."
LIMITE_FEITOS = 50  # os Feitos mais antigos saem do arquivo
# Cores de bloco de notas; a tela escolhe o tom. Automático sem cor própria fica cinza.
CORES: tuple[str, ...] = ("amarelo", "verde", "azul", "rosa", "laranja", "roxo")
COR_PADRAO = "amarelo"


@dataclass(frozen=True)
class Cartao:
    id: str
    titulo: str
    coluna: Coluna = "pendente"
    nota: str = ""
    autor: str = ""  # login do técnico; vazio nos automáticos
    origem: str = ""  # "" = manual; senão a fonte (inicio, prep, remoto, prog)
    chave: str = ""  # identifica o problema dentro da fonte
    tela: str = ""  # chave do menu que resolve
    cor: str = ""  # uma de CORES; vazio = automático (cinza)
    criado: str = ""
    mudado: str = ""

    @property
    def automatico(self) -> bool:
        return bool(self.origem)


@dataclass(frozen=True)
class Achado:
    chave: str
    titulo: str
    tela: str = ""


def _agora() -> str:
    return datetime.now().isoformat(timespec="seconds")


def chave_de(texto: str) -> str:
    """Números mudam de uma leitura para outra (92% → 93%): não viram cartão novo."""
    return re.sub(r"\d+", "#", texto.strip().casefold())


class Quadro:
    def __init__(self, arquivo: Path | None = None) -> None:
        self.arquivo = arquivo if arquivo is not None else caminhos.dados() / "quadro.json"

    # ------------------------------------------------------------ disco

    def cartoes(self) -> list[Cartao]:
        """Relê o arquivo a cada chamada: outra conta pode ter mexido."""
        try:
            bruto = json.loads(self.arquivo.read_text("utf-8"))
        except FileNotFoundError:
            return []
        except (OSError, ValueError) as e:
            log.error("Quadro: não consegui ler %s: %s", self.arquivo, e)
            raise RuntimeError(f"Não consegui ler o quadro de pendências: {e}") from e
        saida = []
        campos = set(Cartao.__dataclass_fields__)
        for item in bruto.get("cartoes", []) if isinstance(bruto, dict) else []:
            if not isinstance(item, dict) or item.get("coluna") not in COLUNAS:
                continue
            dados = {k: str(v) for k, v in item.items() if k in campos}
            if dados.get("id") and dados.get("titulo"):
                saida.append(Cartao(**dados))  # type: ignore[arg-type]
        return saida

    def _gravar(self, cartoes: list[Cartao]) -> None:
        feitos = [c for c in cartoes if c.coluna == "feito"]
        if len(feitos) > LIMITE_FEITOS:
            velhos = {c.id for c in sorted(feitos, key=lambda c: c.mudado)[:-LIMITE_FEITOS]}
            cartoes = [c for c in cartoes if c.id not in velhos]
        self.arquivo.parent.mkdir(parents=True, exist_ok=True)
        texto = json.dumps(
            {"versao": 1, "cartoes": [asdict(c) for c in cartoes]}, ensure_ascii=False, indent=1
        )
        tmp = self.arquivo.with_name(self.arquivo.name + ".tmp")
        try:
            tmp.write_text(texto, encoding="utf-8")
            tmp.replace(self.arquivo)
        finally:
            tmp.unlink(missing_ok=True)

    # ------------------------------------------------------------ manuais

    def adicionar(
        self, titulo: str, nota: str = "", autor: str = "", cor: str = COR_PADRAO
    ) -> Cartao:
        titulo = titulo.strip()
        if not titulo:
            raise ValueError("Escreva o que está pendente.")
        agora = _agora()
        novo = Cartao(
            uuid.uuid4().hex,
            titulo,
            "pendente",
            nota.strip(),
            autor,
            criado=agora,
            mudado=agora,
            cor=cor if cor in CORES else COR_PADRAO,
        )
        self._gravar([*self.cartoes(), novo])
        log.info("Quadro: cartão novo %r (%s)", titulo, autor or "-")
        return novo

    def _trocar(self, id_: str, **mudar: str) -> Cartao:
        cartoes = self.cartoes()
        for i, c in enumerate(cartoes):
            if c.id == id_:
                cartoes[i] = replace(c, mudado=_agora(), **mudar)  # type: ignore[arg-type]
                self._gravar(cartoes)
                return cartoes[i]
        raise KeyError("Esse cartão não está mais no quadro (outra pessoa pode ter apagado).")

    def mover(self, id_: str, coluna: Coluna) -> Cartao:
        """Para o fim da coluna."""
        return self.posicionar(id_, coluna)

    def posicionar(self, id_: str, coluna: Coluna, antes: str | None = None) -> Cartao:
        """Põe o cartão na coluna, logo antes do cartão `antes` (ou no fim dela).

        A ordem do arquivo é a ordem na tela (Pendente e Fazendo).
        """
        if coluna not in COLUNAS:
            raise ValueError(coluna)
        cartoes = self.cartoes()
        atual = next((c for c in cartoes if c.id == id_), None)
        if atual is None:
            raise KeyError("Esse cartão não está mais no quadro (outra pessoa pode ter apagado).")
        resto = [c for c in cartoes if c.id != id_]
        novo = atual if atual.coluna == coluna else replace(atual, coluna=coluna, mudado=_agora())
        i = next((n for n, c in enumerate(resto) if c.id == antes), len(resto))
        resto.insert(i, novo)
        if resto != cartoes:
            self._gravar(resto)
        if atual.coluna != coluna:
            log.info("Quadro: %r → %s", novo.titulo, coluna)
        return novo

    def editar(self, id_: str, titulo: str, nota: str, cor: str | None = None) -> Cartao:
        if not titulo.strip():
            raise ValueError("Escreva o que está pendente.")
        mudar = {"titulo": titulo.strip(), "nota": nota.strip()}
        if cor is not None:
            mudar["cor"] = cor if cor in CORES else ""
        return self._trocar(id_, **mudar)

    def apagar(self, id_: str) -> None:
        cartoes = self.cartoes()
        restantes = [c for c in cartoes if c.id != id_]
        if len(restantes) != len(cartoes):
            self._gravar(restantes)
            log.info("Quadro: cartão %s apagado", id_)

    def limpar_feitos(self) -> int:
        cartoes = self.cartoes()
        restantes = [c for c in cartoes if c.coluna != "feito"]
        self._gravar(restantes)
        return len(cartoes) - len(restantes)

    # ------------------------------------------------------------ automáticos

    def sincronizar(self, origem: str, achados: list[Achado]) -> bool:
        """Leitura completa de uma fonte: cria, reabre e fecha os cartões dela.

        Só chame depois de ler a fonte de verdade: o que não veio é dado como resolvido.
        Devolve se algo mudou.
        """
        if not origem:
            raise ValueError("origem vazia")
        agora = _agora()
        por_chave = {a.chave: a for a in achados}
        cartoes = self.cartoes()
        mudou = False
        vistos = set()
        for i, c in enumerate(cartoes):
            if c.origem != origem:
                continue
            a = por_chave.get(c.chave)
            if a is None:
                if c.coluna != "feito":
                    cartoes[i] = replace(c, coluna="feito", nota=RESOLVIDO, mudado=agora)
                    mudou = True
                continue
            vistos.add(c.chave)
            if c.coluna == "feito":  # o problema voltou
                cartoes[i] = replace(c, coluna="pendente", titulo=a.titulo, nota="", mudado=agora)
                mudou = True
            elif c.titulo != a.titulo or c.tela != a.tela:
                cartoes[i] = replace(c, titulo=a.titulo, tela=a.tela)
                mudou = True
        for a in achados:
            if a.chave not in vistos:
                vistos.add(a.chave)
                cartoes.append(
                    Cartao(
                        uuid.uuid4().hex,
                        a.titulo,
                        "pendente",
                        origem=origem,
                        chave=a.chave,
                        tela=a.tela,
                        criado=agora,
                        mudado=agora,
                    )
                )
                mudou = True
        if mudou:
            self._gravar(cartoes)
            log.info("Quadro: %s sincronizado (%d achado(s))", origem, len(achados))
        return mudou


# ---------------------------------------------------------------- de onde vêm os automáticos


def de_alertas(alertas: Iterable[inicio.Alerta]) -> list[Achado]:
    """Alertas do Início (críticos e de atenção)."""
    return [Achado(chave_de(a.texto), a.texto, a.tela) for a in alertas]


def de_preparacao(andamento: preparacao.Andamento | None) -> list[Achado]:
    """Etapas da Configuração pendentes ou com falha, e o reinício pendente."""
    if andamento is None:
        return []
    saida = []
    for etapa in andamento.etapas:
        leitura = andamento.situacao.get(etapa)
        if leitura is None or leitura.situacao not in ("pendente", "falhou"):
            continue
        try:
            nome = perfis.rotulo(etapa)
        except KeyError:
            nome = etapa
        falhou = leitura.situacao == "falhou"
        titulo = f"Configuração: {nome} " + ("falhou" if falhou else "pendente")
        saida.append(Achado(f"etapa:{etapa}", titulo, "prep"))
    if andamento.reinicio:
        saida.append(Achado("reinicio", "Reiniciar o notebook (reinício pendente)", "prep"))
    return saida


def de_remoto(situacoes: Mapping[str, remoto.Situacao]) -> list[Achado]:
    """GLPI Agent, RustDesk e AnyDesk ausentes ou desatualizados."""
    saida = []
    for programa, s in situacoes.items():
        if not s.instalada:
            saida.append(Achado(f"falta:{programa}", f"Instalar {programa}", "remoto"))
        elif s.comparacao == "velha":
            saida.append(Achado(f"velho:{programa}", f"Atualizar {programa}", "remoto"))
    return saida


def de_programas(linhas: Iterable[programas.Linha]) -> list[Achado]:
    """Programas do perfil que faltam ou estão desatualizados."""
    saida = []
    for linha in linhas:
        nome = linha.item.linha.programa
        if linha.situacao == "nao_instalado":
            saida.append(Achado(f"falta:{nome}", f"Instalar {nome}", "prog"))
        elif linha.situacao == "desatualizado":
            saida.append(Achado(f"velho:{nome}", f"Atualizar {nome}", "prog"))
    return saida
