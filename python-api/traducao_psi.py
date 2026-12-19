"""Traducao psicologica do tema para a cena da imagem (todos os estilos).

Em vez de escolher o objeto pela palavra-chave do tema (ex. "vazio" virava comodo vazio),
uma chamada curta a IA de texto le o tema como psicologo e devolve:
  - leitura: o que a imagem precisa dizer, em uma frase;
  - sujeito: uma cena simples, NAO literal, que mostra essa ideia de relance, com o elemento-simbolo do estilo
    como VEICULO da ideia (a unica coisa diferente, a parte escondida, o que esta mudando).
A cada imagem sorteia-se um "mundo de cenas" (jardim, fachada, pedra, caminho...) para as imagens nao
sairem todas como natureza-morta de mesa (copo, xicara, tigela).
Se algo falhar (sem chave, erro, resposta fora do formato), devolve None e o fluxo antigo segue como estava.
"""
import json
import random
import re
import zlib

import requests

_CACHE = {}
_HUMANO = re.compile(r"\b(person|people|man|woman|girl|boy|child|children|hand|hands|finger|fingers|face|faces|silhouette|figure|portrait|body)\b", re.I)
_LOUCA = re.compile(r"\b(cup|cups|mug|mugs|glass|glasses|bowl|bowls|jar|jars|bell jar|teacup|teacups|teapot|bottle|bottles|thermos|plate|plates|saucer|vase)\b", re.I)

_MUNDOS = (
    "a garden or meadow outdoors, in plants, grass and flowers",
    "a building facade or row of windows seen from outside at dusk or dawn, with light and shadow in the windows",
    "stone, sand and rock: walls, boulders, a quarry or a dry riverbed (no water)",
    "a path, road, staircase or passage that leads somewhere, in a landscape or an old town",
    "trees, branches, leaves, roots or a forest clearing",
    "sky, clouds and light over an open landscape (no sea, no lake)",
    "fabric, curtains, sheets or ribbon moving in light near a window or on a line outdoors",
    "an interior shown only through light, shadow and architecture (doors, arches, corridors, windows), without tableware",
    "a field, orchard or vineyard at a particular hour of the day",
    "a courtyard, terrace or garden wall with plants and weathered surfaces",
)

_PROMPT = (
    "You are the art director of a psychology clinic's Instagram. Translate a post theme into ONE image whose composition "
    "tells the emotional, psychological or social meaning of the theme at first glance, without any caption.\n\n"
    "THEME (Portuguese, read it exactly as written and keep its meaning): \"{tema}\"\n"
    "VISUAL STYLE: {rotulo}. Its feel: {conceito}\n\n"
    "STYLE AS VEHICLE: the style's signature element (gold-mended crack, smoke, ice or frost, thread, mirror, door, stone, light...) "
    "must be visibly present, but as the carrier of the idea: the one thing that differs, the hidden part, the thing that is "
    "changing. Never as decoration and never as the whole subject.\n\n"
    "SCENE WORLD for this image: {mundo}. Build the scene in this world; it keeps the images varied.\n\n"
    "Think in this order and fill the JSON:\n"
    "1. mecanismo: the mechanism behind the theme in one sentence (for example social comparison, suffering hidden behind a "
    "normal surface, exhaustion from pleasing others, grief with no place, anxiety about what has not happened). Do not flip "
    "the meaning: emptiness inside a busy life is meaning missing under constant activity, NOT an empty room.\n"
    "2. relacao: the single visual relation that expresses it, understandable at a glance: many versus one, inside versus "
    "outside, surface versus depth, before versus after, near versus far, held versus released.\n"
    "3. leitura: one sentence on what the viewer must feel.\n"
    "4. sujeito: 25 to 50 words. ONE simple scene with at most three kinds of things, in a believable setting, built on that "
    "relation, with the style's signature element as the vehicle. Name materials, scale, the hour of the day and where the "
    "light falls. Image models fail on busy scenes, so keep it simple and sharp.\n\n"
    "Rules:\n"
    "- Never illustrate a keyword literally (emptiness = empty room, anxiety = storm, sadness = rain, busy = clock or calendar, "
    "healing = bandage).\n"
    "- Prefer scenes with atmosphere and space (landscape, architecture, light, nature) over tabletop still lifes. {loica}\n"
    "- No desk plants, stacks of books, laptops or planners unless the theme is about work or study.\n"
    "- {pessoas}\n"
    "- No readable text, numbers, letters, logos or screens. No sea, lake or beach.\n"
    "- Keep only the style's hard limits (an abstract style stays abstract; a mirror style never shows people).\n"
    "- Calm, dignified, hopeful in tone, never gloomy or clinical.\n\n"
    "Examples of the level expected, each in a different world (other themes; never copy their objects):\n"
    "- Theme \"ansiedade pelo que ainda nem aconteceu\", style smoke: {{\"mecanismo\": \"the mind rehearsing a danger that does not "
    "exist yet\", \"relacao\": \"near versus far\", \"leitura\": \"a threat that is only in the distance\", \"sujeito\": \"A sunlit wheat "
    "field at midday under a clear sky, with one small dark column of smoke standing motionless at the far horizon, the rest of "
    "the landscape calm and golden\"}}\n"
    "- Theme \"cansaco de agradar todo mundo\", style gold: {{\"mecanismo\": \"carrying others while being worn down yourself\", "
    "\"relacao\": \"held versus released\", \"leitura\": \"quiet weight borne without complaint\", \"sujeito\": \"A long old stone staircase "
    "in warm afternoon light, every step worn smooth, with one step in the middle split by a crack mended with fine gold seams\"}}\n"
    "- Theme \"o luto que ninguem ve\", style ice: {{\"mecanismo\": \"grief that has no place to be shown\", \"relacao\": \"outside "
    "versus inside\", \"leitura\": \"a hidden cold inside an ordinary day\", \"sujeito\": \"A garden in full bloom at dawn, every plant "
    "dusted with dew, except one small shrub in the middle crusted white with frost\"}}\n\n"
    "Answer with JSON only, in English, exactly: {{\"mecanismo\": \"...\", \"relacao\": \"...\", \"leitura\": \"...\", \"sujeito\": \"...\"}}"
)


def _extrair(txt, permitir_louca=False):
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
    if not permitir_louca and _LOUCA.search(sujeito):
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
    mesa = (estilo == "table")  # o estilo Mesa e justamente sobre a mesa: louca permitida
    loica = ("Tableware is allowed because this style is about the table." if mesa else
             "Do NOT use cups, mugs, glasses, bowls, jars, bell jars, teapots, bottles, thermos, plates or vases: they are overused.")
    rnd = random.Random(zlib.crc32(f"{estilo}|{tema}|{int(seed or 0)}".encode()))
    mundo = rnd.choice(_MUNDOS)
    prompt = _PROMPT.format(tema=tema, rotulo=rotulo, conceito=conceito, pessoas=pessoas, mundo=mundo, loica=loica)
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
            res = _extrair(_txt, permitir_louca=mesa)
            if not res:
                print(f"[traducao_psi] {modelo}: resposta fora do formato ou com louca/pessoa: {_txt[:160]!r}")
            if res:
                print(f"[traducao_psi] {estilo} | mundo={mundo[:35]} | mecanismo={res['mecanismo'][:60]} | relacao={res['relacao'][:30]} | {res['sujeito'][:90]}")
                if len(_CACHE) > 200:
                    _CACHE.clear()
                _CACHE[chave] = res
                return res
        except Exception as e:
            print(f"[traducao_psi] {modelo} falhou: {e}")
    return None
