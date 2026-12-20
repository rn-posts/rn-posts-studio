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
    "pure atmosphere: light, haze, soft color fields and gradients with no recognisable objects, only a quality of air and light",
    "stone, sand and rock: walls, boulders, a quarry or a dry riverbed (no water)",
    "matter in close-up: the surface and grain of stone, paper, plaster, clay or cloth, shown as texture and light rather than as an object",
    "trees, branches, leaves, roots or a forest clearing",
    "sky, clouds and light over an open landscape (no sea, no lake)",
    "fabric, curtains, sheets or ribbon moving in light near a window or on a line outdoors",
    "an interior shown only through light, shadow and architecture (doors, arches, corridors, windows), without tableware",
    "a field, orchard or vineyard at a particular hour of the day",
    "a courtyard, terrace or garden wall with plants and weathered surfaces",
)

# Nome psicologico de cada estilo: so o que a IA de texto le (as chaves e os rotulos da tela nao mudam).
# Evita que o nome do estilo seja lido como um objeto literal.
_NOME_PSI = {
    "gold": "Integration (what stayed and became part of the story)",
    "smoke": "Release (a racing mind loosening)",
    "portal": "Welcome (the first step toward being received)",
    "ice": "Thaw (numbed feeling slowly returning)",
    "floating": "Breathing room (few things, a lot of space)",
    "macro": "Attention (noticing the small, precious detail)",
    "museum": "Dignity (a personal story treated as worthy of respect)",
    "sprout": "Beginning again (fragile life that persists)",
    "roots": "Belonging (what holds a person up)",
    "stone": "Grounding (steadiness when everything speeds up)",
    "bluehour": "Threshold hour (between what ended and what begins)",
    "shadow": "Contrast (what is understood by its shadow)",
    "lamp": "Company in the dark (a small steady warmth)",
    "thread": "Connection (what ties, tangles and mends)",
    "mirror": "Self-perception (how a person sees themselves)",
    "paper": "Blank page (room to begin, nothing written yet)",
    "mosaic": "Many pieces, one whole",
    "shelter": "Safety (feeling protected and held)",
    "path": "Direction (moving forward without hurry)",
    "watercolor": "Feeling without edges (emotion with no fixed shape)",
    "ripple": "Reverberation (how one event spreads and settles)",
    "maze": "Disorientation and the way through",
    "time": "Patience (time as what heals)",
    "table": "Being welcome (belonging at a shared place)",
    "network": "Connections (memory, attention, links between things)",
    "boundary": "Protective limit (a boundary as care)",
}

# Conceito psicologico (em vez do conceito com o objeto do estilo) para a leitura da IA de texto.
_CONCEITO_PSI = {
    "gold": ("healing as integration: the mark that stays and becomes part of the story, the wound that does not have to be hidden "
             "to have value, what hurt being absorbed into who the person is. Shown as matter, not as a broken or mended object: a "
             "handmade, imperfect surface whose tone shifts softly where it was touched by time, a subtle warm sheen, soft dawn light. "
             "Themes: trauma, grief, starting again, acceptance"),
    "smoke": ("the relief of a racing mind: what weighs inside losing force and opening space, anxiety that is not solved but loosens. "
              "Pure atmosphere: translucent vapor in slow believable motion with no visible source, soft light behind it, clean calm air "
              "above. Themes: anxiety, rumination, mental overload"),
}

_PROMPT = (
    "You are the art director of a psychology clinic's Instagram. Translate a post theme into ONE image whose composition "
    "tells the emotional, psychological or social meaning of the theme at first glance, without any caption.\n\n"
    "THEME (Portuguese, read it exactly as written and keep its meaning): \"{tema}\"\n"
    "VISUAL STYLE: {rotulo}. Its feel: {conceito}\n\n"
    "STYLE AS VEHICLE: the style's signature quality of light and matter must be visibly present, but as the carrier of the idea: "
    "the one thing that differs, the hidden part, the thing that is changing. Never as decoration and never as the whole subject.\n\n"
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
    "- PSYCHOLOGICAL, NOT LITERAL: the image shows the inner state of the theme, never the scene its words describe. Do not "
    "illustrate the caption: no buildings, windows, streets, crowds, people or objects appear just because the text names them. "
    "Express the state through atmosphere, light, texture and matter (weight versus openness, warmth versus cold, tension "
    "versus release, one element out of step with the rest), not through a story, a building, a street or a stand-in for a person.\n"
    "- The style name is a feeling, not an object: render its quality of light and matter and never add the literal object or scene "
    "its name happens to suggest.\n"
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
    "exist yet\", \"relacao\": \"dense versus open\", \"leitura\": \"a threat that stays in the distance while the mind tightens\", \"sujeito\": \"Soft translucent vapor in slow "
    "motion, dense and dark teal at the bottom of the frame and thinning upward into clear luminous air, a single warm point of light "
    "behind it, no visible source, no objects and no scene\"}}\n"
    "- Theme \"cansaco de agradar todo mundo\", style gold: {{\"mecanismo\": \"carrying others while being worn down yourself\", "
    "\"relacao\": \"held versus released\", \"leitura\": \"quiet weight borne without complaint\", \"sujeito\": \"Extreme close-up of a matte handmade "
    "surface in sage and navy, its tone shifting softly along a long weathered seam of light, a faint warm glow in the dawn side-light, no object and no scene\"}}\n"
    "- Theme \"o luto que ninguem ve\", style ice: {{\"mecanismo\": \"grief that has no place to be shown\", \"relacao\": \"outside "
    "versus inside\", \"leitura\": \"a hidden cold inside an ordinary day\", \"sujeito\": \"A garden in full bloom at dawn, every plant "
    "dusted with dew, except one small shrub in the middle crusted white with frost\"}}\n\n"
    "Answer with JSON only, in English, exactly: {{\"mecanismo\": \"...\", \"relacao\": \"...\", \"leitura\": \"...\", \"sujeito\": \"...\"}}"
)


