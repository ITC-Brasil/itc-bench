r"""Remover programas (ADR-020), sem Qt: desinstalação sem shell, a partir do registro.

MSI por `ProductCode` (`msiexec /x`); EXE pela `QuietUninstallString` (silencioso) ou
`UninstallString` (interativo), separadas em lista de argumentos. Recusa interpretadores,
comandos que não dá para separar de volta ao mesmo texto e executáveis fora de `Program Files` e
`%WINDIR%` (pasta gravável por usuário comum seria executada como admin). Sem limpeza de
resíduos. O log nunca recebe a `UninstallString`, só o nome do executável e o modo.
"""

import ctypes
import json
import os
import re
import threading
from collections.abc import Callable
from ctypes import wintypes
from dataclasses import dataclass
from pathlib import Path, PureWindowsPath
from typing import Literal

from itc_bench.nucleo.log import log
from itc_bench.servicos import executor, programas, remoto
from itc_bench.servicos.programas import Instalado

Rodar = Callable[..., executor.Resultado]
Modo = Literal["silencioso", "interativo", "recusado", "protegido", "ausente"]
Estado = Literal["ok", "reinicio", "falha", "cancelado", "em_execucao", "pulado"]
Tipo = Literal["programa", "atalho", "terminal"]

TIMEOUT = 900
GUID = re.compile(
    r"^\{[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12}\}$"
)
PROIBIDOS = {
    "cmd.exe",
    "powershell.exe",
    "pwsh.exe",
    "rundll32.exe",
    "wscript.exe",
    "cscript.exe",
    "mshta.exe",
    "regsvr32.exe",
    "msiexec.exe",  # só pelo caminho MSI, com o ProductCode
}
PROTEGIDOS = (
    ("ITC Bench", "É o próprio Bench."),
    *(
        (nome, "É do Acesso remoto: desinstale pela tela Acesso remoto.")
        for nome in remoto.NOME_DESINSTALACAO.values()
    ),
    ("Microsoft Visual C++", "Runtime usado por outros programas."),
    ("Microsoft .NET", "Runtime usado por outros programas."),
    ("Microsoft Windows Desktop Runtime", "Runtime usado por outros programas."),
    ("Windows Driver Package", "Driver."),
    ("Intel", "Driver ou ferramenta do fabricante."),
    ("Realtek", "Driver."),
    ("AMD", "Driver."),
    ("NVIDIA", "Driver."),
)
MSI_OK = {**remoto.MSI_OK, 1605: ""}  # 1605: já não estava instalado
EXE_OK = {0: "", 3010: "reinício pendente"}


@dataclass(frozen=True)
class Entrada:
    nome: str
    tipo: Tipo
    modo: Modo
    comando: tuple[str, ...] = ()
    motivo: str = ""
    versao: str = ""
    usuario: bool = False

    @property
    def executavel(self) -> str:
        """Só o nome do arquivo (para log e confirmação; nunca o caminho de perfil)."""
        return PureWindowsPath(self.comando[0]).name if self.comando else ""

    @property
    def selecionavel(self) -> bool:
        return self.modo in ("silencioso", "interativo")


# ---------------------------------------------------------------- separação (pura)


def argv(resto: str) -> list[str]:
    """Regras do Windows (`CommandLineToArgvW`) para os argumentos depois do executável."""
    if not resto.strip():
        return []
    shell32 = ctypes.WinDLL("shell32")
    shell32.CommandLineToArgvW.restype = ctypes.POINTER(wintypes.LPWSTR)
    shell32.CommandLineToArgvW.argtypes = (wintypes.LPCWSTR, ctypes.POINTER(ctypes.c_int))
    n = ctypes.c_int()
    lista = shell32.CommandLineToArgvW("x " + resto, ctypes.byref(n))
    if not lista:
        raise ctypes.WinError()
    try:
        return [lista[i] for i in range(1, n.value)]
    finally:
        ctypes.windll.kernel32.LocalFree(lista)


