# Changelog

All notable changes to the Synesis LSP project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added — rótulo do ITEM, `ITEM @ref AS rótulo` (SEP-0004)

- O arquivo aberto mostra o rótulo de ITEM repetido em outro arquivo (`SYNESIS_E180`), e o erro
  sai quando o outro arquivo é corrigido e o projeto é recarregado. O repetido no mesmo arquivo
  já aparecia e continua vindo da validação do texto aberto. O E180 existe a partir do
  compilador que aceita `AS`; o piso continua `synesis>=0.16.0`.
- Cor no cabeçalho do ITEM: `AS` como keyword e o rótulo como variable, igual ao `@bibref`.
  `AS` no texto de um campo não muda de cor.
- Com o cursor no rótulo de ITEM, renomear, ir para a definição e buscar referências não agem
  mais sobre um conceito da ontologia que tenha o mesmo nome.

### Fixed — cor dos valores com o compilador 0.18

- Com `synesis` 0.18, o valor de um campo com nome de keyword (`memo:`, `code:`, `chain:`,
  `description:`, `text:`, `date:`) ficava sem cor no editor, e a cadeia perdia as cores de
  código, seta e relação. O lexer do compilador passou a entregar esse trecho como `COLON_TEXT`
  em vez de `CONCEPT_NAME`; o LSP agora trata os dois do mesmo modo, e o piso continua
  `synesis>=0.16.0`.

## [0.25.1] - 2026-11-23

### Alterado — piso do compilador

- `synesis>=0.16.0` (era `>=0.15.0`): arquivo `.syn`/`.syno` vazio deixa de ser erro
  de sintaxe (C-2) e os valores com linhas de continuação chegam inteiros (C-1).

### Fixed — identificador SPDX da licença (L-1)

- `license` passa de `AGPL-3.0-only AND LicenseRef-Synesis-data-output-exception` para
  `LicenseRef-Synesis-AGPL-3.0-with-Data-Output-Exception`. Em SPDX, `AND` significa duas
  licenças cumulativas, não uma permissão adicional sobre a AGPL; uma exceção não
  cadastrada se representa por um único `LicenseRef` com o conjunto dos termos
  (`LICENSE` + `LICENSE.exception`). A licença em si não mudou. O `CITATION.cff` segue
  `AGPL-3.0-only` (o CFF só aceita a lista SPDX).

## [0.25.0] - 2026-11-17

### Changed — piso do compilador

- `synesis>=0.15.0` (era `>=0.13.4`): a especificação U exige piso
  compatível com `USE` nos consumidores. Vira `>=0.15.0` no release.

### Changed — interface em inglês

- Mensagens de erro das requisições, logs, hover (`Parents`, `Children`,
  `Aliases (USE)`, `Ungrounded`), completamento (`(block)`, placeholders
  `concept_name`/`value`), assinatura e diagnósticos do `.synt` passam a inglês
  (idioma oficial das saídas, 2026-11-17). Os padrões em português de
  `code_actions.py` ficam: reconhecem mensagens antigas do compilador.

### Fixed

- Quick fix de campo obrigatório (`SYNESIS_E020`) nunca aparecia: o nome do
  campo era procurado entre aspas, e a mensagem do compilador o traz entre
  crases. `_extract_field_name_from_message` passa a ler crases primeiro.

### Added — USE (etapa U)

- Hover do preterido: "usar → alvo"; hover do alvo lista os preteridos e
  conta os ITEMs deles na subárvore. Completion de `ROLE` oferece `USE`.

### Added — rastreio da hierarquia adotada (etapa A2d)

Requer synesis >= 0.15 (papéis `ROLE HIERARCHY`); com um compilador anterior,
nada muda.

- **Referências** de um conceito incluem os blocos ONTOLOGY que o citam num
  campo `HIERARCHY` (`tipo_de: phishing`), além dos ITEMs.
- **Hierarquia de tipos** (`textDocument/prepareTypeHierarchy`,
  `typeHierarchy/supertypes` = pais, `typeHierarchy/subtypes` = filhos), com a
  espécie (`KIND`, `PART`, `INSTANCE`) no detalhe: "Show Type Hierarchy" no VS Code.
- **Hover** de conceito: pais e filhos por espécie, ITEMs próprios e da
  subárvore (união: um ITEM que cita dois descendentes conta uma vez) e a marca
  de conceito sem fundamentação.
- **Explorador de ontologia**: com papel `HIERARCHY` no template,
  `synesis/getOntologyTopics` devolve a árvore da hierarquia (topos na raiz; um
  conceito com dois pais aparece nos dois ramos), com ITEMs próprios e da
  subárvore. Sem o papel, segue o agrupamento por tópico.
- **`synesis/getSubtreeEvidence`**: ITEMs de um conceito e de todos os
  descendentes, sem repetir.
- **Completion**: papéis depois de `ROLE` e propriedades dentro de `EXPORT`
  (mais `MAP RELATIONS` no SKOS), lidos dos catálogos do compilador.
- Tokens semânticos: a lista de tipos de campo vem do enum `FieldType` do
  compilador.

### Added — questões e blocos `EXPORT` na estrutura do `.synp`

- Na estrutura do documento (Outline), o `PROJECT` passa a ter como filhos as
  questões de competência (`Q1`, `Q2`…, com o texto no detalhe) e os blocos
  `EXPORT` (com o `OUTPUT` no detalhe). Requer synesis >= 0.15; com um compilador
  anterior, o `PROJECT` continua sem filhos.

## [0.24.0] - 2026-10-14

Requer `synesis>=0.13.4`.

### Added — `synesisExplorer.diagnostics.checkCodes`

- O servidor lê a configuração `checkCodes` da extensão, que vem desligada.
  Desligada, código sem conceito na ontologia não gera E004 por ocorrência: a
  compilação do projeto publica um único resumo `SYNESIS_E090` no `.synp`. No
  face85, o painel tinha 66 mil avisos.
- A opção vai a `SynesisCompiler(..., check_codes=)` (`loadProject`,
  `validateWorkspace`) e a `validate_single_file(..., check_codes=)`.
- Ao mudar a opção, os projetos em cache são recompilados, os diagnósticos são
  republicados e os documentos abertos, revalidados. O cache guarda com qual
  opção e qual `.synp` foi compilado (`CachedCompilation.check_codes`,
  `synp_path`) e não serve um resultado compilado com a outra.
- `SYNESIS_E090` entra em `_CROSS_FILE_CODES`: abrir o `.synp` não apaga o
  resumo.

### Fixed — aviso antigo ficava na tela depois de recompilar

- `_publish_compilation_diagnostics` só publicava arquivos que ainda tinham
  diagnóstico. Um arquivo corrigido mantinha o aviso antigo até ser aberto, e
  desligar `checkCodes` deixaria todos os E004 no painel. Agora o servidor
  guarda os arquivos publicados na compilação anterior e envia lista vazia aos
  que saíram. Os documentos abertos ficam de fora, porque `validate_document`
  os republica.

## [0.23.1] - 2026-10-09

### Fixed — CHAIN fields by their declared TYPE

Audit of 2026-10-09. CHAIN fields with arbitrary names were already read by type
from `extra_fields`; three places still looked for the field named `chain`:

- the spec of `item.chains` came from `field_specs.get("chain")` — a field named
  `chains` or `Chain` lost its RELATIONS and had relations read as concepts
  (`_traditional_chain_spec`);
- the Mermaid graph (`_has_chain_relations`) and the project stats
  (`chainHasRelations`) only checked the field `chain`; they now check every
  CHAIN field (`any_chain_has_relations`).

Works with the compiler fix in `synesis` 0.13.2, which adds the triples of
arbitrarily named CHAIN fields to `all_triples`.

### Changed — `dependabot.yml`: `pygls`/`lsprotocol` ignorados por completo

- A regra anterior cobria apenas `version-update:semver-major`, e **não bastou**:
  o PR #12 não atualizou a versão instalada, **afrouxou o teto da constraint**
  (`<2.0.0` → `<3.0.0`), operação que o Dependabot classifica de outra forma. A
  regressão do PR #6 reincidiu por essa fresta.
- Agora os dois são ignorados integralmente — qualquer mexida neles é decisão
  manual, feita junto com a migração do servidor.
- O grupo `python-dependencies` passa a aceitar apenas `minor`/`patch`; majors
  vêm em PR individual, revisável e reversível.
- Mesmo padrão aplicado ao `synesis-vscode`, onde o PR #8 juntou 9 pacotes com
  6 majors num diff de 2 mil linhas.

## [0.23.0] - 2026-08-18

### Fixed — Regressão do `pygls<3.0.0` reintroduzida (2ª vez)

- **Teto de `pygls` restaurado para `<2.0.0`** — o PR #12 do Dependabot
  afrouxou novamente para `<3.0.0`, repetindo exatamente o defeito do PR #6
  descrito em 0.22.0: o resolvedor instala pygls 2.x, cuja API é incompatível,
  e o pytest falha já na coleta.
- **Por que o `ignore` do `dependabot.yml` não barrou:** a regra cobre
  `version-update:semver-major` — o *upgrade* da dependência. O PR #12 não
  atualizou a versão instalada, **afrouxou o teto da constraint**, operação que
  o Dependabot classifica de outra forma. O `lsprotocol` permaneceu em
  `<2024.0.0`, deixando o par de versões dessincronizado.
- Passa despercebido em máquina de desenvolvimento: com `pygls` 1.3.1 já
  instalado, a suíte local continua verde. Só o CI, resolvendo do zero, expõe
  o problema.

### Fixed — Erros de projeto não apareciam no editor

- **`ITEM` cuja referência não existe não acusava erro** (`synesis_lsp/server.py`)
  - Escrever `ITEM @barbieri20101` (chave inexistente) não produzia diagnóstico
    algum no editor, embora `synesis compile` apontasse o erro. O mesmo valia
    para `SOURCE` sem nenhum `ITEM` e para conceito de ontologia declarado duas
    vezes.
  - Causa: a validação que roda a cada tecla olha **um arquivo por vez**. Erros
    que dependem da relação entre blocos existem apenas na compilação do
    projeto, e o resultado por arquivo era publicado por cima deles, apagando-os
    da tela.
  - Explica por que o defeito parecia inconsistente: escrever `SOURCE` **e**
    `ITEM` com a chave inexistente acusava normalmente — esse caso é detectável
    olhando só o arquivo. Sem o `SOURCE`, não havia o que cruzar.
  - Agora os dois conjuntos são combinados. Quatro classes entram: ITEM sem
    SOURCE, SOURCE sem ITEM, conceito de ontologia duplicado e ontologia sem
    campos no template. A severidade de origem é preservada — o que é aviso no
    compilador continua aviso no editor.
  - **Limitação conhecida:** corrigir um desses erros sem salvar mantém a marca
    na tela até o próximo save, quando o projeto é recompilado.

### Fixed — Conceito usado apenas em CHAIN contava como "0 itens"

- **Hover, autocomplete, Find All References e Graph View ignoravam chains**
  (`synesis_lsp/code_usage.py`, novo)
  - Parar o mouse sobre um conceito exibia a descrição correta da ontologia
    seguida de "Usado em **0** itens", mesmo com o conceito em uso. *Find All
    References* devolvia lista vazia, sugerindo que o conceito não era usado em
    lugar nenhum, e o Graph View o omitia.
  - Causa: o índice de uso montado pelo compilador cobre apenas campos do tipo
    CODE. Um conceito que aparece só dentro de uma CHAIN não tem entrada nele.
    O painel **Codes** era o único lugar correto, porque complementava com as
    chains por conta própria.
  - Essa lógica virou módulo compartilhado (`code_usage.py`), agora usado pelos
    cinco consumidores. Corrigir copiando o trecho para cada um seria repetir a
    causa da divergência.
  - **Dois defeitos adicionais** encontrados na lógica que serviu de base: as
    chaves não eram normalizadas (o mesmo conceito virava duas entradas conforme
    a caixa) e um conceito usado em CODE **e** em CHAIN não somava os dois usos.
    Ambos ficavam escondidos porque o painel Codes reagrupava depois.
  - No Graph View havia ainda um agravante: o caminho alternativo que teria
    capturado as chains só era acionado quando o principal devolvia **zero**
    resultados — nunca quando devolvia resultado incompleto.

### Fixed — `synesis/getBlocks`: fim do bloco era estimado, não lido

