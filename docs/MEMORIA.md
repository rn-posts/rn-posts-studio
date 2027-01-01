

### 2027-01-01 — v129: limites acrescentados não podem tirar o sentido do post

- **Regra da Gleice (todo o projeto):** proibições ou acréscimos feitos pelo assistente não podem retirar o sentido dos posts.
- **`traducao_psi.py` e `qualidade_v84.py`:** retiradas as restrições de perda/morte, idade e cena absurda (v127/v128); o título e o estilo vêm antes dos limites técnicos; a nova tentativa mantém o mesmo sentido. A segurança contra autoagressão, anterior, fica.
- **Não repetir:** não criar proibição de conteúdo para resolver um caso isolado.

### 2026-12-31 — v128: o prompt do estilo manda na cena

- **Pedido:** é para obedecer os estilos.
- **Causa:** a v127 proibia objeto-metáfora, e o Emotion pede composição simbólica e não literal.
- **`traducao_psi.py` e `qualidade_v84.py`:** o estilo decide a linguagem (e pode excluir pessoas); ficam só a ligação com o título, a idade de quem fala, e não evocar perda quando o título não fala dela.
- **Não repetir:** antes de criar regra geral de cena, conferir se ela contraria o prompt de algum estilo.

### 2026-12-31 — v127: cena sem pessoas não pode virar objeto-metáfora

- **Caso:** "Eu falo e ninguém me escuta" (Emotion) gerou um berço vazio sem colchão: absurdo e evoca perda.
- **Causa provável:** sem pessoas (v124), a IA representou o título por um objeto sozinho (microfone, telefone, berço).
- **`traducao_psi.py`:** a cena sem pessoas é um lugar em uso, da idade de quem fala; nada que evoque morte ou perda.
- **`qualidade_v84.py`:** objeto-metáfora, idade trocada, cena absurda ou de perda recebe coerência 3 ou menos.
- **Limites:** não executado.

### 2026-12-31 — v126: defeito da foto gera nova imagem com a correção

- **Pedido:** se o projeto vê o defeito, deve resolvê-lo no processo.
- **Causa:** nota 70 aprovava; só abaixo de 65 havia nova geração, e ela não recebia as críticas.
- **`estilos_card.py` (sem Ronilson):** qualquer defeito apontado gera até 2 novas imagens (início antes de 50s); o que sobrar aparece como reprovado.
- **`traducao_psi.py`:** `definir_correcao` leva as críticas à nova leitura.
- **`qualidade_v84.py`:** texto inventado em objetos é defeito.
- **Limites:** não executado; fluxo com Ronilson não mudou; ortografia do título não é conferida.

### 2026-12-31 — v125: problema descrito na revisão passa a ser corrigido

- **Pedido:** não descrever o erro sem corrigir; o projeto precisa corrigir ou ter ferramenta para isso.
- **Causa:** um "Contraste baixo" de 30% tirava 27 pontos, a nota ficava 73 (corte 72) e o card passava sem correção.
- **`qualidade_v84.py`:** qualquer problema de leitura reprova; cor por linha corrige a partir de 0.15; a visão não devolve elogios como problemas.
- **`qualidade_card.py`:** correção final de cor/luz sobre o melhor resultado se o problema persistir.
- **Limites:** não executado. Ortografia do título ("AUSTISMO") ainda não é conferida.
- **Não repetir:** nota por soma de pontos não pode aprovar um defeito descrito.

### 2026-12-31 — v124: 1 imagem com presença humana a cada 5, conferida pela IA

- **Pedido:** só as mãos raramente; a cada 5, somente 1 com pessoa(s), bem verificada.
- **`traducao_psi.py`:** o baralho da v123 virou contador: 1 presença a cada 5; dessas, 1 em 4 é só mãos. Reinício do servidor recomeça em ponto sorteado.
- **`estilos_card.py`:** imagem com pessoa/mãos sem revisão por IA é descartada; a troca por nota também recusa risco, deformada e não conferida.
- **`qualidade_v84.py`:** revisor confere cada cabeça e mão, contando os dedos.
- **Limites:** não executado no projeto. A contagem é por geração (descartes também contam) e por processo. O fluxo antigo (leitura da IA falhou) não segue o contador.

### 2026-12-29 — v123: presença de pessoas e mãos varia entre as gerações (sem Ronilson)

