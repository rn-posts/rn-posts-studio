# Memória do Projeto AlvoreSer

> Memória operacional curta e cumulativa. Registrar somente fatos úteis para futuras correções. Não guardar segredos, chaves, tokens ou dados pessoais.

## Identidade protegida

- O projeto deve continuar reconhecível; melhorias devem ser localizadas ou aditivas.
- A marca, o tom, o propósito e a hierarquia visual existentes não devem ser substituídos para resolver um defeito técnico.
- O custo deve permanecer zero por padrão.
- Diagnóstico visível é preferível a comportamento silenciosamente incorreto.

## Problemas recorrentes e conhecimento atual

### 1. Título com altura ou quebra incorreta

- **Sintoma:** título/subtítulo não respeita a composição esperada ou o texto parece não mudar após uma correção.
- **Conhecimento:** houve uma correção relacionada à contagem de linhas, teto de altura e limitação pelo rosto. A lógica pode estar no código sem que isso prove que o deploy publicado a está executando.
- **Causas a separar:** deploy não entrou no ar; o resultado exibido veio da IA e não do código do título; ou ocorreu erro no servidor.
- **Regra:** não declarar resolvido apenas por inspeção do código. Comparar versão publicada e resultado visual com o mesmo texto.
- **Teste recomendado:** usar um título fixo de teste e registrar versão, escala, altura, correções aplicadas e resultado da chamada de IA.

### 2. Estado “foto não avaliada”

- **Sintoma:** o card informa que a foto não foi avaliada, sem evidência suficiente para saber por quê.
- **Conhecimento:** a causa ainda não foi confirmada.
- **Hipóteses:** imagem não chegou; formato/tamanho inválido; chamada da IA não ocorreu; chamada falhou; resposta veio vazia ou fora do contrato; parsing ou fallback descartou a resposta.
- **Regra:** nunca substituir esse estado por uma avaliação inventada. Tornar cada etapa observável.
- **Teste recomendado:** diagnóstico por etapa: recebimento da imagem, chamada, status, resposta válida e motivo do bloqueio.

### 3. Diferença entre código local e produção

- **Sintoma:** correção parece existir no repositório, mas o usuário não percebe mudança no site.
- **Conhecimento:** houve deploys anteriores, porém a versão ativa precisa ser confirmada no ambiente publicado.
- **Regra:** `/health` deve informar a versão/build quando possível; a interface pode oferecer “copiar diagnóstico”.
- **Evidência necessária:** status do último deploy no provedor e card gerado em produção com entrada reproduzível.

### 4. Testes sintéticos confundidos com resultado visual real

- **Sintoma:** teste passa, mas o card real continua errado.
- **Regra:** teste sintético prova apenas a lógica sob aquelas entradas. Não prova fonte real, imagem real, IA, deploy ou composição final.
- **Ação:** combinar teste automatizado barato com uma reprodução real controlada.

## Histórico de decisões

### 2026-11-30 — criação da equipe de agentes

- **Decisão:** usar papéis documentados em `docs/AGENTES.md`, em vez de agentes pagos ou processos autônomos.
- **Motivo:** manter a solução gratuita, auditável e dentro do projeto.
- **Limite aceito:** os papéis não executam sozinhos nem enxergam produção; precisam ser acionados em cada tarefa.
- **Próximo princípio:** toda correção futura deve ler esta memória primeiro e atualizá-la ao final.

## Registro de novas correções

Use este modelo ao finalizar cada tarefa:

```md
### AAAA-MM-DD — resumo curto

- **Pedido:**
- **Agentes envolvidos:**
- **Fato observado:**
- **Hipótese ou causa confirmada:**
- **Alteração feita:**
- **Teste executado e resultado:**
- **Evidência ainda pendente:**
- **O que não repetir:**
- **Identidade preservada?** Sim/Não — justificativa:
```

### 2026-11-30 — correção visual do Com Ronilson

- **Pedido:** o colarinho não acompanhava o tingimento, a mão recebia cor do ambiente e o texto tinha pouco tamanho e destaque.
- **Agentes envolvidos:** Cenário e Foto, Título e Hierarquia, Portão de Qualidade e Guardião da Identidade.
- **Fato observado:** a rota usa `_integrar_v58`; a máscara de pele baseada apenas em Lab podia falhar sob luz quente, e o caminho do título limitava a escala para caber na metade esquerda.
- **Alteração feita:** proteção de pele reforçada com YCrCb; tecidos neutros podem acompanhar a paleta para incluir colarinho e punhos; teto e escala do título aumentados sem liberar invasão do rosto.
- **Teste executado e resultado:** sintaxe não pôde ser executada neste ambiente porque o launcher Python não está instalado/disponível; revisão dos trechos editados concluída.
- **Evidência ainda pendente:** gerar um novo card no Render e conferir visualmente mãos, colarinho, tamanho e destaque.
- **O que não repetir:** apontar apenas os defeitos sem aplicar a correção localizada e sem testar a reprodução real.
- **Identidade preservada?** Sim — a paleta, a composição e o uso do guardião do rosto foram mantidos; apenas o tratamento e a escala tipográfica foram ajustados.

