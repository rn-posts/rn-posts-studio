"""Traducao psicologica do tema para a cena da imagem (todos os estilos).

Em vez de escolher o objeto pela palavra-chave do tema (ex. "vazio" virava comodo vazio),
uma chamada curta a IA de texto le o tema como psicologo e devolve:
  - leitura: o que a imagem precisa dizer, em uma frase;
  - sujeito: uma cena simples, NAO literal, que mostra essa ideia de relance, com o elemento-simbolo do estilo
    como VEICULO da ideia (a unica coisa diferente, a parte escondida, o que esta mudando).
Se algo falhar (sem chave, erro, resposta fora do formato), devolve None e o fluxo antigo segue como estava.
"""
import json
import re

import requests

_CACHE = {}
_HUMANO = re.compile(r"\b(person|people|man|woman|girl|boy|child|children|hand|hands|finger|fingers|face|faces|silhouette|figure|portrait|body)\b", re.I)

_PROMPT = (
    "You are the art director of a psychology clinic's Instagram. Translate a post theme into ONE image whose composition "
    "tells the emotional, psychological or social meaning of the theme at first glance, without any caption.\n\n"
    "THEME (Portuguese, read it exactly as written and keep its meaning): \"{tema}\"\n"
    "VISUAL STYLE: {rotulo}. Its feel: {conceito}\n\n"
    "STYLE AS VEHICLE: the style's signature element (gold-mended crack, smoke, ice or frost, thread, mirror, door, stone, light...) "
    "must be visibly present, but as the carrier of the idea: the one thing that differs, the hidden part, the thing that is "
    "changing. Never as decoration and never as the whole subject.\n\n"
    "Think in this order and fill the JSON:\n"
    "1. mecanismo: the mechanism behind the theme in one sentence (for example social comparison, suffering hidden behind a "
    "normal surface, exhaustion from pleasing others, grief with no place, anxiety about what has not happened). Do not flip "
    "the meaning: emptiness inside a busy life is meaning missing under constant activity, NOT an empty room.\n"
    "2. relacao: the single visual relation that expresses it, understandable at a glance: many versus one, inside versus "
    "outside, surface versus depth, before versus after, near versus far, held versus released.\n"
    "3. leitura: one sentence on what the viewer must feel.\n"
    "4. sujeito: 25 to 50 words. ONE simple scene with at most three kinds of objects, in a believable setting, built on that "
    "relation, with the style's signature element as the vehicle. Name materials, scale and where the light falls. Image "
    "models fail on busy scenes, so keep it simple and sharp.\n\n"
    "Rules:\n"
    "- Never illustrate a keyword literally (emptiness = empty room, anxiety = storm, sadness = rain, busy = clock or calendar, "
    "healing = bandage).\n"
    "- Avoid generic stock props (thermos, desk plants, stacks of books, laptops, planners) unless the theme is about work or study.\n"
    "- {pessoas}\n"
    "- No readable text, numbers, letters, logos or screens. No sea, lake or beach.\n"
    "- Keep only the style's hard limits (an abstract style stays abstract; a mirror style never shows people).\n"
    "- Calm, dignified, hopeful in tone, never gloomy or clinical.\n\n"
    "Examples of the level expected (other themes; never copy them):\n"
    "- Theme \"ansiedade pelo que ainda nem aconteceu\", style smoke: {{\"mecanismo\": \"the mind rehearsing a danger that does not "
    "exist yet\", \"relacao\": \"inside versus outside\", \"leitura\": \"a storm contained in a calm room\", \"sujeito\": \"On a pale oak "
    "shelf in soft morning light, a clear glass bell jar holds a tight knot of dark smoke while two identical jars beside it are "
    "clear and the room around is calm and bare\"}}\n"
    "- Theme \"cansaco de agradar todo mundo\", style gold: {{\"mecanismo\": \"carrying others while being damaged yourself\", "
    "\"relacao\": \"held versus released\", \"leitura\": \"quiet weight borne without complaint\", \"sujeito\": \"A stack of five matching "
    "matte white bowls on a linen cloth, the bottom bowl cracked and mended with fine gold seams while the four above rest on it, "
    "soft window light from the left\"}}\n"
    "- Theme \"o luto que ninguem ve\", style ice: {{\"mecanismo\": \"grief that has no place to be shown\", \"relacao\": \"surface "
    "versus depth\", \"leitura\": \"a hidden cold inside an ordinary day\", \"sujeito\": \"A table set for two in warm morning light, "
    "one glass of water clear and the other frosted white and beaded with ice, both with the same linen napkin beside them\"}}\n\n"
    "Answer with JSON only, in English, exactly: {{\"mecanismo\": \"...\", \"relacao\": \"...\", \"leitura\": \"...\", \"sujeito\": \"...\"}}"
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
    return {"leitura": leitura.rstrip("."), "sujeito": sujeito.rstrip("."),
            "mecanismo": str(d.get("mecanismo", "")).strip(), "relacao": str(d.get("relacao", "")).strip()}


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
    pessoas = ("A person may be added later by another step: describe only the setting, props and light, never a person."
               if com_pessoa else "No people, faces, hands, silhouettes or body parts.")
    prompt = _PROMPT.format(tema=tema, rotulo=rotulo, conceito=conceito, pessoas=pessoas)
    for modelo in getattr(M, "GROQ_MODELOS", ()):
        try:
            corpo = {"model": modelo, "messages": [{"role": "user", "content": prompt}],
                     "max_tokens": 900, "temperature": 0.8}
            if modelo.startswith("openai/gpt-oss"):
                corpo["max_tokens"] = 2500
                corpo["reasoning_effort"] = "medium"
            r = requests.post(M.GROQ_URL,
                              headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                              json=corpo, timeout=40)
            r.raise_for_status()
            _txt = r.json()["choices"][0]["message"].get("content") or ""
            res = _extrair(_txt)
            if not res:
                print(f"[traducao_psi] {modelo}: resposta fora do formato: {_txt[:160]!r}")
            if res:
                print(f"[traducao_psi] {estilo}: mecanismo={res['mecanismo'][:70]} | relacao={res['relacao'][:40]} | {res['sujeito'][:90]}")
                if len(_CACHE) > 200:
                    _CACHE.clear()
                _CACHE[chave] = res
                return res
        except Exception as e:
            print(f"[traducao_psi] {modelo} falhou: {e}")
    return None