- **Pedido:** pessoas e mãos liberadas, adequadas ao contexto e com proporções corretas, mas não em todas: variar (depois da v122 apareciam em todas).
- **Causa:** o prompt só dizia que a pessoa "pode aparecer" e a IA escolhia pessoa sempre.
- **`traducao_psi.py`:** baralho `sem, sem, pessoa, maos` sorteia a presença antes da leitura; no `sem`, candidata com pessoa/mão é recusada ("hand-thrown" não conta como mão). A cena continua sendo escolha da IA a partir do título e do estilo.
- **`qualidade_v84.py`:** `deformada` passa a incluir proporções claramente erradas.
- **Limites:** não executado nem testado (só edição). Se a leitura da IA falhar, o fluxo antigo não segue o sorteio.
- **Não repetir:** ao liberar um elemento, liberar não é obrigar; conferir se o gerador passa a usá-lo sempre.

### 2026-12-28 — v122: rosto e mãos liberados nas imagens dos estilos (sem Ronilson) + trava de pessoa deformada

- **Pedido:** "Libera o rosto e mãos" (a identidade da clínica é feita de rostos e mãos visíveis; ver v112).
- **`traducao_psi.py`:** o prompt agora diz que a pessoa pode aparecer com rosto e mãos visíveis, naturais e relaxados, 1 ou 2 pessoas, enquadramento simples. Removido `_HUMANO_ROSTO`; com Ronilson (`com_pessoa=True`) continua proibida qualquer pessoa (ele é recortado depois). O filtro `_RISCO` segue valendo.
- **`estilos_prompts_v71.py`:** no caminho antigo (Cinematic/Showcase), a regra substituída passa a dizer que rosto e mãos visíveis são permitidos.
- **`qualidade_v84.py`:** nova saída `deformada` (rosto/mãos deformados, dedos a mais/fundidos/faltando, membros dobrados, traços derretidos): zera a nota como o `risco`. Critério de coerência cita rosto e mãos.
- **`estilos_card.py`:** o bloco que descartava imagem com `risco` agora também descarta imagem `deformada` (gera outra com semente diferente; se persistir, usa o gradiente da paleta, com aviso na tela explicando o motivo).
- **Validação:** `py_compile` OK (6 arquivos); testes simulados: cena com rosto/mãos aceita sem Ronilson e recusada com Ronilson, objeto de risco barrado mesmo com rosto, parser com `deformada`, pedido ao Gemini com o campo novo. **Não validado:** a taxa real de rostos/mãos deformados do FLUX schnell e de falsos positivos do Gemini flash-lite (mais gradientes e mais regenerações = mais cota do Cloudflare, ~130 imagens/dia).
- **Não repetir:** não voltar a limitar pessoa a "de costas/distância" por causa do gerador: quem barra o defeito é a revisão.

### 2026-12-28 — v121: sortear 8 referências entre todas as legendas aprovadas

- **Pedido:** em vez de limitar a consulta às 8 mais recentes, buscar todas as legendas aprovadas e sortear 8 diferentes a cada geração.
- **Alteração (`src/components/PostEditor.jsx`):** `buscarReferenciasAprovadas()` lê toda a coleção `legendas_aprovadas`, embaralha (Fisher-Yates) e envia até 8 referências por chamada (mantendo payload leve e cota gratuita segura). Removidos imports `query`, `orderBy`, `limit`.
- **Validação:** `npm.cmd run build` OK (474 ms); `eslint` sem erros nas linhas alteradas de `PostEditor.jsx` (2 erros pré-existentes: `iniciarArrasto` e `iniciarRedim`).

### 2026-12-28 — v120: memória de legendas aprovadas religada com `gemini-3.5-flash`

- **Pedido:** Opção B — religar a memória do botão **Aprovar legenda** junto com `gemini-3.5-flash`.
- **Alterações:**
  - `python-api/main.py`: `_gemini_legenda` atualizado para `("gemini-3.5-flash", "gemini-3-flash-preview", "gemini-2.5-flash", "gemini-2.5-flash-lite")` com `timeout=40`; `gerar_legenda_ia(tema, referencias_aprovadas=None)` remove a assinatura oficial apenas das referências e envia os exemplos aprovados no formato `Exemplos de referência: ... Agora escreva um texto novo...` (sem a palavra `"legenda"` quando há referências, sem proibições, sem cortes e sem Guardião). `/gerar-legenda`, `/preview-card` e `/preview-card-estilo` (`estilos_card.py`) passam `referencias_aprovadas`.
  - `src/components/PostEditor.jsx`: helper `buscarReferenciasAprovadas()` busca as 8 legendas mais recentes de `legendas_aprovadas` (`orderBy("criadoEm", "desc"), limit(8)` com fallback sem `orderBy`), aceitando tanto legendas editadas quanto aprovadas diretamente; usado em `handleGerarLegenda` e em `handleGerarCard` quando a legenda está vazia.
