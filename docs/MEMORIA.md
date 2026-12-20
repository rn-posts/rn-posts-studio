

### 2026-12-20 — v107: cota do Cloudflare (só FLUX) + limpeza dos modelos Groq

- **Pedido:** depois do deploy do v106, a geração de imagem passou a falhar (`429 ... you have used up your daily free allocation of 10,000 neurons`).
- **Causa raiz:** a cota grátis da Cloudflare é **10.000 neurons/dia compartilhados por todos os modelos da conta**. Custo por imagem: `@cf/black-forest-labs/flux-1-schnell` ≈ 77 neurons (≈130 imagens/dia); `@cf/leonardo/phoenix-1.0` e `@cf/leonardo/lucid-origin` ≈ 2.400 neurons cada (≈4/dia). O rodízio dos 3 (v106) fazia 2 de cada 3 gerações custarem ≈2.400 → a cota do dia acabava em poucas imagens.
- **Alteração 1 — cota:** `estilos_card._CLOUDFLARE_MODELOS` agora só com `@cf/black-forest-labs/flux-1-schnell`. O rodízio já suporta vários modelos: se a conta virar paga, basta reativar os Leonardo na tupla.
- **Alteração 2 — Groq:** `main.GROQ_MODELOS` sem `llama-3.3-70b-versatile`, `llama-3.1-8b-instant` e `llama-4-scout` (descontinuados, respondiam 404 no log); restam `openai/gpt-oss-120b` e `openai/gpt-oss-20b`.
- **Alteração 3 — `traducao_psi` mais tolerante:** a falha `resposta fora do formato` vinha de o JSON do `gpt-oss` chegar **cortado** (modelo de raciocínio consome parte do `max_tokens` "pensando"), e com isso o viés psicológico caía no fluxo antigo. Agora `traducao_psi._json_tolerante` aceita cercas de markdown, vírgula sobrando e resposta cortada (aproveita o trecho final como `sujeito`); o `max_tokens` do gpt-oss subiu de 2500 para 3500; e o log passa a dizer o motivo exato de uma rejeição (`campos curtos` / `citou pessoa` / `citou louca`).
- **Observação:** a cota de imagem do Gemini no free tier é zero (429 permanente), então o FLUX segue como o único gerador de imagem recorrente e gratuito.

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