### 2026-11-30 — escala global dos objetos de cenário

- **Pedido:** plantas, travesseiros, vasos e objetos apareceram desproporcionais; corrigir em todos os estilos.
- **Agentes envolvidos:** Cenário e Foto, Prompts e IA, Verificador e Guardião da Identidade.
- **Fato observado:** já havia uma instrução de escala real, mas ela era insuficiente e podia ser contrariada por descrições de close-up dos estilos poéticos.
- **Alteração feita:** reforço global de escala real nos prompts com Ronilson, no fallback e na regra geral dos estilos poéticos; objetos agora devem ser pequenos ou médios, secundários e vistos a 2–4 metros.
- **Teste executado e resultado:** revisão dos pontos de montagem dos prompts concluída; confirmação visual depende de nova geração no Render.
- **Evidência ainda pendente:** gerar vários estilos, incluindo Caminho e Aquarela, e conferir plantas, almofadas, vasos e objetos simbólicos.
- **O que não repetir:** corrigir apenas o estilo mostrado no print; a regra deve ficar no prompt global.
- **Identidade preservada?** Sim — a metáfora e a paleta continuam iguais; apenas a escala e o enquadramento foram normalizados.

### 2026-11-30 — validação de cenário conectada ao fluxo ativo

- **Evidência visual:** novo card ainda mostrou plantas grandes no primeiro plano, raios de luz estourados e cenário visualmente pesado, apesar da regra global de escala.
- **Causa encontrada:** as funções de validação v59/v60 estavam no arquivo, mas `_cenario_ronilson` continuava chamando diretamente a geração antiga; portanto a validação não era aplicada na rota real.
- **Correção:** a rota ativa passou a usar `_cenario_ronilson_v60`, mantendo o fallback da paleta apenas quando a geração falhar; a revisão Gemini também passou a reprovar explicitamente objetos grandes, macro e primeiro plano ocupado.
- **Resultado esperado:** cenários com plantas, travesseiros, vasos ou objetos decorativos desproporcionais devem ser refeitos antes da integração, sem mudar metáfora, estilo ou identidade visual.

### 2026-12-01 — card reprovado ainda aparecia aprovável

- **Evidência visual:** a revisão exibiu Foto e cenário 60 e informou que a linha secundária estava pequena para celular, mas o card continuava com botão de aprovação ativo.
- **Correção:** piso da linha secundária elevado para 58px; a aprovação agora é bloqueada no frontend e no backend quando `qa.ok` é falso; o status visual também informa que o envio está bloqueado.
- **Persistência:** o resultado de QA passou a ser armazenado no card pendente e atualizado após ajuste manual, evitando que o backend aceite uma versão antiga reprovada.

### 2026-12-01 — geração ruim ainda passava pela validação

- **Evidência:** mesmo com o bloqueio de aprovação, a prévia continuava mostrando objetos desproporcionais, luz pesada e composição inadequada; bloquear não corrige a imagem.
- **Causa:** a validação anterior media pessoa e desvio de luminância, mas não avaliava semanticamente escala de objetos, luz estourada e área livre do título.
- **Correção:** adicionada revisão visual Gemini v95 antes da integração. Se planta/folha/vaso/travesseiro for grande ou estiver no primeiro plano, se houver luz estourada ou se o lado esquerdo estiver poluído, a tentativa é rejeitada; se todas falharem, usa-se o fallback seguro em vez da imagem menos ruim.

### 2026-12-01 — falhas específicas eram exibidas, mas a correção era descartada

- **Evidência:** relatório com contraste fraco em “É” e “não”, linha secundária abaixo de 58px, luz fria divergente, planta/cortina na área do título e montagem artificial na mão/cabeça, mesmo após três tentativas.
- **Causa:** a correção local só era mantida quando a nota geral subia; uma melhoria de integração podia ser descartada porque outro critério ainda estava ruim.
- **Correção:** a correção agora é mantida quando melhora o critério específico reprovado; o piso secundário foi elevado para 72px; a correção por linha passou a agir também em pequenas palavras; o escurecimento/limpeza da área do título ficou mais forte e remove detalhe reconhecível de plantas e cortinas.

### 2026-12-20 — Kintsugi como linguagem emocional