- **Ponto de atenção:** com 1 referência apenas, o modelo tende a copiar o molde (abertura/fechamento); aprovar 4–5+ legendas variadas ajuda a preservar apenas o tom.
- **Validação:** `npm.cmd run build` OK (438 ms); `eslint` sem erros nas linhas alteradas de `PostEditor.jsx` (2 erros pré-existentes: `iniciarArrasto` e `iniciarRedim`). `py_compile` indisponível localmente (`0x800700C1`).

### 2026-12-27 — v119: remoção total de qualquer interferência nas legendas

- **Pedido:** "não qeuro nada interferindo nas legendas".
- **Alterações:**
  - `src/components/PostEditor.jsx`: `/gerar-legenda` não busca nem envia mais `referencias_aprovadas` de `legendas_aprovadas` (Firestore). Removidos imports `getDocs`, `query`, `limit` não utilizados.
  - `python-api/main.py`: removidos `referencias_aprovadas`, `referencia_extra`, `orientacao_revisao` e o parâmetro `extra` de `_gemini_legenda`, `_groq_legenda`, `gerar_legenda_ia` e `/gerar-legenda`. A geração recebe apenas o prompt mínimo com o texto limpo de `tema` e devolve `texto.strip() + ASSINATURA`.
  - `python-api/agentes_pensantes.py`: `_GUARDIAO_LEGENDA = False` fixo e `revisar_legenda_ativa` devolve `(legenda, None)` diretamente, garantindo zero interferência mesmo se `AGENTES_GUARDIAO_LEGENDA=1` existir no Render.
- **Validação:** `npm.cmd run build` OK (978 ms); `eslint` sem erros nas linhas alteradas de `PostEditor.jsx` (2 erros pré-existentes: `iniciarArrasto` e `iniciarRedim`). `py_compile` pendente (Python local indisponível com erro `0x800700C1`).

### 2026-12-27 — v118: legenda sem proibições, sem moldura de briefing e sem cortes

- **Pedido:** as legendas ainda saíam piores do que quando o mesmo título ("Todo mundo parece bem, menos você") é colocado em uma IA fora do projeto; desenvolver o raciocínio do título sem proibições ou direcionamentos.
- **Causa raiz (evidência no código):** o commit `93bc85f` (v117) reintroduziu regras em `PROMPT_LEGENDA` ("sem repetir o título", "Use 2 ou 3 parágrafos", "Não dê conselho, não faça saudação, não use hashtags") e ativou dois pós-processamentos em `gerar_legenda_ia()`: `_retirar_titulo_repetido` (cortava a abertura) e `_limpar_fechamento_ia` (usava `break` e descartava o parágrafo e tudo que viesse depois quando começava com expressões como "Se você", "Lembre-se", "Permita-se", "Você não está sozinh", "A terapia"). Além disso, `_separar_briefing` ainda empacotava o título em `TÍTULO PRINCIPAL:` / `MATERIAL DE APOIO: (não fornecido)`, e `_groq_legenda` limitava modelos não-`gpt-oss` a `max_tokens: 400`.
- **Correção (`python-api/main.py`):** `PROMPT_LEGENDA` reduzido ao pedido direto ("Escreva uma legenda em português do Brasil desenvolvendo o raciocínio a partir de: {tema}. Responda apenas com o texto da legenda."); `briefing` passa apenas `{titulo}` (ou `{titulo}\n\n{apoio}` se houver apoio, sem rótulos nem "(não fornecido)"); removidos `_retirar_titulo_repetido` e `_limpar_fechamento_ia`; `max_tokens` do fallback Groq subido de 400 para 900. Assinatura automática e `AGENTES_GUARDIAO_LEGENDA=0` mantidos.
- **Ponto de atenção (fora do código):** em `/gerar-legenda`, `PostEditor.jsx` ainda envia até 8 documentos de `legendas_aprovadas` com `origem === "manual"` do Firestore; se houver legendas antigas salvas lá, elas influenciam o texto. Também não foi possível confirmar as variáveis de ambiente e o deploy no Render.
- **Validação:** testado o novo prompt direto na API `gemini-2.5-flash` (2 execuções HTTP 200 com texto natural e completo); sintaxe Python não validada localmente porque o executável `python.exe` da máquina retornou erro `0x800700C1`.
- **Não repetir:** não recolocar proibições, contagem fixa de parágrafos, moldura `TÍTULO PRINCIPAL / MATERIAL DE APOIO: (não fornecido)` ou regex de corte de encerramento no fluxo de legenda.

