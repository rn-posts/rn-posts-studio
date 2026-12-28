"""
python-api/agentes_pensantes.py  —  v104  —  os 7 agentes ATIVOS do AlvoreSer

Transforma os papéis descritos em docs/AGENTES.md em agentes que realmente
PENSAM e CORRIGEM o card antes de ele ser entregue. Módulo ADITIVO: se falhar ao
carregar ou em qualquer chamada, o card sai exatamente como antes (nunca 500).

Motor de IA em cascata, só em camada gratuita:
    texto  : Groq  ->  Gemini  ->  OpenRouter
    visão  : Gemini ->  Groq    ->  OpenRouter

Os 7 agentes:
  1 Título e Hierarquia    (IA texto)  julga a mensagem e corrige destaque/quebra
  2 Portão de Qualidade    (código)    mede e aprova/reprova com motivo
  3 Cenário e Foto         (IA visão)  avalia a foto quando ela não foi avaliada
  4 Prompts e IA           (código)    valida/normaliza as respostas da IA
  5 Interface e Experiência(código)    traduz o resultado em estado para a tela
  6 Verificador            (código)    confirma o que foi realmente corrigido
  7 Guardião da Identidade (IA texto)  revisa tom/marca e tem poder de veto

Custo: cada agente de IA é 1 chamada. Há um teto diário (AGENTES_MAX_CHAMADAS_DIA)
para nunca estourar a cota gratuita. Chave liga/desliga geral: AGENTES_PENSANTES=0.
"""
import os
import io
import re
import json
import time
import base64
import threading

import requests

# ───────────────────────────── chaves e modelos ─────────────────────────────
GROQ_API_KEY       = os.getenv("GROQ_API_KEY")
GEMINI_API_KEY     = os.getenv("GEMINI_API_KEY")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")

GROQ_URL       = "https://api.groq.com/openai/v1/chat/completions"
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
GEMINI_URL     = "https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={k}"

_LIGADO = os.getenv("AGENTES_PENSANTES", "1") != "0"
# v111: o Guardião NÃO interfere na legenda (nem a revisa nem a reescreve): a legenda vem direto do prompt mínimo de main.py.
# Para religar a revisão/reescrita da legenda: AGENTES_GUARDIAO_LEGENDA=1 no Render.
_GUARDIAO_LEGENDA = os.getenv("AGENTES_GUARDIAO_LEGENDA", "0") == "1"


def _lista_env(nome, padrao):
    """Lista de modelos vinda do ambiente (separada por vírgula); usa o padrão se vazia."""
    v = os.getenv(nome, "")
    itens = [m.strip() for m in v.split(",") if m.strip()]
    return itens or list(padrao)


MODELOS_TEXTO = {
    "groq":       _lista_env("AGENTES_GROQ_MODELOS", ["openai/gpt-oss-120b", "openai/gpt-oss-20b", "llama-3.3-70b-versatile"]),
    "gemini":     _lista_env("AGENTES_GEMINI_MODELOS", ["gemini-2.5-flash", "gemini-2.5-flash-lite"]),
    "openrouter": _lista_env("AGENTES_OPENROUTER_MODELOS", ["openrouter/free"]),
}
MODELOS_VISAO = {
    "gemini":     _lista_env("AGENTES_GEMINI_VISAO", ["gemini-2.5-flash", "gemini-2.5-flash-lite"]),
    "groq":       _lista_env("AGENTES_GROQ_VISAO", ["meta-llama/llama-4-scout-17b-16e-instruct"]),
    "openrouter": _lista_env("AGENTES_OPENROUTER_VISAO", ["google/gemma-4-31b-it:free", "qwen/qwen3.8-27b:free"]),
}

# ───────────────────────────── teto diário de chamadas ─────────────────────────────
_LIMITE_DIA = int(os.getenv("AGENTES_MAX_CHAMADAS_DIA", "400") or "400")
_ORC = {"dia": "", "n": 0}
_ORC_LOCK = threading.Lock()