def separar(texto: str, existe: Callable[[str], bool]) -> tuple[str, list[str]] | None:
    """(executável, argumentos), ou None se não dá para separar com segurança.

    Entre aspas: até a aspa seguinte. Sem aspas: o primeiro prefixo terminado em `.exe` numa
    fronteira de espaço que existe como arquivo (regra do `CreateProcess`). Os argumentos só valem
    se `list2cmdline` devolve exatamente o texto original (o programa recebe a mesma linha).
    """
    texto = texto.strip()
    if texto.startswith('"'):
        fim = texto.find('"', 1)
        if fim < 0:
            return None
        exe, resto = texto[1:fim], texto[fim + 1 :]
        if resto and not resto.startswith(" "):
            return None
    else:
        partes = texto.split(" ")
        for i in range(len(partes)):
            candidato = " ".join(partes[: i + 1])
            if candidato.lower().endswith(".exe") and existe(candidato):
                exe, resto = candidato, " ".join(partes[i + 1 :])
                break
        else:
            return None
    resto = resto.strip()
    args = argv(resto)
    # Sem aspas, espaços repetidos entre argumentos não mudam o que o programa recebe.
    original = resto if '"' in resto else " ".join(resto.split())
    if executor.linha_de_comando(args) != original:
        return None
    return exe, args


# Subpastas de %WINDIR% em que Usuários gravam: executável ali nunca roda (ADR-020).
GRAVAVEIS_WINDOWS = tuple(
    PureWindowsPath(p)
    for base in ("System32", "SysWOW64")
    for p in (
        rf"{base}\Tasks",
        rf"{base}\Tasks_Migrated",
        rf"{base}\spool\drivers\color",
        rf"{base}\spool\PRINTERS",
        rf"{base}\spool\SERVERS",
        rf"{base}\com\dmp",
        rf"{base}\FxsTmp",
        rf"{base}\Microsoft\Crypto\RSA\MachineKeys",
    )
) + tuple(PureWindowsPath(p) for p in ("Temp", "Tasks", "tracing", r"Registration\CRMLog"))


def pastas_aceitas() -> tuple[Path, ...]:
    return remoto.program_files(), remoto.program_files_x86(), remoto.windows()


def recusa(
    exe: str, *, usuario: bool = False, resolver: Callable[[str], str] = os.path.realpath
) -> str:
    """Motivo de não rodar o executável, ou vazio.

    Entrada de HKU (gravável pelo próprio usuário): só Program Files. HKLM: também %WINDIR%, fora
    das subpastas graváveis por Usuários.
    """
    nome = PureWindowsPath(exe).name.lower()
    if not nome.endswith(".exe"):
        return "O desinstalador não é um .exe."
    if nome in PROIBIDOS:
        return f"O registro manda rodar {nome}; remova pelo Painel de Controle."
    if not PureWindowsPath(exe).is_absolute():
        return "O desinstalador não tem caminho absoluto."
    # Caminho final: `..`, junções e links resolvidos.
    final = PureWindowsPath(resolver(exe))
    if PureWindowsPath(final).name.lower() in PROIBIDOS:
        return f"O registro manda rodar {PureWindowsPath(final).name}; remova pelo Painel."
    programas_, programas86, windows = (PureWindowsPath(b) for b in pastas_aceitas())
    if final.is_relative_to(programas_) or final.is_relative_to(programas86):
        return ""
    if usuario:
        return "Remova pelo Painel de Controle, entrando na conta do usuário."
    if not final.is_relative_to(windows):
        return "O desinstalador está fora de Program Files e do Windows; remova pelo Painel."
    relativo = final.relative_to(windows)
    if any(relativo.is_relative_to(g) for g in GRAVAVEIS_WINDOWS):
        return (
            "O desinstalador está numa pasta do Windows gravável por usuários; remova pelo Painel."
        )
    return ""


def protegido(nome: str) -> str:
    dobrado = nome.casefold()
    return next((m for p, m in PROTEGIDOS if dobrado.startswith(p.casefold())), "")


def plano(
    i: Instalado,
    *,
    existe: Callable[[str], bool] = os.path.isfile,
    resolver: Callable[[str], str] = os.path.realpath,
    ignorar_protecao: bool = False,
) -> Entrada:
    def entrada(modo: Modo, comando: tuple[str, ...] = (), motivo: str = "") -> Entrada:
        return Entrada(i.nome, "programa", modo, comando, motivo, i.versao, i.usuario)

    motivo = "" if ignorar_protecao else protegido(i.nome)
    if motivo:
        return entrada("protegido", motivo=motivo)
    if GUID.fullmatch(i.chave) and i.valores.get("WindowsInstaller") == "1":
        msiexec = executor.sistema32("msiexec.exe")
        comando = (msiexec, "/x", i.chave.upper(), "/qn", "/norestart")
        return entrada("silencioso", comando)
    ultimo = "Sem comando de desinstalação no registro."
    tentativas: tuple[tuple[str, Modo], ...] = (
        ("QuietUninstallString", "silencioso"),
        ("UninstallString", "interativo"),
    )
    for valor, modo in tentativas:
        texto = i.valores.get(valor, "").strip()
        if not texto:
            continue
        separado = separar(texto, existe)
        if separado is None:
            ultimo = "Comando de desinstalação que não dá para separar com segurança."
            continue
        exe, args = separado
        ultimo = recusa(exe, usuario=i.usuario, resolver=resolver)
        if ultimo:
            continue
        if not existe(exe):
            return entrada("ausente", motivo="Desinstalador ausente.")
        return entrada(modo, (exe, *args))
    return entrada("recusado", motivo=ultimo)