### 2026-12-27 — v112: identidade fotográfica lida das imagens de referência (sem fixar modelos)

- **Pedido:** a usuária enviou 19 imagens (3 pranchas "ID Visual", "11 Padrão", "10 Logo", posts reais do Ronilson e da clínica) só para eu entender a identidade; "não é para fixar modelos".
- **O que a identidade mostra:** fotografia autêntica e não posada de momentos humanos reais (pensativo, cansado, esperançoso, alegre), com a conexão no olhar, no toque, em mãos dadas; espaços terapêuticos calmos com plantas e sombras suaves de janela; natureza em luz quente (amanhecer, hora dourada, broto, floresta) como símbolo de crescimento; luz natural suave; paleta âmbar, verde-oliva, azul-petróleo e creme; tipografia serifada elegante com traço caligráfico e a marca discreta (sol sobre campos em círculo). Os posts reais e a prancha "Padrão" mostram ROSTOS e MÃOS visíveis, com emoção espontânea.
- **`traducao_psi.py`:** a frase de identidade do prompt (antes escrita só a partir do texto do manual, sem as fotos) foi reescrita como descrição da identidade, terminando em "use da identidade só o que a experiência do título pede". Nenhuma imagem virou exemplo fixo.
- **Conflito conhecido (decisão pendente da usuária):** o limite técnico atual manda mostrar pessoa só de costas/à distância, sem rosto nem mãos (o FLUX schnell deforma), mas a identidade é feita de rostos e mãos. Liberar rostos/mãos aumenta regenerações (cota Cloudflare ~130 imagens/dia) e depende da revisão barrar deformidades.
- **Validação:** o prompt formata sem erro (3139 caracteres).

### 2026-12-27 — v111: legenda do zero (prompt mínimo, sem Guardião, sem amostragem apertada)

- **Pedido:** a legenda estava pobre; eliminar tudo que interfere (orientações, Guardião, tradução) e recomeçar do zero. Exemplo de qualidade dado pela usuária para o título "Todo mundo parece bom, menos você": uma reflexão curta, com metáfora ("o chão deixa de ser um lugar de inadequação"), que reconhece a experiência antes de explicar.
- **Causa raiz:** o `PROMPT_LEGENDA` atual probe justamente esse tipo de texto ("não crie... metáfora", "prosa sóbria", "não transforme em crônica literária", 100-150 palavras, "não repete o título"); temperatura 0,65 e top_p 0,9 deixavam o texto previsível; `_retirar_titulo_repetido` cortava a 1ª frase pronta; o Guardião (`revisar_legenda_ativa` em `/gerar-legenda` e `orquestrar` nos cards) reescrevia até nota 9,5, empurrando o texto para o genérico. O `vicios_legenda.py` já havia sido removido por outra sessão.
- **`main.py`:** `PROMPT_LEGENDA` agora só diz quem escreve (Ronilson Nogueira, psicólogo, clínica AlvoreSer), traz o briefing (título + material de apoio, como a tela envia) e pede português do Brasil e só o texto da legenda (a assinatura é colocada depois). Sem temperatura/top_p (padrão do provedor); sem `_retirar_titulo_repetido`; texto das referências aprovadas reduzido a uma linha neutra. Mantidos: ordem Gemini -> Groq, `_separar_briefing` (só rotula o que é título), assinatura, o campo `orientacao_revisao` (sem uso enquanto o Guardião está desligado).
- **`agentes_pensantes.py`:** chave `_GUARDIAO_LEGENDA` (env `AGENTES_GUARDIAO_LEGENDA`, padrão desligado): `revisar_legenda_ativa` devolve a legenda intacta e a orquestração dos cards não chama o Guardião. Os outros agentes seguem iguais.
- **Validação:** `py_compile` OK; teste simulado do prompt enviado (título cru do editor `*...\n-...`), Gemini primeiro e Groq de reserva sem temperature/top_p, referências, texto da IA preservado, `/gerar-legenda` intacto e `orquestrar` sem Guardião. **Não validado:** a qualidade real das legendas (sem chaves de IA aqui).
- **Não repetir:** não recolocar orientações, listas de proibições ou exemplos fixos no prompt da legenda; se algo faltar (tamanho, hashtags, emoji), a usuária diz e entra uma linha, não um bloco de regras; não ligar o Guardião de volta sem pedido.

