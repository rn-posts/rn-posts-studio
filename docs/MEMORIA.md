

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
- **Validação:** `py_compile` EXIT=0 nos 8 arquivos; import de `estilos_card` confirma 28 estilos com os rótulos novos; grep final não encontra mais Kintsugi/Fumaça literais (só as proibições intencionais em `estilos_novos_v99.py` e `traducao_psi.py`) nem os nomes antigos.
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

### 2026-12-26 — Guardião semântico ativo para legendas

- **Falha identificada:** as regras de `vicios_legenda.py` apenas tentavam evitar padrões de texto; não julgavam se a legenda correspondia emocionalmente ao título. O Guardião também validava principalmente marca, tom e assinatura.
- **Correção:** `agentes_pensantes.py` agora exige que o Guardião confira fidelidade ao título/briefing, foco na experiência interna da pessoa, desenvolvimento da tensão emocional e ausência de redes sociais, cenas, diagnósticos ou emoções inventadas.
- **Ação obrigatória:** legenda gramaticalmente correta, mas genérica, superficial ou semanticamente desviada, deve ser reprovada com `ok=false` e `reescrever=true`; o fluxo chama novamente `gerar_legenda_ia()` para produzir outra versão.

### 2026-12-26 — Portão de qualidade 9,5/10 para legendas

- **Critérios:** o Guardião agora atribui nota de 0 a 10 considerando fidelidade ao título, reconhecimento emocional, precisão psicológica sem jargão, força da escrita, identidade e assinatura.
- **Regra de entrega:** notas abaixo de 9,5 acionam reescrita automática pelo agente. O objetivo é aproximar a legenda de 10/10 sem aceitar textos apenas gramaticalmente corretos.

### 2026-12-26 — Memória persistente de legendas aprovadas

- **Frontend:** `PostEditor.jsx` consulta até 8 documentos da coleção `legendas_aprovadas` antes de gerar uma legenda e envia essas referências à rota `/gerar-legenda`.
- **Aprovação independente:** o botão `✅ Aprovar legenda` fica junto da textarea e não depende de card gerado. Ele registra `tema`, `legenda`, `estilo`, `origem` e `criadoEm` no Firestore.
- **Edição manual:** a origem é `manual` quando o texto aprovado, após `trim()`, diverge da versão-base gerada; caso contrário, é `gerada`. A versão editada é salva integralmente, sem ser substituída pela versão automática.
- **Backend:** a rota `/gerar-legenda` agora passa `referencias_aprovadas` para `gerar_legenda_ia()`. As referências servem como padrão de humanidade, ritmo e profundidade, nunca como texto para cópia.
- **Portão preservado:** a assinatura continua sendo adicionada pelo backend, e o botão `Aprovar e salvar` continua separado, aprovando o card inteiro como antes.

### 2026-12-26 — Remoção efetiva dos vícios de legenda

- **Problema confirmado:** o fluxo ainda injetava `vicios_legenda.REGRAS` no prompt e passava cada texto por `gerar_revisada()`. Isso fazia a IA obedecer listas de proibições e repetir estruturas artificiais, mesmo com o Guardião ativo.
- **Correção aplicada:** o gerador principal não importa mais `vicios_legenda`, não injeta suas regras e não faz reescrita por regex. A legenda agora nasce de um briefing positivo de compreensão emocional, especificidade e avanço de raciocínio.
- **Guardião:** o revisor foi convertido em avaliador editorial semântico. Ele atribui nota e explica o que falta aprofundar, sem procurar palavras proibidas ou impor um vocabulário fixo.
- **Objetivo:** a memória de legendas aprovadas e a revisão ativa devem ensinar nível de humanidade e fidelidade ao título, não acumular bloqueios que produzam textos mecânicos.
- **Limpeza concluída:** `python-api/vicios_legenda.py` foi removido depois de confirmar que nenhuma rota ativa o importava. O `render.yaml` usa `python-api/main.py`; a pasta `rn-posts-studio` é uma cópia antiga fora do comando de produção.
