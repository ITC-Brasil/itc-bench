# PROGRESS — ITC Bench

## ESTADO ATUAL

- **30/12/2026: branch `docs/deploy-key-restrita`, saindo da `develop` (`4bb7c9f`).** Só
  documentação e um comentário no `api-deploy.yml`: a chave SSH do deploy da API agora executa um
  comando fixo no glpi-srv, e o bloco `REMOTE` do workflow é ignorado; mudar os passos do deploy
  exige alterar também o comando no servidor (`docs/api/DEPLOY.md`). `DEPLOY_HOST` e
  `DEPLOY_KNOWN_HOSTS` trocados no mesmo dia. Deploy manual depois da mudança passou, com health
  check ok no commit `19b24fb` da `main`. Sem ADR: ajuste operacional, sem mudança no ADR-012.
  Próximo passo: o responsável revisa e mescla o PR na `develop`; vai para a `main` com a próxima
  versão. A Release `v0.23.0` continua em rascunho (publicar fica com o responsável).
- **10/12/2026: branch `chore/versao-0.23.0`, saindo da `develop`.** Versão **0.23.0** no
  código e no README, para o release com topo padrão no Início (ADR-086), animações (ADR-087),
  padrão de mensagens e erros (ADR-088, 089), Desinstalar no Acesso remoto (ADR-090), tela Notas
  (ADR-091), dos ITC-Brasil/itc-bench#129 a #131, e Configurações e Políticas em cartões
  (ADR-092, 093) do ITC-Brasil/itc-bench#133. API: fastapi 0.165.1, pydantic-settings 2.16.4 e
  uvicorn 0.55.0 (#135 a #137). Depois: PR `develop` → `main`, tag `v0.23.0`, conferir o
  rascunho da Release (publicar fica com o responsável) e apagar a branch.
- **05/12/2026: branch `feat/tema-chave`, saindo da `develop`.** Configurações numa coluna de
  cartões (aviso Usar/Manter da unidade, Esta máquina, Aparência com Escuro/Claro/Sistema,
  Sincronização com a chave Sincronizar automaticamente) e o Cadastro central em subpágina; lista de Políticas em cartão com selos de escopo e situação (ADR-093, roteiro 10.46) (ADR-092,
  roteiro 10.45). As branches 129–131 já estão na `develop` e na `main`. Próximo passo: o
  responsável testa; depois PR para `develop`.
- **04/12/2026: branch `feat/padrao-mensagens`, saindo de `feat/animacoes`.** Mensagens, topo e
  leitura num padrão só (ADR-088): sucesso, aviso e erro no canto (erro só sai pelo Fechar),
  confirmação com a ação no botão e Cancelar como padrão (`ui/mensagens.py`); "Lido às" e
  Atualizar no topo de toda tela que lê; "Lendo…" com esqueleto na primeira leitura; leitura em
  fila ao entrar (`ui/leitura.py`). Roteiro 10.41. Erros com o que fazer (ADR-089, `nucleo/erros.py`): a frase crua do
  Windows vai para "Ver detalhes"; roteiro 10.42. Políticas: título e botões próprios em cada
  lista ("Marcar todas as contas", "Marcar todas as políticas"). Acesso remoto: botão Desinstalar nos três cartões,
  com limpeza da configuração (ADR-090, roteiro 10.43). Tela Notas (ADR-091, roteiro
  10.44): quadro Pendente/Fazendo/Feito gravado só neste PC, com notas do técnico e cartões
  automáticos (Início, Configuração, reinício, Acesso remoto, Programas). Energia redesenhada:
  ícone e explicação em cada ajuste, campo que vai mudar com borda, hibernação em cartão com
  selo Ligada/Desligada. Acesso remoto redesenhado: cartão com ícone, selo de situação, dados
  lado a lado, ID em destaque e Últimas ações só depois da primeira ação. Próximo passo: o responsável testa; depois
  PR das três branches (`feat/inicio-topo-padrao`, `feat/animacoes`, esta) para `develop`.
- **03/12/2026: branch `feat/animacoes`, saindo de `feat/inicio-topo-padrao`.** Animações curtas
  (ADR-087): troca de tela suave e anéis e barras do Início crescendo, desligadas com "Efeitos de
  animação" do Windows desligado. Roteiro 10.40. Próximo passo: o responsável testa; depois
  indicador de leitura e aviso de resultado.
- **03/12/2026: branch `feat/inicio-topo-padrao`, saindo da `develop`.** O Início passa a usar o
  topo padrão das telas (ADR-086): trilha, título, "Lido às", Atualizar e o "?" de 20 px.
  Roteiro 10.39. Próximo passo: conferir na máquina e PR para `develop`.
- **03/12/2026: branch `feat/marcar-todos`, saindo da `develop`.** **Marcar todos** e
  **Desmarcar todos** em toda lista com caixas de marcar (ADR-085, `ui/marcar.py`): Aparência,
  Encerrar sessões, Identificação, Inicialização, Limpeza, Programas, Remover programas e Wi-Fi.
  Só o que dá para marcar com o mouse; nada no Windows. Roteiro 10.38. Próximo passo: roteiro 10.38 na
  máquina real.
- **03/12/2026: branch `fix/papel-estilo-politica`, saindo da `develop`.** `WallpaperStyle` do papel
  de parede na escala da política do Windows (ADR-084, `Desktop.admx`), com a lista e a ordem das
  Configurações: Preencher 4, Ajustar 3, Ampliar 2, Lado a lado 1, Centralizar 0, Estender 5 (antes
  10/6/22/0, escala de `Control Panel\Desktop`; Ampliar e Lado a lado novos). Contas aplicadas
  antes precisam de Aplicar de novo. Roteiro 10.37. Próximo passo: roteiro na máquina real.
- **23/11/2026: branch `feat/organizar-icones`, saindo da `develop`; entra na v0.22.0 refeita.** Caixa **Organizar os
  ícones da Área de Trabalho** (marcada) na Limpeza de contas e na Manutenção, etapa 1
  (ADR-083): liga Organizar automaticamente e Alinhar à grade nas contas limpas. Roteiro 10.36.
- **23/11/2026: branch `fix/inicializacao-hive-repetido`, saindo da `develop`; entra na v0.22.0 refeita (rascunho e tag anteriores apagados, decisão do responsável).** No notebook
  BSBIA04, o Desligar da Inicialização (0.22.0) desligava só um item por conta sem sessão a cada
  clique (`conta_em_uso` no resto): o trecho carregava de novo o `NTUSER.DAT` que já tinha
  carregado. Agora reaproveita o hive na mesma execução. Teste no PowerShell cobre o caso.
  Na mesma branch: tela **Wi-Fi com seletor de Perfil** (ADR-079), coluna Para e perfil no
  modelo; roteiro 10.33.
  E a **etapa 5. Desligar inicialização de apps não necessários da Manutenção** (ADR-080): encerra as outras sessões e desliga
  os sem função em todas as contas, respeitando os mantidos; roteiro 10.34.
  Manutenção **só nas contas Suporte, Gestão e Administrador** (ADR-082) e **encerra as outras contas antes de tudo**
  (ADR-081); conta logada pode ser marcada na limpeza; roteiro 10.35.
- **23/11/2026: branch `feat/modelo-usar-sempre`, saindo da `develop` (`d249e98`).** Importar
  modelo com **Usar sempre nesta máquina** (ADR-078): copia para a pasta indicada e passa a
  carregar ao abrir; **Parar de usar** tira as cópias. A v0.22.0 ainda não
  publicada é refeita com isto (rascunho e tag antigos apagados, decisão do responsável).
- **23/11/2026: branch `chore/bump-0.22.0`, saindo da `develop` (`dacfd44`).** Versão
  **0.22.0** no código e no README, para o release com Diagnóstico › Inicialização (ADR-075),
  Sistema › Importar configurações (ADR-076) e perfil na tela Programas (ADR-077), do
  ITC-Brasil/itc-bench#111. Depois: PR `develop` → `main`, tag `v0.22.0`, conferir o rascunho
  da Release (publicar fica com o responsável) e apagar a branch. Sem mudança na API.
- **23/11/2026: `feat/inicializacao` na `develop` pelo ITC-Brasil/itc-bench#111 (`dacfd44`).**
  Tela nova **Diagnóstico › Inicialização** (ADR-075): vê o que abre com o Windows em todas as
  contas (Run, pasta Inicializar, apps da Loja, tarefas de logon), serviços de terceiros e o
  tempo de boot; desliga os marcados do jeito do Gerenciador de Tarefas, com recomendados já
  marcados e essenciais (acesso remoto, GLPI, antivírus, áudio, Bench) travados. Próximo passo:
  conferir na tela, roteiro 10.30 como administrador, PR para `develop`.
  Na mesma branch, **Sistema › Importar configurações** (ADR-076): salva as marcações das telas
  (perfil e etapas, turnos, redes, programas para remover e já removidos, políticas,
  inicialização) num `.itcbench` e carrega em outra máquina pelo arquivo ou pela pasta
  `%ProgramData%\ITC\Bench\modelos`; só marca, não aplica. Roteiro 10.31.
  Tela Programas com seletor de **Perfil** (ADR-077: no projeto da máquina, só os programas do
  perfil, a mesma regra da etapa 6), e Programas também no modelo. Grupo Sistema na ordem
  Configurações, Registro, Importar configurações, Ajuda. Desligar em contas sem sessão
  corrigido (chaves fechadas antes do unload; sobras `ITCBench_*` descarregadas ao começar).
- **19/11/2026 (noite): branch `chore/bump-0.21.0`, saindo da `develop` (`28155e5`).** Versão
  **0.21.0** no código e no README, para o release com a nova tela Início (#107) e os programas
  por projeto (#108); os instaladores de teste dos PRs saíram como 0.20.0, por isso número novo.
  **Release parado** até existir a coluna `Perfis` (SingleLineText) em Instaladores no NocoDB:
  sem ela, a API nova faria a sincronização parar (`instaladores:http_400`). Depois: PR
  `develop` → `main`, tag `v0.21.0`, publicar e apagar as branches dos PRs #107 e #108. O
  rascunho da v0.20.0 continua sem publicar (decisão do responsável). Lista completa de
  pendências em `PENDENCIAS.md`, fora do repositório.
- **19/11/2026 (noite): `feat/programas-por-projeto` na `develop` pelo ITC-Brasil/itc-bench#108
  (`28155e5`).** Programas por projeto e perfil, como o Wi-Fi (ADR-074, TA-ADR-042): a API manda
  `projeto` e `perfis` em todo instalador (sigla ou perfil desconhecido descarta a linha); a
  etapa 6 da Configuração instala só os gerais e os do projeto da unidade que valem para o
  perfil (e some sem nenhum); a tela Programas abre em "Projeto desta máquina", com "Todos os
  projetos" e a coluna Para. Doc em `docs/modules/programas-por-projeto.md`, roteiro 8.8f e
  10.29, auditoria em `docs/security/2026-11-19-programas-por-projeto.md`.
  **Pendente no NocoDB:** criar a coluna `Perfis` (SingleLineText) em Instaladores.
  Release na entrada acima (0.21.0).
- **19/11/2026 (noite): `feat/inicio-visual` na `develop` pelo ITC-Brasil/itc-bench#107
  (`e28c1f8`).** Nova tela Início (ADR-073), pelo design aprovado: grade de 4 colunas iguais, cartão
  Máquina com desenho do notebook, Configuração com anel, indicadores de Disco, Bateria,
  Processador e Memória (dados novos no `ler.ps1`), Alertas com ícone e botão da tela que
  resolve, Último diagnóstico e Ações rápidas. Cores novas na `Paleta` (`anel`, `ok_fundo`,
  `err_fundo`). Doc em `docs/modules/inicio-visual.md`, roteiro 3.6a a 3.6c, auditoria em
  `docs/security/2026-11-19-inicio-visual.md`, capturas em `.conversa/`.
  A **v0.20.0** (ADR-071, ADR-072) está na `main` (`9988e3c`) com a tag criada; o rascunho da
  Release está conferido e espera o responsável publicar. Instalador de teste do #107 testado
  pelo responsável. Também: saúde da bateria e ciclos pelo `powercfg`, Windows 10 ou 11 pelo
  build e leitura automática da Configuração (roteiro 3.6a a 3.6d).
- **19/11/2026 (fim da tarde): branch `feat/preparacao-contas-rodar`, saindo da `develop`
  (`f4450ca`), sem commit.** Configuração e Manutenção (ADR-071): o Rodar usa as etapas
  marcadas na hora do clique (bug: a desmarcada depois de ler rodava) e não exige mais "Ler
  situação"; a confirmação lista as contas marcadas; o painel vira "Contas locais", com todas
  as contas locais e as bloqueadas em cinza com o motivo (regras do ADR-021 sem mudança);
  Marcar todas / Desmarcar todas, Atualizar e Encerrar sessões… (o mesmo da tela Contas).
  ADR-072: Suporte, Gestão e Administrador nativo nunca aparecem no painel; a conta do Bench e
  a logada continuam bloqueadas (liberar a logada fica para depois). **Versão 0.20.0** no
  código e no README (bump; a última publicada é a v0.18.0).
  Doc em `docs/modules/preparacao-contas-rodar.md`, roteiro 10.25 a 10.28, auditoria em
  `docs/security/2026-11-19-preparacao-contas-rodar.md`. Capturas em `.conversa/`.
  Entrou pelo ITC-Brasil/itc-bench#105 (`develop`) e pelo release ITC-Brasil/itc-bench#106
  (`main` `9988e3c`, tag `v0.20.0`). Falta: publicar o rascunho da Release e o roteiro 10.25 a
  10.28 em máquina real.
- **19/11/2026 (tarde): nenhuma branch de código em andamento.** `main` (`33f4ce7`) com o código
  atual; a `develop` tem a mais só documentação (`PROGRESS.md`). Entraram na `develop` o ITC-Brasil/itc-bench#99 (TA-ADR-041,
  Projetos e Perfis falham sozinhas, campo `avisos`) e o ITC-Brasil/itc-bench#100 (ADR-070,
  tabela e Ids das linhas descartadas no aviso e no log), e na `main` o release
  ITC-Brasil/itc-bench#101. O `api-deploy` publicou a API (health check ok no commit `33f4ce7`).
  As branches `feat/tabelas-opcionais` e `feat/descartados-ids` foram apagadas (regra nova do
  responsável: apagar as `feat/...` depois de cada release `develop` → `main`). Versão do Bench
  ainda **0.19.0**, sem bump e sem tag: o ADR-070 só chega às máquinas com versão nova (decisão
  do responsável).
  **Pendente com o responsável:**
  - confirmar se o id de Projetos no `api/.env` foi corrigido;
  - conferir o `Nome` dos perfis (vazio em 18/11; o Bench mostra o código);
  - checks obrigatórios na `main` e na `develop`: hoje nenhuma das duas tem proteção, e o #101
    entrou antes de o CI terminar (proposta com o chat de planejamento);
  - bump e tag do Bench;
  - Bench mostrar os `avisos` da API (fora de escopo por enquanto).
  **Próximo passo:** o responsável decidir a proposta de checks obrigatórios; com a liberação,
  ADR e PR dos workflows para a `develop`.
  **Resolvido em 19/11:** as 15 linhas descartadas no NocoDB (perfil `coordenacao` inativo,
  WiFi Id 5 e 34, papéis de parede Id 8, 12, 19 e 20 sem `Link`) foram corrigidas pelo
  responsável.
- **19/11/2026: branch `feat/tabelas-opcionais`, saindo da `develop`.**
  Projetos e Perfis falham sozinhas: erro numa delas não para a sincronização; a API segue sem
  a tabela e manda `avisos` (`projetos:http_404`) no `GET /v1/bench/cadastros` (TA-ADR-041). A
  busca da tabela pelo nome foi descartada pelo responsável: o id vem só do `api/.env`. API:
  290 testes no container. Auditoria em `docs/security/2026-11-19-tabelas-opcionais.md`.
  Entrou pelo ITC-Brasil/itc-bench#99 (ver a entrada acima).
- **18/11/2026 (noite): branch `feat/descartados-ids`, saindo da `develop`.** O aviso de linhas
  ignoradas pela API mostra a tabela e os Ids ("WiFi: Id 12, 37"), e o mesmo resumo vai ao log
  do Bench (ADR-070). Antes só o total, e o texto citava só "sem nome ou unidade inexistente".
  A API não muda. Entrou pelo ITC-Brasil/itc-bench#100 (ver a entrada acima).
- **18/11/2026 (fim do dia): branch `feat/motivo-cadastros`, saindo da `develop`.** A
  `feat/sem-tabelas` (PR #93) e a `feat/com-tabelas` (PR #95) já estão na `develop` e na
  `main` (PRs #94 e #96; API publicada). Depois do deploy das tabelas Projetos e Perfis, a
  sincronização ficou em `cadastros_indisponivel`. Esta branch faz a API mandar ao Bench o
  motivo (tabela e erro, TA-ADR-040), mostrado em Configurações e no log.
  **Pendente com o responsável:** achar a causa (coluna faltando ou id errado no
  `api/.env`); preencher `Nome` dos perfis; links dos papéis de parede; versão do MCPR;
  release do Bench novo só depois de a sincronização voltar. USB por `USBSTOR`; senha da
  Suporte/Gestão quando vazia; Wi-Fi pela unidade, vários projetos por perfil e perfil
  padrão vazio.
- **18/11/2026: branch `feat/sem-tabelas`, saindo da `develop`.** Só o que não depende de
  tabela nova no NocoDB nem de variável no servidor, para subir antes: etapas da Preparação
  numeradas (ADR-056), Remover programas só com os removíveis (ADR-058), Windows Terminal e
  PowerShell ISE na etapa de pré-instalados (ADR-061), código de unidade só de letras até 15
  (ADR-055 revisado, para `ITCBRASIL`) e Office de fábrica na mesma etapa (ADR-063). O resto
  (Projetos, papel por projeto, Perfis pelo NocoDB, Configuração/Manutenção, Wi-Fi por projeto)
  fica na `feat/com-tabelas`, por cima desta. Também aqui: **MCPR fora da lista de Programas**
  (ADR-066), primeiro passo da remoção assistida do McAfee. E **Unidades sem Cidade e
  TagGLPI** (ADR-067, TA-ADR-039): apagar as colunas só depois de publicar a API. E a
  **remoção assistida do McAfee** (ADR-068): botão Remover McAfee com o MCPR em Remover
  programas; a etapa Remover pré-instalados avisa e segue. A linha `MCPR` precisa ficar ativa. E a **conta
  Gestão igual à Suporte** (ADR-069, provisório): linhas `Conta Gestão` em Servidores,
  botão Aplicar conta Gestão e a etapa Contas aplica a que faltar.
- **16/11/2026 (tarde): branch `feat/unidades-sem-numero`, saindo da `develop`.** Unidades sem
  número no código, MOBILITY e INESQ (ADR-055): `cadastros.CODIGO_UNIDADE` aceita também só a
  sigla, de 2 a 8 letras, para a identificação pelo nome do computador (`INESQ-EST03` → `INESQ`).
  Ajuda de Configurações e Identificação, `BACKEND-SCHEMA.md`, `modules/unidade-pelo-nome.md` e
  roteiro 11.9 atualizados. Ruff, format e mypy limpos; `pytest` 1076 passando, 10 pulados; as
  falhas da rodada completa são de ambiente (caminho longo do temp em `test_instaladores`, que
  passa com temp curto; `test_papel_de_parede`, que exige elevação).
  **Pendente com o responsável:** cadastrar as linhas `MOBILITY` e `INESQ` (Ativo) na tabela
  Unidades do NocoDB, e o Wi-Fi delas em `WiFi.Unidade`; a API e o Bench não mudam para isso.
- **16/11/2026: nenhuma branch em andamento.** `develop` e `main` iguais, versão **0.19.0**,
  sem bump e sem tag (decisão do responsável). A `feat/windows-home-contas` (commit `253978b`)
  entrou na `develop` pelo PR #83 (merge `648a9f8`) e foi levada à `main` pelo PR #84 (merge
  `c29dad1`), com o CI verde (test, build, gitleaks); a branch foi apagada.
  **Próximo passo:** testar com o instalador do CI; bump de versão e tag quando o responsável
  decidir. **Pendente com o responsável:** alternativa por edição para as políticas `usb`,
  `compartilhamento`, `wifidirect` e `store` (roteiro 12.1; ADR próprio).
  Oito entregas na feature: as três de 14/11 abaixo (ADR-049, ADR-050, rolagem das telas) e
  cinco de 16/11:
  - contas criadas pelo Bench sem a animação do primeiro logon (ADR-051; `criar.ps1` grava
    `EnableFirstLogonAnimation` = 0 no HKLM, falha vira aviso);
  - Proteção do login (ADR-052): cmd e PowerShell na detecção, "Restaurar originais" para todos
    os trocados, tela nova (resumo, Proteger azul / Desproteger vermelho, "Em caso de ataque");
  - tela Energia como "Editar configurações do plano" do Windows, "Nunca" por padrão (ADR-053);
  - aba Ajuda revisada contra o código de todas as telas (estava desatualizada; inclui Monitores
    e Atualização);
  - contas novas sem a tela de privacidade do primeiro logon: localização sim, o resto não
    (ADR-054; valores fixos da máquina no `criar.ps1`).
  Ruff, format e mypy limpos; `pytest` 1076 passando, 10 pulados, 1 falha de ambiente conhecida
  (que passa elevado). Doc: `docs/modules/windows-home-contas.md`. Auditoria:
  `docs/security/2026-11-16-windows-home-contas.md` (nada crítico ou alto).
  Máquina real (Inspiron 5423, Home, 16/11): 12.3, 12.5, 12.7 e 12.8 passaram; 12.6 com os
  valores gravados (animação e privacidade). A máquina voltou ao estado de antes, menos esses
  valores do primeiro logon, que ficam.
  12.6 visual também passou (responsável): direto para a área de trabalho, sem animação e sem a
  tela de privacidade.
- **14/11/2026:** três mudanças.
  3. **Perfil da conta nova sem entrar nela (ADR-050):** Contas › Criar conta e contas por turno
     (Identificação) chamam `CreateProfile` (`nucleo/perfil_conta.py`, ctypes, lista fechada)
     com o SID que o `criar.ps1` agora escreve (`SID|`). Falha não desfaz a conta, vira aviso.
     `servicos/contas.py` (`criar`, `preparar_perfil`), `servicos/contas_turno.py`,
     `conftest.py` (`_sem_criar_perfil`), testes em `test_contas.py` e `test_contas_turno.py`.
     Testado pelo responsável em 14/11/2026 (conta "Ola"): perfil, papel de parede e políticas
     valeram sem entrar.
  1. **Encerrar sessões no Windows Home (ADR-049):** o `logoff.exe` não existe no Home. O
     `recursos/contas/encerrar.ps1` agora só acha as sessões (`SESSAO|n`); o logoff é por
     `WTSLogoffSession` em `nucleo/sessoes.py` (ctypes, lista fechada do `test_invariantes.py`),
     que recusa a sessão 0 e a do Bench. `servicos/contas.py` (`encerrar_sessao`), `conftest.py`
     (`_sem_encerrar_sessao`), testes em `test_contas.py`. Sem `Add-Type` (proibido nos trechos).
  2. **Telas espremidas em resolução baixa:** `ui/janela.py`, `Tela`: o conteúdo de toda tela
     fica numa `QScrollArea` (`rolagemTela`); sem espaço, rola em vez de sobrepor controles
     (visto em 1536x764 numa VM). `ui/tema.py` (fundo transparente), teste em `test_janela.py`.
  Verificado na VM (Windows 11 Home Single Language 25H2): ruff, format e mypy limpos; `pytest`
  1064 passaram, 10 pulados, 1 falha de ambiente (`test_papel_de_parede`, exige elevação);
  `test_invariantes` passa. **Próximo passo:** encerrar uma sessão real no Home
  (roteiro 12.3); branch saindo da `develop` e PR. **Pendente com o responsável:** alternativa
  por edição para as políticas `usb`, `compartilhamento`, `wifidirect` e `store` (roteiro
  12.1; ADR próprio); mapa de edições da tela Início (ficou de fora a pedido).
- **Branch (13/11/2026):** nenhuma em andamento. **13/11/2026:** PR #80 (`feat/monitores-video`) mesclado
  na `develop` pelo responsável (merge `20fd768`; commits `6c56082` e `20cf8a0`, este corrigindo
  o teste que no runner roda como Administrador nativo). CI do PR verde (test, build, gitleaks).
  `develop` à frente da `main`; versão **0.19.0**, sem bump e sem tag. Oito entregas:
  - unidade da máquina pelo código no começo do nome do computador (ADR-048):
    `docs/modules/unidade-pelo-nome.md`, auditoria `docs/security/2026-11-13-unidade-pelo-nome.md`;
  - aparência (ADR-043 a ADR-047): janela maximizada, modo do Windows, ponteiro por
    quadradinhos, colorido e de 1 a 15, aba Papel de parede: `docs/modules/aparencia-ponteiro-modo.md`,
    auditorias `docs/security/2026-11-13-aparencia-ponteiro-modo.md` e
    `docs/security/2026-11-13-ponteiro-colorido.md`;
  - aba Monitores (ADR-041): `docs/modules/monitores.md`, auditoria
    `docs/security/2026-11-13-monitores.md`;
  - Limpeza de contas (ADR-042): `docs/modules/limpeza-contas.md`, auditoria
    `docs/security/2026-11-13-limpeza-contas.md`.
  **Próximo passo:** roteiro 10.11 a 10.15 (dois monitores, modo escuro, ponteiro colorido) e
  11.6 a 11.9 (limpeza de contas numa conta de teste, unidade pelo nome) com o instalador do
  CI; depois PR da `develop` para a `main`, bump de versão e tag (decisão do responsável).
  **Pendências com o responsável:** visibilidade pública do repositório (os ADRs dizem privado);
  proposta de perfis no NocoDB (fora do repositório; vira ADR-049 se aprovada); escopo da
  "Preparação completa" nova citada abaixo.
- **Antes (12/11/2026):** `develop` e `main` iguais, versão **0.19.0**,
  **sem bump e sem tag** (decisão do responsável: não versionar agora).
- **Correção dos testes (#76 na `develop`, #77 na `main`):** o `app-ci` do push na `develop`
  depois do #74 deu código 1 duas vezes com `952 passed`, e a suíte tinha ido de ~3,5 para ~15
  min. Causa: as janelas dos testes ficavam vivas (5.020 widgets depois de `test_janela.py`), e
  cada troca de tema do `test_modo_escuro.py` repintava todas (30 a 50 s por troca).
  `tests/conftest.py`, `_apaga_janelas_do_teste`: espera as tarefas de fundo e apaga as janelas
  ao fim de cada teste. CI do #76: teste em 3 min 23 s, sem código 1. Suíte local de ~21 min
  para 3 min 35 s.
- **Antes, no mesmo dia:** a pedido do responsável, a `feat/modo-escuro` foi mesclada na
  `develop` (#74) e a `develop` levada à `main` (#75); a branch de feature foi apagada. **Versão continua 0.19.0, sem bump e sem tag** (decisão do
  responsável: não versionar agora). Commits: `6cc5e6d` (modo escuro, tema e topo), `29a032d`
  (Ajuda em seções), `5ec6162` (papel de parede) e o de documentação. Entrou:
  - modo escuro escolhido em Configurações e tema do design em todos os controles (ADR-037);
  - botão desativado volta a parecer desativado; texto de Entrar que cortava agora quebra linha;
  - Ajuda em seções: índice por grupo, cartões, passos numerados e "Abrir esta tela" (ADR-038);
  - prévia do papel de parede no estilo escolhido e "Baixar e ver a imagem" (ADR-038);
  - topo das telas com 80 px e "?" redondo no canto direito (ADR-040);
  - papel de parede também na conta que roda o Bench, só pela tela, com aviso (ADR-039;
    Preparação completa e Mouse e teclado continuam recusando).
  Uma mudança na tela Registro (log colorido) foi desfeita a pedido e não entra.
  Doc: `docs/modules/modo-escuro-ajuda-papel.md`. Auditoria:
  `docs/security/2026-11-12-modo-escuro-ajuda-papel.md` (2 baixos corrigidos, 3 informativos).
  Ruff, format e mypy limpos; `pytest` 951 passando, 10 pulados, 2 falhas do ambiente local, as
  mesmas da `develop` (`test_papel_de_parede::test_trecho_aparencia_recusa_valor_e_caminho_fora`,
  que exige elevação; `test_paridade::test_gravacoes_anonimas`, por causa da conta "Teste" desta
  máquina).
  Prompt de entrada para usuário ou agente novo: `PROMPT_ANALISE.md` (citado no `AGENTS.md`).
  **Próximo passo:** roteiro 10.9, 10.10, 11.3 e 11.5 (`docs/testes/maquina-real.md`) com
  `uv run` elevado; depois, a Preparação completa (pedido do responsável, ainda sem escopo
  definido). A tag `v0.19.0` **não será criada**: por decisão do responsável, a próxima tag sai
  com a próxima versão.
- **Antes (11/11/2026):** `develop` e `main` iguais com a versão
  **0.19.0**: PR #68 mesclado na `develop` e levado à `main` pelo #71. Na 0.19.0:
  - Políticas: "Marcar todas"/"Desmarcar todas" e "Desativar todas" (ADR-033);
  - políticas também na conta que está rodando o Bench, com aviso (ADR-034; Aparência e
    Preparação continuam recusando). Os 3 testes com PowerShell real são pulados no runner
    do CI (conta nativa `-500`);
  - Proteção do login: `setowner_5` corrigido ligando SeTakeOwnership/SeRestore só durante os
    passos (ADR-035); **confirmado na máquina real** (dono TrustedInstaller de volta);
  - Contas: filtro "modificáveis"/"não modificáveis", Gestão restrita como a Suporte e
    "Encerrar sessões…" (ADR-036);
  - a revisão da 0.18 (#69, abaixo), que entrou antes na `develop`.
  Máquina real (11/11/2026, `uv run` elevado): 9.2, 9.8 e 10.1 passaram.
  Tag, assinatura e publicação ficam para a próxima versão (`docs/BUILD.md`). O bump 0.18.1 previsto ficou sem efeito: a `main` foi direto
  para a 0.19.0. **Pendente em máquina real com o instalador:** roteiro 5.8, 6.5, 7.2d e 7.2e.
- **Revisão da 0.18 (`fix/revisao-0.18`, #69):** mesclada na `develop` e na `main` (#70) em
  11/11/2026, sem bump de versão; entra na 0.19.0. Conta por turno que já existe
  e é administradora vira ✕ (ADR-029, item 11); senha do RustDesk com mínimo de 14 caracteres,
  recusada antes do `rustdesk.exe` (ADR-031); ADR-029 declara a emenda ao ADR-017; ADR-031
  registra a exposição da senha na auditoria de processos. Pendente: roteiro 6.5, 7.2d e 7.2e
  com o instalador.
- **0.18.0:** na `main` (#66), tag `v0.18.0`; **publicada e assinada pelo responsável**. Antes
  (`chore/versao-0.18.0`): contas por turno (ADR-029, #61/#62) e acesso remoto do RustDesk 1.5.1
  (#63/#64).
- **Na 0.18.0 (PR #63):** acesso remoto acertado na máquina real com o RustDesk 1.5.1:
  - "Servidor da API" pela linha opcional `RustDesk`/`api` (ADR-030);
  - senha por `rustdesk.exe --password`, sem senha no disco (ADR-031; risco aceito) e
    reconhecimento do prefixo `01` (emenda ao ADR-019);
  - serviço criado com `--install-service` se faltar e segundo início se não subir (ADR-032);
  - downloads com User-Agent `ITC-Bench/<versão>` (o AnyDesk dava 403) e código HTTP na tela
    e no log.
- **Testado em desenvolvimento (10/11/2026, `uv run` elevado, RustDesk 1.5.1):** passaram o 7.2a
  (Servidor da API), o 7.2b (conexão de outro computador com a senha do cadastro), o 7.2c
  (Instalar com o RustDesk desinstalado) e o download do AnyDesk depois de trocar o Link no
  cadastro (`docs/testes/maquina-real.md`, "Resultados registrados"). **Pendente:** a mesma
  rodada com o instalador do CI, no roteiro completo antes da 1.0.
- **Cadastro no NocoDB (Servidores):** os papéis do RustDesk precisam ser os do contrato
  (`servidor`, `chave`, `senha`, `api`); o GLPI continua `GLPI Agent`/`servidor`
  (`docs/BACKEND-SCHEMA.md`).
- **Releases de 10/11/2026:** #62 (contas por turno, ADR-029, e pydantic 2.14.3) e #64 (acesso
  remoto), mesclados na `main`. Pendente: criar as contas e reiniciar em máquina real
  (`docs/modules/contas-por-turno.md`).
- **Antes (0.17.1):** `chore/versao-0.17.1`, PR para `develop`: versão 0.17.1 com a correção do papel
  de parede sem SHA256 (`escrever.ps1`, PR #57). A 0.17.0 foi publicada na API (mínima 0.17.0,
  obrigatória). Depois do merge até a `main` (PR #58): tag `v0.17.1`, publicar o rascunho,
  assinar e publicar a versão na API (`docs/BUILD.md`). Até lá, papel de parede só com SHA256.
  Pendente: roteiro 7.7 e 7.8 em máquina real.
- ADR-027 (endereço embutido no instalador de release): responsável cria o environment
  `release` e o secret `BENCH_API_URL` antes da tag. Release do 16 no PR #46 (develop → main).
- **Cloudflare Access (09/11/2026):** aplicação Self-hosted com caminho `v1/bench/` e política
  Bypass/Everyone criada e conferida pelo responsável (`401` da API, sem `Cf-Access-*`). O `403`
  que existia antes impediria o login em todos os notebooks (`docs/api/DEPLOY.md`).
- **Chaves reais (2026-11-09):** `principal.pub` e `reserva.pub` comitadas (SHA-256 começando por
  `deb3807c3797` e `3835c1295c0e`); teste de ida e volta assinado pelo responsável conferido.
- **Feito:** Módulo 16 (atualização automática; ADR-026, TA-ADR-033).
  - API: `bench_versoes` (migração 0007), CLI `app.bench_versao` e rotas `/v1/bench/versao` e
    `/versao/arquivo` com sessão, `Range` e limite por técnico.
  - App: manifesto assinado (ECDSA P-256 pela CNG, chaves principal e reserva no pacote),
    download conferido em `protegido\atualizacao`, faixa e instalação ao fechar por
    `executor.disparar`; recusa versão menor ou igual, Preparação em andamento e retomada.
  - Instalador: sem `AppMutex` (usuário comum criava o nome); só mutex de Administradores conta;
    `/ESPERAPID`; recusa versão menor.
  - CI: atualização N → N+1 por API falsa local no runner, recusas e mutex de usuário comum;
    build de tag exige as chaves públicas comitadas. Versão 0.16.0.
- **Tarefas futuras:**
  - obrigatória bloqueando as telas de ação (hoje só impede adiar);
  - assinatura de código (OV ou Trusted Signing) antes de distribuir em larga escala;
  - senha por máquina para a Suporte (LAPS), no lugar da senha única;
  - exigir `https` no GLPI quando ele tiver certificado (TA-ADR-031);
  - alerta de USB por conta no Início (exige carregar hives);
  - trocar a pasta de deploy no servidor para `itc-bench`;
  - PR no TA trocando o README;
  - teste de borda pelo túnel;
  - corrigir no pendrive o `Sort-Object LocalPort -Unique`, se ele continuar em uso;
  - cadeado por edição no catálogo de políticas, depois do teste em Home/Pro;
  - estado do BitLocker no Diagnóstico (recomendação do ADR-022);
  - tampa e botão de energia (`SUB_BUTTONS`), se a carreta pedir.
- **Pendências externas:** UAC real do 01 e bancada de 04–16 pelo roteiro de máquina real;
  deploy da API do 15 e do 16; release #24.

## Registro

| Data | Módulo | Resumo |
|---|---|---|
| 2026-11-13 | pós-16 — Unidade pelo nome do computador (sem versão) | `cadastros.codigo_do_nome` (antes do primeiro hífen, formato `^[A-Z]{1,6}[0-9]{2}$`), `nome_do_computador` (nome pendente no HKLM) e `unidade_pelo_nome`. Sem unidade gravada e sem escolha do técnico, a janela escolhe a do nome pelo `escolher_unidade` de sempre; Configurações avisa a identificação e a divergência. 13 testes novos; app 1043 passando. ADR-048. Roteiro 11.9. |
| 2026-11-13 | pós-16 — Tamanho do ponteiro de 1 a 15 (sem versão) | Ajuste `ponteiro` com `<cor>_<n>`, `n` de 1 a 15, `CursorSize = n` e `CursorBaseSize = 32 + (n - 1) x 16` para todos os estilos; preto e invertido só com os arquivos do tamanho base. Tela com controle deslizante entre uma seta pequena e uma grande, como no Windows 11. Testes ajustados aos novos ids e 1 novo; app 1030 passando. ADR-047. |
| 2026-11-13 | pós-16 — Ponteiro colorido (sem versão) | `servicos/cursores.py`: recolore os `aero_*.cur` do Windows (BMP 32 bits; branco vira a cor, preto, sombra e transparência ficam) em seis cores fixas, gravados em `%ProgramData%\ITC\Bench\cursores\<cor>\` com a ACL do papel de parede. Ajuste `ponteiro` com `<cor>_<tamanho>`; os cursores são gerados antes de gravar o registro e, se falharem, nenhuma conta muda. `escrever.ps1` só aceita cursores do Windows ou os do Bench. Quadradinho Personalizado com a fileira de cores. 15 testes novos; app 1029 passando. ADR-046. Auditoria: 2 informativos. Roteiro 10.15. |
| 2026-11-13 | pós-16 — Ponteiro por quadradinhos (sem versão) | Tela Mouse e teclado com `ui/ponteiro.py` (`SeletorPonteiro`): quadradinhos Branco, Preto e Invertido desenhados pelo Bench e lista de tamanho, sincronizados com a linha "Ponteiro do mouse"; serviço e trecho sem mudança. Personalizado (cor) fora. 3 testes novos; app 1014 passando. ADR-045. |
| 2026-11-13 | pós-16 — Modo do Windows e ajustes da aba Papel de parede (sem versão) | Aba Papel de parede com "Modo do Windows" (Não mudar, Claro, Escuro): ajuste `modo_windows` em `servicos/aparencia.py` (`AppsUseLightTheme` e `SystemUsesLightTheme` em `Themes\Personalize`), chave na lista fechada do Python e do `comum.ps1`, aplicado nas mesmas contas do papel de parede, menos a que roda o Bench. Na mesma aba, saem a frase e o botão de vídeo repetidos (ficam na aba Monitores) e a prévia encolhe em vez de cobrir a legenda. Dica das colunas da Limpeza de contas por `texto.dica`. 5 testes novos; app 1011 passando. ADR-044. Roteiro 10.14. |
| 2026-11-13 | pós-16 — Janela maximizada (sem versão) | `__main__.py` abre a janela com `showMaximized()`, mantendo a barra de título e a de tarefas; o tamanho de 1180x720 vale ao restaurar. Sem tela cheia. 1 teste novo (`test_abre_maximizada`). ADR-043. |
| 2026-11-13 | pós-16 — Limpeza de contas (sem versão) | Seção "Limpeza de contas" na tela Limpeza (o "zerar aluno" do ADR-023): prévia por conta e por categoria (pastas pessoais; temporários e caches do Windows; cache do Edge, Chrome, Firefox e Teams; `AppData\Local\Programs`) e limpeza de vez com duas confirmações. Fica o registro da conta (papel de parede, políticas, preferências), o tipo de conta, favoritos e senhas, `Packages` e `desktop.ini`. Qualquer conta marcada, menos nativo, Suporte, Gestão, a que roda o Bench e conta com sessão, no Python e no trecho `recursos/limpeza/contas.ps1`. Sem reparse, só números na saída, log sem SID nem nome. 23 casos novos; app 1005 passando. ADR-042. Auditoria: 1 baixo corrigido, 2 informativos. Roteiro 11.6 a 11.8. |
| 2026-11-13 | pós-16 — Monitores (sem versão) | Tela "Tela e papel de parede" com abas Monitores e Papel de parede. `nucleo/video.py` (ctypes do `user32`: `QueryDisplayConfig`, `EnumDisplaySettingsExW`, `ChangeDisplaySettingsExW` com `CDS_TEST` antes, escala pelos tipos não documentados `-3`/`-4`); `servicos/video.py` valida contra a lista do Windows, aplica monitor por monitor e desfaz; `ui/monitores.py` com o desenho dos monitores como no Windows (1 a N, clicável) e 15 s para Manter, senão volta sozinho. A escala vale para a conta que roda o Bench. Testes nunca mudam o monitor real. 30 casos novos; app 982 passando. ADR-041. Auditoria: 2 informativos. Roteiro 10.11 a 10.13. |
| 2026-11-12 | pós-16 — Testes: janelas apagadas ao fim de cada teste | `app-ci` do push na `develop` saiu com código 1 duas vezes com `952 passed`, e a suíte foi de ~3,5 para ~15 min no CI. As janelas criadas nos testes ficavam vivas até o fim (5.020 widgets depois de `test_janela.py`); as trocas de tema do `test_modo_escuro.py` repintavam todas (30 a 50 s cada), e destruí-las no encerramento é a causa provável do código 1. `tests/conftest.py` ganha `_apaga_janelas_do_teste` (espera o `QThreadPool` até 60 s, fecha e apaga as janelas, processa `DeferredDelete`). Suíte local de ~21 min para 3 min 35 s; CI do #76 com teste em 3 min 23 s, sem código 1. Só testes; o app não muda. PRs #76 e #77. |
| 2026-11-12 | pós-16 — Modo escuro, Ajuda em seções, papel de parede e topo (0.19.0, sem tag) | `ui/tema.py` com `Paleta` `CLARO` (design, sem mudança) e `ESCURO` (superfícies do design, `--cy5`, estados clareados), `Fusion` + `QPalette` + folha `qss(paleta)` em todos os controles, seis nomes sem regra estilizados, desativado legível. Configurações › "Aparência do Bench" (Claro/Escuro), em `%LOCALAPPDATA%\ITC\Bench\preferencias.json` (`servicos/preferencias.py`), aplicado antes da tela Entrar. Ajuda com índice por grupo e seções (`blocos`), passos numerados e "Abrir esta tela". Prévia do papel de parede (monitor 16:9 por estilo, conferência e decodificador fixo) e "Baixar e ver a imagem" sem aplicar. Papel de parede também na conta que roda o Bench, só pela tela (`So-Papel` no `comum.ps1`). Entrar quebra linha. 27 casos novos (6 com PowerShell real); app 951 passando. ADR-037 a ADR-040 (topo de 80 px e "?" à direita). Auditoria: 2 baixos corrigidos (caminho do perfil no log, decodificador pelo conteúdo), 3 informativos. Roteiro 10.9, 10.10, 11.3 e 11.5. |
| 2026-11-11 | pós-16 — Contas: filtro e encerrar sessões (0.19.0) | Tela Contas com filtro "Contas modificáveis" (padrão: locais menos nativo, Suporte e Gestão) e "Contas não modificáveis" (o resto, consulta), contagem "N de M". "Encerrar sessões…": lista as contas com sessão aberta, marca e confirma; `contas.encerrar_sessao` pelo trecho fixo `encerrar.ps1` (sessões pelo dono do `explorer.exe`, `logoff.exe` por sessão, recusa a sessão do Bench). **Gestão restrita fixa** (`RESTRITAS`, no Python e no `comum.ps1`): toda ação recusada, nome reservado, fora do lote, não vale como Suporte, não deixa a Preparação pendente. 22 testes novos (4 com PowerShell real), 2 ajustados. ADR-036. Auditoria: 2 informativos. Roteiro 5.8. |
| 2026-11-11 | pós-16 — Proteção do login: dono de volta (0.19.0) | Máquina real: "Proteger" dava `setowner_5` no utilman e no sethc (negação aplicada, dono ficava Administradores), porque o `icacls /setowner` para o TrustedInstaller exige o SeRestore ligado no token herdado. `protecao.alterar` liga SeTakeOwnership/SeRestore antes dos passos e desliga no `finally`; `acl.proteger` passa a desligar depois da segunda tentativa (antes ficava ligado). 4 testes novos, 1 ajustado. ADR-035. Auditoria: 1 baixo corrigido, 1 informativo. Roteiro 10.1. |
| 2026-11-11 | pós-16 — Políticas na conta que roda o Bench (0.19.0) | A conta dona do processo elevado deixa de ser recusada em Políticas e USB: `hive.recusa_alvo`/`hive.aplicar` com `permitir_dono` (padrão falso), e o `comum.ps1` só libera com perfil `politicas` e `ITC_PERMITIR_DONO=1`. Aparência e Preparação continuam recusando; nativo e Suporte também. Aviso na confirmação e na ajuda. 9 testes novos (3 com PowerShell real; pulados quando a conta que roda é a nativa `-500` ou de serviço, como no runner do CI, que pararia em `ERRO|nativo` antes do dono). ADR-034. Auditoria: 1 informativo (risco aceito). Roteiro 9.2 atualizado. |
| 2026-11-11 | pós-16 — Políticas: marcar e desativar todas (0.19.0) | Tela Políticas: botão "Marcar todas"/"Desmarcar todas" (alterna, acompanha a marcação manual, sobrevive a "Atualizar", vale sem admin) e "Desativar todas" (desfaz o catálogo inteiro nos alvos marcados pelo mesmo Desfazer do ADR-021, com confirmação detalhada; sem alvo avisa; USB fora). Tela USB sem mudança. 9 testes novos. ADR-033. Auditoria: 1 informativo. Versão 0.19.0. Máquina real pendente (9.8). |
| 2026-11-10 | Versão 0.18.0 | `__version__` 0.18.0 (README corrigido, ainda dizia 0.16.0). Entram as contas por turno na Identificação (ADR-029) e o acesso remoto do RustDesk 1.5.1 e os downloads (ADR-030 a 032). |
| 2026-11-10 | pós-16 — Código HTTP no download | Download recusado pelo servidor (`HTTPError`) deixa de aparecer como "Sem rede": a tela diz "recusou o pedido (HTTP N)" e manda conferir o Link; o log tem só o Id e o código, sem link nem host. Ajuda da tela Acesso remoto atualizada (serviço do RustDesk, `--password`, download recusado). Auditorias: `2026-11-10-rustdesk-servico.md` e `2026-11-10-download-user-agent.md` (informativos). |
| 2026-11-10 | pós-16 — Download com User-Agent próprio | Máquina real: o download do AnyDesk respondia 403 ao User-Agent padrão do urllib (`Python-urllib/3.x`); com um nome próprio, 200. `instaladores._abrir` passa a mandar `ITC-Bench/<versão>`, mantido no redirecionamento (só https). Vale para todos os downloads de Instaladores. |
| 2026-11-10 | pós-16 — Serviço do RustDesk 1.5.1 | Máquina real: o MSI 1.5.1 não cria o serviço e o primeiro início estoura o tempo do Windows. `_subir_rustdesk`: `--install-service` se o serviço faltar e, se não subir, parar e iniciar uma vez; `Start-Service` com erro vira aviso no `servico.ps1`. ADR-032; roteiro 7.2c. |
| 2026-11-10 | pós-16 — Senha do RustDesk por `--password` | Máquina real: o RustDesk 1.5.1 não cifra a senha posta no `RustDesk.toml` (3 tentativas). Decisão do responsável: `rustdesk.exe --password` pelo trecho fixo `senha.ps1` (senha em `ITC_SENHA`), com o serviço rodando; o Bench não grava mais a senha no disco e confere a forma cifrada (`0` + dígito). Risco aceito: senha na linha de comando do `rustdesk.exe` durante a chamada. ADR-031. Auditoria: 1 baixo (aceito), 1 informativo. Roteiro 7.2b. |
| 2026-11-10 | pós-16 — Senha do RustDesk 1.5.1 | Máquina real: o RustDesk 1.5.1 regrava a senha permanente com prefixo `01` (antes `00`). O Bench só aceitava `00`, dava "não aceitou a senha" e retirava a senha já cifrada. `senha_cifrada` passa a aceitar qualquer versão (`0` + dígito + texto), mantida a conferência de que o texto puro sumiu. Emenda ao ADR-019; roteiro 7.2b. |
| 2026-11-10 | pós-16 — Servidor da API do RustDesk | Linha opcional `RustDesk`/`api` (pública, `https://` com host, sem credencial, query nem fragmento) gravada em `[options] api-server` do `RustDesk2.toml`; sem a linha, o campo fica como estava. Situação "conferida" compara também a API; confirmação mostra o endereço. Duplicada, não pública ou inválida recusa o RustDesk. 12 testes novos. ADR-030. Auditoria: 1 informativo. Máquina real pendente (7.2a). |
| 2026-11-10 | pós-16 — Contas por turno | Seção "Criação de usuários" na Identificação (ADR-029): nome base lido do Windows (o que vale depois de reiniciar), turnos Manhã/Tarde/Noite (`BASE-Manha`...) ou, sem turno, sufixo opcional (`BASE-Sufixo`) ou só `BASE`; prévia automática com ✓/⚠/✕ (20 caracteres, sufixo sem acento nem espaço, já existe); contas Local padrão sem senha por `contas.criar`, uma falha não para as outras; resumo com criados, já existentes e erros; reinício só com duas confirmações. `permitir_nome_computador` só aqui (Python e `criar.ps1`). 34 testes novos, app 846. Auditoria: 3 informativos (riscos aceitos). Criação e reinício reais pendentes (máquina real). |
| 2026-11-09 | pós-16 — SHA256 opcional | Instaladores sem SHA256 valem (ADR-028, TA-ADR-034): download só `https://`, hash calculado no download e guardado no nome `c<chave>.<sha>.<ext>` (chave de Id, Link e Versao), conferido antes de executar; Link ou Versao novos não reaproveitam o cache, e a limpeza apaga o antigo. Com hash, sem mudança; hash inválido recusado. Telas mostram "SHA-256: não cadastrado"; log sem link nem host. API aceita `papel` sem SHA256. Roteiro 7.7 e 7.8. |
| 2026-11-08 | 16 — Atualização automática | API serve a versão (`bench_versoes`, CLI com operador, migração 0007) e o instalador (sessão, `Range` 206, `no-store`, downloads e retomadas contados em separado). Manifesto assinado ECDSA P-256 conferido pela CNG antes de ler o JSON, chaves principal e reserva no pacote, privadas só com o responsável. Download em `protegido\atualizacao` com teto e hash; faixa no alto e instalação ao fechar por `executor.disparar` (fora do Job, hash pelo handle); recusa versão menor ou igual, Preparação em andamento e retomada. Prova no runner: usuário comum cria `Global\ITCBench`; o `AppMutex` saiu e só mutex de Administradores conta; `/ESPERAPID` confere o executável; instalador recusa versão menor. CI: N → N+1 pela API falsa com cinco recusas e mutex alheio. App 47 testes novos, API 268. ADR-026, TA-ADR-033. Auditoria: 1 alto corrigido, 1 baixo e 4 informativos aceitos. UAC, SmartScreen e túnel pendentes (máquina real). |
| 2026-11-08 | 15 — Empacotamento, instalador e CI | PyInstaller `onedir` com `VERSIONINFO`, ícone de 8 tamanhos e OpenSSL fixado no do Python (o `PATH` da máquina de build trazia outro `libcrypto`). Inno Setup 6.7.4 com SHA-256 conferido: pasta fixa `Program Files\ITC\Bench`, endereço da API por `/APIURL=` ou página (`https://`, sem credencial, query ou fragmento, no instalador e no app), `AppMutex` sem matar o Bench, upgrade mantém `protegido\` e `ApiUrl`, desinstalação apaga `protegido\` e a chave HKLM com aviso de que a preparação fica. App empacotado confere pasta, pai e árvore (reparse, dono, ACL), ignora `QT_*`/`QML*`/`PYTHON*`, tira o `PATH` da busca de DLL; `--teste` só leitura e lendo os recursos. `app-build`: varredura do pacote (com o `PYZ`) e da árvore instalada, gitleaks, 37 conferências de instalação/desinstalação no runner, Release em rascunho por tag. Lock da API com hash. App 740 testes, API 246. ADR-025, TA-ADR-032. Auditoria: 1 médio corrigido, 5 informativos. Cenários com GUI, UAC e SmartScreen em máquina real pendentes. |
| 2026-11-07 | 14 — Revisão de segurança e ponta a ponta | Auditoria transversal de app e API com inventário dos 56 itens abertos de 00 a 13 (origem e destino). Corrigidos: `%ProgramData%` e perfis pelo HKLM sem o ambiente do usuário (médio), limite de login conferido e reservado na mesma transação, propriedades MSI que carregam arquivo, dicas e caixas do Qt em texto puro (`ui/texto.py`), `--dev` só leitura também elevado, `certifi`. Testes de invariantes (trechos PS, `ITC_*`, script nunca montado, `winreg`/`ctypes` em lista fechada, SID de Administradores, rich text, rotas da API) e ponta a ponta simulado dos três perfis sem vazar marcador. Roteiro único de máquina real. `pip-audit` no CI. Histórico: conta de dev num doc, mascarada. App 708 testes, API 246. ADR-024, TA-ADR-031. Auditoria: 1 médio e 5 baixos corrigidos, 2 informativos. Roteiro de máquina real pendente (depois do 15). |
| 2026-11-06 | 13 — Preparação completa, Início e Limpeza | Perfis fechados no código (`Unidades.PerfilPadrao` escolhe), motor sem Qt (etapa lida do Windows antes de aplicar, feita pulada, dependência Contas → Políticas/USB/papel/mouse, falha parcial, pausa depois da etapa), 14 etapas sobre os serviços de 07 a 12. Appx da Microsoft por lista fechada (todas as contas e provisionado; recusa sistema, `NonRemovable`, framework). Retomada assistida: `protegido\preparacao.json` com ACL conferida, ids validados, 24 h, 2 reinícios, sem Run/RunOnce. Limpeza de manutenção (temporários por SID, lixeira, WU com serviços devolvidos, WER) com prévia e sem seguir reparse (teste com junction real). Início por CIM sem texto localizado, alertas com atalho e selos. Registro com exportação mascarada. Ajuda consolidada com busca. Contas por turno fora. App 691 testes. ADR-023. Auditoria: 1 médio corrigido (corrida na cadeia do Temp), 5 informativos. Cenários em máquina real pendentes. |
| 2026-11-06 | 12 — Proteção do login e Aparência | Hive do 11 extraído para `servicos/hive.py` sem mudar o 11; perfil `aparencia` com chaves exatas e só `Wallpaper`/`WallpaperStyle` em `Policies\System`. Proteção: `(D;;FX;;;SY)` no utilman/sethc por `takeown`/`icacls`, dono de volta ao TrustedInstaller num `finally`; detecção por `IsOSBinary` + `OriginalFilename` (lista por exe) + IFEO (chave e subchaves) + `SilentProcessExit`, "não lida" sem `CryptSvc`; Shift 5x em `.DEFAULT`; remover depurador e `sfc /scanfile` com confirmação dupla. Papel de parede do cadastro (`Tipo = papel`) em `papel\` com ACL, imagem conferida, política por alvo. Mouse e teclado por alvo em tipo nativo, ACL herdada. Energia por `powercfg` com aliases, leitura só dos números, desfazer pelo padrão do plano, hibernação. Resolução/escala fora (atalho do Windows). App 641 testes, API 242. ADR-022, TA-ADR-030. Auditoria: 6 informativos. Cenários em máquina real pendentes. Revisão do PR #35: qualquer `Debugger` em subchave IFEO conta; troca da imagem no cadastro exige reaplicar. |
| 2026-11-06 | 11 — Políticas e USB | Catálogo fechado no código (CMD, Regedit, Painel, Programas e Recursos, Temas, ponteiros, PowerShell pelo Explorer com legado do Configurador, Store, compartilhamento, Wi-Fi Direct, ICS com desfazer em Manual, armazenamento removível `Deny_All`). Alvo por SID: máquina, Contas futuras (Default User) e contas; perfil fechado carregado em `HKU\ITCBench_<hex>` pelo trecho e sempre descarregado (finally do Python, sobras na próxima operação); Python sem `winreg`; 64 bits. Recusa nativo, Suporte e a conta que roda o Bench. Chave nova com dono Administradores e Usuários leitura; situação com "usuário pode alterar". Sem reaplicação no logon; sobras do Configurador removíveis. USB = Desabilitar/Habilitar, sem cópia. Aviso de edição no lugar de cadeado. App 581 testes. ADR-021. Auditoria: 5 informativos (1 risco aceito). Cenários em máquina real pendentes. |
| 2026-11-06 | 10 — Programas | Lista única em Instaladores (`Tipo` instalador/winget/webapp, `Categoria`, `Identificador`, `Argumentos`, `Deteccao`, `Modo`), validada na API. Instaladores pelo serviço do 09, argumentos um por linha. winget pelo caminho do pacote, assinado pela Microsoft, `--source winget --scope machine`, sem `--force`, situação pelo `export`. Web Apps por `.lnk` no Desktop Público para o Edge (quiosque ou app), ícone com SHA-256 em `icones\` com ACL própria. Remover: MSI por `ProductCode`; `Quiet`/`UninstallString` separadas sem shell só se voltam ao mesmo texto; interpretadores e caminho fora de Program Files/Windows recusados; protegidos com cadeado; Windows Terminal para todos e provisionado; sem limpeza de resíduos. Timeout não mata instalador; lote não inicia o próximo. App 539 testes, API 241. ADR-020, TA-ADR-029. Auditoria: 1 médio corrigido (HKU executado de %WINDIR%), 5 informativos. Cenários em máquina real pendentes. |
| 2026-11-05 | 09 — Acesso remoto | GLPI Agent, RustDesk e AnyDesk pelo executor, com dados de Servidores (`GLPI Agent`/`servidor`, `RustDesk`/`servidor`/`chave`/`senha`, `AnyDesk`/`senha`) e tag opcional de `Unidades.TagGLPI`. Instaladores do cadastro em `protegido\instaladores\` com SHA-256 (download `https` ou arquivo escolhido, hash sobre a cópia, conferido antes de executar), serviço comum para o 10. Senha do AnyDesk pela entrada padrão; do RustDesk pelo `RustDesk.toml` do serviço, cifrada pelo próprio RustDesk e retirada em qualquer falha; `RustDesk2.toml` mesclado. Versão pela primeira sequência numérica; não rebaixa. Polling no lugar do `sleep`. Forçar inventário pelo `/now` local. Log sem senha, chave, host, tag, link ou ID. Tela com ajuda. App 433 testes. ADR-019. Auditoria: 1 médio corrigido, 5 informativos. Cenários em máquina real pendentes. |
| 2026-11-05 | 08 — Identificação e Wi-Fi | Renomear por `Rename-Computer` no executor (`ITC_NOME`), validação NetBIOS em Python e no PS, nome pendente na tela, domínio/Azure AD recusa, reiniciar agora ou depois. Wi-Fi pela `wlanapi.dll` (ctypes): XML por `ElementTree` com SSID em hex, só WPA2, senha vazia/inválida = erro de cadastro, comparação da senha instalada sem sair da função, instalar com cancelamento. Wi-Fi é exceção registrada ao executor único. "Testar conexão" saiu na revisão (a conexão é conferida na carreta). Sem `netsh`, arquivo ou processo no Wi-Fi; log só por `Id`. Telas com ajuda. `Unidades.Codigo` = `<SIGLA><nn>` documentado. App 366 testes. ADR-018. Auditoria: 1 baixo corrigido, 4 informativos. Cenários em máquina real pendentes. |
| 2026-11-05 | 07 — Contas | `servicos/contas.py` + trechos PS (executor, `ITC_*`, `Sensivel`), alvo por SID, grupos pelo SID, sem `wmic`/`net user`. Regras (nativo RID 500, conta Microsoft só leitura, Suporte pelo nome cadastrado e `Suporte`, conta logada, último admin ativo, sessão aberta) em Python e de novo no PS. Conta Suporte de Servidores (`Conta Suporte`/`usuario`/`senha`). Lote: tornar todos admins; remover admin de todos exceto Suporte (inclui a logada). Cópia de pastas fora. Tela Contas com ajuda. App 313 testes. ADR-017. Auditoria: 5 informativos. Ajustes da revisão: Suporte logada pode ser aplicada (com aviso), log só com código. Cenários em máquina real pendentes. |
| 2026-11-04 | 06 — Diagnóstico | App: coletores portados (trechos PS embutidos, regras em Python), executor com cancelamento, contrato 1.3 saneado, fila DPAPI 10/14 dias, telas Coleta e laudo e Histórico, laudo só com `insertText`, paridade com o pendrive sobre gravações anonimizadas (achou 2 defeitos de PS 5.1). API: `/v1/bench/relatorio` e `/historico` com sessão, 30/h por técnico, idempotência por `envio_id`, `0006` reconstrói `diagnosticos`. `itcta_` fora dos notebooks. App 265 testes, API 240. ADR-015, ADR-016, TA-ADR-028. Auditoria: 5 informativos (1 risco aceito). Deploy e bancada pendentes do responsável. |
| 2026-11-04 | 05 — Cadastros | API: `GET /v1/bench/cadastros[?unidade=]` com sessão `itcbs_`, NocoDB lido por token Viewer em `nocodb_cadastros.py` (inativo, sem nome e unidade inexistente descartados), cópia em memória TTL 60 s com uma leitura por vez, cópia defasada até 24 h, `ETag` HMAC e `304`, `503 cadastros_indisponivel`, auditoria `0005` com 12 caracteres da versão. App: cache DPAPI em `protegido\cadastros.dpapi` (só memória sem admin), 7 dias, vencido/corrompido apagado, mantido no logout, filtro pela unidade da máquina em HKLM, sincronização após login/30 min/manual, rodapé com unidade e "sincronizado HH:MM", tela Configurações só leitura com segredos mascarados. `Servidores.Publico` falha fechado. API 221 testes, app 186. ADR-014, TA-ADR-027. Auditoria: 1 baixo corrigido (dica rich text), 4 informativos. Espelho ligado no deploy (decisão do responsável). Deploy e cadastros reais pendentes do responsável. |
| 2026-11-04 | 04 — Login | API: login pelo GLPI v2 (OAuth2 `password`, `/session`, perfil em qualquer entidade), sessão `itcbs_` de 12 h só em SHA-256, limite 5/usuário (HMAC) e 20/IP em 15 min no SQLite, auditoria sem senha, migração `0004`, sobe sem as variáveis novas (login `503`). App: cliente stdlib sem redirecionamento, tela Entrar, bloqueio 15 min, offline 7 dias com scrypt + DPAPI de máquina em `protegido\` (SY/BA), técnico no log. Reset do ACL da árvore passou a pular a pasta protegida (o Windows sobrescrevia a DACL dela). API 194 testes, app 149. ADR-013. Auditoria: 2 médios corrigidos, 4 informativos. Deploy, Cloudflare e login real pendentes do responsável. |
| 2026-11-04 | 03 — Transição | Servidor passou a puxar do itc-bench (apelido `github-itc-bench`); backup com SHA-256 registrado; primeiro `api-deploy` verde sem recriar o container; volume, loopback, saúde e migrações iguais; relatório de teste `200` (um `503 ia_timeout` antes, latência do provedor). `push` em `api/**` de volta no `api-deploy.yml`. Pendentes: borda pelo túnel, pasta de deploy, README do TA; NocoDB desligado vai para o 05. Módulo 03 concluído. |
| 2026-11-03 | 03 — Monorepo | `app/` (programa Windows, `git mv`) + `api/` importada com histórico (filter-repo `--path api/` + `--replace-text`, fonte `0bc5620`, merge por `--allow-unrelated-histories`). Hosts reais do histórico reescritos antes do merge; regex e gitleaks limpos na cópia e na branch. Workflows `app-ci`, `api-ci`, `api-deploy` (manual, environment `producao`, `DEPLOY_DIR`), `gitleaks`; dependabot com `uv`. `docs/api/` com TA-ADRs. Plano 03–16 sem [TA]. App 87 testes, API 151. Auditoria só com informativos. ADR-012. Transição no servidor pendente. |
| 2026-11-03 | 02 — Executor | `executar()`/`powershell()` com lista de argumentos, caminho absoluto pela API, dados em `ITC_*` ou stdin, `Sensivel` mascarado (inclusive no CLIXML), Job Object no timeout, saída `auto` (UTF-8/OEM). Ruff `TID251` + teste de AST contra processo fora do executor. `ui/tarefa.py`. ACL SDDL em `%ProgramData%\ITC` com recusa de reparse e retry com privilégios. 87 testes; auditoria sem achado aberto acima de informativo; achado médio do 01 fechado. ADR-011. |
| 2026-11-03 | 01 — Esqueleto | Python 3.13 + PySide6 6.12 com uv (ADR-010). `src/itc_bench/` com `nucleo/` sem Qt, `ui/`, `recursos/` (Archivo e Inter OFL, 20 ícones, símbolo). UAC/`--dev`/`--teste`, log 1 MiB × 5 com queda para `%LOCALAPPDATA%` sem permissão, janela com 7 grupos e 20 telas vazias com "?". 14 testes; auditoria com 1 achado médio (ACL do ProgramData) planejado no 02. |
| 2026-11-03 | 00 — Kickoff | `.gitignore` em `main`; `develop` criada. `AGENTS.md` canônico, `CLAUDE.md` com `@AGENTS.md`, `PROMPT_CLAUDE_CODE.md`; PRD, TRD, APP-FLOW, UI-UX-BRIEF, BACKEND-SCHEMA (4 tabelas do NocoDB lidas por metadados), IMPLEMENTATION-PLAN (módulos 00–15), DECISIONS (ADR-001 a ADR-008), AUDIT-PROMPT e baseline `docs/security/2026-11-03-modulo-00.md`. Inclui `docs/design/` e `docs/referencia/`. |