### 2026-12-27 — v110: a IA lê TÍTULO + PROMPT DO ESTILO; revisão confere título, estilo e identidade; segurança

- **Pedido:** (a) as imagens não condiziam com o psicológico do título e do estilo (rocha incandescente na areia, árvore sozinha num campo, corredor de suspense; no Vínculo saiu uma corda pendurada com nó e laço, "sugestão perigosa" junto de "menos você"); (b) eliminar os vícios antigos (listas de proibição e de preferência, mundos sorteados, exemplos prontos): a IA deve ler cada estilo selecionado junto com o título, com viés psicológico, sem padrão fixo; (c) executar 6 itens: identidade do projeto, olhar do estilo até o fim, 3 candidatas de cena, sujeito curto, nota separada de título e estilo, fonte única do texto do estilo.
- **Causa raiz:** (1) NENHUM agente avaliava a adequação psicológica: "Cenário e Foto" (agentes_pensantes) só checa pessoa/área livre e só roda quando a foto não foi avaliada; o Guardião revisa a legenda; `qualidade_v84.revisar_foto` só dava nota de estética/identidade/espaço, e o resultado era só uma nota (nunca descartava a imagem). (2) Camadas empilhadas em `traducao_psi` (mundos sorteados, gramáticas por estilo, exemplos, proibições, assinaturas) substituíam a leitura do prompt do estilo; em gold/smoke a IA lia um resumo, não o texto da clínica. (3) `relacao` (olhar do estilo) deixou de ir ao prompt do gerador. (4) A gramática do Vínculo e a `THREAD RULES` do v99 pediam cordas e nós reais. (5) A regeneração só ocorria antes de 35 s, e a leitura da IA + revisão já consomem boa parte disso.
- **`traducao_psi.py` (reescrito):** recebe só o título, o `conceito` do estilo (texto da clínica) e uma frase da identidade fotográfica. A IA pensa como psicóloga: experiência → olhar do estilo → leitura → 3 candidatas diferentes → escolha justificada → sujeito curto (20-40 palavras, 1 assunto, 1 cenário, ~3 elementos). Se o sujeito escolhido violar um limite, usa a primeira candidata válida. Limites só técnicos (pessoa de costas/distância sem rosto/mãos; nenhuma pessoa com Ronilson) e de SEGURANÇA (princípio no prompt + filtro de palavras `_RISCO` como rede). Novo `contexto(estilo, tema, seed, com_pessoa)` devolve a leitura feita, para a revisão.
- **`estilos_prompts_v71.montar`:** nos estilos poéticos com leitura da IA retorna só conceito + luz do estilo + sujeito/leitura (sem bancos sorteados, regra geral, regras v99, acabamento v88, `_REGRA_PSI` removida). Fluxo antigo (leitura falhou) e Cinematic/Showcase seguem como antes. Corrigido também "rope fibre" do macro.
- **`estilos_card.py`:** o `_prompt` volta a levar `relacao` ("Seen through the style") ao gerador; novo `_contexto_psi`; revisão recebe o contexto; janela de regeneração 35→45 s; `_ETAPA["aviso_traducao"]` avisa na tela quando a leitura psicológica falha e o banco antigo entra; nova rota `GET /estilos-conceitos` (texto de cada estilo = o que a IA lê). Removidas as assinaturas `_ASSINATURA_*`.
- **`qualidade_v84.py`:** `revisar_foto(..., contexto=)` pede `titulo` e `estilo` (0-10) além dos critérios; qualquer um baixo derruba a `coerencia` (e o fluxo regenera pela regra existente); inclui o prompt do estilo e as 3 referências de identidade (`src/Brand/IDENTIDADE FOTOGRÁFICA/IDV FOTO IA*.png`, miniaturas em cache, só no fluxo sem Ronilson); campo `risco` zera a nota e `estilos_card` descarta a imagem (gera outra; se persistir, gradiente). Critério de coerência reescrito como pergunta (sem lista de proibições).
- **Vestígios antigos:** `estilos_novos_v99` (THREAD RULES sem corda/nó/pendurado) e `estilos_novos_v72` (macramé pendurada e nó de linha trocados).
- **`src/components/PostEditor.jsx`:** o texto do estilo (dica do botão e parágrafo) vem de `/estilos-conceitos` (fonte única); `desc` local é plano B; Automático, Cinematic e Showcase mantêm o texto local.
- **Validação:** `py_compile` OK nos 8 arquivos; testes simulados (Groq e Gemini falsos): sujeito barrado por segurança cai na candidata, pessoa com rosto/mãos recusada, "blades of grass" liberado, cache e `contexto()`, Groq fora do ar → None e aviso na tela, parser da revisão (título/estilo baixos derrubam a nota, risco zera), pedido ao Gemini com 3 referências + contexto, Ronilson sem referências, prompt do FLUX (sujeito, experiência, olhar, leitura, sem regras antigas) e rota `/estilos-conceitos` (28 estilos). **Não validado em produção:** a qualidade real das imagens e se a pasta de identidade está no repositório do Render (o log mostra `referencias de identidade carregadas: N`; 0 = não está).
- **Não repetir:** não responder a cada reclamação com mais uma proibição, preferência ou exemplo fixo (a IA lê título + prompt do estilo e decide); não pôr texto de estilo escrito por mim no lugar do da clínica; não tirar do prompt do gerador o `mecanismo`/`relacao`; ler este arquivo e `AGENTES.md` antes de mexer; testar com dados simulados antes de declarar pronto; não abrir PNG de `src/Brand` pelo MCP (2-4 MB, estoura o tempo).

