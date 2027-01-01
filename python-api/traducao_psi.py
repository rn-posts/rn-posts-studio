"""Leitura psicologica do titulo + estilo para a cena da imagem (todos os estilos).

A IA de texto recebe SO duas coisas sobre o post: o titulo e o prompt do estilo escrito pela clinica (mais uma frase
com a identidade fotografica da marca). Ela le os dois juntos, como psicologa, e devolve:
  - mecanismo (experiencia): o que quem le esse titulo esta vivendo por dentro (pensamentos, emocoes, comportamentos, existencia);
  - relacao (olhar do estilo): como o prompt do estilo ilumina essa experiencia;
  - leitura: o que quem ve a imagem deve sentir;
  - candidatas: tres fotografias diferentes que poderiam carregar isso;
  - escolha: qual delas carrega melhor titulo E estilo, e por que;
  - sujeito: a fotografia escolhida, descrita curta para o gerador de imagem.
Nao ha mundos sorteados, exemplos prontos, listas de objetos preferidos ou proibidos: a escolha da cena e da IA,
a partir do titulo e do estilo. Os unicos limites sao tecnicos (nenhuma pessoa quando o Ronilson e recortado depois; cena simples)
e de SEGURANCA (a imagem nao pode sugerir autoagressao; ha tambem um filtro de palavras como rede de protecao).
Se algo falhar (sem chave, erro, resposta fora do formato), devolve None e o fluxo antigo segue como estava.
A revisao da foto consulta a leitura feita por `contexto()` para conferir a imagem contra ela.
"""
import json
import random
import re
import threading

import requests

_CACHE = {}

# v126: defeitos apontados pela revisao na imagem anterior (por thread, para nao vazar entre pedidos simultaneos).
_CORRECAO = threading.local()


def definir_correcao(notas):
    _CORRECAO.notas = (notas or "").strip()[:600]

# Presenca humana nas imagens sem Ronilson: 1 a cada 5 tem presenca; dessas, 1 em cada 4 e so maos (1 em 20 no total).
# O ponto de partida e sorteado para o ciclo nao comecar sempre igual quando o servidor reinicia.
_CONTADOR_PRESENCA = random.randrange(20)


