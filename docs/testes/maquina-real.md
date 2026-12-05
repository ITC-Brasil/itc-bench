# Roteiro de máquina real — ITC Bench

Roteiro único dos cenários que alteram a máquina (Módulos 01 e 04 a 16). Executado **depois do
Módulo 15** (instalador) e **antes da primeira release com instalador** (decisão do responsável no
Módulo 14). Situação de todos os passos: **Pendente (máquina real, com o instalador)**.

Cada passo cita o cenário de origem (`MM/Vn`, `MM/Cn` ou `MM/Dn`) do `docs/modules/MM-*.md`. O
resultado de cada passo volta para a tabela de verificação do doc de origem e para o doc do 15.

## Antes de começar

- **Máquina:** notebook reserva, Windows 11 Pro pt-BR instalado do zero, sem domínio nem Azure AD,
  sem conta Microsoft. Uma conta local administradora para o técnico (`Bancada`). Rodada opcional
  num Windows Home e num Windows em inglês (passo 12).
- **Contas de teste:** `Teste01` e `Teste02`, criadas pelo próprio Bench no passo 5.
- **Cadastros:** unidade de teste no NocoDB, com linhas de teste em Servidores (Conta Suporte,
  GLPI Agent, RustDesk, AnyDesk), Instaladores (um MSI, um EXE com silencioso, um winget, um Web
  App, um papel de parede) e Wi-Fi (SSID de um roteador de teste, um com acento). Nada de
  instalador ou rede real de carreta.
- **API:** deploy de `develop` feito (`docs/api/DEPLOY.md`), borda conferida.
- **Bypass do Bench (antes do passo 0):** `curl.exe -s -D - -o NUL https://<endereço da API>/v1/bench/sessao`
  responde `401` com `www-authenticate: Bearer` e sem `Cf-Access-*`. `403` com `Cf-Access-*` = Bypass ausente
  (o login falha); `502`/`530` = túnel ou container fora (`docs/api/DEPLOY.md`). No PowerShell 5.1,
  `curl` é apelido do `Invoke-WebRequest`: use `curl.exe`.
- **Instalador** do Módulo 15, baixado do artefato do `app-build` ou da Release (nunca de build
  local, `docs/BUILD.md`), com o SHA-256 conferido contra o `SHA256SUMS`.
- **Marcadores:** antes de começar, anote fora do repositório as senhas de teste usadas
  (Suporte, Wi-Fi, RustDesk, AnyDesk, `Teste01`). As buscas do passo 11 procuram por elas.

## O que registrar

Para cada passo: data, versão do Bench, resultado (passou/falhou), código de saída ou situação
mostrada na tela, e as linhas do `bench.log` que provam o resultado. Na evidência gravada no
repositório, troque nome de máquina, nomes de conta, SIDs, SSIDs, hosts e caminhos de perfil por
placeholders (`<computador>`, `<conta-1>`, `S-1-5-21-…-1002`, `<ssid>`, `*.exemplo.invalid`,
`C:\Users\<conta>`), como manda o ADR-009. Print de tela só sem esses dados.

## Passos

### 0. Instalador (Módulo 15)