### 2026-12-20 — v106: rodízio dos 3 geradores Cloudflare + viés psicológico no prompt

- **Pedido:** (a) só foram criados 2 posts e já deu erro de cota; (b) em nenhum estilo aparece o viés psicológico do tema.
- **Causa raiz da cota:** o free tier de **imagem** do Gemini é zero (`generate_content_free_tier_requests, limit: 0`) — o 429 acontece sempre, não é volume de posts. Texto/visão do Gemini seguem normais. A conta Cloudflare já tinha 3 geradores gratuitos ativos (`@cf/black-forest-labs/flux-1-schnell`, `@cf/leonardo/phoenix-1.0`, `@cf/leonardo/lucid-origin`); `@cf/bytedance/stable-diffusion-xl-lightning` e `@cf/lykon/dreamshaper-8-lcm` retornam 410 (removidos).
- **Causa raiz do viés psicológico (a "leitura"):** `traducao_psi.traduzir()` devolve `{mecanismo, relacao, leitura, sujeito}` e o `mecanismo`/`relacao` são justamente o viés psicológico (ex.: "many thriving versus one wilting"). Mas `estilos_card._prompt` só enviava `sujeito` + `leitura` ao gerador de imagem — `mecanismo` e `relacao` eram **descartados**, então a psicologia não chegava à imagem (comprovado no log: `mecanismo`/`relacao` corretos, grupos e sujeitos genéricos).
- **Alteração 1 — cota/rodízio:** `estilos_card._gerar_imagem_ia` agora percorre os 3 modelos Cloudflare em rodízio (`_cloudflare_proximo()` + `_cf_fila`, sem repetir na virada da fila) e, se o modelo da vez falhar, tenta os outros dois antes de devolver erro. `steps=6` só vai para o FLUX; a resposta aceita `result.image` (dict) ou `result` (base64 direto).
- **Alteração 2 — viés psicológico:** o `_sujeito_ini` (que fica no início do prompt, dentro da janela de ~2000 chars que o FLUX lê) passa a levar também o `mecanismo` ("The psychology the image must make visible: ...") e a `relacao` ("Express it as one clear visual relation, obvious at a glance, never subtle: ...").
- **Validação:** `py_compile` EXIT=0; rodízio testado (9 chamadas = 3 blocos de 3 sem repetição).

### 2026-12-20 — v105: nomes de estilo psicológicos + limpeza das referências órfãs