# Teto de tempo da orquestração (protege o timeout do gunicorn/Render: o card é gerado antes, então
# os agentes têm uma janela curta. Passou do teto, o que faltou é pulado e o card sai como está.)
_ORCAMENTO_SEG = float(os.getenv("AGENTES_ORCAMENTO_SEG", "30") or "30")
_TIMEOUT_TEXTO = {"groq": 25, "gemini": 20, "openrouter": 20}
_TIMEOUT_VISAO = {"gemini": 25, "groq": 25, "openrouter": 20}


def _timeout_restante(deadline, padrao):
    """Timeout de UMA chamada: o menor entre o padrão do provedor e o tempo restante da orquestração.
    Devolve None quando não há mais tempo (a chamada é pulada)."""
    if deadline is None:
        return float(padrao)
    restante = deadline - time.time()
    if restante < 4:
        return None
    return max(4.0, min(float(padrao), restante))


def _orcamento_ok():
    """True se ainda há cota de agente hoje. Conta 1 chamada de IA quando permite."""
    with _ORC_LOCK:
        hoje = time.strftime("%Y-%m-%d")
        if _ORC["dia"] != hoje:
            _ORC["dia"] = hoje
            _ORC["n"] = 0
        if _ORC["n"] >= _LIMITE_DIA:
            return False
        _ORC["n"] += 1
        return True


def orcamento_restante():
    with _ORC_LOCK:
        if _ORC["dia"] == time.strftime("%Y-%m-%d"):
            return max(0, _LIMITE_DIA - _ORC["n"])
        return _LIMITE_DIA