- **Comentários e linhas em branco eram atribuídos ao bloco anterior**
  (`synesis_lsp/blocks.py`)
  - `_block_end` calculava o fim de um bloco como *"a linha anterior ao início do
    próximo"*. O `END SOURCE` / `END ITEM` real nunca era consultado, então tudo
    entre o fim verdadeiro e o bloco seguinte — sobretudo **comentários** —
    passava a pertencer ao bloco anterior.
  - Efeitos observados na extensão: com o cursor sobre um comentário que rotula a
    fonte seguinte, o *Show Abstract* abria o abstract da fonte anterior; e o
    `synesis-coder` inseria o ITEM gerado **depois** desse comentário, isto é, no
    território visual da próxima fonte.
  - Comentários são `%ignore` na gramática: não existem no AST nem no lexer. O
    fim precisa ser derivado do texto, e é o que `_find_block_end` faz.
  - **A comparação de indentação não é cosmética:** um valor de campo multilinha
    pode conter uma linha `END ITEM` indentada — e isso compila. Sem exigir que o
    `END` esteja no nível da abertura do bloco, um bloco assim seria truncado no
    meio.
  - Corrigido nos **três** degraus da escada de degradação (AST, lexer, regex):
    qual degrau roda depende de o documento compilar, não da intenção de quem
    edita, e os ranges não podem divergir entre eles. `_blocks_from_regex` passou
    a delegar a `_build_ranges` em vez de manter cópia própria da lógica.

### Added — `synesis/getExcerpts` devolve os campos do bloco SOURCE

- **Nova chave `source` no payload** (`synesis_lsp/explorer_requests.py`)
  - `get_excerpts` devolvia apenas ITEMs. Um template com campos de escopo SOURCE
    (`description`, `method`, `epistemic_model`) produzia um abstract viewer onde
    **nenhum deles aparecia**: o cabeçalho era montado só a partir do `.bib`, e os
    campos do `.syn` não tinham por onde chegar ao cliente.
  - `source` é um dicionário `{nome: valor}`, sempre presente na resposta de
    sucesso — vazio quando o SOURCE não tem campos extras ou a referência não
    existe, **nunca `null`**.
  - Chave **nova**, sem alteração da forma de `items`: um cliente anterior ignora
    o campo desconhecido e segue funcionando.
  - Ao contrário do `ItemNode`, o `SourceNode` não passa por promoção de campos —
    o transformer roteia `quote`/`note` por nome apenas para items. `src.fields`
    já é o dicionário completo.

- **`contracts/schemas/getExcerpts.schema.json`** — o endpoint não tinha schema,
  o que é a razão de o defeito acima ter passado despercebido. Agora entra no
  teste de contrato, validado contra a saída real do handler.

## [0.22.0] - 2026-08-10

### Fixed — Regressão: `pygls<3.0.0` quebrou a suíte inteira

- **Teto de `pygls` restaurado para `<2.0.0`** (`pyproject.toml`) — o PR #6 do
  Dependabot afrouxou para `<3.0.0` e o resolvedor passou a instalar **pygls
  2.1.1**, uma reescrita com API incompatível. `from pygls.server import
  LanguageServer` (`server.py:83`) deixa de existir e o pytest falha já na
  **coleta**:

  ```
  ImportError: cannot import name 'LanguageServer' from 'pygls.server'
  collected 118 items / 1 error
  ```

  Derrubou os **9 jobs da matriz** de uma vez (run `31445874003`), em todos os
  SOs e versões de Python. `lsprotocol` volta a `<2024.0.0` porque o par de
  versões é casado com o pygls.

- **`.github/dependabot.yml` passa a ignorar major de `pygls` e `lsprotocol`** —
  sem isso o mesmo PR é reaberto toda semana. Migrar para pygls 2.x é trabalho
  próprio (a API de registro de features e o ciclo de vida do servidor mudam),
  não um bump de constraint.

