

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
