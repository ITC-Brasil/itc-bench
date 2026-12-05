# UI/UX Brief — ITC Bench

Fonte: `docs/design/README.md` e `docs/design/itc-bench-identidade-telas.html` (aprovados em
03/11/2026). Regras gerais de cor e contraste: skill `itc-identidade-visual`.

## Marca

- Símbolo: grade 64, módulo 8, traço 8u. Tela `#008F95` (retângulo 8,10 → 56,44), base
  `#1B1B1B` (barra 4 → 60 em y=52), prompt `›` `#003C3F`.
- Arquivos: `docs/design/simbolo/itc-bench-simbolo.svg` (principal), `-escuro.svg`
  (`#30A5AB`/`#F5F0E8`), `-mono.svg`, `-negativo.svg`, `-16.svg` (≤ 24px: traço 10u, prompt
  recolhido).
- Lockup: "ITC" Archivo 600, 11px, espaçamento .42em, ciano; "Bench" Archivo 800, 36px, -.025em,
  `#1B1B1B`. Mesma montagem do ITC NoteScan e do ITC Tasks.
- `.ico` multi-tamanho (16, 24, 32, 48, 256): pendente, módulo de empacotamento.

## Tokens (do HTML de design)

| Token | Valor | Uso |
|---|---|---|
| `--cy` | `#008F95` | Ciano principal |
| `--cy5` | `#30A5AB` | Ciano sobre escuro, item ativo na barra |
| `--cy9` | `#006C72` | Ícones e texto ciano sobre claro |
| `--cy12` | `#003C3F` | Prompt, texto sobre ciano claro |
| `--cy50` | `#E0F4F5` | Fundo de item selecionado |
| `--ink` | `#1B1B1B` | Texto, barra lateral |
| `--mute` / `--faint` | `#5F594E` / `#8A8378` | Texto secundário |
| `--page` / `--card` / `--well` | `#E9E5DD` / `#FDFBF7` / `#F5F0E8` | Fundos |
| `--line` / `--line2` | `#D8D2C6` / `#EDE8DE` | Bordas |
| `--ok` / `--warn` / `--err` / `--info` | `#1A7F3C` / `#CC7A00` / `#C0392B` / `#1565C0` | Estados |

Tipografia: Archivo (títulos, 400–800), Inter (interface, 400–600). Números e versões com
`tabular-nums`. No Qt, as fontes vão embutidas no app (Módulo 01).

## Ícones

18 ícones de navegação, grade 24, traço 2px, terminação reta, sem preenchimento; um por item do
menu. Desenhados em SVG no HTML de design (`inicio`, `prep`, `id`, `contas`, `wifi`, `remoto`,
`prog`, `remover`, `gpo`, `protecao`, `usb`, `aparencia`, `mouse`, `energia`, `diag`, `hist`,
`limpeza`, `registro`, `ajuda`, `config`). Extrair para arquivos no Módulo 01.

## Modo escuro (ADR-037)