# ---------------------------------------------------------------- lista


def terminal(*, rodar: Rodar = executor.powershell) -> Entrada | None:
    r = rodar(programas.script("terminal"), timeout=programas.TIMEOUT_LEITURA, acao="ver")
    if not (r.ok and '"instalado":true' in r.saida.replace(" ", "")):
        return None
    return Entrada("Windows Terminal (Store)", "terminal", "silencioso")


def listar(
    *,
    rodar: Rodar = executor.powershell,
    ler_registro: Callable[[], list[Instalado]] = programas.instalados,
) -> list[Entrada]:
    """Programas do registro, atalhos do Bench e o Windows Terminal, em ordem de nome."""
    vistos: set[tuple[str, str]] = set()
    entradas = []
    for i in ler_registro():
        if i.valores.get("SystemComponent") == "1" or i.valores.get("ParentKeyName"):
            continue
        if (i.nome, i.versao) in vistos:
            continue  # mesma entrada em 64 e 32 bits
        vistos.add((i.nome, i.versao))
        entradas.append(plano(i))
    atalhos = programas.atalhos(rodar=rodar)
    entradas += [
        Entrada(nome.removesuffix(".lnk"), "atalho", "silencioso")
        for nome, descricao in atalhos.items()
        if descricao == programas.DESCRICAO_ATALHO
    ]
    if (t := terminal(rodar=rodar)) is not None:
        entradas.append(t)
    return sorted(entradas, key=lambda e: e.nome.casefold())


# ---------------------------------------------------------------- execução


@dataclass(frozen=True)
class Feito:
    entrada: Entrada
    estado: Estado
    mensagem: str


def _programa(e: Entrada, *, executar: Rodar) -> Feito:
    msi = e.executavel.lower() == "msiexec.exe"
    r = executar(
        list(e.comando),
        timeout=TIMEOUT,
        encerrar_no_timeout=False,
        descricao=f"desinstalar ({e.modo}): {e.executavel}",
    )
    if r.esgotado:
        log.error("Remover: %s: ainda em execução no fim do tempo", e.nome)
        return Feito(e, "em_execucao", f"{e.nome}: ainda em execução, confira depois.")
    codigo = (r.codigo or 0) & 0xFFFFFFFF
    ok = MSI_OK if msi else EXE_OK
    if codigo in ok:
        estado: Estado = "reinicio" if ok[codigo] else "ok"
        log.info("Remover: %s (%s, %s): %s", e.nome, e.modo, e.executavel, estado)
        sufixo = " Reinicie o computador para concluir." if ok[codigo] else ""
        return Feito(e, estado, f"{e.nome} removido.{sufixo}")
    log.error("Remover: %s (%s, %s): código %s", e.nome, e.modo, e.executavel, codigo)
    texto = remoto.MSI_ERROS.get(codigo) if msi else None
    return Feito(e, "falha", f"{e.nome}: {texto or f'falhou (código {codigo}).'}")


def _atalho(e: Entrada, *, rodar: Rodar) -> Feito:
    r = rodar(
        programas.script("atalho"),
        timeout=programas.TIMEOUT_LEITURA,
        acao="apagar",
        pasta=str(programas.area_publica()),
        nome=f"{e.nome}.lnk",
    )
    if r.ok and "OK" in r.saida.split():
        log.info("Remover: atalho web removido")
        return Feito(e, "ok", f"Atalho {e.nome} removido.")
    log.error("Remover: atalho web não removido (código %s)", r.codigo)
    return Feito(e, "falha", f"O atalho {e.nome} não é do Bench ou não existe mais.")