- **Pedido:** substituir a descrição literal de `/gold — Kintsugi` por um prompt `Emotion(Kintsugi)` centrado em trauma, luto, recomeço, aceitação, integração e transformação emocional.
- **Alteração:** o conceito do estilo foi reescrito com laca dourada real, brilho sutil, irregularidades, textura artesanal, luz suave de amanhecer, marinho, petróleo e sálvia; a metáfora passou a ser simbólica e não literal.
- **Regra removida:** o montador não força mais a frase `kintsugi-mended` nem exige que o significado apareça somente como objeto quebrado; a laca pode acompanhar organicamente a memória, a dor e a transformação do tema.

### 2026-12-20 — novos nomes e prompts emocionais dos estilos poéticos

- **Pedido:** substituir Fumaça/smoke por Bruma, Portal por Limiar, Gelo por Degelo e Flutuante por Suspensão, usando os prompts psicológicos fornecidos.
- **Alteração:** conceitos, descrições da interface e rótulos da API foram atualizados; os IDs técnicos (`smoke`, `portal`, `ice`, `floating`) foram preservados para não quebrar chamadas existentes.
- **Identidade preservada:** a mudança altera a linguagem emocional e os nomes exibidos, mantendo os estilos selecionáveis, a paleta e as famílias de composição compatíveis.

### 2026-12-14 — legendas com cara de IA e -palavra sem fundo no título

- **Problema:** legendas em tom de autoajuda, previsíveis e rasas (lista de 36 vícios a evitar); `-palavra` no meio da linha saía escrita no card, sem fundo.
- **Causa:** o prompt pedia tom coloquial e cenas do dia a dia; ao condensar as regras, parte dos 36 vícios ficou fora do prompt. No título com várias linhas só o símbolo do início da linha era lido.
- **Correção:** `python-api/vicios_legenda.py` (regras no prompt e revisão com até 2 reescritas); prompt em `main.py` ajustado; sem cenas do cotidiano; símbolos no meio da linha passaram a valer.
- **Teste:** só local (leitura dos símbolos, desenho com fonte substituta, detecção em texto de exemplo). Não testado com Groq/Gemini nem no Render.
- **Não repetir:** acumular só proibições não melhora o texto; a revisão por código não cobre falsa profundidade, abstração nem repetição de ideia.
### 2026-12-15 — imagens dos estilos literais (arco vazio no Showcase para "vazio de uma vida ocupada")

- **Problema:** a cena era escolhida pela palavra-chave do tema ("vazio" virava comodo vazio) e o texto de leitura de "vazio" dizia o contrário do tema; as famílias de cada estilo eram objetos literais.
- **Correção:** `python-api/traducao_psi.py` (nova) pede à IA de texto o sentido psicológico do tema e uma cena não literal na linguagem do estilo; `estilos_prompts_v71.montar` recebeu `traducao` (opcional) e `estilos_card._prompt` chama a tradução. Sem chave/erro, o fluxo antigo segue. Descrições dos 22 estilos em `src/components/PostEditor.jsx` reescritas.
- **Fora do escopo:** o caminho "Com Ronilson" (`_prompt_cenario_ronilson`/v59/v73) não usa essa tradução. Pastas duplicadas `rn-posts-studio/` não foram alteradas.
- **Teste:** só local (leitura da resposta da IA). Não testado com Groq nem gerando imagem.
- **Observação:** no card de teste aparece uma cópia borrada do título atrás da primeira linha; não investigado.

### 2026-12-16 — 6 estilos novos e regras por estilo

