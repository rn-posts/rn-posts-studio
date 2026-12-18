"""Traducao psicologica do tema para a cena da imagem (todos os estilos).

Em vez de escolher o objeto pela palavra-chave do tema (ex. "vazio" virava comodo vazio),
uma chamada curta a IA de texto le o tema como psicologo e devolve:
  - leitura: o que a imagem precisa dizer, em uma frase;
  - sujeito: uma cena/objeto concreto e NAO literal que mostra essa ideia, na linguagem visual do estilo.
Se algo falhar (sem chave, erro, resposta fora do formato), devolve None e o fluxo antigo segue como estava.
"""
import json
import re

import requests

_CACHE = {}
_HUMANO = re.compile(r"\b(person|people|man|woman|girl|boy|child|children|hand|hands|finger|fingers|face|faces|silhouette|figure|portrait|body)\b", re.I)

_PROMPT = (
    "You are the art director of a psychology clinic's Instagram. Your job is to translate a post theme into "
    "ONE image idea that carries its PSYCHOLOGICAL meaning, never its literal keywords.\n\n"
    "THEME (Portuguese, read it exactly as written and keep its meaning): \"{tema}\"\n"
    "VISUAL STYLE (a treatment, not a subject): {rotulo}. Its feel: {conceito}\n"
    "Do NOT use the style's signature material or object as the subject (kintsugi bowl or gold seams, smoke, ice cube, thread, "
    "door, mirror, stones...) unless the theme itself is about that very process (repair, dissolving, thawing, tying, crossing...). "
    "Otherwise the style only changes light, texture and mood, and the subject comes from the idea.\n\n"
    "Do this:\n"
    "1. leitura: one sentence stating the emotional, psychological or social idea of the theme (what the person feels, how the mind works in it, or what others and society expect of them, and what the "
    "image must make the viewer feel). Do not flip the meaning: a theme about emptiness inside a busy life is about "
    "meaning missing under constant activity, NOT about an empty room.\n"
    "2. sujeito: one concrete scene or still life, 20 to 45 words, in a believable setting, that shows that idea. Choose the "
    "object freely from everyday life, nature, architecture or craft, wherever the idea lives best; the style only dresses it. "
    "Use composition to say it: excess next to absence, one thing missing, one thing left unused, imbalance, something held back, "
    "something starting to give way, two things compared, something hidden or exposed. Social themes (pressure to perform, "
    "comparison, loneliness among others, stigma, family roles, being invisible) are shown through the arrangement and contrast of "
    "objects, never with people.\n\n"
    "Rules:\n"
    "- Never illustrate a keyword literally (emptiness = empty room, anxiety = storm, sadness = rain, busy = clock or calendar, "
    "healing = bandage). Find the mechanism behind the word.\n"
    "- {pessoas}\n"
    "- No readable text, numbers, letters, logos or screens. No sea, lake or beach.\n"
    "- Keep only the style's hard limits (an abstract style stays abstract; a mirror style never shows people).\n"
    "- Calm, dignified, hopeful in tone, never gloomy or clinical.\n\n"
    "Answer with JSON only, in English, exactly: {{\"leitura\": \"...\", \"sujeito\": \"...\"}}"
)


def _extrair(txt):
    m = re.search(r"\{.*\}", txt or "", re.S)
    if not m:
        return None
    try:
        d = json.loads(m.group(0))
    except Exception:
        return None
    leitura = str(d.get("leitura", "")).strip()
    sujeito = str(d.get("sujeito", "")).strip()
    if len(leitura) < 20 or len(sujeito) < 25:
        return None
    if _HUMANO.search(sujeito):
        return None
    return {"leitura": leitura.rstrip("."), "sujeito": sujeito.rstrip(".")}


def traduzir(M, estilo, rotulo, conceito, tema, seed, com_pessoa=False):
    """Devolve {'leitura','sujeito'} ou None. M = modulo principal (chaves e modelos do Groq)."""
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
    pessoas = ("A person may be added later by another step: describe only the setting, props and light, never a person."
               if com_pessoa else "No people, faces, hands, silhouettes or body parts.")
    prompt = _PROMPT.format(tema=tema, rotulo=rotulo, conceito=conceito, pessoas=pessoas)
    for modelo in getattr(M, "GROQ_MODELOS", ()):
        try:
            corpo = {"model": modelo, "messages": [{"role": "user", "content": prompt}],
                     "max_tokens": 700, "temperature": 0.9}
            if modelo.startswith("openai/gpt-oss"):
                corpo["max_tokens"] = 1500
                corpo["reasoning_effort"] = "low"
            r = requests.post(M.GROQ_URL,
                              headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                              json=corpo, timeout=25)
            r.raise_for_status()
            _txt = r.json()["choices"][0]["message"].get("content") or ""
            res = _extrair(_txt)
            if not res:
                print(f"[traducao_psi] {modelo}: resposta fora do formato: {_txt[:160]!r}")
            if res:
                print(f"[traducao_psi] {estilo}: {res['sujeito'][:90]}")
                if len(_CACHE) > 200:
                    _CACHE.clear()
                _CACHE[chave] = res
                return res
        except Exception as e:
            print(f"[traducao_psi] {modelo} falhou: {e}")
    return None