Configurações › "Aparência do Bench": Claro (padrão) ou Escuro. As paletas `CLARO` e `ESCURO`
ficam em `app/src/itc_bench/ui/tema.py`. O claro usa os valores acima, e o escuro reaproveita as
superfícies escuras do design (#1A2020, #1B1B1B, #2C2C2C), o `--cy5` e os estados clareados do
log. A barra lateral, a marca e o botão primário são os mesmos nos dois modos. Cor nova vai na
`Paleta`, nunca direto numa tela. O ADR-073 acrescentou `anel` (trilha de anéis e barras),
`ok_fundo` e `err_fundo` (fundo dos selos de ok e de erro), nos dois modos.

## Texto de ajuda (ADR-038)

A tela Ajuda separa cada `AJUDA*` em seções sozinha. Para isso, o texto segue este formato:
- um parágrafo de abertura;
- depois, blocos separados por linha em branco, cada um com um subtítulo curto (até 60
  caracteres, sem pontuação final) na primeira linha;
- passos como `1.`, `2.` e tópicos como `•`.

## Layout

- Janela com barra lateral escura (`--ink`), marca no topo, grupos com rótulo em caixa alta,
  rodapé com hostname · usuário e versão.
- Área principal: trilha (`Grupo › Tela`) e título no topo de 80 px; "?" redondo no canto
  direito do topo, por último (ADR-040); ações da tela no painel (primária por último). O Início
  usa o mesmo topo (ADR-086), com "Lido às" e Atualizar antes do "?".
- Animações curtas (ADR-087, `ui/animacao.py`): a tela aparece suave ao trocar (160 ms) e os
  anéis e barras crescem até o valor (600 ms). Com "Efeitos de animação" desligado no Windows,
  nada anima. Nenhuma animação bloqueia clique. Linha ciano de 3 px sob o topo enquanto há
  tarefa em segundo plano.
- Mensagens (ADR-088, `ui/mensagens.py`): sucesso, aviso e erro no canto de baixo à direita, com
  ícone ✓ ! ✕; sucesso some em 4,5 s, aviso em 10 s, erro só pelo Fechar; "Ver detalhes" abre o
  texto inteiro com Copiar. Confirmação é caixa do Bench: ação nomeada no botão, Cancelar como
  padrão, botão vermelho para apagar, remover ou reiniciar.
  Erro diz o que houve e o que fazer (ADR-089); a frase do Windows fica em "Ver detalhes".
- Leitura (ADR-088, `ui/leitura.py`): "Lido às HH:MM" e Atualizar no topo de toda tela que lê;
  "Lendo…" enquanto lê; na primeira leitura, esqueleto cinza no lugar da lista. Ao entrar, o
  Bench lê em fila as telas ainda não lidas.
- Tabelas com coluna de situação em selo colorido (feito, pendente, não iniciado, atenção, crítico).
- Log ao vivo em fonte mono com horário.
- Toda lista com caixas de marcar tem **Marcar todos** e **Desmarcar todos** (ou "todas"), nessa
  ordem, numa linha própria logo abaixo da lista e alinhados à esquerda (ADR-085,
  `ui/marcar.py`, sempre `marcar.botoes`): mudam só o que dá para marcar com o
  mouse (visível, ativo e com caixa) e nada no Windows.

## Cartão com indicador (ADR-073)

Padrão da tela Início, para usar de novo em telas de resumo:
- **Grade de colunas iguais** (`QGridLayout`, `setColumnStretch` igual e mínimo por coluna, gutter
  de 20 px); o cartão não define largura própria (`QSizePolicy.Ignored`), então uma divisão
  desce reta por todas as faixas.
- **Cartão** `#inicioCartao`: superfície, borda `linha`, raio 14 px, margem 20 (24 nos largos);
  em estado crítico, a borda vira `err` (`nivel="critico"`).
- **Cabeça do indicador**: ícone 20 px em `mute`, rótulo, e à direita o estado em texto curto
  (Normal, Atenção, Quase cheio, Na tomada) na cor do nível.
- **Indicadores pintados** com `QPainter` em `ui/indicadores.py`: `Anel` (fração e texto no meio),
  `Barra` (10 px) e `Bateria`; trilha na cor `anel` da `Paleta`.
- **Número** em Archivo 800 24 px com algarismos de largura fixa (`tnum`); texto de apoio em
  `mute`. Dado que não foi lido aparece como "—".
- **Selos** (`#inicioSelo`) com raio 13 px: neutro em `selecao`, ok em `ok_fundo`, erro em
  `err_fundo`. Caixas internas com raio 8 a 12 px; botões com raio 8 px.
- **Ícones de tela** (não de navegação) em `recursos/icones/`, mesmo padrão (grade 24, traço 2
  px, `butt`/`miter`): `atualizar`, `disco`, `bateria`, `cpu`, `memoria`, `escudo`, `raio`,
  `inventario`, `lixeira`, `avancar`, `lista`, `ok`, e o desenho `notebook` (164×112).

## Estados obrigatórios por tela

Carregando, vazio, erro (com o que fazer), offline (dados do cache e data da última sincronização,
ex.: "sincronizado 11:40"), sem permissão.

## Conteúdo

- Português do Brasil, frases curtas, verbo no imperativo nas ações ("Instalar 2 redes").
- Endereços, chaves e nomes de máquina das telas de design são exemplos; não copiar para código
  nem para teste.
- Segredos nunca exibidos: senha mostrada como `••••••••`, chave pública truncada com "copiar".