def _json_tolerante(txt):
    """Le o JSON mesmo com cercas de markdown, virgula sobrando ou resposta cortada no fim.

    Os modelos de raciocinio (gpt-oss) gastam parte do orcamento de tokens "pensando" e as
    vezes a resposta chega incompleta; sem isto o json.loads falhava e a traducao era descartada.
    """
    t = re.sub(r"^```[a-zA-Z]*\s*", "", (txt or "").strip())
    t = re.sub(r"\s*```$", "", t)
    m = re.search(r"\{.*\}", t, re.S)
    base = m.group(0) if m else (t[t.find("{"):] if "{" in t else "")
    if not base:
        return None
    for cand in (base, base.replace("\u201c", '"').replace("\u201d", '"')):
        try:
            return json.loads(cand)
        except Exception:
            pass
    r = re.sub(r",\s*([}\]])", r"\1", base.replace("\u201c", '"').replace("\u201d", '"'))
    try:
        return json.loads(r)
    except Exception:
        pass
    campos = {}
    for k in ("mecanismo", "relacao", "leitura", "sujeito"):
        mm = re.search(r'"%s"\s*:\s*"([^"]*)"' % k, base)
        if mm:
            campos[k] = mm.group(1).strip()
    if "sujeito" not in campos:  # resposta cortada: aproveita o que sobrou como sujeito
        mm = re.search(r'"sujeito"\s*:\s*"(.+)$', base, re.S)
        if mm:
            campos["sujeito"] = mm.group(1).rstrip('"} \n\t').strip()
    return campos or None


def _extrair(txt, permitir_louca=False):
    d = _json_tolerante(txt)
    if not isinstance(d, dict):
        print(f"[traducao_psi] sem JSON na resposta: {str(txt)[:200]!r}")
        return None
    leitura = str(d.get("leitura", "")).strip()
    sujeito = str(d.get("sujeito", "")).strip()
    if len(leitura) < 20 or len(sujeito) < 25:
        print(f"[traducao_psi] campos curtos (leitura={len(leitura)}, sujeito={len(sujeito)}): {sujeito[:140]!r}")
        return None
    if _HUMANO.search(sujeito):
        print(f"[traducao_psi] sujeito citou pessoa: {sujeito[:140]!r}")
        return None
    if not permitir_louca and _LOUCA.search(sujeito):
        print(f"[traducao_psi] sujeito citou louca: {sujeito[:140]!r}")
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
    prompt = _PROMPT.format(tema=tema, rotulo=_NOME_PSI.get(estilo, rotulo), conceito=_CONCEITO_PSI.get(estilo, conceito), pessoas=pessoas, mundo=mundo, loica=loica)
    for modelo in getattr(M, "GROQ_MODELOS", ()):
        try:
            corpo = {"model": modelo, "messages": [{"role": "user", "content": prompt}],
                     "max_tokens": 900, "temperature": 0.8}
            if modelo.startswith("openai/gpt-oss"):
                corpo["max_tokens"] = 3500
                corpo["reasoning_effort"] = "medium"
            r = requests.post(M.GROQ_URL,
                              headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                              json=corpo, timeout=40)
            r.raise_for_status()
            _txt = r.json()["choices"][0]["message"].get("content") or ""
            res = _extrair(_txt, permitir_louca=mesa)
            if res:
                print(f"[traducao_psi] {estilo} | mundo={mundo[:35]} | mecanismo={res['mecanismo'][:60]} | relacao={res['relacao'][:30]} | {res['sujeito'][:90]}")
                if len(_CACHE) > 200:
                    _CACHE.clear()
                _CACHE[chave] = res
                return res
        except Exception as e:
            print(f"[traducao_psi] {modelo} falhou: {e}")
    return None