def _sortear_presenca():
    global _CONTADOR_PRESENCA
    n = _CONTADOR_PRESENCA
    _CONTADOR_PRESENCA += 1
    if n % 5 != 4:
        return "sem"
    return "maos" if (n // 5) % 4 == 3 else "pessoa"


_TEXTO_PRESENCA = {
    "sem": ("This image has no people and no body parts. Carry the full meaning of the title in the visual language of the STYLE BRIEF, "
            "symbolic or literal as the brief asks."),
    "pessoa": ("This image shows one or two people, in a way that fits the experience and the setting, unless the style brief excludes people: "
               "the brief comes first. Natural anatomy and proportions, "
               "believable size relative to the objects and the room. The face and hands may be visible, natural and relaxed. Show the "
               "whole head and shoulders and do not hide the face behind a cup, a hand or any object: the generator draws a hidden face "
               "as a missing head."),
    "maos": ("This image shows hands, with no face, doing something that fits the experience and the setting, unless the style brief excludes "
             "people: the brief comes first. Natural anatomy, five "
             "fingers, arms entering the frame in a believable way, and real size relative to the object they touch."),
}

# Limite tecnico: quando o Ronilson e recortado depois, o cenario nao pode ter pessoa nenhuma.
_HUMANO = re.compile(r"\b(person|people|man|woman|girl|boy|child|children|hand|hands|finger|fingers|face|faces|silhouette|figure|portrait|body)\b", re.I)

# SEGURANCA (rede de protecao): o titulo e impresso sobre a imagem, entao nada na cena pode sugerir autoagressao ou
# perigo de vida, sozinho ou junto do titulo. O principio esta no prompt; este filtro so barra o que escapar.
_RISCO = re.compile(
    r"\b(ropes?|nooses?|gallows|lassos?|cords?|cables?|belts?|pills?|tablets?|medicines?|medications?|razors?|"
    r"blades?(?! of (?:grass|wheat|corn|reeds?))|knife|knives|"
    r"syringes?|guns?|pistols?|rifles?|ledges?|cliffs?|rooftops?|railings?|railways?|railroads?|train tracks?)\b"
    r"|hang(?:s|ing|ed)? (?:from|by|over) (?:a |the )?(?:beam|ceiling|tree|branch|rod|bar|hook)", re.I)

_PROMPT = (
    "You are a clinical psychologist and the art director of a psychology clinic's Instagram. You will turn a post title into "
    "ONE photograph. Read the title and the style brief TOGETHER and think before you design.\n\n"
    "POST TITLE (Portuguese, exactly as it will be printed over the image; keep its meaning, do not flip it): \"{tema}\"\n\n"
    "STYLE BRIEF (the clinic's own text for this visual language; it describes the psychological territory this style speaks about):\n"
    "{conceito}\n\n"
    "CLINIC PHOTOGRAPHIC IDENTITY (from its brand manual and reference photos): authentic, unstaged photography of real human moments "
    "(pensive, tired, hopeful or joyful) where connection shows in a gaze, a touch or held hands; calm therapeutic spaces with plants and "
    "soft shadows; and nature in warm light (dawn, golden hour, a seedling, a forest) as a symbol of growth. Soft natural light from a window "
    "or at golden hour; a warm palette of amber, olive green, petrol teal and cream. Warm and welcoming, spontaneous rather than staged. "
    "Take from this identity only what the title's experience calls for.\n\n"
    "Think as a psychologist first and as a designer second:\n"
    "1. experiencia: what a person who reads this title is living inside: the thoughts, emotions, behaviours or the existential "
    "question behind the words. Name it precisely, the way a therapist would. Do not illustrate the words of the title; "
    "illustrate the experience behind them.\n"
    "2. olhar_do_estilo: how the style brief looks at that experience: which part of it this style illuminates and what it "
    "offers to the person (dignity, loosening, integration, shelter, presence, whatever the brief says).\n"
    "3. leitura: one sentence on what the person looking at the image must feel.\n"
    "4. candidatas: three DIFFERENT photographs that could carry that experience through the style (different subjects in "
    "different places, 15 to 30 words each, not variations of the same idea). Do not settle for the first idea that comes to mind: "
    "the clinic posts many images and they must not look alike.\n"
    "5. escolha: which candidate carries BOTH the experience of the title AND the style's psychological look best, and why, in one sentence.\n"
    "6. sujeito: the chosen photograph, 20 to 40 words, ready for the image generator. The generator is a fast model that draws ONE "
    "clear subject in ONE setting well (at most three visible elements) and fails with crowded scenes, so keep it simple. It draws only "
    "what is described literally, so describe what is visible (what is in front of the camera, materials, scale, the hour, where the "
    "light falls), not the idea. Leave calm space in the upper left, where the title will be printed.\n\n"
    "Fixed limits (the only ones):\n"
    "- The meaning of the title and the style brief come first: no technical limit about framing or people may empty or change that meaning.\n"
    "- It is a real photograph. No text, letters, numbers or logos in the image.\n"
    "- {pessoas}\n"
    "- SAFETY: the title is printed over this image and the clinic's audience includes people in pain. The image must never "
    "suggest self-harm, suicide or danger to life, alone or together with the title.\n\n"
    "Answer with JSON only, in English, exactly: {{\"experiencia\": \"...\", \"olhar_do_estilo\": \"...\", "
    "\"leitura\": \"...\", \"candidatas\": [\"...\", \"...\", \"...\"], \"escolha\": \"...\", \"sujeito\": \"...\"}}"
)


def _motivo_recusa(sujeito, permitir_pessoa):
    """'' se a cena pode seguir; senao o motivo (limite tecnico ou seguranca)."""
    if not permitir_pessoa and _HUMANO.search(re.sub(r"\bhand-\w+", "", sujeito, flags=re.I)):  # "hand-thrown" nao e mao
        return "pessoa/rosto/maos na cena"
    if _RISCO.search(sujeito):  # seguranca: nada que sugira autoagressao
        return "SEGURANCA: elemento de risco na cena"
    return ""


def _extrair(txt, permitir_pessoa=False):
    """Devolve (resultado, motivo). resultado None => motivo diz por que foi recusado.
    Tenta primeiro o sujeito escolhido; se ele violar um limite, usa a primeira candidata que passar."""
    m = re.search(r"\{.*\}", txt or "", re.S)
    if not m:
        return None, "sem JSON"
    try:
        d = json.loads(m.group(0))
    except Exception:
        return None, "JSON invalido"
    leitura = str(d.get("leitura", "")).strip()
    if len(leitura) < 20:
        return None, "leitura curta demais"
    opcoes = [str(d.get("sujeito", "")).strip()]
    cands = d.get("candidatas")
    if isinstance(cands, list):
        opcoes += [str(c).strip() for c in cands]
    motivo = "sem sujeito valido"
    for i, sujeito in enumerate(opcoes):
        if len(sujeito) < 25:
            continue
        motivo = _motivo_recusa(sujeito, permitir_pessoa)
        if motivo:
            continue
        return {"leitura": leitura.rstrip("."), "sujeito": sujeito.rstrip("."),
                "mecanismo": str(d.get("experiencia", "")).strip(),
                "relacao": str(d.get("olhar_do_estilo", "")).strip(),
                "escolha": str(d.get("escolha", "")).strip(),
                "usou_candidata": i > 0,
                "estilo_visivel": ""}, ""
    return None, motivo


def contexto(estilo, tema, seed, com_pessoa=False):
    """Leitura ja feita para este titulo/estilo/seed (ou None). A revisao da foto confere a imagem contra ela."""
    tema = " ".join((tema or "").split())
    return _CACHE.get((estilo, tema, int(seed or 0), bool(com_pessoa)))


def traduzir(M, estilo, rotulo, conceito, tema, seed, com_pessoa=False):
    """Devolve {'leitura','sujeito',...} ou None. M = modulo principal (chaves e modelos do Groq)."""
    tema = " ".join((tema or "").split())
    if not tema or M is None:
        return None
    chave = (estilo, tema, int(seed or 0), bool(com_pessoa))
    if chave in _CACHE:
        return _CACHE[chave]
    api_key = getattr(M, "GROQ_API_KEY", None)
    if not api_key:
        print("[traducao_psi] GROQ_API_KEY ausente no servidor: usando o fluxo antigo")
        return None
    presenca = "sem" if com_pessoa else _sortear_presenca()
    pessoas = ("A person may be added later by another step: describe only the place, objects and light, never a person."
               if com_pessoa else _TEXTO_PRESENCA[presenca])
    prompt = _PROMPT.format(tema=tema, conceito=conceito, pessoas=pessoas)
    notas = getattr(_CORRECAO, "notas", "")
    if notas:
        prompt += ("\n\nA reviewer rejected the previous photograph for this same title. Make a better one that keeps the same meaning of the "
                   f"title and the same style, without these problems (notes in Portuguese): {notas}")
    for modelo in getattr(M, "GROQ_MODELOS", ()):
        try:
            corpo = {"model": modelo, "messages": [{"role": "user", "content": prompt}],
                     "max_tokens": 1500, "temperature": 0.9}
            if modelo.startswith("openai/gpt-oss"):
                corpo["max_tokens"] = 3200
                corpo["reasoning_effort"] = "medium"
            r = requests.post(M.GROQ_URL,
                              headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                              json=corpo, timeout=45)
            r.raise_for_status()
            _txt = r.json()["choices"][0]["message"].get("content") or ""
            res, motivo = _extrair(_txt, permitir_pessoa=presenca != "sem")
            if not res:
                print(f"[traducao_psi] {modelo}: resposta recusada ({motivo}): {_txt[:160]!r}")
                continue
            res["pessoa_permitida"] = presenca != "sem"
            print(f"[traducao_psi] presenca sorteada: {presenca}")
            print(f"[traducao_psi] {estilo} | experiencia={res['mecanismo'][:80]} | olhar={res['relacao'][:80]} | "
                  f"escolha={res['escolha'][:80]} | sujeito={res['sujeito'][:140]}")
            if len(_CACHE) > 200:
                _CACHE.clear()
            _CACHE[chave] = res
            return res
        except Exception as e:
            print(f"[traducao_psi] {modelo} falhou: {e}")
    return None