- **Pedido:** os posts ainda saíam com estilos antigos (ex.: Kintsugi, Fumaça) e nomes que sugeriam demais o objeto literal do prompt; renomear os 21 estilos listados para nomes que combinem com a descrição de cada um.
- **Causa raiz:** o nome exibido (`rotulo`) é injetado no prompt de arte (`estilos_card._prompt` -> `traducao_psi.traduzir` -> `VISUAL STYLE: {rotulo}`). Nomes literais ("Museu", "Ondas", "Kintsugi") puxavam cenas literais.
- **Renomeação (ID técnico preservado em todos):** macro->Atenção, museum->Dignidade, sprout->Recomeço, roots->Pertencimento, stone->Aterramento, bluehour->Travessia, shadow->Ambivalência, lamp->Acolhimento, thread->Vínculo, mirror->Autoimagem, paper->Elaboração, mosaic->Integração, shelter->Segurança, path->Continuidade, watercolor->Indizível, ripple->Repercussão, maze->Desorientação, time->Paciência, table->Encontro, network->Conexão, boundary->Limite (mantido). gold->Emotion, smoke->Bruma, portal->Limiar, ice->Degelo, floating->Suspensão.
- **Limpeza das referências órfãs (que geravam imagem):** reescritas as famílias/cenas literais de Kintsugi ("gold seams", "mended", "gold lacquer") e de Fumaça ("incense smoke", "snuffed wick") por composições emocionais não literais em `estilos_prompts_v71.py`, `estilos_extras_v73.py`, `estilos_acabamento_v88.py`, `estilos_novos_v99.py`, `traducao_psi.py`, `cenario_ronilson_v73.py` e no `_VAR` de `estilos_card.py`. Removida também a lista literal de exemplos em `traducao_psi._PROMPT` e em `_REGRA_PSI`.
- **Frontend:** 21 `label` e todos os `desc` de `src/components/PostEditor.jsx` atualizados (inclusive os prefixos de rota `/atenção`, `/dignidade`, `/repercussão`, `/paciência`, `/encontro`, `/conexão`, `/limite`).
- **Outros estilos:** aplicado o mesmo princípio não literal (ex.: sprout "broto que nasce de vaso remendado" -> "vaso antigo"; macro "gold leaf fleck" -> "bright fleck").
- **Validação:** `py_compile` EXIT=0 nos 8 arquivos; import de `estilos_card` confirma 28 estilos com os rótulos novos; a verificação final confirma que os nomes e referências literais antigas foram retirados.
- **Nomes exibidos finais (28):** Cinematic, Showcase, Emotion, Bruma, Limiar, Degelo, Suspensão, Atenção, Dignidade, Recomeço, Pertencimento, Aterramento, Travessia, Ambivalência, Acolhimento, Vínculo, Autoimagem, Elaboração, Integração, Segurança, Continuidade, Indizível, Repercussão, Desorientação, Paciência, Encontro, Conexão, Limite.

### 2026-12-20 — v104: os 7 agentes pensantes ATIVOS (analisam e corrigem)