def _terminal(e: Entrada, *, rodar: Rodar) -> Feito:
    r = rodar(programas.script("terminal"), timeout=TIMEOUT, acao="remover")
    if r.ok and "OK" in r.saida.split():
        log.info("Remover: Windows Terminal removido (usuários e provisionado)")
        return Feito(e, "ok", "Windows Terminal removido para todos os usuários.")
    log.error("Remover: Windows Terminal: código %s", r.codigo)
    return Feito(e, "falha", "Não foi possível remover o Windows Terminal.")


def desinstalar(
    entradas: list[Entrada],
    *,
    avisar: Callable[[str], None] = lambda _t: None,
    cancelar: threading.Event | None = None,
    rodar: Rodar = executor.powershell,
    executar: Rodar = executor.executar,
) -> list[Feito]:
    """Lote em ordem; um falhou, os outros seguem; cancela entre itens.

    Desinstalador ainda em execução no fim do tempo: os programas seguintes não começam (podem
    usar o Windows Installer); atalhos e Terminal seguem (ADR-020).
    """
    travado = ""
    feitos = []
    for n, e in enumerate(entradas, 1):
        if cancelar is not None and cancelar.is_set():
            feitos.append(Feito(e, "cancelado", "Cancelado antes de começar."))
            continue
        if not e.selecionavel:
            feitos.append(Feito(e, "pulado", e.motivo or "Não pode ser removido."))
            continue
        if travado and e.tipo == "programa":
            feitos.append(Feito(e, "pulado", travado))
            continue
        avisar(f"[{n}/{len(entradas)}] Removendo {e.nome}…")
        if e.tipo == "programa":
            f = _programa(e, executar=executar)
        elif e.tipo == "atalho":
            f = _atalho(e, rodar=rodar)
        else:
            f = _terminal(e, rodar=rodar)
        if f.estado == "em_execucao":
            travado = f"Não iniciado: {e.nome} ainda estava em execução."
        feitos.append(f)
    return feitos


def remover_remoto(
    programa: remoto.Programa,
    *,
    limpar: bool = True,
    ler_registro: Callable[[], list[Instalado]] = programas.instalados,
    executar: Rodar = executor.executar,
    limpar_config: Callable[[remoto.Programa], list[str]] = remoto.limpar_config,
) -> remoto.Feito:
    """Botão Desinstalar do Acesso remoto (ADR-090). Em Remover programas eles continuam
    protegidos: só aqui, com confirmação própria. Mesmo plano seguro (ADR-020) e, se saiu,
    apaga a configuração que o Bench gravou."""
    prefixo = remoto.NOME_DESINSTALACAO[programa].casefold()
    achados = [i for i in ler_registro() if i.nome.casefold().startswith(prefixo) and not i.usuario]
    if not achados:
        return remoto.Feito(False, f"{programa} não está instalado. Atualize a tela.")
    e = plano(achados[0], ignorar_protecao=True)
    if not e.selecionavel:
        return remoto.Feito(False, f"{programa}: {e.motivo or 'sem desinstalador.'}")
    f = _programa(e, executar=executar)
    if f.estado not in ("ok", "reinicio"):
        return remoto.Feito(False, f.mensagem)
    avisos: tuple[str, ...] = ()
    if limpar:
        falhas = limpar_config(programa)
        avisos = tuple(f"Não consegui apagar: {x}." for x in falhas)
    texto = f"{programa} desinstalado." + (
        " Configuração apagada." if limpar and not avisos else ""
    )
    return remoto.Feito(True, texto, avisos, reinicio=f.estado == "reinicio")


# ---------------------------------------------------------------- pré-instalados Appx (ADR-023)

# Apps de consumidor da própria Microsoft, por nome de família do pacote. Lista fechada: o trecho
# recebe só esta lista e confere de novo cada nome pedido.
APPX_PREINSTALADOS: tuple[str, ...] = (
    "Clipchamp.Clipchamp",
    "Microsoft.BingNews",
    "Microsoft.BingWeather",
    "Microsoft.GamingApp",
    "Microsoft.GetHelp",
    "Microsoft.Getstarted",
    "Microsoft.MicrosoftOfficeHub",
    "Microsoft.MicrosoftSolitaireCollection",
    "Microsoft.MixedReality.Portal",
    "Microsoft.People",
    "Microsoft.PowerAutomateDesktop",
    "Microsoft.SkypeApp",
    "Microsoft.Todos",
    "Microsoft.WindowsFeedbackHub",
    "Microsoft.WindowsMaps",
    "Microsoft.WindowsTerminal",  # ADR-061: também na etapa 6 (antes só em Remover programas)
    "Microsoft.XboxGameOverlay",
    "Microsoft.XboxGamingOverlay",
    "Microsoft.XboxSpeechToTextOverlay",
    "Microsoft.YourPhone",
    "Microsoft.ZuneMusic",
    "Microsoft.ZuneVideo",
    "microsoft.windowscommunicationsapps",
)
NOME_APPX = re.compile(r"^[A-Za-z0-9][A-Za-z0-9.]{2,63}$")
RECUSA_APPX = {
    "fora_da_lista": "fora da lista fechada",
    "sistema": "pacote de sistema",
    "nao_removivel": "marcado como não removível",
    "framework": "framework usado por outros apps",
    "remover": "o Windows recusou a remoção",
}