| # | Ação | Esperado | Origem |
|---|---|---|---|
| 0.1 | Baixar o instalador pelo navegador e abrir | SmartScreen avisa (sem assinatura, ADR-025); "Mais informações" → "Executar assim mesmo". UAC com "Editor desconhecido". Registrar o texto das duas telas | 15 |
| 0.1a | Numa máquina sem o Bench, rodar o instalador da Release sem parâmetro (`/VERYSILENT /SUPPRESSMSGBOXES /NORESTART`, administrador) | Instala; `reg query HKLM\SOFTWARE\ITC\Bench /v ApiUrl` mostra o endereço embutido; login online funciona (ADR-027). Desinstalar antes do 0.2 | 27 |
| 0.2 | No assistente, informar `http://...`, depois `https://u:s@...` | Mensagem de endereço inválido; não avança | 15 |
| 0.3 | Informar o endereço real `https://` e concluir | Instala em `C:\Program Files\ITC\Bench`; atalho só no Menu Iniciar; `reg query HKLM\SOFTWARE\ITC\Bench /v ApiUrl` mostra o endereço | 15 |
| 0.4 | `icacls "C:\Program Files\ITC\Bench"` e `...\ITC` | Escrita só para SYSTEM, Administradores, TrustedInstaller e CREATOR OWNER (herdado); Usuários só leitura e execução | 15 |
| 0.5 | Propriedades do `ITC Bench.exe` → Detalhes; Configurações → Aplicativos | Versão do produto = versão do instalador; "ITC Bench" com a mesma versão e editor Grupo ITC Brasil | 15 |
| 0.6 | Com o Bench aberto, rodar o instalador de novo (assistente) | Pede para fechar o ITC Bench; não fecha sozinho | 15 |
| 0.7 | Fechar o Bench e rodar o instalador por cima, numa máquina já preparada (depois do passo 3) | Atualiza sem perguntar de novo o que já está gravado (página vem com o endereço atual); `protegido\`, login offline e cadastros continuam; preparação intacta | 15 |
| 0.8 | Copiar `ITC Bench.exe` e `_internal` para `C:	empench` e abrir elevado | "A pasta de instalação foi alterada. Reinstale o ITC Bench."; sai sem mexer na máquina; log com "Pasta de instalação recusada" | 15 |
| 0.9 | No fim do roteiro: desinstalar pelo Configurações | Aviso de que a preparação não é desfeita; somem a pasta, o atalho e `HKLM\SOFTWARE\ITC\Bench`; `protegido\` some; ficam `logs\`, `papel\`, `icones\`; papel de parede e atalhos de Web App continuam funcionando | 15 |

### 1. Instalação, elevação e `--dev`

| # | Ação | Esperado | Origem |
|---|---|---|---|
| 1.1 | Instalar pelo instalador; abrir pelo atalho numa sessão sem elevação | Pedido do UAC; recusar mostra a mensagem e sai com 1; aceitar abre o Bench | 01/7 |
| 1.2 | `icacls "%ProgramData%\ITC\Bench"` e `...\protegido` | SDDL do ADR-011; `protegido\` só SYSTEM e Administradores | 02, 04/C1 |
| 1.3 | Abrir com `--dev` sem elevação: Contas, Wi-Fi, Remoto, Programas, Políticas, USB, Proteção, Aparência, Preparação, Limpeza | Telas leem; botões de ação desativados com "Precisa de administrador." | 09/V11, 10/V9, 11/V11, 12/V10, 13/V11 |
| 1.4 | Abrir com `--dev` **de um terminal elevado** | Mesma coisa que 1.3: só leitura; log com `admin=False` | 14 |
| 1.5 | Variável de usuário `PROGRAMDATA` apontando para uma pasta de teste (`setx PROGRAMDATA C:\temp\pd`, nova sessão), abrir o Bench elevado | Log e pastas continuam em `C:\ProgramData\ITC\Bench`; nada criado na pasta de teste. Apagar a variável depois | 14 |

### 2. Login e cadastros

| # | Ação | Esperado | Origem |
|---|---|---|---|
| 2.1 | Primeiro login com técnico com perfil no GLPI; um sem o perfil | Entra; o outro recebe "fora do perfil" | 04/D3 |
| 2.2 | Antes do primeiro login, abrir Wi-Fi | Aviso de cadastros ausentes, nada instalado | 08/V6 |
| 2.3 | Configurações depois do login | Cadastros de teste; segredos mascarados | 05/D2 |
| 2.3a | Com uma rede ativa no WiFi apontando para uma unidade que não existe: Configurações › Sincronizar agora | Aviso "1 linha(s) do cadastro central ignoradas … (WiFi: Id N)" com o Id da rede; a mesma tabela e Id no log do Bench; o motivo (`unidade_invalida`) no log da API | ADR-070 |
| 2.4 | Desligar a rede, fechar e abrir o Bench | Login offline do mesmo técnico; cadastros do cache | 04, 07/V7 |
| 2.5 | Na conta `Teste01` (depois do passo 5): `type` e `dir` em `protegido\` | Acesso negado | 04/C4, 05/C3 |

### 3. Preparação completa do zero

Perfil `sala_de_aula` (pré-selecionado pelo `Unidades.PerfilPadrao` da unidade de teste), contas
`Teste01` e `Teste02` marcadas como alunos (criar antes, passo 5.1, se ainda não existirem).

| # | Ação | Esperado | Origem |
|---|---|---|---|
| 3.1 | Rodar o perfil completo, com a rede ligada | Cada etapa lida antes de aplicar; ao fim, todas "feito" (Contas "pendente" se o RID 500 estiver ativo, sem bloquear as dependentes) | 13/V1 |
| 3.2 | Rodar o mesmo perfil de novo | Nada refeito; todas "feito" na leitura | 13/V2 |
| 3.3 | Tirar a rede no meio de Programas | Programas "falhou"; as independentes seguem; dependentes de Contas não são afetadas | 13/V3 |
| 3.4 | Pausar e cancelar | Pausa depois da etapa corrente; cancelar não deixa hive carregado nem serviço parado | 13/V4 |
| 3.5 | Renomear pela Preparação e reiniciar; reabrir com e sem rede, com sessão vencida e offline | Retomada pede login; `preparacao.json` com ACL; no máximo 2 reinícios; arquivo de mais de 24 h ignorado | 13/V5, 08/V2, 08/V9 |
| 3.6 | Início depois da preparação | Máquina, alertas e selos coerentes com o que foi feito | 13/V7 |
| 3.6a | Início em 1366x768 e em 1536x864 (escala 100%), modo claro e escuro | Grade de 4 colunas com a coluna da direita reta nas três faixas; nada se sobrepõe nem corta; sem rolagem horizontal; "?" abre a ajuda da tela; Atualizar relê | ADR-073 |
| 3.6b | Início numa máquina com bateria (na tomada e fora dela) e num desktop sem bateria; conferir Processador e Memória com o Gerenciador de Tarefas; conferir a saúde com `powercfg /batteryreport` (Design Capacity e Full Charge Capacity); numa máquina com Windows 10 e noutra com 11 | Bateria com a carga e "Na tomada"/"Na bateria" (fora da tomada, laranja abaixo de 30% e vermelha abaixo de 15%); "Saúde: N% · C ciclos" igual a Full Charge / Design e Cycle Count do relatório (também em `--dev`, sem administrador); nenhum `itc-bench-bateria-*.xml` sobrando no TEMP; desktop mostra "Sem bateria" e sem linha de saúde; modelo, núcleos, threads, memória total, tipo e slots iguais aos do Windows; campo Windows com "Windows 10 …" ou "Windows 11 …" certo | ADR-073 |
| 3.6d | Entrar no Bench e ficar no Início, sem abrir a Configuração | O cartão Configuração mostra "Lendo a situação das etapas…" e depois o anel com N/M e as pendentes, sem clicar em nada; nada é aplicado (Registro só com leituras); abrir a Configuração durante a leitura mostra a lista sendo lida | ADR-073 |
| 3.6c | Encher o disco até menos de 10% livre (arquivo grande) e abrir o Início; depois apagar | Cartão Disco com borda vermelha e "Quase cheio"; alerta "Disco quase cheio" com o botão Limpar temporários, que abre a Limpeza; depois de apagar, volta ao normal | ADR-073 |

### 4. Diagnóstico

| # | Ação | Esperado | Origem |
|---|---|---|---|
| 4.1 | Coleta elevada com laudo pela borda | Laudo na tela; tempo anotado | 06/D3 |
| 4.2 | Coletar, desligar a rede antes do envio, religar | Reenvio pela fila; uma linha no SQLite (`envio_id`) | 06/D4 |

### 5. Contas

| # | Ação | Esperado | Origem |
|---|---|---|---|
| 5.1 | Criar `Teste01` (padrão, com senha, não expira) e `Teste02` (admin, sem senha) | Criadas; grupo por SID | 07/V1 |
| 5.2 | Tornar admin/padrão, trocar e remover senha | Feito; lista lida de novo | 07/V2 |
| 5.3 | Tentar alterar o nativo, a conta logada, a Suporte e o último admin | Recusas com a mensagem do ADR-017 | 07/V3 |
| 5.4 | Excluir com e sem perfil e com perfil carregado (`Teste01` logada em outra sessão) | Recusa com sessão aberta; exclusão sem deixar perfil órfão | 07/V4 |
| 5.5 | Clonar grupos de uma conta em "Usuários da área de trabalho remota" | Grupos iguais | 07/V5 |
| 5.6 | Conta Suporte com e sem rede | Criada com a senha do cadastro; sem rede, do cache | 07/V7 |
| 5.7 | Durante criar e trocar senha, `Get-CimInstance Win32_Process` em loop | Senha nunca na linha de comando | 07/V8 |
| 5.8 | Filtro modificáveis/não modificáveis; com `Teste01` aberta por troca rápida de usuário, Encerrar sessões… marcando `Teste01` | Nativo, Suporte e Gestão só em "não modificáveis" e sem botão ativo na Gestão; "Remover administrador de todos" mantém a Gestão administradora; a sessão de `Teste01` some (`query user`); marcar a sessão do Bench é recusado com a mensagem "É a sessão em que o Bench está rodando" | 07/V9 |

### 6. Identificação e Wi-Fi

| # | Ação | Esperado | Origem |
|---|---|---|---|
| 6.1 | Renomear e reiniciar depois; voltar ao nome original | Nome pendente na tela | 08/V1 |
| 6.2 | Instalar uma e várias redes; já instalada; senha diferente | Situações certas por rede | 08/V3 |
| 6.3 | SSID com acento e caractere especial | O Windows conecta sozinho | 08/V4 |
| 6.4 | Cancelar no meio de várias | Para entre redes | 08/V5 |
| 6.5 | **Com o instalador (não `uv run`)**: contas por turno. (a) Manhã, Tarde e Noite; (b) sem turno e com sufixo; (c) turno + "Criar também o usuário do sufixo"; (d) sem turno e sem sufixo (conta com o nome do PC); (e) base de 15 caracteres com turno (`-Manha` passa de 20); (f) uma conta já existente padrão; (g) uma conta já existente administradora | (a)–(c) `BASE-Turno`/`BASE-Sufixo` Local padrão, sem senha; (d) conta `BASE` criada, a tela Contas continua recusando esse nome; (e) ✕ com o limite de 20, nada abreviado; (f) ⚠ "já existia", não recriada; (g) ✕ "já existe como administradora: confira antes", fora das prontas no resumo, conta não alterada (confira em `lusrmgr.msc`); o reinício só é oferecido depois de criar, com duas confirmações | ADR-029 |

### 7. Acesso remoto

| # | Ação | Esperado | Origem |
|---|---|---|---|
| 7.1 | GLPI Agent do zero; "Forçar inventário" | Servidor e tag no registro; inventário no GLPI | 09/V1 |
| 7.2 | RustDesk do zero (máquina lenta se houver) | ID na tela; conexão com a senha do cadastro; `RustDesk.toml` sem `.tmp` | 09/V2, 09/V8 |
| 7.2b | RustDesk 1.5.1: Reconfigurar com o Bench elevado e conectar de outra máquina com a senha do cadastro | Sem aviso de senha; `RustDesk.toml` do serviço com `password` começando por `01`; conexão aceita; `bench.log` sem a senha | ADR-031 |
| 7.2c | RustDesk 1.5.1 desinstalado: Instalar pelo Bench elevado | Sem "não respondeu a tempo"; `bench.log` com `--install-service` e, se preciso, "parando e iniciando"; serviço `RustDesk` Running e automático; Configuração conferida | ADR-032 |
| 7.2d | Depois de 7.2/7.2c, no prompt elevado: `sc qc RustDesk` | `BINARY_PATH_NAME` (ImagePath) entre aspas; `SERVICE_START_NAME` = `LocalSystem` | ADR-032 |
| 7.2e | Senha do RustDesk no cadastro com 13 caracteres; sincronizar e Reconfigurar. Depois com 14 | 13: recusa na tela com "pelo menos 14", sem mostrar a senha e sem chamar o `rustdesk.exe` (`bench.log` sem `--password`); 14: segue como 7.2b | ADR-031 |
| 7.2a | Com `RustDesk`/`api` no cadastro: Instalar ou Reconfigurar o RustDesk e abrir Configurações › Rede › Servidor ID/Relay | "Servidor da API" preenchido com a URL do cadastro; cartão "Configuração: conferida"; sem a linha, o campo fica como estava | ADR-030 |
| 7.3 | AnyDesk do zero | ID na tela; acesso sem supervisão | 09/V3 |
| 7.4 | Mesma versão (Reconfigurar) e versão mais velha (Atualizar) | Não rebaixa | 09/V4 |
| 7.5 | SHA-256 errado; sem rede com "Escolher arquivo…"; linha de Servidores vazia | Recusa antes de executar; mensagem do cadastro | 09/V5, 09/V6 |
| 7.6 | Cancelar no download e no MSI | Arquivo parcial apagado; MSI não morto | 09/V7 |
| 7.7 | RustDesk com `SHA256` vazio no cadastro; depois troque a `Versao` e sincronize. Papel de parede com `SHA256` vazio: aplicar numa conta não aberta (ex.: RESERVA-06) e entrar nela | Instala; confirmação com "SHA-256: não cadastrado"; `bench.log` com "sem SHA-256 cadastrado" e o começo do hash; a versão nova baixa de novo e o arquivo antigo some de `protegido\instaladores`; o papel fica "Aplicado", sem "Falhou (valor)", e aparece no logon da conta | ADR-028 |
| 7.8 | `SHA256` preenchido com um hash que não é o do arquivo | Recusa antes de executar, como em 7.5 | ADR-028 |

### 8. Programas

| # | Ação | Esperado | Origem |
|---|---|---|---|
| 8.1 | MSI e EXE do zero; mesma versão; versão mais velha | Instala; não reinstala; não rebaixa | 10/V1 |
| 8.2 | SHA-256 errado; sem rede com e sem arquivo guardado | Recusa; usa o guardado | 10/V2 |
| 8.3 | winget presente, ID inexistente, pacote só de usuário, winget ausente | Mensagens próprias; escopo de máquina | 10/V3 |
| 8.4 | Web App (quiosque e app); atalho alheio com o mesmo nome | Atalho e ícone; o alheio não é trocado | 10/V4 |
| 8.5 | Lote com um item falhando; cancelar no meio | Segue e mostra a falha; não inicia o próximo | 10/V5 |
| 8.6 | Instalador MSI com `TRANSFORMS=` em Argumentos | Recusado antes de executar | 14 |
| 8.7 | Desinstalar MSI, EXE silencioso, EXE interativo, comando recusado, protegido | Conforme o ADR-020 | 10/V6 |
| 8.8 | Entrada em HKU criada por `Teste01` apontando para `%WINDIR%` | Recusada | 10/V11 |
| 8.8a | Remover programas ao abrir: só removíveis; o aviso conta os ocultos; buscar um driver; marcar "Mostrar também os que não podem ser removidos" | Lista sem protegidos, recusados e sem desinstalador; aviso "N oculto(s)…"; a busca pelo driver avisa "1 com esse nome está(ão) oculto(s)"; com a caixa marcada, eles voltam com o motivo e sem caixa de marcar | ADR-058 |
| 8.8b | Cadastro com a linha `MCPR` ativa (`instalador`, `Programas`); abrir Programas e Ler situação na Preparação | MCPR não aparece em Programas nem na etapa Programas; nada é baixado nem executado | ADR-066 |
| 8.8c | Com a API do TA-ADR-039 publicada e as colunas `Cidade` e `TagGLPI` apagadas de Unidades: sincronizar; abrir Configurações › Unidades; instalar o GLPI Agent no Acesso remoto | Sincroniza sem erro; a aba mostra Código, Nome, UF e Perfil padrão; o agente instala sem tag | ADR-067 |
| 8.8d | Máquina com McAfee de fábrica e a linha `MCPR` ativa: abrir Remover programas; Remover McAfee com o MCPR; seguir no MCPR (Next, Agree, código); depois rodar a etapa 2 da Configuração numa máquina ainda com McAfee | Aviso McAfee encontrado com os nomes; o MCPR abre; ao fechar, "McAfee removido. Reinicie a máquina" e o aviso some depois de Atualizar; a etapa 2 termina parcial com o aviso e as etapas seguintes rodam; sem a linha MCPR, o botão fica desativado e o aviso diz o que falta | ADR-068 |
| 8.8e | Com as linhas `Conta Gestão` (usuario `Gestão`, senha não pública) em Servidores: Contas › Aplicar conta Gestão numa máquina sem a Gestão; depois rodar a etapa Contas da Preparação numa máquina sem a Gestão; e sem as linhas, rodar de novo | A Gestão é criada administradora com a senha do cadastro; a etapa cria a Gestão que falta e não reaplica a que já está certa; sem as linhas, o botão avisa o que falta e a etapa não mexe na Gestão | ADR-069 |
| 8.8f | No cadastro: um programa sem Projeto, um com o Projeto da unidade da máquina, um de outro projeto e um com `Perfis = pedagogo`; abrir Programas; trocar para Todos os projetos; sair e voltar; depois com a máquina em bancada | Abre em Projeto desta máquina com o geral, o do projeto e o de pedagogo, sem o de outro projeto; coluna Para com o projeto e os perfis; Todos os projetos mostra os quatro; ao voltar, reabre em Projeto desta máquina; em bancada, só o geral e o de pedagogo (sem projeto) com o aviso | ADR-074 |
| 8.8f | Com a API do TA-ADR-040 publicada e uma coluna nova faltando no NocoDB (ou um id errado no `api/.env`): Sincronizar agora em Configurações | O aviso diz "Servidor sem acesso aos cadastros (tabela …: causa)" e o `bench.log` tem o motivo; corrigido o NocoDB, a próxima sincronização volta ao normal | TA-ADR-040 |
| 8.9 | Remover o Windows Terminal; criar conta nova | Não volta | 10/V7 |

### 9. Políticas e USB

| # | Ação | Esperado | Origem |
|---|---|---|---|
| 9.1 | Aplicar e desfazer política de máquina | Situação lida de novo | 11/V1 |
| 9.2 | Política de conta na logada, em perfil carregado e em perfil fechado; conta que roda o Bench | Aplica; na do Bench, a confirmação avisa e aplica (ADR-034); desfazer em seguida | 11/V2, 11/V6 |
| 9.3 | Cancelar com perfil fechado | Hive descarregado (`reg query HKU`) | 11/V3 |
| 9.4 | Contas futuras: criar conta depois | Recebe as políticas, só lê | 11/V4 |
| 9.5 | `Teste01` tenta apagar a política | Acesso negado (dono Administradores) | 11/V5 |
| 9.6 | Sobras do Configurador e `DisallowRun` legado | Detectadas e removíveis | 11/V7 |
| 9.7 | USB desabilitar e habilitar por conta e na máquina | Pendrive não abre / abre | 11/V8 |
| 9.8 | Em `Teste01`: Marcar todas → Aplicar; depois, com as caixas desmarcadas, Desativar todas | Todas aplicadas; depois todas "não aplicada" (ICS em Manual); a USB não muda | 11/V13 |

### 10. Proteção e Aparência

| # | Ação | Esperado | Origem |
|---|---|---|---|
| 10.1 | Proteger e desproteger utilman/sethc | Dono TrustedInstaller de volta (sem `setowner_5`, ADR-035); acessibilidade funciona depois | 12/V1 |
| 10.2 | Win+U, botão de Acessibilidade e Shift 5x na tela de login | Bloqueados quando protegido | 12/V2 |
| 10.3 | `sfc /verifyonly` | Sem violação | 12/V3 |
| 10.4 | Binário trocado e IFEO `Debugger` (com e sem `UseFilter`) | Detectados, removidos, restaurados | 12/V4 |
| 10.5 | Papel de parede na logada, em perfil fechado e em Contas futuras; `Teste01` tenta trocar | Aplicado; usuário não troca | 12/V5 |
| 10.6 | Mouse e teclado por alvo; desfazer | Valores nativos | 12/V6 |
| 10.7 | Energia AC/DC, hibernação; desfazer | `powercfg /q` confere | 12/V7 |
| 10.8 | Cadastro com nome de programa `<b>Teste</b>`: abrir Programas, Preparação e Configurações | Texto aparece literal, sem negrito, inclusive nas dicas | 14 |
| 10.18 | Configuração, etapa 2, numa máquina com Windows Terminal e PowerShell ISE | A confirmação lista o Terminal e o PowerShell ISE; depois, os dois somem (Terminal também numa conta nova); `powershell.exe` continua abrindo | ADR-061 |
| 10.21 | Configuração, etapa 2 (Remover pré-instalados), num notebook novo com Microsoft 365 e OneNote de fábrica (e, em outra máquina, com Office corporativo) | A confirmação lista "Microsoft 365 pré-instalado" e "OneNote pré-instalado"; depois, somem de Aplicativos instalados sem janela; o Office corporativo não aparece na lista nem é removido | ADR-063 |
| 10.16 | Papel de parede por projeto: um papel com `Projeto` = projeto da unidade da máquina e outro de outro projeto; sincronizar; abrir Preparação e Tela e papel de parede. Depois trocar a máquina para uma unidade de projeto sem papel | Preparação mostra a 10 com o papel do projeto; a tela mostra "— projeto X" em cada imagem e marca a do projeto da máquina. No projeto sem papel, a lista vai de 9. Proteção do login direto para 11. Mouse e teclado | ADR-057 |
| 10.17 | Perfis do cadastro: Configurações › Perfis lista os perfis; na Preparação, o seletor mostra os gerais e os do projeto da unidade, com o `PerfilPadrao` marcado; escolher um perfil com `Etapas = 14` | A lista mostra só 14. Diagnóstico; sem perfil no cadastro, a Preparação avisa e não lê | ADR-060 |
| 10.19 | Configuração com um perfil 1–12 numa máquina que dorme em 5 min: Ler e Rodar | A 1 deixa tela e suspensão em Nunca antes das outras; ao fim, a 10 deixa tela em 30 min e suspensão em 1 h (tomada e bateria); a lista não tem Identificação nem Mouse e teclado | ADR-062 |
| 10.20 | Manutenção numa máquina com uma rede do cadastro instalada com senha antiga e sem outra rede do cadastro | Lista mostra 2. Wi-Fi: atualizar senhas e 3. Diagnóstico, sem perfil nem contas de aluno; a 2 regrava só a rede que já existia, com a senha nova; a outra rede não é instalada | ADR-062 |
| 10.22 | Manutenção, etapa 1, com uma conta de aluno sem sessão que tem arquivos na Área de Trabalho (e atalhos), Documentos, Downloads, Imagens, Vídeos, Jogos salvos, Músicas e o Chrome conectado a uma conta Google | Ler mostra o total; a confirmação mostra por conta; depois, só os atalhos ficam na Área de Trabalho, as pastas pessoais estão vazias, Músicas continua, o Chrome abre como novo; políticas e papel de parede da conta continuam; Suporte e conta aberta recusadas | ADR-064 |
| 10.23 | Manutenção numa máquina com Steam e um jogo instalados; depois numa sem Steam | Com Steam: aparece 4. Remover Steam; ao rodar, a Steam e o jogo somem de Aplicativos instalados e de Program Files (x86). Sem Steam: a etapa 4 não aparece | ADR-064 |
| 10.24 | Wi-Fi por projeto: no cadastro, uma rede do projeto com `Perfis = aluno`, outra com `Perfis = pedagogo` e outra sem perfil, de unidades diferentes do projeto; Configuração com perfil aluno; depois com a máquina em bancada | Com aluno: instala a de aluno e a sem perfil (inclusive a de outra unidade do projeto), não a de pedagogo. Em bancada: a etapa 3 não aparece. Tela Wi-Fi: abre em "Projeto desta máquina" (mesmo depois de escolher Todas e sair), com "N rede(s) do projeto X"; outras redes só em Todas | ADR-065 |
| 10.25 | Configuração: Ler situação, desmarcar uma etapa pendente, Rodar; depois marcar outra que estava desmarcada | O botão conta a menos e a etapa desmarcada não roda (situação dela não muda); a marcada depois entra no contador e roda | ADR-071 |
| 10.26 | Configuração e Manutenção sem Ler situação: marcar etapas e Rodar | Rodar habilitado com "Rodar N etapa(s)"; a confirmação lista as etapas sem detalhe e as contas marcadas; etapa já feita é pulada | ADR-071 |
| 10.27 | Contas locais numa máquina com aluno, administradora, conta desativada, conta sem perfil (nunca entrou), Suporte, Gestão, Administrador nativo e a conta do técnico | Suporte, Gestão e Administrador nativo não aparecem; as outras aparecem, as bloqueadas em cinza, sem marcar, com o motivo; Marcar todas não marca as bloqueadas; Atualizar mantém as marcações | ADR-071, ADR-072 |
| 10.28 | Com uma conta de aluno logada (troca rápida de usuário): Encerrar sessões… na Configuração e na Manutenção | O mesmo diálogo da tela Contas; a conta do Bench aparece "(em uso)" e, se marcada, é recusada; depois de confirmar, a conta fecha e a lista mostra a conta como alvo, marcada | ADR-036, ADR-071 |
| 10.29 | Configuração com perfil aluno numa máquina da unidade do projeto (cadastro do 8.8f); depois num perfil sem programa nenhum do projeto | Etapa 6 instala só o geral e o do projeto (não o de pedagogo nem o de outro projeto); no perfil sem programa, a etapa 6 não aparece | ADR-074 |
| 10.30 | Notebook de aluno com OneDrive, Copilot e jogo instalados, como administrador: Diagnóstico › Inicialização; Desligar marcados; reiniciar e entrar numa conta de aluno | Só os itens sem função, de todas as contas (inclusive sem sessão), todos marcados; AnyDesk, RustDesk e GLPI não aparecem; depois do boot, os desligados não abrem e aparecem Desabilitado no Gerenciador de Tarefas; Tempo de inicialização com os boots e atrasos do maior para o menor | ADR-075 |
| 10.31 | Máquina A da unidade: marcar perfil, etapas, turnos, redes, programas para instalar e remover, políticas; Sistema › Importar configurações › Salvar modelo… no pendrive. Máquina B da mesma unidade: Importar modelo… (Usar sempre marcado), fechar e abrir o Bench de novo; Parar de usar e abrir de novo; depois, copiar o arquivo para `%ProgramData%ITCBenchmodelos` numa máquina C e abrir o Bench | B e C abrem com as telas marcadas como em A (nada aplicado); B volta marcada ao reabrir e deixa de voltar depois de Parar de usar; o arquivo não tem senha nem nome do computador; perfil inexistente aparece como Atenção | ADR-076 |
| 10.32 | Unidade com perfis aluno e pedagogo e um jogo cadastrado só para aluno: Software › Programas | Abre no perfil padrão; no Aluno aparece o jogo, no Pedagogo não; Todos os perfis mostra os dois; Todos os projetos desliga o perfil | ADR-077 |
| 10.33 | Unidade com rede só para aluno e rede só para pedagogo: Preparar › Wi-Fi | Abre no perfil padrão; no Aluno aparece a rede dos alunos, no Pedagogo a dos professores; Todos os perfis mostra as duas; coluna Para com o perfil | ADR-079 |
| 10.34 | Notebook de aluno com OneDrive e jogo, com a conta Tarde logada (troca rápida), Bench numa conta administradora: Manutenção com a etapa 5 marcada, Rodar | A confirmação avisa que vai encerrar sessões; a Tarde é deslogada; todos os sem função de todas as contas desligam num clique só, sem `conta_em_uso`; o que foi desmarcado na tela Inicialização continua ligado | ADR-080 |
| 10.35 | Manutenção: abrir numa conta comum (Bench elevado pelo UAC) e numa administradora que não é Suporte/Gestão; depois numa conta administradora com um aluno logado pela troca rápida, marcar esse aluno e Rodar | Nas duas: aviso "entre com a conta Suporte, Gestão ou Administrador" e botões desligados. Na Suporte: a confirmação avisa das sessões, o aluno é deslogado antes da etapa 1 e a limpeza dele roda | ADR-081, ADR-082 |
| 10.36 | Conta de aluno com atalhos espalhados na Área de Trabalho: Limpeza de contas (ou Manutenção, etapa 1) com Organizar os ícones marcado; entrar na conta depois | Ícones organizados em coluna e alinhados à grade; botão direito › Exibir com as duas opções marcadas | ADR-083 |
| 10.37 | Aparência › Papel de parede: aplicar em uma conta com Preencher, entrar; repetir com Ajustar, Ampliar, Lado a lado, Centralizar e Estender | Cada estilo igual ao do mesmo nome em Configurações › Personalização › Tela de fundo: Preencher corta as sobras, Ajustar mostra a imagem inteira com faixas, Ampliar deforma, Lado a lado repete, Centralizar no meio, Estender com dois monitores passa uma imagem só pelos dois. `WallpaperStyle` em `Policies\System` = 4, 3, 2, 1, 0 e 5 | ADR-084 |
| 10.38 | Em Aparência, Encerrar sessões, Identificação, Inicialização, Limpeza, Programas (com uma busca), Remover programas e Wi-Fi: Marcar todos e depois Desmarcar todos | Marca e desmarca só os itens visíveis, ativos e com caixa; contas recusadas, redes inválidas e programas bloqueados não mudam; nada é aplicado até o botão da ação | ADR-085 |
| 10.39 | Abrir o Início: o topo é igual ao das outras telas (faixa de 80 px, trilha "Início", título, "Lido às", Atualizar e o "?" pequeno por último); Atualizar lê de novo e o "?" abre a ajuda | Topo igual, Atualizar e ajuda funcionando | |
| 10.40 | Trocar de tela pelo menu e abrir o Início; abrir o "?"; rodar uma etapa da Preparação; criar uma conta em Contas; aplicar algo com sucesso em Políticas e forçar um erro; depois desligar Efeitos de animação no Windows (Acessibilidade › Efeitos visuais) e abrir o Bench de novo | Com a opção ligada, a tela aparece suave e os anéis e barras do Início crescem até o valor; desligada, tudo aparece direto; a linha ciano corre sob o topo enquanto lê; o sucesso aparece no canto e some sozinho, o erro abre caixa | |
| 10.41 | Entrar no Bench e esperar 1 minuto no Início; abrir Contas, Wi-Fi, Políticas e Energia; Atualizar em Contas; criar uma conta; forçar um erro (Aplicar em Políticas sem administrador ou com a rede fora); Excluir uma conta e responder Cancelar com Enter | As telas já abrem lidas, com "Lido às" e Atualizar no topo; Atualizar mostra "Lendo…" sem apagar a lista; uma tela aberta antes de ser lida mostra o esqueleto; sucesso no canto some sozinho; erro fica até Fechar, com Ver detalhes; a caixa de Excluir tem o botão vermelho "Excluir" e Enter cancela | ADR-088 |
| 10.42 | Contas, elevado: criar uma conta com nome que já existe; depois com a senha "1"; abrir o Bench sem administrador (--dev) e tentar Aplicar em Políticas | Erro no canto em português, com o que fazer ("Escolha outro nome.", "Use uma senha mais longa…", "Abra o Bench como administrador…"); Ver detalhes mostra a frase original do Windows em Detalhe técnico | ADR-089 |
| 10.43 | Acesso remoto, elevado, com os três instalados: Desinstalar no AnyDesk e Cancelar; depois Desinstalar de verdade no AnyDesk, no RustDesk e no GLPI Agent; Instalar de novo um deles; abrir Remover programas antes | Cancelar não muda nada; cada um some do Painel de Controle e o cartão mostra "Instalado: não"; `%ProgramData%\AnyDesk` e os `.toml` do RustDesk somem; `server`/`tag` do GLPI somem do registro; reinstalar pede o servidor do cadastro de novo; em Remover programas os três seguem protegidos, com o motivo apontando para o Acesso remoto | ADR-090 |
| 10.44 | Notas: adicionar uma nota verde e outra amarela, trocar a cor em Editar, arrastar um cartão de Pendente para Fazendo e depois para Feito, trocar dois cartões de lugar na mesma coluna e reabrir o Bench, Editar e Apagar; Acesso remoto com o AnyDesk desinstalado; Instalar e Atualizar o Acesso remoto; entrar com outra conta de técnico | A nota aparece na cor escolhida e com o login; os automáticos ficam cinza; o selo do menu conta Pendente + Fazendo; aparece "⚙ Instalar AnyDesk" com Ir para a tela abrindo o Acesso remoto; depois de instalar ele vai sozinho para Feito com "Resolvido sozinho"; a outra conta vê os mesmos cartões | ADR-091 |
| 10.45 | Trocar o modo por Escuro/Claro/Sistema em Configurações (Sistema com o Windows em claro e em escuro); desligar Sincronizar automaticamente; em máquina com nome de outra unidade, Usar e Manter; Abrir o Cadastro central e voltar; fechar e abrir o Bench; janela baixa (768 px) | A tela toda troca na hora; o modo volta igual ao reabrir; Sistema segue o Windows; Usar troca a unidade e Manter some com o aviso; a preferência de sincronizar volta igual | ADR-092 |
| 10.46 | Políticas: marcar duas políticas, depois Marcar todas e Desmarcar todas, nos dois cartões; passar o mouse nos selos; aplicar numa conta e Atualizar; modo claro e escuro | O título mostra 2/total, todas e 0; linha marcada destacada; a dica mostra a situação por conta; depois de aplicar, o selo verde aparece; legível nos dois modos | ADR-093 |
| 10.9 | Tela e papel de parede, elevado: imagem do cadastro ainda não baixada → "Baixar e ver a imagem"; trocar o estilo entre os quatro; depois "Escolher arquivo…" com um PNG local | Prévia aparece só depois de conferida, sem nenhuma conta alterada (situação das contas igual); o desenho muda com o estilo; a legenda mostra dimensões, tipo e tamanho; o arquivo escolhido aparece na prévia | ADR-038 |
| 10.10 | Tela e papel de parede: marcar a conta que roda o Bench e Aplicar; sair e entrar; tentar trocar; Desfazer. Depois, em Mouse e teclado, marcar a mesma conta e Aplicar | Lista mostra "(você)"; a confirmação avisa; papel do Grupo no logon, sem trocar; Desfazer devolve o dela. Mouse e teclado: recusada ("É a conta que está rodando o Bench") | ADR-039 |
| 10.11 | Monitores, elevado, notebook + monitor externo: mudar resolução e frequência de cada um; Manter | Cada cartão só lista o que o monitor aceita; muda na hora; Manter mantém | ADR-041 |
| 10.12 | Monitores: externo em Retrato e escala 150% no notebook; Aplicar e não responder | Volta sozinho em 15 s para como estava (resolução, orientação e escala) | ADR-041 |
| 10.13 | Monitores com dois externos (notebook fechado ou desktop); tirar um cabo e Atualizar; aplicar no que saiu | Dois cartões, depois um; aplicar no que saiu é recusado ("não está mais conectado") | ADR-041 |
| 10.14 | Tela e papel de parede: Modo do Windows = Escuro, marcar `Teste01` e a conta que roda o Bench, Aplicar; entrar em `Teste01` | Confirmação cita o modo; `Teste01` entra no escuro com o papel do Grupo e consegue trocar o modo; a conta do Bench recebe só o papel de parede | ADR-044 |
| 10.15 | Mouse e teclado: Personalizado, cor rosa, tamanho 6, marcar `Teste01`, Aplicar; entrar em `Teste01` | `%ProgramData%\ITC\Bench\cursores\rosa\` com 11 `.cur` e ACL de leitura para Usuários; ponteiro rosa no tamanho 6; ocupado igual ao do Windows; Desfazer volta ao branco | ADR-046 |

### 11. Limpeza, Registro e varreduras finais

| # | Ação | Esperado | Origem |
|---|---|---|---|
| 11.1 | Limpeza com prévia; junction em `Temp` de `Teste01` apontando para fora | Prévia com números; nada fora apagado | 13/V6 |
| 11.2 | Registro e Exportar | Arquivo sem nome de máquina, contas nem caminho de perfil | 13/V8 |
| 11.3 | Ajuda com busca em todas as telas; índice, seções e "Abrir esta tela"; "Ver toda a ajuda" no "?" de Contas | Resultados e "?" em toda tela; a busca filtra o índice; passos numerados; abre a tela certa; o popup leva à ajuda de Contas | 13/V9, ADR-038 |
| 11.5 | Configurações › Aparência do Bench: Escuro; fechar e abrir o Bench; voltar para Claro | Troca na hora em todas as telas; abre no escuro já na tela Entrar; `%LOCALAPPDATA%\ITC\Bench\preferencias.json` com `"modo"`; sem senha nem dado de cadastro no arquivo | ADR-037 |
| 11.6 | Limpeza de contas, elevado: `Teste01` com arquivos em Downloads, Documentos e Área de Trabalho, cache do Edge e um programa em `AppData\Local\Programs`; Calcular contas | Tamanhos por categoria; Suporte, Gestão, Administrador nativo, a conta do técnico e conta com sessão aparecem sem caixa de marcar, com o motivo | ADR-042 |
| 11.7 | Marcar `Teste01`, Limpar contas, confirmar duas vezes; entrar em `Teste01` | Pastas vazias (com nome em português); papel de parede e políticas iguais; favoritos e senhas do Edge ficam; conta continua padrão | ADR-042 |
| 11.8 | Junction em `Downloads` de `Teste01` apontando para outra pasta com arquivo; Limpar contas | A junction some, o arquivo de destino fica | ADR-042 |
| 11.9 | Renomear para `<código de uma unidade>-EST01` (também uma unidade sem número, como `INESQ-EST01`) na Identificação, reiniciar, abrir o Bench sem unidade gravada e entrar online | Configurações mostra a unidade do nome e o aviso "identificada pelo nome do computador"; o Wi-Fi é só dessa unidade; escolher bancada fica valendo na sessão | ADR-048, ADR-055 |
| 11.4 | `findstr /s /i` pelos marcadores no `bench.log` (todos os rotacionados), em `%TEMP%`, `protegido\` e na pasta do serviço do RustDesk | Nenhuma senha; sem SSID, host, SID, nome de conta ou caminho de perfil no log | 07/V8, 08/V8, 09/V10, 10/V10, 11/V12, 12/V11 |

### 13. Atualização automática (Módulo 16)

Com a API publicando uma versão de teste maior que a instalada (`docs/BUILD.md`, "Publicar uma
versão"), assinada com a chave principal real, e o notebook já preparado nos passos anteriores.

| # | Passo | Esperado | Origem |
|---|---|---|---|
| 13.1 | Entrar online pelo túnel | Faixa com a versão e as notas; `protegido\atualizacao\setup-<hash>.exe` | 16/V9 |
| 13.2 | "Instalar ao fechar" e fechar | UAC não aparece de novo; o instalador espera o Bench sair; ao abrir, versão nova no rodapé e em Aplicativos | 16/V9 |
| 13.3 | Conferir `ApiUrl`, login offline e `protegido\` | Mantidos | 16/V9 |
| 13.4 | Com retomada pendente (passo 3), confirmar e fechar | Aviso; nada instalado | 16/V10 |
| 13.5 | Usuário comum logado em outra sessão, com o Bench do técnico fechado | Atualização não trava | 16/V11 |
| 13.6 | `minima` acima da instalada | Faixa obrigatória, sem "Agora não" | 16/V12 |
| 13.7 | SmartScreen e UAC no instalador baixado | "Editor desconhecido" (ADR-025) | 15 |
| 13.8 | `findstr /s /i` pelo endereço da API e pelo token no `bench.log` | Nenhum token; endereço só no log do Inno | 16/V13 |

### 12. Rodada em Windows Home e em inglês (se houver máquina)

Repetir 3.1, 5.1, 6.2, 9.1, 10.5 e 11.4.

| # | Esperado | Origem |
|---|---|---|
| 12.1 | Home: políticas com aviso de edição; Store só no Pro | 11/V9, 12/V8, 13/V10 |
| 12.2 | Inglês: grupos por SID, mesmas situações | 07/V6, 08/V7, 09/V9, 10/V8, 11/V10, 12/V9, 13/V10 |
| 12.3 | Home: Contas › Encerrar sessões… numa conta aberta pela troca rápida de usuário encerra a sessão, sem "Falha do PowerShell" | ADR-049 |
| 12.5 | Contas › Criar conta e contas por turno (Identificação): a conta nova já aparece com perfil em `C:\Users`; Aparência e Políticas aceitam a conta sem ninguém ter entrado nela | ADR-050 |
| 12.6 | Contas › Criar conta e entrar nela pela primeira vez: vai direto para a área de trabalho, sem a animação "Olá" e sem a tela de privacidade | ADR-051, ADR-054 |
| 12.7 | Proteção do login: tabela com cmd e PowerShell "original"; Proteger (azul) protege e vira Desproteger (vermelho); resumo fica verde; botões de ataque desativados | ADR-052 |
| 12.8 | Energia: tudo em "Nunca" ao abrir, "Agora" e padrão embaixo de cada campo; Aplicar grava só o diferente e o Windows mostra "Nunca" em Configurações › Energia | ADR-053 |

**Registro parcial, 14/11/2026 (Windows 11 Home Single Language 25H2, VirtualBox, `uv run`, não
o instalador do CI):** antes do ADR-049, 12.3 falhava com "Falha do PowerShell (código 1)"
porque o `logoff.exe` não existe no Home. Depois da correção, o trecho que acha as sessões
respondeu `propria` para a conta que roda o Bench e `sem_sessao` para as demais (só leitura).
O encerramento de uma sessão real e o 12.1 ainda estão pendentes.

## Resultados registrados

### 10/11/2026 — Acesso remoto (RustDesk 1.5.1 e AnyDesk), em desenvolvimento

Condição: máquina de desenvolvimento do responsável, Windows 11 pt-BR, Bench **0.17.1** da branch
`feat/rustdesk-servidor-api` rodado por `uv run` **elevado** (não o instalador do CI). Vale como
prova das correções dos ADR-030 a 032; a rodada com o instalador continua pendente.

| # | Resultado | Evidência |
|---|---|---|
| 7.2a | **Passou.** "Servidor da API" preenchido na tela do RustDesk (Rede › Servidor ID/Relay) | `RustDesk2.toml` do serviço com `api-server` de 26 caracteres, começando por `ht` |
| 7.2b | **Passou.** Conexão de outro computador com a senha do cadastro | `bench.log`: "Senha permanente do RustDesk (ADR-031) … código 0" e "RustDesk: reconfigurado"; `RustDesk.toml` com `password` começando por `01` |
| 7.2c | **Passou.** Instalar com o RustDesk desinstalado antes, sem "não respondeu a tempo" | Serviço `RustDesk` Running e automático depois do Instalar |
| 09/V3 (download) | **Passou** depois de trocar o `Link` da linha AnyDesk em Instaladores | O Link anterior era recusado (HTTP), também com o User-Agent novo |

### 11/11/2026 — Proteção do login e Políticas, em desenvolvimento

Condição: a mesma máquina, Bench **0.19.0** da branch `feat/politicas-marcar-desativar-todas`
por `uv run` elevado.

| # | Resultado | Evidência |
|---|---|---|
| 10.1 (proteger) | **Passou** depois do ADR-035 | Antes: `setowner_5` e dono Administradores; depois: `utilman.exe` e `sethc.exe` com dono `NT SERVICE\TrustedInstaller` e `Deny SYSTEM ExecuteFile` (`Get-Acl`) |
| 9.2 (conta do Bench) | **Passou** | Políticas aplicadas na conta que roda o Bench: "Feito." no registro da tela (ADR-034) |
| 9.8 (marcar e desativar todas) | **Passou** (aprovado pelo responsável) | Marcar todas → Aplicar numa conta de teste; depois, com as caixas desmarcadas, Desativar todas (ADR-033) |

Observado: o atalho Shift 5x continua aparecendo na tela de bloqueio porque ele é uma
configuração à parte da proteção do `sethc.exe` (`StickyKeys` em 510 no `.DEFAULT` e na conta).
Desliga-se em Proteção do login (tela de login) e em Mouse e teclado (por conta), como manda o
ADR-022; a proteção impede o `sethc.exe` de rodar como SYSTEM, não a janela do atalho.

Antes das correções, na mesma máquina: o arquivo não era aceito como meio da senha (3 tentativas,
"a senha não foi cifrada; linha removida"); o MSI 1.5.1 instalava sem criar o serviço
(eventos 7045, 7009 e 7000 do Service Control Manager); o download do AnyDesk dava 403 ao
User-Agent padrão do urllib.

**Registro, 16/11/2026 (Windows 11 Home Single Language, Inspiron 5423, `uv run` elevado pelo
UAC, branch `feat/windows-home-contas`, não o instalador do CI):** `test_papel_de_parede` 22
passaram elevado. 12.5 em parte: Contas › Criar conta (`TesteBench01`) saiu com perfil
(`ProfileList` e `NTUSER.DAT`) sem entrar; conta e perfil excluídos depois. 12.6 em parte:
`EnableFirstLogonAnimation` = 0 no HKLM (fica gravado). 12.7: os 9 programas "original";
Proteger e Desproteger conferidos pela leitura; voltou a "não protegido". 12.8: os 8 valores em
"Nunca" conferidos pela leitura do Windows; valores de antes restaurados. Pendentes: 12.3, 12.5
com contas por turno e o primeiro logon visual do 12.6.
Depois, no mesmo dia, pelo responsável: 12.5 com conta por turno (sufixo) na Identificação:
"criado", sem aviso de perfil; pasta em `C:\Users` e entrada em `ProfileList` conferidas.
12.3: `DESKTOP-104LH4L-jjh` aberta pela troca rápida (sessão 8) e encerrada pelo Bench às 14:46
("encerrar sessão …: ok (1 sessão(ões))"); conferência elevada depois: a sessão não existe mais.
Antes, no mesmo dia, mais três contas encerradas com "ok". Sem "Falha do PowerShell".
12.6, depois do primeiro logon da `DESKTOP-104LH4L-jjh`: sem animação, mas a tela de
privacidade apareceu; corrigido pelo ADR-054. Conta `TesteBench02` criada elevada: os 6 valores
de privacidade e a animação gravados; conta excluída. Falta repetir o primeiro logon visual.
12.6 completo (responsável, 16/11/2026): conta nova entrou direto na área de trabalho, sem animação e sem a tela de privacidade.