- **`ruff==0.16.1` e `mypy==2.3.0` foram preservados** — vieram no mesmo PR #6 e
  não têm relação com o defeito. Verificado: `ruff check synesis_lsp/` passa
  limpo na versão nova.

  ⚠️ Isso deixa `synesis-lsp` **fora de sincronia** com `synesis-graph` e
  `synesis-coder`, ainda em `ruff==0.15.17` / `mypy==1.16.0` (`synesis` também
  já subiu, via seu PR #7). O pin compartilhado existe para evitar drift
  silencioso entre repos — os dois restantes precisam subir junto.

### Fixed — CI

- **O job `Security` nunca auditou nada** (`.github/workflows/ci.yml`) — o passo
  monta `runtime-requirements.txt` lendo o `pyproject.toml` com `tomllib`, que
  só entrou na stdlib no **Python 3.11**, mas o job fixava `python-version:
  '3.10'`. O script morria em `ModuleNotFoundError: No module named 'tomllib'`
  **antes** de chamar o `pip-audit`.

  O efeito era duplamente ruim: o job ficava vermelho sugerindo vulnerabilidade
  em dependência, e a auditoria de fato nunca rodou desde que foi escrita.
  Verificado com o comando exato do CI sob 3.11, em venv limpo: `No known
  vulnerabilities found`.

  Era a **única** causa do CI vermelho neste repositório desde 2026-07-19 — os
  9 jobs da matriz de testes, o de integração, o lint e o build sempre passaram,
  inclusive no commit `8aee570` (v0.22.0).

  Corrigido subindo **apenas o runner** desse job para 3.11. `requires-python =
  ">=3.10"` continua valendo e a matriz de testes segue cobrindo 3.10, 3.11 e
  3.12.

  Mesmo defeito e mesma correção em `synesis` (compilador).


### Changed — Blocos de anotação no autocomplete

Refina os blocos `SOURCE`/`ITEM`/`ONTOLOGY` introduzidos em 0.21.0
(`completion.py`).

- **Obrigatórios como linhas ativas; opcionais comentados logo abaixo.** Em
  0.21.0 os opcionais ficavam só na documentação do item, sob o argumento de que
  incluí-los transformaria o bloco num formulário. O comentário resolve os dois
  lados: documenta o que o escopo aceita sem que um campo vazio quebre a
  validação — basta descomentar o que for usar:

  ```
  ONTOLOGY nome_do_conceito
      ontology_description: valor
      # opcionais — descomente o que for usar:
      # topic:
      # aspect:
      # dimension:
  END ONTOLOGY
  ```

  Sem isso, os 8 opcionais de `ONTOLOGY` em `social_acceptance.synt` ficavam
  invisíveis para quem não decorou o template. Linhas comentadas não recebem
  tab-stop: o `Tab` só para no que precisa ser preenchido.

- **A grafia acompanha o que foi digitado.** A gramática aceita `item`, `Item` e
  `ITEM` igualmente, então o bloco não reescreve a caixa sob o cursor: digitar
  `ite` insere `item … END item`; `It` insere `Item … END Item`. Sem nada
  digitado, mantém MAIÚSCULAS, a convenção dos templates do ecossistema.

### Fixed

- **`REQUIRED BUNDLE` não contava como obrigatório** (`completion.py`) — o
  `TemplateNode` guarda os bundles em `bundled_fields`, estrutura separada de
  `required_fields`; ler apenas a segunda produzia blocos incompletos. Em
  `social_acceptance.synt`, que declara `REQUIRED BUNDLE note, chain` em `ITEM`,
  os dois campos sumiam do bloco.

- **Campos MEMO e QUOTATION nunca chegavam ao cliente** (`explorer_requests.py`,
  `synesis/getExcerpts`)
  - O transformer do compilador roteia campos do ITEM por **nome literal**, não
    pelo tipo declarado no template (`synesis/parser/transformer.py:682–700`):
    `quote`/`quotation` → `item.quote`, `note`/`notes`/`memo`/`memos` →
    `item.notes`, `code`/`codes` → `item.codes`, `chain`/`chains` →
    `item.chains`. Todo o resto vai para `extra_fields`.
  - `get_excerpts` serializava **apenas** `extra_fields` (mais `codes` e
    `chains`). Consequência: um `FIELD memo TYPE MEMO` declarado no template
    existia no `.syn`, era compilado corretamente, e **desaparecia** no caminho
    até a extensão — sem erro, sem aviso.
  - **Medido no face85** (`case-studies/ufmg/face85`): todos os ITEMs têm `memo`
    preenchido e `extra_fields` chegava com apenas `text`, `zone` e
    `confidence`. O campo `text` escapava por acaso — é `QUOTATION` mas não se
    chama `quote`, então não era promovido.
  - Novo `_reinsert_promoted_fields()` recoloca `item.quote` e `item.notes` em
    `extra_fields` usando `item.field_names` para recuperar o **nome original**
    do campo (`memo` num projeto, `note` noutro), preservando a correspondência
    com o template. Não sobrescreve chave já existente.
  - Sem `field_names` (item sem tokens), cai nos nomes canônicos `quote`/`memo`:
    perder o dado em silêncio é pior que nomeá-lo canonicamente, e assim ele
    continua auditável.
  - Múltiplas ocorrências do mesmo campo viram lista, sem parear por índice com
    outras listas do bloco.

### Added — testes

- `tests/test_excerpts_promoted_fields.py` (novo) — 10 testes cobrindo
  reinserção de MEMO/QUOTATION, preservação do nome do template, múltiplas
  notes, precedência de valor existente e o fallback sem `field_names`.

- `tests/test_completion_blocks.py` — 10 testes acrescentados: opcionais
  comentados e com linha-guia, escopo sem opcionais, campos de `REQUIRED BUNDLE`
  presentes e contabilizados no `detail`, grafia seguindo o que foi digitado,
  maiúsculas por padrão. Os blocos resultantes — com opcionais comentados e com
  bundle — continuam **fazendo parse** como Synesis válido.

### Nota — pendência relacionada

`synesis/getTemplate` (`template_info.py:_serialize_fields`) ainda **não envia**
a `description` dos campos, e reduz `relations` a `list(spec.relations.keys())`,
descartando a descrição de cada relação. O `abstractViewer` da extensão já
consome ambas quando presentes (rótulo legível e tooltip por relação) e hoje cai
no nome cru do campo. Expor os dois campos tornaria os rótulos legíveis sem
nenhuma mudança na extensão.

## [0.21.0] - 2026-08-04

### Added — Blocos SOURCE/ITEM/ONTOLOGY no autocomplete

- O completion passa a oferecer **blocos de anotação completos**, já com os
  campos obrigatórios **do template daquele projeto**:

  ```
  SOURCE @bibref
      slug: valor
      nome: valor
  END SOURCE
  ```

  Entregues como snippet (`InsertTextFormat.Snippet`), com tab-stops: `Tab`
  navega bibref → cada valor → fim do bloco.

- **Por que no LSP e não em snippets estáticos da extensão.** Quais campos um
  bloco `SOURCE` exige varia por projeto — `linkedin` pede `slug`+`nome`,
  `lattes` pede `lattes_id`+`nome`+`cargo_institucional`. Um arquivo
  `.code-snippets` é estático e não teria como saber; o LSP tem o template
  carregado e gera o bloco correto. Verificado por teste: mudar o template muda
  o bloco.

- **Só os obrigatórios entram no corpo** — incluir opcionais transformaria o
  bloco num formulário. Opcionais e *bundles* aparecem na documentação do item
  (ex.: `Bundles opcionais (tudo ou nada): chain+memo`), e os campos seguem
  sendo sugeridos individualmente pelo completion existente.

- Escopo não declarado no template não gera bloco. Blocos são suprimidos dentro
  do valor de um campo e logo após `@`, onde o usuário quer um bibref.

- Verificado por teste permanente: os blocos expandidos **fazem parse** como
  Synesis válido; os tab-stops são sequenciais e não se repetem; o completion
  de campos e bibrefs continua funcionando.

### Fixed — Suíte de testes não coletava nada

- **`jsonschema` da série 3.x quebrava a coleta inteira.** `tests/test_contract.py`
  importa `Draft202012Validator`, ausente antes da 4.18 (versão já declarada em
  `[dev]`). O erro de import abortava a coleta de **toda** a suíte — não só
  desse arquivo.

  Efeito combinado com o passo de testes do CI, que tolerava exit code 5
  (`no tests collected`) como sucesso: **CI verde com zero testes executados**.
  Ambos corrigidos.

- **`RefResolver` → `referencing`** em `tests/test_contract.py`. A API antiga
  está deprecada desde `jsonschema` 4.18 e será removida. Verificado que a
  resolução de `$ref` continua funcionando (um registro mal montado passaria
  silenciosamente — testado com exemplo inválido de propósito).

- **Passo de testes do CI** deixa de mascarar suíte vazia:

  ```
  python -c "... sys.exit(0 if code == 5 else code)"   # antes
  pytest --cov=synesis_lsp --cov-report=xml --cov-report=term   # agora
  ```

- **Baseline de mypy do workflow atualizado**: 51 → 49 erros. Permanece
  não-bloqueante.

### Notas

- Requer `synesis >= 0.10.0` (inalterado — o LSP não consome as APIs
  introduzidas em 0.11.0).
- Suíte: 112 testes (antes: 0 coletados).

## [0.20.0] - 2026-07-24

### Licença — MIT → AGPL-3.0-only + Synesis Data-Output Exception

- Acompanha a migração do compilador (`synesis` 0.10.0) — o LSP importa o
  core no mesmo processo, o que aciona o copyleft da AGPL. Estudo completo:
  `synesis-planning/synesis/new_licence_policy.md`.
  - `LICENSE` (AGPL-3.0 integral) e `LICENSE.exception` replicados do core.
  - `pyproject.toml`: `license = "AGPL-3.0-only AND LicenseRef-Synesis-data-output-exception"`
    + `license-files = ["LICENSE", "LICENSE.exception"]`; `setuptools>=77`;
    dependência `synesis>=0.10.0`.
  - `CITATION.cff`, `README.md` e badge de licença atualizados.
  - Releases publicados antes desta mudança (≤ 0.19.1) permanecem sob MIT.

### Added

- **Coloração de `INCLUDE DATASET` / `ON DATASET` / `CONTEXT ... FROM DATASET`**
  (`synesis_lsp/semantic_tokens.py`), acompanhando a sintaxe nova do
  `synesis` 0.10.0. Requer `synesis >= 0.10.0`.
  - `KW_DATASET` adicionado a `_NAMESPACE_KEYWORDS`: `INCLUDE DATASET` e o
    `DATASET` de `CONTEXT ... FROM DATASET` coram como namespace, igual a
    `INCLUDE BIBLIOGRAPHY`.
  - `_RE_TRAILING_KEYWORDS` ganha `DATASET`, `FROM` e `CONTEXT`: recupera as
    keywords quando `REQUIRED/OPTIONAL <campo> ON DATASET "<caminho>"` ou
    `CONTEXT FROM DATASET "<seção>"` colapsam num único `TEXT_LINE` (mesma
    classe de recuperação já usada para `ON BIBLIOGRAPHY`).
  - `_RE_FIELD_PROP_KEYWORDS` ganha `CONTEXT|FROM`: a cláusula passou a ser
    propriedade do bloco `FIELD` (ver `synesis` 0.10.0, D1 revisado), logo
    aparece na mesma posição de `SCOPE`/`FORMAT`/`ARITY`.

### Testing

- 4 testes novos em `test_semantic_tokens.py` cobrindo os três construtos, mais
  um que garante que a palavra "contexto" na prosa de `GUIDELINES` não é
  colorida como keyword. Guardrails existentes
  (`test_..._cobre_todos_os_KW`,
  `test_namespace_keywords_sao_subconjunto_da_gramatica`) validam que as
  adições são terminais reais da gramática. Suíte completa: 96 passed.

### Known limitation

- A coloração dessas cláusulas depende de **recuperação por regex** sobre
  `TEXT_LINE`, não de tokens vindos do compilador. Causa: o lexer contextual da
  gramática colapsa a linha inteira num único `TEXT_LINE` nesses contextos, então
  os `KW_*` não chegam separados ao LSP. O regex é sintoma dessa limitação da
  gramática, não escolha de design do LSP. Correção estrutural (fazer a gramática
  emitir os tokens separados e eliminar `_RE_TRAILING_KEYWORDS` /
  `_RE_FIELD_PROP_KEYWORDS`) fica pendente — afeta o lexer de todos os blocos e
  merece tarefa própria.

---

## [0.19.1] - 2026-07-18

### Fixed

- **Vários construtos com keywords embutidas sem cor** (`synesis_lsp/semantic_tokens.py`)

  Classe comum: o lexer contextual colapsa keywords num `TEXT_LINE` opaco.
  Encontrados por varredura sistemática de todos os construtos da gramática que
  produzem `TEXT_LINE` estruturado, mais fuzzing sobre as fixtures reais.

  - **Cabeçalho de FIELD** (`FIELD x TYPE SCALE`): `TYPE` e o tipo
    (`SCALE`/`TEXT`/`ENUMERATED`/...) ficavam sem cor. Agora o nome vira
    property, `TYPE` e o tipo viram keyword, e props na mesma linha (`ARITY`,
    `VALUES`, `FORMAT`, `BUNDLE`) também.
  - **`REFERS TO abstract ON BIBLIOGRAPHY`**: `ON`/`BIBLIOGRAPHY` embutidos num
    `TEXT_LINE`; agora keyword, com o alvo como enumMember.
  - **`REQUIRED/OPTIONAL ... ON BIBLIOGRAPHY`** em `SOURCE FIELDS`: mesmo padrão;
    nomes de campo como property, `ON`/`BIBLIOGRAPHY` como keyword.
  - **`FIELD memo TYPE MEMO`**: nome `memo` (colide com `KW_MEMO`) era colorido
    como keyword; agora property.
  - **Nome de campo que começa com keyword** (`source_date`, `item_id`,
    `ontology_description`): keywords de bloco não têm lookahead de fronteira, o
    lexer partia o nome em `KW_SOURCE` + `_date`. O nome inteiro é reconstruído
    como property. Presente em arquivos reais do case study.
  - **Valor de campo colidente** (`memo:`, `code:`): vinha como enumMember; agora
    string, consistente com campos não-colidentes (`note:`, `tag:`).
  - **Consistência IDENTIFIES/REFERS TO**: o rótulo de entidade em ambos os lados
    do par de ligação multiprojeto agora é enumMember.

## [0.19.0] - 2026-07-18

### Fixed

- **`getBlocks` reportava blocos fantasma citados na prosa** (`synesis_lsp/blocks.py`)
  - Quando o documento não compila (estado normal durante digitação), a extração
    caía num fallback regex que casava `^\s*SOURCE\s+@x` em qualquer linha —
    inclusive dentro de `GUIDELINES`/`DESCRIPTION`, onde o texto é livre. Um
    exemplo escrito na documentação de um campo virava um bloco inexistente na
    árvore da extensão.
  - A extração agora degrada em escada: **AST → lexer → regex**. O degrau do
    lexer (`synesis.lex_tokens`) respeita a estrutura da linguagem e ignora
    keywords dentro de blocos de texto livre. O regex permanece como último
    recurso.

### Changed

- **Colorização semântica passa a derivar da gramática** (`synesis_lsp/semantic_tokens.py`)
  - O módulo reimplementava a sintaxe do Synesis em listas de regex escritas à
    mão, que divergiam da gramática a cada construto novo. Agora consome
    `synesis.lex_tokens()` — o fluxo de tokens do próprio lexer do compilador.
  - Keywords novas na gramática passam a ser coloridas **sem editar este
    módulo**: terminais `KW_*` desconhecidos caem num fallback para `keyword`.
    Coberto pelo teste de contrato `test_toda_keyword_da_gramatica_recebe_cor`.
  - Requer `synesis>=0.9.0`.

### Fixed

- **`IDENTIFIES` / `REFERS TO` não recebiam cor.** Existiam na gramática
  (`KW_IDENTIFIES`, `KW_REFERS`) desde a implementação multiprojeto, mas não em
  nenhuma das listas de regex. Não emitiam token algum.
- **Keywords eram coloridas dentro de `DESCRIPTION`.** O conteúdo desses blocos
  é texto livre na gramática (`description_lines: TEXT_LINE`), mas o motor de
  regex marcava `FIELD`/`TYPE`/`SCOPE` como keywords no meio da prosa. Havia
  tratamento manual para `GUIDELINES` e nenhum para `DESCRIPTION`; o lexer
  contextual resolve ambos sem caso especial.
- **Cache fazia thrashing entre arquivos.** Mantinha uma única entrada global,
  invalidada a cada troca de documento; agora é por URI. A chave de conteúdo
  passou de `hash()` (salted por processo, colisível) para digest blake2b.

### Added

- `tests/test_semantic_tokens.py` — 23 testes de comportamento, incluindo o
  contrato de propagação automática de keywords.
- `tests/test_blocks_lex_fallback.py` — 14 testes do fallback de `getBlocks`,
  cobrindo blocos fantasma e paridade com o comportamento anterior.
- `tests/test_semantic_tokens_golden.py` + `tests/capture_golden.py` —
  characterization tests sobre fixtures reais, capturados com o motor anterior
  para detectar regressões não previstas na troca. Atualizar com
  `python tests/capture_golden.py` após mudanças intencionais.
- `invalidate_cache(uri=None)` para descartar tokens de um documento.

## [0.18.0] - 2026-07-15

### Fixed

- **Cache servia dados obsoletos quando a ontologia compartilhada mudava** (`synesis_lsp/server.py`)
  - `_compute_workspace_fingerprint` fazia `os.walk` **apenas na raiz do workspace**. Uma ontologia declarada com `INCLUDE SHARED ONTOLOGY` vive fora dessa raiz (outro drive, rede, `..`), então nunca entrava no fingerprint: editá-la não invalidava o cache e o `loadProject` devolvia o projeto compilado **antigo**, silenciosamente. Verificado antes da correção — o fingerprint permanecia byte-idêntico após alterar o arquivo compartilhado.
  - O fingerprint agora inclui o `mtime` de cada alvo `INCLUDE SHARED ONTOLOGY`. Um alvo ausente entra como `0.0` em vez de ser ignorado, para que **criar** o arquivo depois também invalide o cache.
  - Projeto sem `SHARED` produz fingerprint **byte-idêntico** ao anterior (sufixo vazio) — nenhum cache legado é invalidado e o custo de indexação é zero.

### Added

- **Índice reverso dos alvos de `INCLUDE SHARED ONTOLOGY`** (`synesis_lsp/shared_includes.py`)
  - Novo módulo que resolve os alvos externos declarados nos `.synp` do workspace e monta o índice `alvo → projetos que o incluem`. Alimenta tanto a correção do fingerprint quanto os watchers da extensão, que precisam saber **quais** projetos invalidar quando um alvo muda.
  - `.synp` inválido não derruba o índice (nem o servidor): falha de parse é ignorada, já que o arquivo quebrado é reportado por outra via.
  - `INCLUDE ONTOLOGY` comum (sem `SHARED`) não entra no índice.
- **`loadProject` retorna `sharedIncludes`** (`synesis_lsp/server.py`)
  - Campo aditivo com `[{target, projects}]`, consumido pela extensão para instalar um `FileSystemWatcher` por alvo externo. Lista vazia para todo projeto sem `SHARED`. Presente nas duas respostas (cache e compilação nova). `loadProject` não é governado pelos schemas de `contracts/`, então nenhuma versão de contrato muda.

---

## [0.17.0] - 2026-07-13

### Added

- **Contrato LSP↔extensão versionado** (`contracts/`, `tests/test_contract.py`)
  - JSON Schema (draft 2020-12) para os 4 custom requests — `getReferences`, `getCodes`, `getRelations`, `getOntologyAnnotations` — mais exemplos canônicos gerados de compilação real. Este diretório é a **fonte de verdade** do formato; a extensão mantém uma cópia versionada.
  - Teste de contrato (16 casos) valida a **saída real dos handlers** (compilada das fixtures do `synesis`) e os exemplos contra os schemas. Fecha o diagnóstico D6 do Golden Standard: o contrato antes era implícito e foi origem dos bugs de dedup CODE/CHAIN. Se o formato divergir, o CI de produtor e consumidor fica vermelho.
  - `jsonschema>=4.18` adicionado aos extras `[dev]`. Política de versionamento/depreciação e matriz de compatibilidade em `contracts/README.md`.

### Security

- **Higiene de supply chain no CI** (`.github/workflows/ci.yml`, `.pre-commit-config.yaml`)
  - Novo job `security`: `pip-audit` sobre as dependências de runtime declaradas (synesis, pygls, lsprotocol), isolado dos extras `[dev]` para ser determinístico; e Gitleaks (varredura de segredos no histórico). Gitleaks também adicionado ao `pre-commit`. Alinha o CI do LSP à Frente 1 do Golden Baseline, espelhando o compilador.

## [0.16.0] - 2026-06-22

### Fixed

- **`_triples_for_item` — logging detalhado de filtros** (`synesis_lsp/graph.py`)
  - Adicionado `logger.debug` em cada passo do filtro de arquivo e linha — permite diagnóstico preciso via `synesis-lsp --log-file` quando o grafo por ITEM retorna resultado inesperado.

- **`synesis/getRelationGraph` — grafo por arquivo filtra por ITEM, não por bibref** (`synesis_lsp/graph.py`)
  - `_triples_for_file` agora agrega as chains **apenas dos ITEMs cujo `location.file` bate com o arquivo**, em vez de coletar os bibrefs do arquivo e expandir via `_triples_for_bibref`.
  - Antes: num projeto onde todos os ITEMs compartilham o mesmo `SOURCE` (ex.: `@biblia` com um ITEM por versículo espalhado em vários `.syn`), o "grafo por arquivo" devolvia o grafo do projeto inteiro — incluía conceitos de ITEMs declarados em outros arquivos.
  - Após: a hierarquia de escopo fica coerente — ITEM ⊂ FILE ⊂ BIBREF. O grafo por arquivo mostra só as relações dos ITEMs daquele arquivo.
  - Refatoração de suporte: extraído `_item_chain_triples(item, template)` no nível do módulo, reutilizado por `_triples_for_file` e `_triples_for_item`.

### Added

- **`synesis/getBlocks`** (`synesis_lsp/blocks.py`, `server.py`)
  - Novo comando LSP que retorna blocos `SOURCE` e `ITEM` de um arquivo `.syn` com `kind`, `bibref` (normalizado, sem `@`) e `range` (coordenadas 0-based, padrão LSP).
  - Usa `compile_string()` → AST nodes para máxima fidelidade; fallback regex Unicode (`regex` module, `\p{L}\p{N}`) para documentos em edição com parse inválido.
  - Substitui `synesisParser.js` (regex hardcoded) no `coderService` e no `abstractViewer` da extensão.
  - Params: `{ "file": "<path>", "workspaceRoot": "<path>" }` — padrão idêntico a `synesis/getAbstract`.

- **`synesis/getTemplate`** (`synesis_lsp/template_info.py`, `server.py`)
  - Novo comando LSP que serializa o `TemplateNode` compilado (do cache do workspace) para o cliente.
  - Shape: `{ "name", "fields": [{name, type, scope, relations, arity, values}], "requirements": { SOURCE/ITEM/ONTOLOGY: {required, optional, forbidden, bundles, optional_bundles} } }`.
  - Inclui `optional_bundles` por escopo — exposição correta da feature `OPTIONAL BUNDLE` introduzida no compilador 0.6.0.
  - `arity` serializado como `{operator, value}` compatível com o shape anterior do `templateParser.js`.
  - Substitui `templateParser.js` (regex hardcoded de `.synt`) no `templateManager` da extensão.

### Changed

- **Dependência mínima do compilador** (`pyproject.toml`)
  - `synesis>=0.5.5` → `synesis>=0.6.0` para garantir disponibilidade de `optional_bundles` no `TemplateNode`.

## [0.15.5] - 2026-06-12

### Added

- **`--log-level` CLI flag and `SYNESIS_LSP_LOG_LEVEL` env var** (`synesis_lsp/server.py`)
  - `synesis-lsp --log-level DEBUG` (or `WARNING`, `ERROR`, `INFO`) configures logging before the STDIO loop starts.
  - `SYNESIS_LSP_LOG_LEVEL` env var is read as fallback when `--log-level` is absent; defaults to `INFO`.
  - Resolution order: `--log-level` CLI arg → `SYNESIS_LSP_LOG_LEVEL` env var → `INFO`.
  - Replaces the previous hardcoded `logging.basicConfig(level=logging.INFO)`.
  - pygls internal loggers (`pygls.feature_manager`, `pygls.server`, `pygls.protocol`) remain silenced at `WARNING` regardless of user level.
  - Implemented via `_resolve_log_level(cli_level)` helper and `argparse.parse_known_args()` before `server.start_io()`.

## [0.15.4] - 2026-06-12

### Added

- **Quality toolchain and CI** (`pyproject.toml`, `.pre-commit-config.yaml`, `.github/workflows/ci.yml`)
  - Replaced `black>=23.0.0` with `ruff==0.15.17` (format + lint); `mypy==1.15.0` added to `dev` extras — both pinned in sync with the ecosystem.
  - `ruff-format` configured with `line-length=100` (same as prior `black` setting); reflow applied as isolated commit.
  - `[tool.ruff.lint]`: `["E","F","I","UP","B","SIM","C4"]`. `[tool.mypy]`: `ignore_missing_imports=true`.
  - `.pre-commit-config.yaml`: `ruff` (lint + `--fix`), `ruff-format`, `mypy`, standard file-hygiene hooks.
  - CI workflow (3 OS × 3 Python): `test`, `lint`, `build`, `integration` — integration uses `python -c "import synesis_lsp.server"` + splash capture (never launches the blocking STDIO loop).

- **`synesis>=0.5.5` constraint** (`pyproject.toml`)
  - Updated from `>=0.4.5`; aligns with the compatibility matrix.

### Changed
- **Startup splash screen** (`server.py`)
  - Replaced line-by-line `logger.info()` startup messages with a structured splash screen printed to `stderr` before `server.start_io()`.
  - Header: `SYNESIS LANGUAGE SERVER (vX.Y.Z) | Core (vX.Y.Z)` with ANSI colors (suppressed when stderr is not a TTY).
  - Two labeled sections: `Runtime Environment` (Python version + path, Core module path) and `Registered Capabilities` (grouped by domain: LSP Core, Workspace, Synesis Graph, Synesis Engine).
  - Single `[INFO]` line after the splash confirms the server is waiting for client requests.
- **pygls log suppression** (`server.py`)
  - `pygls.feature_manager`, `pygls.server`, and `pygls.protocol` loggers set to `WARNING` level — eliminates ~36 per-handler registration messages that leaked implementation details on every startup.
- **Removed unused import** (`server.py`)
  - `from importlib import metadata` removed (was only used in the old `main()` startup logging).

---

## [0.15.3] - 2026-04-29

### Fixed
- **`synesis` adicionado às dependências do pacote** (`pyproject.toml`)
  - `synesis>=0.4.5` declarado em `dependencies` — ausência causava falha imediata do servidor em ambientes novos: `pip install synesis-lsp` instalava `pygls` e `lsprotocol` mas não o compilador, e o servidor falhava ao iniciar com `ImportError` (8 módulos importam `synesis` diretamente: `lsp_adapter`, `SynesisCompiler`, `synesis.ast.normalize`).
  - Versão mínima `>=0.4.5` alinhada com o requisito documentado em v0.14.34 (introdução de `synesis.ast.normalize`).
- **Mensagem de erro do `ImportError` corrigida** (`server.py`)
  - Substituída mensagem de desenvolvimento `"cd ../Compiler && pip install -e ."` por instrução PyPI correta: `"pip install synesis"`.

---

## [0.15.2] - 2026-04-25

### Added
- **Suporte a `.synr` (formato de revisão do pipeline ACT)** (3 arquivos)
  - `workspace_diagnostics.py` — `.synr` adicionado a `synesis_extensions`: a varredura de diagnóstico de workspace agora inclui arquivos `.synr`.
  - `template_diagnostics.py` — `_is_syn_document()` e `_file_kind()` reconhecem `.synr` como variante de `.syn`: diagnósticos de campo de template e de comandos inválidos são aplicados igualmente a arquivos `.synr`.
  - `rename.py` — `_rename_code()` varre `.synr` além de `.syn` e usa `_find_and_replace_in_syn` neles: renomear um código via LSP propaga a mudança também para os arquivos de revisão intermediários do pipeline, mantendo consistência entre o corpus compilado e as sugestões de revisão pendentes.

---

## [0.15.1] - 2026-03-26

### Fixed
- **`getCodes` — `usageCount` corrigido** (`explorer_requests.py`)
  - `usageCount` agora reflete o número de ocorrências individuais (`len(occurrences)`) em vez do número de ITEMs distintos que contêm o código (`len(items)`).
  - O valor anterior subestimava a contagem quando um único ITEM tinha o mesmo código em múltiplos campos CHAIN.

## [0.15.0] - 2026-03-26

### Changed
- **Inlay hint de `@bibref` alterado de autor/ano para trecho do título** (`inlay_hints.py`)
  - Hint exibe `· Primeiras palavras do título…` (truncado em 50 chars, corte na palavra) em vez de `(Autor, Ano)` — elimina redundância com a própria chave bibliográfica, que já codifica autor e ano.
  - Tooltip ao passar o mouse sobre o hint exibe o título completo.
  - Bibrefs sem campo `title` na bibliography não geram hint.

### Added
- **Inlay hints para campos ORDERED e ENUMERATED** (`inlay_hints.py`)
  - Campos com tipo `ORDERED` exibem `← Label` inline após o valor numérico (ex: `aspect: 15 ← Fiducial`), com tooltip `**Label** — description` completa em Markdown.
  - Campos com tipo `ENUMERATED` exibem `← description` truncada (55 chars, corte na palavra) inline após o valor categórico (ex: `confidence: HIGH ← Alta frequência e amplo suporte empírico…`), com tooltip contendo a description completa.
  - Lookup é feito via `cached_result.result.template.field_specs` — dinâmico, sem hardcode de nomes de campo.
  - Fallback case-insensitive para templates com nomes de campo em maiúsculas.
  - Degradação graciosa: sem template carregado ou valor sem correspondência em VALUES, nenhum hint é emitido.

- **Semantic tokens para comentários, setas e relações de chain** (`semantic_tokens.py`)
  - Comentários (`#...`) emitidos como token `Comment` — têm precedência sobre todos os outros patterns.
  - Setas (`->`) emitidas como token `Operator`.
  - Relações de chain (`INFLUENCES`, `ENABLES`, `CONSTRAINS`, `CONTESTED-BY`, `RELATES-TO`, `CAUSES`, `PREVENTS`, `REQUIRES`, `EXCLUDES`, `CORRELATES`, `DEPENDS-ON`) emitidas como `EnumMember`.
  - Conteúdo de blocos `GUIDELINES` emitido como `String` com modifier `modification` (itálico em temas que suportam).
  - Nova função `_tokenize_chain_value` para tokenizar linhas de chain em códigos, setas e relações.
  - Novos tipos na legend: `Comment` (índice 6), `Operator` (índice 7).
  - Novo modifier na legend: `Modification` (bit 1).

### Changed
- **Semantic tokens agora cobrem todos os elementos visuais do arquivo .syn/.syno** (`semantic_tokens.py`)
  - Elimina a dependência de fallback da gramática TextMate para comentários, setas, relações e conteúdo de GUIDELINES — o LSP é agora a única fonte de coloração para esses elementos.

## [0.14.35] - 2026-03-20

### Added
- **Diagnósticos de compilação publicados para todos os arquivos do workspace** (`server.py`, `converters.py`)
  - Após `loadProject` completar (fresh ou cache hit), diagnósticos do `CompilationResult` são agrupados por arquivo e publicados via `publish_diagnostics`. Erros cross-file (linkagem, ontologia, duplicatas entre arquivos) agora aparecem no Problems panel sem precisar abrir cada arquivo.
  - Nova função `group_diagnostics_by_file()` em `converters.py`: agrupa `ValidationError` por `SourceLocation.file`, resolve paths relativos contra `workspace_root`, converte para `Diagnostic` LSP.
  - Nova função `_publish_compilation_diagnostics()` em `server.py`: orquestra agrupamento e publicação com logging de totais.
  - Custo: <10ms para 107 diagnósticos em 33 arquivos (Projeto_Davi).

### Changed
- **`synesis/validateWorkspace` refatorado para async com compilador completo** (`server.py`)
  - Comando agora usa `SynesisCompiler.compile()` via `run_in_executor` em vez de validação per-file sequencial. Event loop permanece responsivo durante compilação.
  - Usa cache do `loadProject` quando disponível (zero latência adicional).
  - Detecta erros cross-file que a validação per-file não encontra.

## [0.14.34] - 2026-03-18

### Fixed
- **Imports de API privada do compilador migrados para nomes públicos** (`server.py`)
  - `_find_workspace_root`, `_discover_context`, `_invalidate_cache` substituídos por `find_workspace_root`, `discover_context`, `invalidate_cache` no bloco de imports (linha 90-96) e em todos os 11 call sites.
  - Requer `synesis >= 0.4.5`. Aliases backward-compat no compilador garantem que versões anteriores do LSP continuam funcionando.

### Fixed
- **Validação de bundles N-ários truncada para 2 campos** (`template_diagnostics.py`)
  - `_scope_to_bundles()` usava `(bundle[0], bundle[1])` — campos além do 2º eram silenciosamente ignorados.
  - Validação usava `for a, b in bundle_pairs` com XOR binário — incompatível com bundles de 3+ campos.
  - Fix: `_scope_to_bundles` agora retorna `tuple[str, ...]` completo via `tuple(bundle)`. Validação usa `present`/`absent` por contagem de presença parcial — funciona para 2 ou N campos sem regressão nos casos existentes.

## [0.14.33] - 2026-03-17

### Fixed
- **Diagnósticos não aparecem ao abrir workspace** (`server.py`, depende de `synesis>=0.4.4`)
  - **Causa 1 — URI Windows** (`synesis/lsp_adapter.py`): `_find_workspace_root()` transformava `file:///C:/...` em `/C:/...` (inválido no Windows) via `Path(uri.replace("file://",""))` → workspace não encontrado → contexto vazio → zero diagnósticos. Fix no compilador `synesis 0.4.3`: substituído por `urlparse/unquote`. Testado: 0 → 10 diagnósticos em T01.
  - **Causa 2 — Ontologia ausente no contexto LSP** (`synesis/lsp_adapter.py`): `_load_context_from_project` ignorava entradas `INCLUDE ONTOLOGY` do `.synp`, retornando sempre `ontology_index={}` → todos os códigos marcados como "não definidos na ontologia". Fix no compilador `synesis 0.4.4`: bloco de carregamento de ontologias adicionado, mesmo padrão de `compiler.py:parse_ontologies`.
  - **Causa 3 — `loadProject` não disparava revalidação** (`server.py`): documentos com diagnósticos stale do `did_open` (sem contexto) nunca eram revalidados. Fix: após `workspace_cache.put()` e no path de cache-hit, incrementa `_context_versions[ws_key]` e agenda `_revalidate_workspace_deferred()` via `asyncio.ensure_future()` — padrão idêntico ao `did_save` (linhas 1465-1466).

## [0.14.32] - 2026-03-15

### Fixed
- **Semantic tokens emitidos dentro de blocos GUIDELINES** (`semantic_tokens.py`)
  - `_extract_tokens_from_source` não rastreava estado de bloco GUIDELINES — linhas como `Economic:`, `Trust -> "High Trust"`, `GOOD:` dentro de GUIDELINES geravam tokens `Property`/`EnumMember`, que sobrepunham a gramática TextMate da extensão (`semanticHighlighting: true`).
  - Fix: adicionado `in_guidelines` com `_RE_GUIDELINES_START`/`_RE_GUIDELINES_END` (mesmos patterns de `template_diagnostics.py`). Linhas internas não emitem tokens; `GUIDELINES` e `END GUIDELINES` emitem `_TK_KEYWORD` com `_MOD_DECLARATION`.

## [0.14.31] - 2026-03-15

### Fixed
- **Falsos diagnósticos dentro de blocos GUIDELINES** (`template_diagnostics.py`)
  - `_parse_blocks` não rastreava `GUIDELINES ... END GUIDELINES`, causando falsos positivos para qualquer linha `palavra:` ou `PALAVRA` dentro do bloco (ex.: `YES`, `PRESERVE`, `Trust: ...`).
  - Fix: adicionado rastreamento `in_guidelines` idêntico ao já existente em `build_command_diagnostics`, usando os regexes `_GUIDELINES_START_RE` e `_GUIDELINES_END_RE` já definidos no módulo.

## [0.14.30] - 2026-03-15

### Fixed
- **`AttributeError: 'WindowsPath' object has no attribute 'startswith'`** em `getOntologyAnnotations` — segundo ponto de falha (`ontology_annotations.py`)
  - `_source_file()` retornava `location.file` como `WindowsPath`; esse valor chegava em `_file_matches` → `_normalize_path_value(src_file)` → `src_file.startswith("file://")` → crash.
  - Fix: `_source_file()` agora faz `str(val)` antes de retornar, garantindo que o resultado é sempre `str | None`.

## [0.14.29] - 2026-03-15

### Removed
- **`build_command_diagnostics` removido** (`server.py`, `template_diagnostics.py`)
  - Função redundante: o compilador Lark (`validate_single_file` → `_parse_with_error_handling`) já reporta erros de sintaxe com linha/coluna precisos via `propagate_positions=True`.
  - O regex linha a linha não tinha contexto de AST — gerava falsos positivos para qualquer palavra em maiúsculas no início de uma linha (incluindo conteúdo de blocos GUIDELINES, memos analíticos, etc.).
  - Nenhum diagnóstico legítimo era produzido por esta função que o compilador não entregasse com maior precisão.

## [0.14.28] - 2026-03-15

### Fixed
- **`build_command_diagnostics` ignorava conteúdo de blocos GUIDELINES** (`template_diagnostics.py`)
  - O validador regex linha a linha não rastreava contexto de bloco — linhas dentro de `GUIDELINES ... END GUIDELINES` eram analisadas como possíveis comandos, gerando falsos positivos (ex: `YES`, `PRESERVE`).
  - Fix: rastreamento de estado `in_guidelines` com `_GUIDELINES_START_RE` / `_GUIDELINES_END_RE`; linhas dentro do bloco são completamente ignoradas pelo validador.

## [0.14.27] - 2026-03-15

### Fixed
- **Grafo funciona com cursor em ITEM filho de SOURCE** (`symbols.py`)
  - O range do symbol SOURCE não englobava seus children ITEM — ao posicionar o cursor num ITEM, `findSymbolPath` no extension não encontrava o parent SOURCE, impedindo a extração do bibref.
  - Fix: após calcular ranges de todos os children ITEM, o range do SOURCE é expandido para o fim do último child se necessário (LSP: parent range must contain children ranges).

- **`AttributeError: 'WindowsPath' object has no attribute 'startswith'`** em `getOntologyAnnotations` (`ontology_annotations.py`)
  - `SourceLocation.file` é `WindowsPath` no compilador; quando passado como `file_path` diretamente para `_normalize_path_value(value: str)`, o `value.startswith("file://")` falhava.
  - Fix: `file_path = str(file_path)` imediatamente após extrair de `location.file`.

## [0.14.26] - 2026-03-15

### Fixed
- **Document symbols com range de bloco completo** (`symbols.py`)
  - `_make_range` cobria apenas a linha de declaração (`SOURCE @ref`, `ITEM @ref`), não o bloco inteiro.
  - Consequência: ao posicionar o cursor no **conteúdo** de um bloco (abaixo da linha de cabeçalho), `executeDocumentSymbolProvider` não encontrava nenhum símbolo contendo a posição → Graph Viewer e Abstract Viewer reportavam "cursor should be inside a SOURCE or ITEM block".
  - Fix: nova função `_make_block_range` calcula o range do bloco até a linha anterior ao próximo bloco (ou fim do arquivo), usando as posições de todos os nós ordenados. `selection_range` mantém apenas a linha de declaração (para navegação de cursor).

### Added
- **Versões do LSP e compilador no retorno de `loadProject`** (`server.py`)
  - `load_project` agora inclui `lsp_version` e `compiler_version` em todas as respostas de sucesso.
  - Helper `_get_versions()` resolve as versões via `importlib.metadata` com fallbacks.

## [0.14.25] - 2026-03-15

### Added
- **`synesis/getExcerpts`** — novo comando LSP que retorna todos os items de um bibref com seus campos de conteúdo (`extra_fields`, `codes`, `chains`, `line`, `file`), eliminando a necessidade da extensão ler arquivos `.syn` do disco e parsear com regex:
  - `get_excerpts(cached_result, bibref)` adicionado em `explorer_requests.py`
  - Handler `cmd_get_excerpts` registrado em `server.py` seguindo o mesmo padrão dos demais comandos
  - Bibref comparado de forma insensível a `@` e case-insensitive
  - Valores de campos serializados recursivamente para tipos JSON-safe (strings, listas, dicts); `ChainNode` serializado como `"A -> B -> C"`
  - Retorna `{"success": True, "items": [...]}` ou `{"success": False, "error": "..."}` se projeto não carregado

## [0.14.24] - 2026-03-15

### Changed

- **Novos diagnósticos do compilador agora propagados ao editor** (requer `synesis >= 0.4.1`):
  o LSP é um protocol adapter puro — nenhum código foi alterado, mas o compilador passou a emitir
  38 novos tipos de `ValidationError` (Fases 1–4 do plano de implementação de erros), todos
  propagados automaticamente via `converters.build_diagnostics()` → `to_diagnostic()` / `CODE`.
  Categorias de diagnósticos agora cobertas:
  - **Template estrutural** (erros 6, 18, 39–59, 69): campos sem definição `FIELD`, `BUNDLE`
    com 1 campo, `CHAIN` sem `ARITY`, `SCALE` sem `FORMAT`, operadores inválidos em `ARITY`,
    `FORMAT`/`ARITY`/`RELATIONS` em tipos errados, valores duplicados em `VALUES`, etc.
  - **Semântica de anotações** (erros 5, 8, 9, 23, 26, 31–33): ontologia sem `ONTOLOGY FIELDS`,
    `chain:` qualificada sem `RELATIONS` no template (e vice-versa), bloco `ITEM` vazio, valor
    decimal em campo `SCALE` inteiro, código duplicado no mesmo campo.
  - **Cross-entity** (erros 13–15, 68, 70, 71): conceito `chain:` com espaços, nome de conceito
    igual a nome de relação, ontologia duplicada, `SOURCE` duplicado no mesmo arquivo, ontologias
    com `description` idêntica.
  - **Estrutura de projeto** (erros 61–63, 65–67): arquivo `.bib` não encontrado, `.syn`/`.syno`
    não referenciados no `.synp`, `PROJECT` sem `TEMPLATE`, dois blocos `PROJECT`, data
    `MODIFIED` anterior a `CREATED`.
  Cada novo erro carrega `CODE` no padrão `SYNESIS_EXXX` — `code_actions.py` pode realizar
  matching type-safe sem depender de substrings da mensagem.

## [0.14.23] - 2026-03-13

### Changed
- **Fase 0 — Consolidação de `_normalize_code`**: as 7 cópias locais de `_normalize_code`
  em `definition.py`, `explorer_requests.py`, `graph.py`, `hover.py`,
  `ontology_annotations.py`, `references.py` e `rename.py` foram removidas e substituídas
  por `from synesis.ast.normalize import normalize_code as _normalize_code`. Todos os
  call sites permanecem inalterados (alias drop-in). Elimina risco de divergência entre
  implementações e unifica com o compilador.

- **Fase 7 — Pre-filtro de Ontology Annotations por arquivo ativo**
  (`ontology_annotations.py`): quando `active_file` é fornecido, `_merge_code_usage_with_chains`
  agora aplica pre-filtro por source antes de iterar chains — sources de outros arquivos são
  descartados sem processar seus items. Nova função auxiliar `_source_file(src)` extrai o
  path do source node. Resultado filtrado não é armazenado no cache global (evita poluir
  cache com resultado parcial); se o cache completo do projeto já existe, aplica
  `_filter_annotations_by_file` sobre ele como atalho.

## [0.14.22] - 2026-03-13

### Changed
- **Cancelamento de validação em progresso** (Fase 6, padrão Pyright `_backgroundAnalysisCancellationSource`):
  - `SynesisLanguageServer.__init__` ganha `_validation_tasks: dict[str, asyncio.Task]`
  - Nova coroutine `_validate_document_async(ls, uri)`: faz `await asyncio.sleep(0)` antes
    de chamar `validate_document()` — checkpoint que permite cancelamento antes de compilar
    conteúdo já obsoleto; captura `CancelledError` e faz cleanup do dict em `finally`
  - Nova função `_schedule_validation(ls, uri)`: cancela a task anterior para o URI (se
    existir e não concluída) antes de criar nova via `asyncio.ensure_future()`
  - `_run_deferred_validation`: atualizado para chamar `_schedule_validation` em vez de
    `validate_document` diretamente — une debounce (Fase 1) + cancelamento (Fase 6)
  - `did_close`: cancela task em andamento além do timer de debounce

## [0.14.21] - 2026-03-13

### Changed
- **Revalidação deferida de documentos não-focados** (Fase 5, padrão Pyright `program.ts analyze()`):
  - Nova coroutine `_revalidate_workspace_deferred(ls, workspace_key, focused_uri)`: valida o
    documento focado imediatamente (síncrono), depois cede ao event loop via `await asyncio.sleep(0)`
    entre cada documento restante — servidor permanece responsivo para hover/completion durante
    revalidação de arquivos não focados
  - `did_save` (.synp/.synt e .bib) e `did_change_watched_files`: substituem loops síncronos
    bloqueantes por `asyncio.ensure_future(_revalidate_workspace_deferred(...))` — bloqueio
    passa de ~N×50ms para ~50ms (apenas arquivo focado)
  - `did_open` e `did_change`: atualizam `ls._last_focused_uri` para priorização correta
  - `SynesisLanguageServer.__init__` ganha `_last_focused_uri: Optional[str]`

## [0.14.20] - 2026-03-13

### Changed
- **Cache de providers** (Fase 4): resultados de `compute_document_symbols`,
  `compute_semantic_tokens` e `get_codes` agora são cacheados e retornados em 0ms
  quando o conteúdo não mudou entre requests.
  - `symbols.py`: `_SYMBOLS_CACHE: dict[(uri, hash), list]` — cache hit evita
    chamada a `compile_string()` (~3-69ms); limpo a cada novo resultado para manter
    apenas a entrada mais recente
  - `semantic_tokens.py`: `_TOKENS_CACHE: dict[(uri, hash), SemanticTokens]` — cache
    hit evita scan regex linha-a-linha; mesmo padrão de limpeza
  - `explorer_requests.py`: `_CODES_CACHE: dict[cache_key, dict]` — mesmo padrão de
    `_RELATIONS_CACHE` (key via `_relations_cache_key`, max 4 entradas); elimina
    iteração O(codes × items × fields) em requests repetidos (~99% para Explorer refresh
    sem mudanças)

## [0.14.19] - 2026-03-13

### Changed
- **Fingerprint leve com mtime-max** (Fase 3): `_compute_workspace_fingerprint()` substituiu
  SHA1 incremental + `stat()` por arquivo por verificação de `max(mtime)` + contagem de
  arquivos — elimina construção de string e hash criptográfico por arquivo. `import hashlib`
  removido. Semântica preservada: qualquer mudança em `.synp/.syn/.syno/.synt/.bib` altera
  o fingerprint e invalida o cache do workspace.

## [0.14.18] - 2026-03-13

### Changed
- **Dirty flags por documento — cache de validação** (Fase 2, padrão Pyright `WriteableData`):
  - `cache.py`: novo dataclass `FileState` com `content_hash`, `validated_content_hash`,
    `context_version` e `last_diagnostics`
  - `SynesisLanguageServer.__init__` ganha `_file_states: dict[str, FileState]` e
    `_context_versions: dict[str, int]`
  - `validate_document`: antes de compilar, verifica se `content_hash` e `context_version`
    não mudaram desde a última validação; se não mudaram, republica os diagnósticos cacheados
    sem chamar `validate_single_file` (0ms vs 3-69ms)
  - `did_save` e `did_change_watched_files`: fazem bump de `_context_versions[workspace_key]`
    ao invalidar caches, forçando revalidação de todos os docs do workspace
  - `did_close`: remove `FileState` do dict para evitar memory leak
  - **Ganho principal:** ao salvar `.syn` sem mudar `.synt`, os outros docs abertos no
    workspace não são recompilados (context_version não mudou + content não mudou)

## [0.14.17] - 2026-03-13

### Changed
- **Debounce de 300ms no `did_change`** (`server.py`): validação por keystroke substituída
  por timer de debounce — padrão Pyright `scheduleReanalysis`. Ao digitar 10 caracteres
  rapidamente, apenas 1 validação é disparada (~300ms após a última tecla), eliminando
  ~80% do CPU desperdiçado durante digitação ativa.
  - `SynesisLanguageServer.__init__` ganha `_pending_validations: dict[str, TimerHandle]`
    e `_validation_debounce_s: float = 0.3`
  - `did_change` cancela o timer anterior para o URI e agenda novo via `loop.call_later()`
  - `did_close` cancela timer pendente para evitar validação após fechar documento
  - `did_open` e `did_save` mantêm validação **imediata** (ação explícita do usuário)
  - Extrai helper `_run_deferred_validation(ls, uri)` como função de módulo (thread-safe)

## [0.14.16] - 2026-03-06

### Fixed
- **GUIDELINES reconhecido como comando válido em `.synt`**: `_allowed_commands()` em `template_diagnostics.py` agora inclui `"GUIDELINES"` e `"END GUIDELINES"` na lista de comandos válidos para arquivos de template
  - Bug: o LSP gerava falso warning `Comando invalido 'GUIDELINES'` ao abrir templates `.synt` com blocos `GUIDELINES...END GUIDELINES`
  - Causa: a lista `_allowed_commands("synt")` não havia sido atualizada quando o suporte a `GUIDELINES` foi adicionado ao compilador (`synesis 0.3.0`)

## [0.14.15] - 2026-02-28

### Fixed
- **Graph Viewer mostra apenas relações do SOURCE atual**: `_triples_for_bibref()` em `graph.py` agora prioriza extração direta dos chains dos ITEMs do SOURCE (escopo restrito), ao invés de filtrar `all_triples` do projeto inteiro por presença de código
  - Bug: `Ctrl+Alt+G` gerava grafo ilegível incluindo relações de outros SOURCEs que compartilhavam os mesmos códigos
  - Mecanismo: Stage 1 anterior coletava códigos do SOURCE e varria `all_triples` globais, trazendo triples de outras fontes
  - Solução: Stage 1 agora itera `source.items → item.chains` e extrai triples diretamente; filtro por `all_triples` ficou como fallback (Stage 2)
- Graph Viewer (`Ctrl+Alt+G`) agora exibe apenas as relações CHAIN definidas nos ITEMs do SOURCE onde o cursor está posicionado

## [0.14.14] - 2026-02-05

### Fixed
- **CODE occurrence duplication in OntologyAnnotationExplorer**: Adicionada função `_dedupe_occurrences()` em `ontology_annotations.py` para eliminar duplicatas
  - Bug: campos CODE apareciam duplicados (2x) no Ontology Annotations Explorer
  - Mecanismo: `_build_occurrences` não tinha deduplicação final, permitindo que a mesma occurrence fosse adicionada múltiplas vezes
  - Solução: Implementada mesma função `_dedupe_occurrences()` de `explorer_requests.py` (Phase 1 only - exact dedup)
  - Normalização de field names para lowercase evita duplicatas "CODE" vs "code"
- Ontology Annotations Explorer agora mostra cada occurrence CODE apenas 1x (comportamento idêntico ao Code Explorer)

### Architecture
- **Consistência**: `ontology_annotations.py` e `explorer_requests.py` agora usam mesma lógica de deduplicação
- **Fix at source**: Correção no LSP (server-side) ao invés de compensação no cliente
- **Exact-match only**: Apenas Phase 1 deduplication (file/line/column/context/field) sem proximity heuristics

## [0.14.13] - 2026-02-05

### Fixed
- **CHAIN last-occurrence-only bug**: Removida Phase 2 "semantic deduplication" de `_dedupe_occurrences()` que colapsava occurrences próximas (≤5 linhas)
  - Bug: quando um código (ex: CCS_Support) aparecia em múltiplas CHAINs consecutivas no mesmo ITEM, apenas a última occurrence era retornada
  - Mecanismo: Phase 2 agrupava por (file, field, context) e mantinha apenas linha mais alta, colapsando todas as 4 chains em uma só
  - Solução: Phase 1 (exact dedup por file/line/column/context/field) é suficiente - cenários de near-duplicate já prevenidos por: (1) item dedup por `id()`, (2) `found_any=True` defense, (3) linker's `existing_keys` check
- Code Explorer agora mostra TODAS as occurrences de códigos em campos CHAIN, não apenas a última

### Architecture
- **Lição aprendida**: Heurísticas baseadas em proximidade para deduplicação são perigosas - removem dados legítimos silenciosamente
- **Princípio**: Sempre preferir exact-match deduplication ao invés de proximity-based heuristics

## [0.14.12] - 2026-02-05

### Fixed
- **CODE occurrence duplication (root cause)**: `get_codes()` agora deduplica items por identidade de objeto (`id(item)`) após normalização de códigos, eliminando duplicação quando chaves diferentes (ex: "A201" e "a201") mapeiam para o mesmo ItemNode
- **Defensive fix in `_append_precise_occurrences`**: Marca `found_any=True` mesmo quando occurrence já existe em `seen`, prevenindo execução indevida do fallback que adiciona localização do bloco ITEM
- **Field name normalization**: `_dedupe_occurrences()` agora normaliza field names para lowercase em ambas as fases de deduplicação (exact + semantic), capturando duplicatas com diferença de case ("code" vs "CODE")
- Code Explorer e Ontology Annotations Explorer agora mostram apenas occurrences nas linhas exatas dos campos CODE/CHAIN, não no início do bloco ITEM

### Architecture
- Implementação de 3 camadas de defesa (defense in depth): (1) dedup items por `id()`, (2) `found_any` defensivo, (3) field name normalization
- Pattern de deduplicação por `id(item)` alinhado com `ontology_annotations.py:_add_item_to_usage` (já implementado)
- Remoção de banda-aid client-side (VSCode extension) que compensava incorretamente o problema na fonte

## [0.14.11] - 2026-02-05

### Fixed
- `_dedupe_occurrences()` agora usa deduplicação semântica para remover duplicatas com linhas próximas (≤5 linhas), mantendo a localização mais específica (linha maior = mais dentro do bloco)
- Code Explorer não mostra mais duplicatas de códigos CODE com linha do ITEM + linha do campo (ex: linha 115 ITEM + linha 117 CODE)
- Correção definitiva para problema de múltiplas fases de compilação (transformer + linker) gerando localizações ligeiramente diferentes do mesmo código

## [0.14.10] - 2026-02-04

### Fixed
- `_dedupe_occurrences()` agora inclui `column` na chave de deduplicação (correção definitiva para duplicatas CODE/CHAIN)
- Tree views do Explorer não mostram mais ocorrências duplicadas (localização ITEM + CODE)
- Correção complementar ao synesis v0.2.9 para garantir deduplicação em camada LSP

## [0.14.9] - 2026-02-04

### Fixed
- Minor fixes

## [0.14.8] - 2026-02-04

### Fixed
- `synesis/getCodes` agora respeita campos CODE/CHAIN definidos no template ao calcular ocorrências e contagens.
- Hover agora exibe ajuda para campos em SOURCE/ITEM/ONTOLOGY e resume blocos conforme o template.
- `synesis/getCodes` remove duplicatas de ocorrências e mantém a localização mais precisa por linha.
- `synesis/getRelationGraph` voltou a filtrar por bibref usando `code_usage` com fallback por fontes.
- `synesis/getOntologyTopics` agora aceita hierarquias simples sem bloco `ONTOLOGY`.
- Rename de códigos em `.syn` passa a funcionar mesmo sem template carregado (fallback).

### Changed
- Completion passa a disparar também em `:` e `>` e sugere ontologia automaticamente.

### Planned
- Centralizar lista de comandos/keywords no compilador/gramatica e expor ao LSP, evitando duplicacao em `template_diagnostics.py`.

## [0.14.7] - 2026-02-04

### Fixed
- `synesis/getCodes` gerando campos duplicados (correção complementar)
- `_dedupe_occurrences()` agora inclui `column` na chave de deduplicação para remover duplicatas exatas
- Tree views do Explorer agora mostram apenas 1 ocorrência por CODE/CHAIN (não mais localização ITEM + localização CODE) 

## [0.14.6] - 2026-02-04

### Fixed
- `synesis/getCodes` e `synesis/getOntologyAnnotations` agora alinham `code_locations` com o campo real do template quando a chave vem como `code`/`codes`, garantindo linha/coluna exatas para campos CODE com nomes customizados.

## [0.14.5] - 2026-02-04

### Fixed
- `synesis/getCodes` agora utiliza localizações precisas de CODE/CHAIN mesmo quando o template não reconhece o nome do campo, reduzindo fallback por item.

## [0.14.4] - 2026-02-04

### Changed
- `synesis/getCodes` agora usa localizações exatas fornecidas pelo compilador para CODE/CHAIN (inclui multiline), evitando fallback regex.

### Fixed
- Ontology annotations agora retornam posições exatas de CODE/CHAIN usando `code_locations` e `node_locations` do compilador.

## [0.14.3] - 2026-02-03

### Changed
- Versao agora derivada do `pyproject.toml` via metadata do pacote, evitando duplicacao.

## [0.14.2] - 2026-02-03

### Fixed
- Code explorer now indexes `CHAIN` fields and `ChainNode` occurrences correctly (codes + positions).
- Ontology annotations now detect `CHAIN` occurrences and merge chain usage with code usage.
- Relation graphs now filter by current SOURCE bibref, reducing graph size to relevant chains.
- Hover now recognizes compound bibrefs with hyphens and dots (e.g. `@martinez-gordon2022`).

### Planned

- Code lens (reference counts)
- Call hierarchy support
- Folding ranges

## [0.14.1] - 2026-02-03

### Fixed

- Relations now resolve locations via `relation_index` when available (compiler provenance).
- Explorer requests fall back to `item.source.location` when `item.location` is missing.
- Ontology annotations file filtering now normalizes `file://` URIs.

## [0.14.0] - 2026-02-03

### Added

- Command `synesis/debug/projectInfo` to expose project stats and timing metadata.

### Changed

- `synesis/loadProject` now supports `synpPath` and reuses cached data when the workspace fingerprint is unchanged.
- `synesis/getCodes` now returns ontology codes even when `usageCount` is 0.
- Relation and ontology requests reuse cached results to reduce repeated computation.

### Fixed

- Graph filtering by bibref now includes chain-based relations (`ChainNode`).
- Hover/definition/references/rename normalize ontology codes and bibrefs consistently.
- `synesis/getAbstract` now resolves abstracts from the bibliography referenced by the project.

## [0.13.0] - 2026-02-02

### Added - Phase 3: Advanced LSP Features

**Task 3.1: textDocument/references**
- **New LSP feature**: Implementa Find All References para codes e bibrefs
- **Implementation**: New module `synesis_lsp/references.py`
  - `compute_references()`: Main function finding all references to symbols
  - `_find_code_references()`: Finds all code usages across workspace
  - `_find_bibref_references()`: Finds all bibref usages
  - `_convert_to_lsp_location()`: Converts 1-based compiler coordinates to 0-based LSP
  - Supports `includeDeclaration` parameter to include/exclude definition
- **Integration**: Feature handler added to `server.py` for TEXT_DOCUMENT_REFERENCES
- **Tests**: 11 tests added (`test_references.py` - NEW FILE)
  - Tests for code and bibref references
  - Tests for declaration inclusion/exclusion
  - Tests for bibref normalization

**Task 3.2: textDocument/codeAction**
- **New LSP feature**: Implementa Code Actions (Quick Fixes) para erros comuns
- **Implementation**: New module `synesis_lsp/code_actions.py`
  - `compute_code_actions()`: Generates code actions for diagnostics
  - `_suggest_field_corrections()`: Suggests similar field names using Levenshtein distance
  - `_suggest_required_field()`: Suggests inserting missing required fields
  - `_levenshtein_distance()`: Calculates edit distance for smart suggestions
  - Quick fixes for: unknown fields, required fields missing, typos
- **Smart suggestions**: Uses edit distance algorithm (max 3 changes) to find similar fields
- **Integration**: Feature handler added to `server.py` for TEXT_DOCUMENT_CODE_ACTION
- **Tests**: 24 tests added (`test_code_actions.py` - NEW FILE)
  - Tests for field correction suggestions
  - Tests for Levenshtein distance calculation
  - Tests for field name extraction from diagnostic messages
  - Tests for multiple suggestions and filtering

**Task 3.3: Workspace Diagnostics**
- **New feature**: Valida todos os arquivos Synesis no workspace, não apenas abertos
- **Implementation**: New module `synesis_lsp/workspace_diagnostics.py`
  - `compute_workspace_diagnostics()`: Validates all Synesis files in workspace
  - `_find_synesis_files()`: Recursively discovers .syn, .synp, .synt, .syno files
  - `validate_workspace_file()`: Validates individual file
  - Returns map of URI → Diagnostics for all files
- **Command**: `synesis/validateWorkspace` triggers workspace-wide validation
- **Integration**: Command handler added to `server.py`
- **Tests**: 18 tests added (`test_workspace_diagnostics.py` - NEW FILE)
  - Tests for file discovery in subdirectories
  - Tests for validation error handling
  - Tests for empty/nonexistent workspaces
  - Tests for individual file validation

### Impact

- **Find All References**: IDE-standard feature now available for Synesis symbols
- **Quick Fixes**: Intelligent corrections reduce typos and speed up development
- **Workspace Validation**: Catch errors across entire project, not just open files
- **Developer Experience**: Synesis LSP now provides modern IDE features on par with mainstream languages

### Test Coverage

- **314 tests total** (261 from Phases 1+2 + 53 from Phase 3)
- **53 new tests** added across Phase 3 tasks (11 + 24 + 18)
- All tests passing ✅

### Files Added

- `synesis_lsp/references.py` - Find All References implementation
- `synesis_lsp/code_actions.py` - Code Actions (Quick Fixes)
- `synesis_lsp/workspace_diagnostics.py` - Workspace-wide validation
- `tests/test_references.py` - 11 tests
- `tests/test_code_actions.py` - 24 tests
- `tests/test_workspace_diagnostics.py` - 18 tests

### Files Modified

- `synesis_lsp/server.py` - Added 3 new feature handlers + 1 command
- `CHANGELOG.md` - Documented Phase 3 implementation

## [0.12.0] - 2026-02-02

### Added - Phase 2: Completeness Endpoints

**Task 2.1: synesis/getOntologyTopics**
- **New endpoint**: `synesis/getOntologyTopics` extracts hierarchical topic structure from `.syno` files
- **Hierarchical parsing**: Respects indentation to build tree of concepts with levels (0, 1, 2...)
- **Implementation**: New module `synesis_lsp/ontology_topics.py`
  - `get_ontology_topics()`: Main function extracting topics from cached LinkedProject
  - `_parse_syno_file()`: Parses individual `.syno` files respecting indentation
  - Supports both space-based (4 spaces = 1 level) and tab-based indentation
  - Returns topics with: name, level, file (relative), line, children (recursive)
- **Integration**: Command handler added to `server.py`
- **Tests**: 13 new tests added (`test_ontology_topics.py` - NEW FILE)
  - Tests for empty ontology, hierarchical parsing, deep nesting, multiple roots
  - Tests for tab indentation, empty lines, relative paths, error handling

**Task 2.2: synesis/getOntologyAnnotations**
- **New endpoint**: `synesis/getOntologyAnnotations` cross-references ontology concepts with annotations
- **Implementation**: New module `synesis_lsp/ontology_annotations.py`
  - `get_ontology_annotations()`: Returns all ontology concepts with their occurrences in `.syn` files
  - `_build_occurrences()`: Builds detailed occurrence list with exact positions
  - `_find_code_in_item()`: Searches for code in item fields (CODE, CHAIN, etc.)
  - Returns annotations with: code, ontologyDefined, ontologyFile, ontologyLine, occurrences
  - Occurrences include: file, itemName, line, column, context ("code"/"chain"), field
- **Active file filtering**: Optional `activeFile` parameter filters occurrences to specific file
- **Integration**: Command handler added to `server.py`
- **Tests**: 15 new tests added (`test_ontology_annotations.py` - NEW FILE)
  - Tests for empty ontology, multiple concepts, active file filtering
  - Tests for occurrence extraction from fields and chains
  - Tests for relative paths and error handling

**Task 2.3: synesis/getAbstract**
- **New endpoint**: `synesis/getAbstract` extracts ABSTRACT field from `.syn` files
- **Implementation**: New module `synesis_lsp/abstract_viewer.py`
  - `get_abstract()`: Main function supporting both LinkedProject extraction and direct file parsing
  - `_extract_from_linked_project()`: Fast path using cached compilation result
  - `_parse_abstract_from_file()`: Fallback parsing directly from file
  - Handles multiline ABSTRACT fields with indentation continuation
  - Returns: abstract (text), file (relative), line (start line of ABSTRACT field)
- **Flexible parsing**:
  - Case-insensitive field name recognition
  - Supports both same-line (`ABSTRACT: text`) and multiline formats
  - Handles empty lines within ABSTRACT
- **Integration**: Command handler added to `server.py`
- **Tests**: 19 new tests added (`test_abstract_viewer.py` - NEW FILE)
  - Tests for simple and multiline abstracts
  - Tests for case insensitivity, relative paths, missing abstract
  - Tests for LinkedProject extraction and direct file parsing

### Impact

- **Ontology Topics Explorer**: Now operates 100% via LSP (no regex fallback)
- **Ontology Annotations Explorer**: Now operates 100% via LSP with precise positioning
- **Abstract Viewer**: Now operates 100% via LSP (eliminates SynesisParser dependency)
- **VSCode Extension**: Eliminates all remaining regex-based local parsing
- **Data Quality**: All endpoints return relative paths and 1-based line numbers (LSP standard)

### Test Coverage

- **261 tests total** (43 from Phase 1 + 47 from Phase 2 + 171 existing)
- **47 new tests** added across Phase 2 tasks (13 + 15 + 19)
- All tests passing ✅

### Files Added

- `synesis_lsp/ontology_topics.py` - Topic hierarchy extraction
- `synesis_lsp/ontology_annotations.py` - Ontology-annotation cross-referencing
- `synesis_lsp/abstract_viewer.py` - ABSTRACT field extraction
- `tests/test_ontology_topics.py` - 13 tests
- `tests/test_ontology_annotations.py` - 15 tests
- `tests/test_abstract_viewer.py` - 19 tests

### Files Modified

- `synesis_lsp/server.py` - Added 3 new command handlers
- `CHANGELOG.md` - Documented Phase 2 implementation

## [0.11.0] - 2026-02-02

### Fixed - Phase 1: Critical LSP Fixes

**Task 1.3: getRelationGraph Bibref Filter**
- **Bibref extraction**: Enhanced `_item_bibref()` with additional fallback strategies
  - Now checks: `bibref`, `source_bibref`, `bibref_id`, `ref`, `source.bibref`, `parent.bibref`
  - Fixes empty graph results when items lack direct bibref attributes
- **Code extraction**: Added `_iter_codes_from_item_all()` without ontology filter
  - Fallback now extracts ALL codes from sources, not just ontology-defined codes
  - Fixes missing codes in bibref-filtered graphs
- **Debugging**: Added comprehensive logging to `get_relation_graph()`
  - Logs bibref filtering steps, code counts, and triple filtering
- **Tests**: 4 new tests added (`test_graph.py`)
  - `test_filter_by_bibref_with_source_reference`
  - `test_filter_by_bibref_without_at`
  - `test_filter_by_bibref_sources_fallback`
  - `test_filter_by_nonexistent_bibref`

**Task 1.2: getRelations Location and Type**
- **Type detection**: Enhanced `_extract_chain_type()` to distinguish "qualified" vs "simple"
  - Qualified: chains with explicit type attribute or "::" separator
  - Simple: plain triples without type prefix
  - Added `_chain_to_string()` helper for format-based detection
- **Location extraction**: Improved `_index_chain()` with priority-based location lookup
  - Priority: `tuple[3]` → `chain.location` → `dict["location"]` → `item.location`
  - Ensures all relations have location and type fields
- **Tests**: 5 new tests added (`test_explorer_requests.py`)
  - `test_get_relations_qualified_type`
  - `test_get_relations_simple_type`
  - `test_get_relations_location_from_tuple`
  - `test_get_relations_dict_location`
  - `test_get_relations_fallback_to_item_location`

**Task 1.4: Template Diagnostics Logging**
- **Enhanced logging**: Added detailed logging to `validate_document()`
  - Template discovery steps logged (cache → auto-discovery)
  - Template diagnostics generation logged with counts
  - Publishing success/failure logged with error details
- **Debug command**: Added `synesis/debug/diagnostics` command
  - Returns diagnostic system status
  - Shows cache availability, template availability, and field specs
  - Useful for troubleshooting validation issues
- **Tests**: 5 new tests added (`test_server_diagnostics.py` - NEW FILE)
  - `test_validate_document_publishes`
  - `test_validate_document_template_integration`
  - `test_validate_document_disabled`
  - `test_debug_diagnostics_command`
  - `test_debug_diagnostics_no_cache`

**Task 1.1: getCodes Exact Occurrences**
- **Exact positioning**: Added field-level and token-level position tracking
  - New `_find_code_in_field_value()`: finds exact token positions within field values
  - New `_extract_field_location()`: extracts field start line/column
  - New `_stringify_value()`: converts field values to searchable strings
- **Enhanced `_build_code_occurrences()`**:
  - Now calculates exact line/column for each code within field values
  - Handles multiline field values (splits by '\n', tracks line offsets)
  - Extracts chain.location when available (not just item.location)
  - Graceful fallback to item.location when field location unavailable
- **Tests**: 4 new tests added (`test_explorer_requests.py`)
  - `test_get_codes_exact_positions`
  - `test_get_codes_multiline_field`
  - `test_get_codes_fallback_to_item_location`
  - `test_get_codes_with_chain_location`

### Impact

- **Graph Viewer**: Now works correctly with bibref filter (no more empty graphs)
- **Relation Explorer**: All relations now have location and type fields
- **Code Explorer**: Codes now show exact positions, not just item-level positions
- **Diagnostics**: Template validation now visible with enhanced logging
- **Extension**: Reduced/eliminated fallback to regex parsing in VSCode extension

### Test Coverage

- **43 tests total** (18 graph + 20 explorer + 5 diagnostics)
- **18 new tests** added across Phase 1 tasks
- All tests passing ✅

## [0.10.4] - 2026-02-02

### Fixed

- **Project loading**: `synesis/loadProject` agora detecta `.synp` quando o
  `workspaceRoot` aponta para arquivo ou pasta.
- **Explorer codes**: `synesis/getCodes` inclui `occurrences` e faz fallback
  via `sources/items` quando `code_usage` não está disponível.
- **Relations**: `synesis/getRelations` agora inclui `location` e `type` com
  parsing mais robusto de CHAINs.
- **Relation graph**: filtro por `bibref` em `synesis/getRelationGraph` foi
  corrigido com normalização e fallback via `sources/items`.
- **Paths**: caminhos relativos normalizados para formato POSIX nas respostas.

## [0.10.3] - 2026-02-01

### Fixed

- **LSP features**: corrigida a resolucao do workspace cache para handlers de
  hover/definition/inlay/signature/rename em Windows quando o rootUri chega
  como `file:///` (fallback para `workspaceFolders`).

## [0.10.2a3] - 2026-02-01

### Changed

- **Empacotamento**: bump de versão para release de teste no TestPyPI.

## [0.10.2a1] - 2026-01-31

### Changed

- **Empacotamento**: bump de versão para release de teste no TestPyPI.

## [0.10.1] - 2026-01-31

### Fixed

- **Semantic Tokens**: legenda agora usa strings e instância fresca para evitar crash no initialize.

## [0.10.0] - 2026-01-30

### Added

- **Relation Graph** (`synesis_lsp/graph.py`) (Step 10a - P3)
  - `synesis/getRelationGraph` gera código Mermaid.js a partir de `all_triples`
  - Filtragem opcional por `bibref` (mostra apenas relações dos códigos usados)
  - Sanitização de IDs para compatibilidade com Mermaid.js
  - Deduplicação de triples no grafo

- **Signature Help** (`synesis_lsp/signature_help.py`) (Step 10b - P3)
  - `textDocument/signatureHelp` com trigger character `:`
  - Detecta padrão `campo:` e exibe definição do FieldSpec
  - Mostra tipo, escopo e descrição do campo do template
  - Inclui `ParameterInformation` com tipo esperado do valor

- **Rename** (`synesis_lsp/rename.py`) (Step 10c - P3)
  - `textDocument/rename` renomeia bibrefs e códigos em todo o workspace
  - `textDocument/prepareRename` verifica se símbolo é renomeável
  - Para bibrefs: busca `@bibref` em todos os arquivos .syn referenciados
  - Para códigos: busca em arquivos .syno (definição) e .syn (uso via code_usage)
  - Produz `WorkspaceEdit` com `TextEdit` por arquivo
  - Lê arquivos do disco para encontrar ocorrências textuais com word boundary

## [0.9.0] - 2026-01-30

### Changed

- **Integração error_handler** (`synesis_lsp/converters.py`) (Step 9 - P2)
  - `enrich_error_message(exc, source, filename)` usa `create_pedagogical_error` do compilador
  - Enriquece exceções Lark encapsuladas (__cause__) com contexto, sugestões e exemplos
  - `_humanize_expected(tokens)` converte nomes de tokens Lark para texto legível em português
  - `build_diagnostic` agora adiciona tokens esperados humanizados para SyntaxError
  - Fallback gracioso: se error_handler não disponível, usa mensagem original
  - `_validate_document` e `loadProject` agora usam mensagens enriquecidas em seus exception handlers

## [0.8.0] - 2026-01-30

### Added

- **Go-to-Definition** (`synesis_lsp/definition.py`) (Step 8 - P2)
  - `textDocument/definition` resolve @bibref → SourceNode.location e código → OntologyNode.location
  - Combina paths relativos do compilador com workspace_root para URI completo
  - Conversão automática de posições 1-based (compilador) para 0-based (LSP)
  - Reutiliza `_get_word_at_position` do hover.py

- **Autocomplete** (`synesis_lsp/completion.py`) (Step 8 - P2)
  - `textDocument/completion` com trigger character "@"
  - Bibrefs após @: label=@bibref, detail=autor (ano), insert_text sem @
  - Códigos da ontologia: label=conceito, detail com contagem de usos
  - Campos do template: label=nome:, detail=tipo (escopo), documentation=descrição
  - Degradação graciosa: retorna lista vazia se cache vazio

## [0.7.0] - 2026-01-30

### Added

- **Inlay Hints** (`synesis_lsp/inlay_hints.py`) (Step 7 - P2)
  - `textDocument/inlayHint` exibe (Autor, Ano) inline após cada @bibref
  - Usa regex para localizar @bibrefs e busca na bibliography do CompilationResult em cache
  - Suporte a range filtering para limitar hints à área visível do editor
  - Formatação: sobrenome do primeiro autor + ano (ex: "Silva, 2023")
  - Degradação graciosa: retorna [] se cache vazio ou bibliography ausente

## [0.6.0] - 2026-01-30

### Added

- **Explorer Requests** (`synesis_lsp/explorer_requests.py`) (Step 6 - P1)
  - `synesis/getReferences` → lista de SOURCEs com bibref, itemCount, fields, location
  - `synesis/getCodes` → lista de codigos com usageCount e ontologyDefined
  - `synesis/getRelations` → lista de triples (from, relation, to)
  - Substitui parsers regex do Explorer com dados reais do compilador
  - Degradacao graciosa: retorna success=False se cache vazio

## [0.5.0] - 2026-01-30

### Added

- **Hover** (`synesis_lsp/hover.py`) (Step 5 - P1)
  - `textDocument/hover` com informacao contextual baseada no workspace_cache
  - @bibref → titulo, autor, ano, tipo (via bibliography do CompilationResult)
  - campo: → tipo, escopo, descricao (via template.field_specs)
  - codigo → conceito, descricao, campos, contagem de uso (via linked_project.ontology_index)
  - Degradacao graciosa: retorna None se cache vazio
  - Helper `_get_word_at_position` para extracao de palavra sob cursor
  - Helper `_is_field_name` para detecao de nomes de campo

## [0.4.0] - 2026-01-30

### Added

- **Document Symbols** (`synesis_lsp/symbols.py`) (Step 4 - P1)
  - Outline view via `textDocument/documentSymbol` usando `compile_string()`
  - SOURCE → Class com children ITEM → Method (hierarquia por bibref)
  - ONTOLOGY → Struct
  - PROJECT → Namespace (quando disponivel)
  - Fallback regex para arquivos com erros de sintaxe
  - Conversao automatica de posicoes 1-based (compilador) para 0-based (LSP)
  - Handler `textDocument/documentSymbol` registrado no servidor

## [0.3.0] - 2026-01-30

### Added

- **WorkspaceCache** (`synesis_lsp/cache.py`)
  - Cache de `CompilationResult` por workspace com `CachedCompilation` dataclass
  - Operacoes: `get`, `put`, `invalidate`, `has`
  - Invalidacao automatica em `didSave` e `didChangeWatchedFiles` para todos os tipos Synesis

- **Custom Request: `synesis/loadProject`** (Step 1 - P0)
  - Compila projeto completo via `SynesisCompiler` e armazena em cache
  - Retorna estatisticas do projeto (source_count, item_count, etc.)
  - Tratamento de `SynesisSyntaxError` com localizacao
  - Funcao helper `_resolve_workspace_root` para resolver workspace via params, documentos abertos ou workspace folders

- **Custom Request: `synesis/getProjectStats`** (Step 2 - P0)
  - Retorna estatisticas do projeto a partir do cache (sem recompilar)
  - Requer `synesis/loadProject` previo

- **Semantic Tokens** (`synesis_lsp/semantic_tokens.py`) (Step 3 - P1)
  - Colorizacao semantica via analise do texto-fonte linha a linha
  - Tokens: Keyword (SOURCE/ITEM/ONTOLOGY/END), Variable (@bibref), Property (campo:), String (valores entre aspas), EnumMember (codigos/valores simples), Namespace (PROJECT/TEMPLATE/INCLUDE)
  - Encoding delta LSP conforme especificacao
  - Handler `textDocument/semanticTokens/full` registrado no servidor

### Changed

- `did_save` agora invalida `workspace_cache` para `.synp`, `.synt`, `.bib`, `.syn`, `.syno`
- `did_change_watched_files` estendido para processar `.syn` e `.syno`

## [0.1.0] - 2026-01-03

### Added

- **LSP Server** (`synesis_lsp/`)
  - Servidor LSP com pygls para validacao em tempo real
  - Handlers: `didOpen`, `didChange`, `didClose`, `didSave`
  - Invalidacao automatica de cache ao salvar `.synp`, `.synt`, `.bib`
  - Monitoramento de arquivos de contexto via `workspace/didChangeWatchedFiles`
  - Configuracao `synesis.validation.enabled` para habilitar/desabilitar validacao
  - Tratamento robusto de excecoes (servidor nunca crasha)

- **Converters** (`synesis_lsp/converters.py`)
  - Conversao `SourceLocation` (1-based) para LSP `Range` (0-based)
  - Mapeamento `ErrorSeverity` para `DiagnosticSeverity`
  - Builder de `Diagnostic` com fallback para erros mal-formados

- **VSCode Extension** (`vscode-extension/`)
  - Cliente LSP em TypeScript com `vscode-languageclient`
  - Syntax highlighting via TextMate grammar (`.syn`, `.synp`, `.synt`, `.syno`)
  - Configuracao de Python path e trace level
  - Auto-indentacao e bracket matching
  - Empacotamento como `.vsix`

- **Compiler Adapter** (em `synesis/lsp_adapter.py` no compilador)
  - Funcao `validate_single_file()` para validacao in-memory
  - Descoberta automatica de contexto (`.synp`, `.synt`, `.bib`)
  - Cache de `ValidationContext` com validacao por mtime
  - 13 testes unitarios passando

### Architecture

- Decisao arquitetural documentada em ADR-002 (`docs/ADR-002.md`)
- LSP opera como Protocol Adapter puro (sem logica de validacao propria)
- Fonte unica de verdade: compilador Synesis
- Fluxo unidirecional: Editor -> LSP -> Compilador -> Diagnosticos