def script_appx() -> str:
    for nome in APPX_PREINSTALADOS:
        if not NOME_APPX.fullmatch(nome):
            raise ValueError(f"Nome Appx inválido na lista: {nome!r}")
    lista = ", ".join(f"'{n}'" for n in APPX_PREINSTALADOS)
    return f"$LISTA = @({lista})\n" + programas.script("appx")


def appx_situacao(*, rodar: Rodar = executor.powershell) -> dict[str, str]:
    """Nome → código da recusa ('' = removível) dos pacotes da lista presentes."""
    r = rodar(script_appx(), timeout=programas.TIMEOUT_LEITURA, acao="ver")
    if not r.ok:
        raise RuntimeError(f"Leitura dos pré-instalados falhou (código {r.codigo}).")
    try:
        lido = json.loads(r.saida or "[]")
    except json.JSONDecodeError:
        raise RuntimeError("Saída inválida da leitura dos pré-instalados.") from None
    return {
        str(i["nome"]): str(i.get("recusa") or "")
        for i in lido
        if isinstance(i, dict) and i.get("nome") in APPX_PREINSTALADOS
    }


def appx_presentes(*, rodar: Rodar = executor.powershell) -> list[str]:
    """Pacotes da lista presentes e removíveis, em ordem."""
    return sorted(n for n, recusa in appx_situacao(rodar=rodar).items() if not recusa)


def remover_appx(
    nomes: list[str],
    *,
    rodar: Rodar = executor.powershell,
    cancelar: threading.Event | None = None,
) -> list[Feito]:
    """Remove para todas as contas e o provisionado. Nome fora da lista é recusado aqui e no
    trecho. Uma chamada por pacote; cancela entre eles."""
    feitos = []
    for nome in nomes:
        e = Entrada(nome, "programa", "silencioso")
        if nome not in APPX_PREINSTALADOS:
            log.warning("Remover: Appx recusado: fora_da_lista")
            feitos.append(Feito(e, "pulado", f"{nome}: {RECUSA_APPX['fora_da_lista']}."))
            continue
        if cancelar is not None and cancelar.is_set():
            feitos.append(Feito(e, "cancelado", "Cancelado antes de começar."))
            continue
        r = rodar(script_appx(), timeout=TIMEOUT, acao="remover", nomes=nome)
        linha = next((x for x in r.saida.splitlines() if x.endswith("|" + nome)), "")
        if r.ok and linha.startswith("OK|"):
            log.info("Remover: Appx %s removido (contas e provisionado)", nome)
            feitos.append(Feito(e, "ok", f"{nome} removido."))
            continue
        codigo = linha.split("|")[1] if linha.startswith("ERRO|") else f"powershell_{r.codigo}"
        log.error("Remover: Appx %s: %s", nome, codigo)
        feitos.append(Feito(e, "falha", f"{nome}: {RECUSA_APPX.get(codigo, codigo)}."))
    return feitos


# ---------------------------------------------------------------- PowerShell ISE (ADR-061)

NOME_ISE = "PowerShell ISE"


def ise_instalado(*, rodar: Rodar = executor.powershell) -> bool:
    """O recurso opcional do Windows "PowerShell ISE" está instalado? Nome fixo no trecho."""
    r = rodar(programas.script("ise"), timeout=programas.TIMEOUT_LEITURA, acao="ver")
    if not r.ok:
        raise RuntimeError(f"Leitura do PowerShell ISE falhou (código {r.codigo}).")
    try:
        lido = json.loads(r.saida or "{}")
    except json.JSONDecodeError:
        raise RuntimeError("Saída inválida da leitura do PowerShell ISE.") from None
    return isinstance(lido, dict) and lido.get("instalado") is True


