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

## Itens pendentes de confirmação

- Confirmar se o último deploy está `Live` ou `Failed` no provedor.
- Gerar novamente o mesmo título de comparação: `Até não aguentar mais / NÃO É UM BOM LIMITE`.
- Adicionar ou confirmar diagnóstico de versão, escala, altura, correções, chamadas de IA e motivos de falha.