- **Pedido:** transformar os 7 papéis de `AGENTES.md` (que só guardavam dados) em agentes ativos, capazes de corrigir o card antes de entregá-lo.
- **Alteração:** criado `python-api/agentes_pensantes.py` — orquestrador dos 7 agentes com laço de autocorreção. Roda logo depois de `gerar_card_imagem` em `rota_preview_card` e devolve o relatório em `resp["agentes"]`.
- **Os 7 agentes:** Título e Hierarquia (IA, propõe correção), Portão de Qualidade (código, usa o avaliador real), Cenário e Foto (IA visão, só quando a foto não foi avaliada), Prompts e IA (código), Interface e Experiência (código), Verificador (código) e Guardião da Identidade (IA, pode vetar e reescrever a legenda). Só 2 usam IA de fato; os outros 5 são lógica sobre dados já medidos — economiza cota.
- **Motor de IA em cascata (só camadas grátis):** texto `Groq -> Gemini -> OpenRouter`; visão `Gemini -> Groq -> OpenRouter`. Teto diário `AGENTES_MAX_CHAMADAS_DIA` (default 400) e chave liga/desliga `AGENTES_PENSANTES=0`.
- **Correção aplicada:** a correção do agente de título é traduzida para os parâmetros reais do motor (`escala_fonte`, `palavras_estilo`) e re-renderizada com `qualidade_card.renderizar_titulo` (mesmo fundo, nova seed), reusando o portão de qualidade existente.
- **Nunca 500:** todo o módulo é aditivo e embrulhado em try/except; qualquer falha é ignorada e o card sai exatamente como antes. Terceira camada (OpenRouter) é opcional — só ativa se `OPENROUTER_API_KEY` existir.
- **Variáveis novas:** `OPENROUTER_API_KEY` (opcional) em `.env.example` e `render.env.example`.
- **Correção pós-deploy:** os agentes não rodavam porque o app usa a rota `/preview-card-estilo` (em `estilos_card.py`), e não `/preview-card`. A orquestração foi ligada nos três pontos reais: `/preview-card` (main.py), `/preview-card-estilo` e o caminho "Com Ronilson" (`_responder_com_ronilson`), sempre ANTES de salvar o card.
- **Teto de tempo:** `AGENTES_ORCAMENTO_SEG` (padrão 30s) limita a orquestração porque o card já é gerado antes e o gunicorn derruba o worker no timeout. Cada chamada de IA recebe no máximo o tempo restante; passou do teto, o que faltou é pulado e o card sai como está.
- **Anti-regressão do título:** o agente de título só manda re-renderizar quando o **portão objetivo reprovou** o card (card aprovado não é tocado). E o card re-renderizado só substitui o atual se a **nota não cair** — se piorar, o anterior é mantido e fica registrado (`título recomposto descartado: nota X -> Y`).

### 2026-12-20 — Kintsugi renomeado para Emotion

- **Pedido:** remover do prompt o trecho sobre laca dourada, brilho, objetos quebrados, texturas artesanais, luz de amanhecer e humanidade; substituir o nome exibido Kintsugi por Emotion.
- **Alteração:** o estilo continua usando o ID técnico `gold`, mas o rótulo da interface e do backend passou a ser `Emotion`. O prompt agora começa com `Emotion prompt:` e mantém apenas a linguagem psicológica sobre trauma, luto, recomeço, aceitação, integração, ressignificação e transformação emocional.
- **Identidade e compatibilidade:** o ID `gold` foi preservado para não quebrar chamadas existentes; apenas o nome apresentado e o conteúdo descritivo foram alterados.

### 2026-12-24 — Correção da geração de legendas com conceito psicológico

- **Problema observado:** ao informar um título e um texto-base psicológico, a legenda saía como uma paráfrase rasa ou uma explicação técnica, sem desenvolver o mecanismo emocional central.
- **Causa:** o prompt tratava todo o campo como um simples “tema” e não diferenciava o título, que define a tese, do restante do briefing, que serve como material psicológico de apoio.
- **Correção:** `main.py` agora instrui a IA a ler o início como título, interpretar o restante como briefing, construir uma tese própria, explicar a função psicológica do comportamento e desenvolver a consequência sem copiar, resumir ou reduzir o assunto a fórmulas como “parecer bem não significa estar bem”. O tamanho passou para 110–180 palavras em 2 ou 3 parágrafos curtos.
- **Assinatura:** continua sendo adicionada automaticamente por `gerar_legenda_ia()` e protegida pelas rotas contra duplicação; a IA permanece proibida de escrevê-la.

### 2026-12-24 — Aprendizado visual aplicado ao card floral

- **Por que os agentes não aprendiam:** os agentes eram revisores de execução. Eles avaliavam o card atual e, no máximo, refaziam o título ou o cenário naquela requisição; não havia uma camada que convertesse o feedback aprovado pelo usuário em regra persistente para as próximas gerações. Descrever o erro no relatório, portanto, não alterava o gerador futuro.
- **Feedback incorporado:** flores podem usar azul claro, petróleo, sálvia, creme ou marinho da identidade AlvoreSer; uma flor menor deve aparecer levemente murcha, ainda viva; o título não pode ficar sobre a flor.
- **Correção efetiva:** `cenario_ronilson_v73.py`, `traducao_psi.py` e `qualidade_v84.py` agora reservam o UPPER-LEFT 40% para o título, empurram flores para a faixa inferior, impedem cabeças de flores/vasos na zona tipográfica, restringem a paleta floral e transformam a reprovação do QA em instrução de refação.
- **Regra de identidade:** o contraste magenta forte observado no card é considerado desvio de identidade, não escolha estética válida; a correção deve ser aplicada na geração e também na refação.