def remover_ise(
    *, rodar: Rodar = executor.powershell, cancelar: threading.Event | None = None
) -> Feito:
    """Remove o recurso opcional (Remove-WindowsCapability). O powershell.exe não é tocado."""
    e = Entrada(NOME_ISE, "programa", "silencioso")
    if cancelar is not None and cancelar.is_set():
        return Feito(e, "cancelado", "Cancelado antes de começar.")
    r = rodar(programas.script("ise"), timeout=TIMEOUT, acao="remover")
    linha = next((x for x in r.saida.splitlines() if x.startswith("OK")), "")
    if r.ok and linha:
        log.info("Remover: PowerShell ISE removido (%s)", linha)
        extra = " Vale depois de reiniciar." if linha == "OK|reinicio" else ""
        return Feito(e, "ok", f"{NOME_ISE} removido.{extra}")
    log.error("Remover: PowerShell ISE: código %s", r.codigo)
    return Feito(e, "falha", f"Não foi possível remover o {NOME_ISE}.")


# ---------------------------------------------------------------- Office pré-instalado (ADR-063)

# Produtos Click-to-Run que vêm de fábrica. Lista fechada: Office corporativo (ProPlus, Business)
# e o que a etapa Programas instala não entram, para Remover pré-instalados nunca desfazer
# Programas.
OFFICE_PRE_INSTALADO: tuple[str, ...] = ("O365HomePremRetail", "OneNoteFreeRetail")
NOME_OFFICE = {
    "O365HomePremRetail": "Microsoft 365 pré-instalado",
    "OneNoteFreeRetail": "OneNote pré-instalado",
}
PRODUTO_OFFICE = re.compile(r"^[A-Za-z0-9]{3,64}$")


def script_office() -> str:
    for nome in OFFICE_PRE_INSTALADO:
        if not PRODUTO_OFFICE.fullmatch(nome):
            raise ValueError(f"Produto do Office inválido na lista: {nome!r}")
    lista = ", ".join(f"'{n}'" for n in OFFICE_PRE_INSTALADO)
    return f"$PRODUTOS = @({lista})\n" + programas.script("office")


def office_presentes(*, rodar: Rodar = executor.powershell) -> list[str]:
    """Produtos da lista fechada instalados (Click-to-Run), em ordem e sem repetir."""
    r = rodar(script_office(), timeout=programas.TIMEOUT_LEITURA, acao="ver")
    if not r.ok:
        raise RuntimeError(f"Leitura do Office falhou (código {r.codigo}).")
    try:
        lido = json.loads(r.saida or "[]")
    except json.JSONDecodeError:
        raise RuntimeError("Saída inválida da leitura do Office.") from None
    achados = {str(i.get("produto")) for i in lido if isinstance(i, dict)}
    return [p for p in OFFICE_PRE_INSTALADO if p in achados]


def remover_office(
    produtos: list[str],
    *,
    rodar: Rodar = executor.powershell,
    cancelar: threading.Event | None = None,
) -> list[Feito]:
    """Remove pelo OfficeClickToRun.exe, em silêncio. Produto fora da lista é recusado aqui e
    no trecho. Uma chamada por produto; cancela entre eles."""
    feitos = []
    for produto in produtos:
        e = Entrada(NOME_OFFICE.get(produto, produto), "programa", "silencioso")
        if produto not in OFFICE_PRE_INSTALADO:
            log.warning("Remover: Office recusado: fora_da_lista")
            feitos.append(Feito(e, "pulado", f"{produto}: fora da lista fechada."))
            continue
        if cancelar is not None and cancelar.is_set():
            feitos.append(Feito(e, "cancelado", "Cancelado antes de começar."))
            continue
        r = rodar(script_office(), timeout=TIMEOUT, acao="remover", nomes=produto)
        linhas = [x for x in r.saida.splitlines() if x.endswith("|" + produto)]
        if r.ok and linhas and all(x.startswith("OK|") for x in linhas):
            log.info("Remover: Office %s removido", produto)
            feitos.append(Feito(e, "ok", f"{e.nome} removido."))
            continue
        erros = [x.split("|")[1] for x in linhas if x.startswith("ERRO|")]
        codigo = erros[0] if erros else f"powershell_{r.codigo}"
        log.error("Remover: Office %s: %s", produto, codigo)
        feitos.append(Feito(e, "falha", f"{e.nome}: não removido ({codigo})."))
    return feitos