- **Pedido:** dar a todos os estilos um prompt tão detalhado quanto Cinematic/Showcase e criar estilos que faltavam.
- **Feito:** `python-api/estilos_novos_v99.py` (novo) com 6 estilos (Ondas `ripple`, Labirinto `maze`, Tempo `time`, Mesa `table`, Conexões `network`, Limite `boundary`: conceito, luz, famílias, acabamento, material e cenário do "Com Ronilson") e `REGRAS_ESTILOS` (regra própria dos 25 estilos, exceto Cinematic/Showcase/Portal que já tinham). Ligado em: `estilos_novos_v72.py` (catálogo), `estilos_acabamento_v88.py`, `cenario_ronilson_v73.py`, `estilos_prompts_v71.montar` (regra somada à geral) e `PostEditor.jsx` (6 botões).
- **Observação:** o bloco fotográfico (lente, textura, tons) dos 20 estilos já existia desde a v88; o que faltava eram regras próprias.
- **Teste:** só a estrutura do arquivo novo foi validada. Não testado gerando imagem nem com o Render.
- **Pendência:** conferir nos logs do Render se aparece `[v99] ... nao carregado`; as pastas duplicadas `rn-posts-studio/` não foram alteradas.
- **Correcao (mesmo dia):** Cinematic e Showcase são a referência de qualidade e NÃO devem ser alterados. Eu havia mexido: (1) reescrevi a descrição deles no editor e (2) a tradução psicológica valia para eles. Revertido: descrições originais restauradas e `estilos_card._prompt` não usa `traducao_psi` para `cinematic`/`showcase`. As descrições dos outros 28 estilos foram reescritas com 3+ linhas e leitura psicológica.
- **Ajuste final (mesmo dia):** a palavra-chave pode continuar guiando, mas de forma psicológica. Cinematic e Showcase voltaram a usar `traducao_psi`, mantendo rótulo, regra, luz, composição e atmosfera deles; só o assunto/leitura vem da tradução. A descrição deles no editor segue a original.
- **Diagnostico pelos logs (18/12):** a traducao funciona (`[traducao_psi]` aparece), mas o Gemini de imagem esta sem cota (429) e o gerador reserva Cloudflare FLUX.1 schnell so le o comeco do prompt; o assunto ficava depois do conceito longo do estilo e era ignorado. Correcao: `estilos_card._prompt` poe o assunto psicologico (+ ideia emocional + luz) no INICIO do prompt; `traducao_psi` proibe usar o objeto-simbolo do estilo como assunto (ex. tigela de kintsugi). Nao testado ainda gerando imagem.
- **Observacao:** `[legenda]` chegou a 3 tentativas com 'frase terminando em gerundio' em todas; regex pode estar rigida demais.
- **Segundo diagnostico (18/12):** com a traducao ativa (`traducao=sim`) as cenas ficaram genericas (objeto solitario ao lado de objetos arrumados) e sem identidade do estilo, porque o elemento-simbolo do estilo foi proibido. Correcao: `traducao_psi.py` reescrito: o simbolo do estilo vira VEICULO da ideia; a IA preenche mecanismo, relacao visual (muitos x um, dentro x fora, superficie x fundo...), leitura e sujeito, com 3 exemplos de nivel esperado; raciocinio medio. `estilos_prompts_v71`: prefixo 'VISUAL TREATMENT AND VEHICLE'. Nao testado ainda.
- **Limite conhecido:** com a cota do Gemini de imagem estourada (429) o gerador e o FLUX.1 schnell (Cloudflare), de qualidade menor; avaliar os prompts so com o Gemini funcionando.

## Itens pendentes de confirmação

- Confirmar se o último deploy está `Live` ou `Failed` no provedor.
- Gerar novamente o mesmo título de comparação: `Até não aguentar mais / NÃO É UM BOM LIMITE`.
- Adicionar ou confirmar diagnóstico de versão, escala, altura, correções, chamadas de IA e motivos de falha.


### 2026-12-20 — estilos convertidos em linguagem psicológica e emocional

- **Pedido:** retirar dos prompts a dependência de descrições literais e materiais dos estilos Macro, Museu, Broto, Raízes, Pedra, Hora azul, Sombra e luz, Abrigo de luz, Fio e tecido, Espelho, Papel, Mosaico, Refúgio, Caminho, Aquarela, Ondas, Labirinto, Tempo, Mesa, Conexões e Limite.
- **Alteração feita:** adicionada a camada `Emotion(...)` v100 em `python-api/estilos_prompts_v71.py`, aplicada após o carregamento dos catálogos v72/v99. Os conceitos agora priorizam atenção, dignidade, recomeço, pertencimento, aterramento, travessia, ambivalência, acolhimento, vínculo, autoimagem, elaboração, integração, segurança, continuidade, indizível, repercussão, desorientação, paciência, pertencimento relacional, conexão e limite.
- **Interface:** as descrições de `src/components/PostEditor.jsx` foram reescritas para comunicar estados emocionais e preservam os IDs técnicos (`macro`, `museum`, `sprout`, `roots`, `stone`, `bluehour`, `shadow`, `lamp`, `thread`, `mirror`, `paper`, `mosaic`, `shelter`, `path`, `watercolor`, `ripple`, `maze`, `time`, `table`, `network`, `boundary`).
- **Identidade preservada:** paleta, seleção, famílias visuais e metáforas continuam disponíveis como veículos de imagem; a mudança remove a obrigação de tratar o objeto ou material como o significado principal.
- **Teste executado e resultado:** leitura estrutural dos arquivos e conferência dos 21 IDs concluídas; não foi possível executar compilação Python local porque o launcher Python não está disponível neste ambiente.
- **Evidência ainda pendente:** publicar a rodada completa e gerar cards reais no Render, especialmente no fluxo Com Ronilson, para confirmar que os cenários não reintroduzem literalidade excessiva, objetos grandes ou integração artificial.
- **O que não repetir:** editar somente a descrição do frontend; a camada backend deve manter o conceito emocional no montador de prompts. Não alterar IDs técnicos sem necessidade.
- **Identidade preservada?** Sim — os nomes exibidos e a linguagem foram refinados, mas a paleta, a lógica de estilos, as metáforas e a compatibilidade das chamadas foram mantidas.