# ───────────────────────────── motor de IA (cascata) ─────────────────────────────
def _groq(system, user, img=None, modelos=None, timeout=25):
    if not GROQ_API_KEY:
        raise RuntimeError("sem GROQ_API_KEY")
    ultimo = None
    for m in (modelos or MODELOS_TEXTO["groq"]):
        try:
            if img:
                conteudo = [{"type": "text", "text": user},
                            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{img}"}}]
            else:
                conteudo = user
            corpo = {"model": m,
                     "messages": [{"role": "system", "content": system}, {"role": "user", "content": conteudo}],
                     "max_tokens": 900, "temperature": 0.35}
            if m.startswith("openai/gpt-oss"):
                corpo["max_tokens"] = 1500
                corpo["reasoning_effort"] = "low"
            r = requests.post(GROQ_URL, headers={"Authorization": f"Bearer {GROQ_API_KEY}"},
                              json=corpo, timeout=timeout)
            r.raise_for_status()
            t = (r.json()["choices"][0]["message"].get("content") or "").strip()
            if not t:
                raise RuntimeError(f"{m} devolveu vazio")
            return t, m
        except Exception as e:
            ultimo = e
    raise RuntimeError(f"groq: {ultimo}")


def _gemini(system, user, img=None, modelos=None, timeout=20):
    if not GEMINI_API_KEY:
        raise RuntimeError("sem GEMINI_API_KEY")
    ultimo = None
    for m in (modelos or MODELOS_TEXTO["gemini"]):
        try:
            partes = [{"text": (system + "\n\n" + user) if system else user}]
            if img:
                partes.append({"inline_data": {"mime_type": "image/jpeg", "data": img}})
            url = GEMINI_URL.format(m=m, k=GEMINI_API_KEY)
            r = requests.post(url, json={"contents": [{"parts": partes}],
                                         "generationConfig": {"temperature": 0.35, "maxOutputTokens": 1024}},
                              timeout=timeout)
            if r.status_code == 429:
                raise RuntimeError(f"{m} 429")
            r.raise_for_status()
            ps = r.json()["candidates"][0]["content"]["parts"]
            t = "".join(p.get("text", "") for p in ps if not p.get("thought")).strip()
            if not t:
                raise RuntimeError(f"{m} sem texto")
            return t, m
        except Exception as e:
            ultimo = e
    raise RuntimeError(f"gemini: {ultimo}")


def _openrouter(system, user, img=None, modelos=None, timeout=20):
    if not OPENROUTER_API_KEY:
        raise RuntimeError("sem OPENROUTER_API_KEY")
    ultimo = None
    for m in (modelos or MODELOS_TEXTO["openrouter"]):
        try:
            if img:
                conteudo = [{"type": "text", "text": user},
                            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{img}"}}]
            else:
                conteudo = user
            corpo = {"model": m,
                     "messages": [{"role": "system", "content": system}, {"role": "user", "content": conteudo}],
                     "max_tokens": 900, "temperature": 0.35}
            r = requests.post(OPENROUTER_URL,
                              headers={"Authorization": f"Bearer {OPENROUTER_API_KEY}",
                                       "HTTP-Referer": "https://rn-posts.onrender.com",
                                       "X-Title": "AlvoreSer Agentes"},
                              json=corpo, timeout=timeout)
            r.raise_for_status()
            t = (r.json()["choices"][0]["message"].get("content") or "").strip()
            if not t:
                raise RuntimeError(f"{m} devolveu vazio")
            return t, m
        except Exception as e:
            ultimo = e
    raise RuntimeError(f"openrouter: {ultimo}")


def _texto(system, user, deadline=None):
    """Pensa em texto com cascata Groq -> Gemini -> OpenRouter. Devolve (texto, fonte) ou (None, None).
    deadline: instante limite da orquestração (cada provedor recebe no máximo o tempo que resta)."""
    if not _orcamento_ok():
        print("[agentes] teto diario de chamadas atingido")
        return None, None
    erros = []
    for nome, fn in (("groq", _groq), ("gemini", _gemini), ("openrouter", _openrouter)):
        t_out = _timeout_restante(deadline, _TIMEOUT_TEXTO[nome])
        if t_out is None:
            erros.append(f"{nome}=sem tempo")
            continue
        try:
            t, m = fn(system, user, timeout=t_out)
            return t, f"{nome}:{m}"
        except Exception as e:
            erros.append(f"{nome}={str(e)[:70]}")
    print("[agentes] IAs de texto falharam: " + " | ".join(erros))
    return None, None


def _visao(system, user, img_b64, deadline=None):
    """Pensa em visão com cascata Gemini -> Groq -> OpenRouter. Devolve (texto, fonte) ou (None, None)."""
    if not _orcamento_ok():
        print("[agentes] teto diario de chamadas atingido")
        return None, None
    erros = []
    for nome, fn in (("gemini", _gemini), ("groq", _groq), ("openrouter", _openrouter)):
        t_out = _timeout_restante(deadline, _TIMEOUT_VISAO[nome])
        if t_out is None:
            erros.append(f"{nome}=sem tempo")
            continue
        try:
            t, m = fn(system, user, img=img_b64, modelos=MODELOS_VISAO[nome], timeout=t_out)
            return t, f"{nome}:{m}"
        except Exception as e:
            erros.append(f"{nome}={str(e)[:70]}")
    print("[agentes] IAs de visao falharam: " + " | ".join(erros))
    return None, None


def _json(txt):
    """Extrai o primeiro objeto JSON de uma resposta da IA (nunca levanta)."""
    if not txt:
        return None
    try:
        return json.loads(txt)
    except Exception:
        pass
    m = re.search(r"\{.*\}", txt, re.S)
    if m:
        try:
            return json.loads(m.group(0))
        except Exception:
            return None
    return None


def _base_jpeg_b64(base, max_w=640):
    """Fundo do card em JPEG base64 (reescalado para economizar tokens de visão)."""
    try:
        im = base.convert("RGB")
        if im.width > max_w:
            im = im.resize((max_w, int(im.height * max_w / im.width)))
        buf = io.BytesIO()
        im.save(buf, format="JPEG", quality=82)
        return base64.b64encode(buf.getvalue()).decode()
    except Exception:
        return None


# ───────────────────────────── os 7 agentes ─────────────────────────────
_SYS_TITULO = (
    "Você é o AGENTE DE TÍTULO E HIERARQUIA do projeto AlvoreSer (clínica de psicologia; "
    "marca, linguagem, estética e hierarquia visual JÁ aprovadas). "
    "Julgue SOMENTE se o título comunica bem e se precisa de correção. "
    "NUNCA reescreva o texto do usuário, nunca invente frases, nunca mude a identidade. "
    "Responda APENAS um JSON, sem comentários: "
    '{"ok": true|false, "motivo": "texto curto", '
    '"correcao": {"palavras_em_destaque": ["palavra"], "escala_delta": 1.0}} . '
    'Use "ok": true quando estiver bom. Use "ok": false e uma "correcao" só quando houver problema real '
    '(ex.: subtítulo competindo com o título, ou uma palavra-chave sem destaque). '
    "palavras_em_destaque: no máximo 2 palavras, exatamente como aparecem no título. "
    "escala_delta: entre 0.9 e 1.15 (1.0 = não mexer no tamanho)."
)


def agente_titulo(M, tema, legenda, info, rel, deadline=None):
    """1. Título e Hierarquia (IA) — julga a mensagem e propõe correção. None se não deu para pensar."""
    palavras = []
    try:
        palavras = [str(p.get("texto") or p.get("id") or "") for p in ((info or {}).get("palavras") or [])]
    except Exception:
        pass
    user = (
        f"TEMA DO POST: {tema}\n\n"
        f"TEXTO DO TÍTULO (legenda, pode conter a assinatura do profissional):\n{str(legenda)[:1200]}\n\n"
        f"PROBLEMAS MEDIDOS NA MEDIÇÃO OBJETIVA: {list((rel or {}).get('problemas') or []) or 'nenhum'}\n"
        f"PALAVRAS DISPONÍVEIS PARA DESTAQUE: {palavras[:40]}\n\n"
        "Se o título estiver bom, responda ok=true. Se precisar corrigir, explique em 'motivo' e proponha a correção."
    )
    txt, fonte = _texto(_SYS_TITULO, user, deadline=deadline)
    d = _json(txt)
    if not isinstance(d, dict):
        return None
    d["_fonte"] = fonte
    return d


def agente_portao(card, rel):
    """2. Portão de Qualidade (código) — usa o relatório já medido pelo avaliador real do projeto."""
    if not rel:
        return {"ok": True, "nota": None, "problemas": [], "origem": "sem_medicao"}
    return {"ok": bool(rel.get("ok")), "nota": rel.get("nota"),
            "problemas": list(rel.get("problemas") or []), "origem": "avaliador"}


_SYS_CENARIO = (
    "Você é o AGENTE DE CENÁRIO E FOTO do AlvoreSer. Olhe a imagem (fundo/foto de um card de psicologia) e avalie "
    "se ela serve: não pode haver pessoa, rosto, figura ou silhueta humana indevida competindo com o texto, e precisa "
    "existir uma área limpa onde o título possa ficar. Responda APENAS um JSON: "
    '{"ok": true|false, "tem_pessoa": true|false, "area_livre_para_texto": true|false, '
    '"motivo": "texto curto", "trocar": true|false} . '
    'Use "trocar": true apenas se a foto realmente não serve por causa de pessoa/rosto no quadro.'
)


def agente_cenario(M, base, tema, foto_rel, deadline=None):
    """3. Cenário e Foto (IA visão) — roda só quando a foto NÃO foi avaliada (economiza cota)."""
    if foto_rel and foto_rel.get("ok") is not None:
        return {"ok": True, "motivo": "foto já avaliada pelo pipeline", "fonte": "pipeline"}
    if base is None:
        return None
    b64 = _base_jpeg_b64(base)
    if not b64:
        return None
    txt, fonte = _visao(_SYS_CENARIO, f"TEMA: {tema}. Avalie a foto/fundo deste card para o título.", b64, deadline=deadline)
    d = _json(txt)
    if isinstance(d, dict):
        d["_fonte"] = fonte
    return d


_SYS_GUARDIAO = (
    "Você é o AGENTE GUARDIÃO DA IDENTIDADE do AlvoreSer, revisor final de uma legenda psicológica. "
    "Avalie o texto como um editor humano experiente, comparando-o diretamente com o título e o briefing. "
    "Julgue a qualidade por cinco dimensões: (1) fidelidade à ideia e à emoção do título, "
    "(2) reconhecimento da experiência interna e da tensão humana, (3) precisão da leitura psicológica, "
    "(4) originalidade, concretude e força da escrita, (5) coerência com a voz profissional do AlvoreSer. "
    "Uma legenda forte faz o leitor se reconhecer antes de explicar; desenvolve o conflito específico do título; "
    "mantém o foco na pessoa; e chega a uma compreensão que não serviria igualmente para qualquer assunto. "
    "A legenda começa no desenvolvimento da experiência e não repete o título como primeira frase ou cabeçalho. "
    "Imagens, cenas e conceitos só entram quando estiverem sustentados pelo briefing; uma palavra emocional genérica não autoriza inventar ansiedade, redes sociais, festas, filmes ou diagnósticos. "
    "Quando houver somente um título, uma legenda publicável permanece sóbria e centrada na experiência interna; trate como falha transformar o texto em crônica metafórica ou em narrativa sobre um cenário não fornecido. "
    "Considere a assinatura apenas como parte da identidade quando ela estiver presente. O estilo visual não interfere no julgamento. "
    "Dê uma nota geral de 0 a 10, com decimais. Notas de 9,5 ou 10 são reservadas para texto publicável, humano, específico e emocionalmente fiel. "
    "Quando a nota for menor, explique em uma frase qual pensamento, emoção ou ligação com o título precisa ser aprofundado para uma nova versão. "
    "Responda APENAS um JSON: "
    '{"ok": true|false, "nota": 0-10, "motivo": "texto curto", "reescrever": true|false}. '
    'Use "reescrever": true quando a legenda estiver genérica, artificial, rasa, deslocada do título ou ainda não publicável.'
)


def agente_guardiao(tema, legenda, rel, deadline=None):
    """7. Guardião da Identidade (IA) — revisa tom, marca e fidelidade emocional ao título; pode vetar e pedir reescrita."""
    user = (
        f"TEMA: {tema}\n\n"
        f"LEGENDA FINAL (com assinatura):\n{str(legenda)[:1600]}\n\n"
        f"MEDIÇÃO OBJETIVA DO CARD: nota={ (rel or {}).get('nota') } ok={ (rel or {}).get('ok') } "
        f"problemas={(rel or {}).get('problemas')}"
    )
    txt, fonte = _texto(_SYS_GUARDIAO, user, deadline=deadline)
    d = _json(txt)
    if isinstance(d, dict):
        d["_fonte"] = fonte
    return d


def revisar_legenda_ativa(M, tema, legenda, referencias_aprovadas=None, max_tentativas=2):
    """Revisa uma legenda isolada e pede nova versão quando ela perde o título.

    Este caminho é usado pela rota /gerar-legenda, que não cria card e por isso
    não passa pelo orquestrador visual. A decisão é semântica: o Guardião aponta
    qual ligação emocional precisa amadurecer e a nova geração recebe o mesmo
    briefing para corrigir o pensamento, não para trocar palavras.
    """
    if not _GUARDIAO_LEGENDA:
        return legenda, None
    atual = legenda
    avaliacao = None
    for tentativa in range(max(1, max_tentativas)):
        avaliacao = agente_guardiao(tema, atual, {}, deadline=None)
        if not isinstance(avaliacao, dict):
            break
        try:
            nota = float(avaliacao.get("nota"))
        except (TypeError, ValueError):
            nota = None
        if nota is not None and nota >= 9.5 and avaliacao.get("ok") is not False:
            break
        if tentativa + 1 >= max_tentativas:
            break
        try:
            nova = M.gerar_legenda_ia(
                tema,
                referencias_aprovadas,
                orientacao_revisao=avaliacao.get("motivo") or "Aprofunde a fidelidade ao briefing e retire generalizações.",
            )
        except Exception as e:
            print(f"[agentes] nova legenda semântica falhou: {type(e).__name__}: {e}")
            break
        if nova and nova.strip() != atual.strip():
            atual = nova
    return atual, avaliacao


def agente_prompts_ia(agentes):
    """4. Prompts e IA (código) — valida/normaliza as respostas da IA; não aceita JSON incompleto em silêncio."""
    validados, invalidos = [], []
    for nome, d in (agentes or {}).items():
        if isinstance(d, dict):
            if "ok" in d and not isinstance(d["ok"], bool):
                d["ok"] = bool(d["ok"])
            validados.append(nome)
        elif d is not None:
            invalidos.append(nome)
    return {"validados": validados, "invalidos": invalidos}


def agente_interface(rel, agentes):
    """5. Interface e Experiência (código) — estado que a tela deve mostrar."""
    nota = (rel or {}).get("nota")
    if nota is None:
        estado, msg = "aviso", "Card gerado sem medição completa."
    elif (rel or {}).get("ok"):
        estado, msg = "ok", "Card aprovado pela revisão automática."
    else:
        probs = list((rel or {}).get("problemas") or [])
        estado = "aviso"
        msg = "Pontos de atenção: " + "; ".join(probs[:2]) if probs else "Card com pontos de atenção."
    cen = agentes.get("cenario") or {}
    if isinstance(cen, dict) and cen.get("ok") is False:
        estado = "aviso"
        msg = (msg + " | Cenário: " + str(cen.get("motivo") or "foto reprovada")).strip()
    return {"estado": estado, "mensagem": msg}


def agente_verificador(correcoes, nota_antes, rel_final):
    """6. Verificador (código) — confirma o que foi realmente corrigido e deixa a evidência."""
    return {"corrigido": bool(correcoes),
            "correcoes": list(correcoes),
            "nota_antes": (nota_antes or {}).get("nota"),
            "nota_depois": (rel_final or {}).get("nota")}


# ───────────────────────────── correção do título ─────────────────────────────
def _chaves_disponiveis(M, info):
    out = set()
    try:
        for p in ((info or {}).get("palavras") or []):
            k = p.get("id")
            if not k:
                try:
                    k = M._chave_palavra(str(p.get("texto") or ""))
                except Exception:
                    k = None
            if k:
                out.add(str(k))
    except Exception:
        pass
    return out


def _kw_corrigido(M, kw, correcao, info):
    """Traduz a correção sugerida pelo agente de título em parâmetros do motor de título.
    Devolve um kw novo só se algo realmente mudou; caso contrário, None."""
    if not isinstance(correcao, dict):
        return None
    novo = dict(kw)
    alterou = False
    disponiveis = _chaves_disponiveis(M, info)

    est = {}
    for w in (correcao.get("palavras_em_destaque") or [])[:2]:
        try:
            chave = M._chave_palavra(str(w))
        except Exception:
            chave = None
        if chave and chave in disponiveis:
            est[chave] = {"escala": 1.15}
    if est:
        novo["palavras_estilo"] = est
        alterou = True

    try:
        esc = float(correcao.get("escala_delta") or 1.0)
    except (TypeError, ValueError):
        esc = 1.0
    if abs(esc - 1.0) > 0.02:
        base_esc = float(novo.get("escala_fonte") or 1.0)
        novo["escala_fonte"] = max(0.5, min(1.6, base_esc * esc))
        alterou = True

    return novo if alterou else None


def _re_renderizar(M, base, tema, seed, kw, foto_rel):
    """Redesenha só o título sobre o MESMO fundo, corrigido. Prefere o portão (com medição)."""
    try:
        import qualidade_card as _qa
        return _qa.renderizar_titulo(M, base, tema, seed, kw, foto_rel=foto_rel)
    except Exception as e:
        print(f"[agentes] portao indisponivel no re-render ({e}); usando desenhar_titulo")
        card, _ = M.desenhar_titulo(base, tema, seed, **kw)
        return card


# ───────────────────────────── orquestrador ─────────────────────────────
def orquestrar(M, card, tema, legenda, foto_rel=None, max_ciclos=2):
    """Roda os 7 agentes sobre o card gerado e CORRIGE antes de entregar.
    Devolve (card, relatorio). Nunca levanta exceção para o chamador."""
    relatorio = {"ligado": _LIGADO, "agentes": {}, "estado": "ok", "mensagem": "",
                 "correcoes": [], "fontes_ia": [], "legenda": legenda}
    if not _LIGADO:
        return card, relatorio
    try:
        reg   = getattr(card, "qa_registro", None) or {}
        base  = reg.get("base")
        kw    = reg.get("kw") or {}
        seed  = reg.get("seed")
        info  = reg.get("info")
        rel   = getattr(card, "qa_relatorio", None) or {}
        frel  = foto_rel if foto_rel is not None else reg.get("foto_rel")
        nota_inicial = {"nota": rel.get("nota")}
        t0 = time.time()
        deadline = t0 + _ORCAMENTO_SEG

        # 2. Portão de Qualidade
        relatorio["agentes"]["portao"] = agente_portao(card, rel)

        # 1. Título e Hierarquia (IA) + correção/re-render
        correcoes = []
        for ciclo in range(max(1, max_ciclos)):
            if base is None or info is None or time.time() >= deadline:
                break
            d_tit = agente_titulo(M, tema, legenda, info, rel, deadline=deadline)
            if not d_tit:
                break
            if d_tit.get("_fonte"):
                relatorio["fontes_ia"].append(d_tit["_fonte"])
            relatorio["agentes"]["titulo"] = {"ok": d_tit.get("ok"), "motivo": d_tit.get("motivo")}
            if d_tit.get("ok"):
                break
            if rel.get("ok"):
                # o portão objetivo já aprovou este card: re-renderizar seria gasto e risco de regressão
                correcoes.append("re-render evitado: portão já aprovou o card")
                break
            kw_novo = _kw_corrigido(M, kw, d_tit.get("correcao"), info)
            if not kw_novo or time.time() >= deadline:
                break
            novo_seed = (int(seed) + (ciclo + 1) * 7919) % 999983
            nota_antes = rel.get("nota")
            try:
                card2 = _re_renderizar(M, base, tema, novo_seed, kw_novo, frel)
            except Exception as e:
                print(f"[agentes] re-render do titulo falhou: {type(e).__name__}: {e}")
                break
            if card2 is None:
                break
            rel2 = getattr(card2, "qa_relatorio", None) or {}
            nota_depois = rel2.get("nota")
            if nota_antes is not None and nota_depois is not None and nota_depois < nota_antes:
                # v104: o re-render saiu pior do que o card que já tínhamos — mantém o melhor
                correcoes.append(f"título recomposto descartado: nota {nota_antes} -> {nota_depois}")
                break
            card = card2
            reg  = getattr(card, "qa_registro", None) or {}
            kw   = reg.get("kw") or kw
            seed = reg.get("seed", novo_seed)
            info = reg.get("info", info)
            rel  = rel2 or rel
            correcoes.append("título recomposto: " + str(d_tit.get("motivo") or "ajuste de destaque")[:140])
            if rel.get("ok"):
                break

        # 3. Cenário e Foto (IA visão) — só quando a foto não foi avaliada
        try:
            d_cen = agente_cenario(M, base, tema, frel, deadline=deadline) if time.time() < deadline else None
            if d_cen:
                relatorio["agentes"]["cenario"] = {
                    "ok": d_cen.get("ok"), "tem_pessoa": d_cen.get("tem_pessoa"),
                    "area_livre_para_texto": d_cen.get("area_livre_para_texto"),
                    "motivo": d_cen.get("motivo")}
                f = d_cen.get("_fonte")
                if f:
                    relatorio["fontes_ia"].append(f)
        except Exception as e:
            print(f"[agentes] cenario ignorado: {type(e).__name__}: {e}")

        # 7. Guardião da Identidade (IA) — pode vetar e pedir reescrita da legenda
        legenda_final = legenda
        try:
            d_gua = agente_guardiao(tema, legenda, rel, deadline=deadline) if (_GUARDIAO_LEGENDA and time.time() < deadline) else None
            if d_gua:
                try:
                    _nota_leg = float(d_gua.get("nota"))
                except (TypeError, ValueError):
                    _nota_leg = None
                _abaixo_portao = _nota_leg is not None and _nota_leg < 9.5
                relatorio["agentes"]["guardiao"] = {"ok": d_gua.get("ok"), "nota": _nota_leg,
                                                    "motivo": d_gua.get("motivo"),
                                                    "reescrever": bool(d_gua.get("reescrever")) or _abaixo_portao}
                if d_gua.get("_fonte"):
                    relatorio["fontes_ia"].append(d_gua["_fonte"])
                if (d_gua.get("ok") is False or _abaixo_portao) and (d_gua.get("reescrever") or _abaixo_portao):
                    try:
                        nova = M.gerar_legenda_ia(tema)
                        if nova and "CRP 04/57327" in nova:
                            legenda_final = nova
                            correcoes.append(f"legenda reescrita pelo Guardião: nota {_nota_leg if _nota_leg is not None else 'sem nota'}")
                    except Exception as e:
                        print(f"[agentes] reescrita da legenda falhou: {type(e).__name__}: {e}")
        except Exception as e:
            print(f"[agentes] guardiao ignorado: {type(e).__name__}: {e}")

        # 4 / 6 / 5 — agentes de código
        relatorio["agentes"]["prompts"]     = agente_prompts_ia(relatorio["agentes"])
        relatorio["agentes"]["verificador"] = agente_verificador(correcoes, nota_inicial, rel)
        relatorio["agentes"]["interface"]   = agente_interface(rel, relatorio["agentes"])

        relatorio["correcoes"] = correcoes
        relatorio["estado"]    = relatorio["agentes"]["interface"]["estado"]
        relatorio["mensagem"]  = relatorio["agentes"]["interface"]["mensagem"]
        relatorio["legenda"]   = legenda_final
        relatorio["qa"]        = {"nota": rel.get("nota"), "ok": rel.get("ok"),
                                  "problemas": list(rel.get("problemas") or [])}
    except Exception as e:
        import traceback
        traceback.print_exc()
        relatorio["erro"] = f"{type(e).__name__}: {e}"
    try:  # v104: resumo sempre visível no log do Render (antes ficava silencioso quando dava certo)
        _resumo = (f"[agentes] estado={relatorio.get('estado')} fontes_ia={relatorio.get('fontes_ia')} "
                   f"correcoes={len(relatorio.get('correcoes') or [])} nota={relatorio.get('qa', {}).get('nota')}")
        if relatorio.get("erro"):
            _resumo += f" erro={relatorio['erro']}"
        print(_resumo)
    except Exception:
        pass
    return card, relatorio
