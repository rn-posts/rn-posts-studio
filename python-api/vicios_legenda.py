"""Regras contra vícios de texto de IA nas legendas automáticas.

REGRAS entra no prompt; revisar() confere o que dá para detectar por código.
Tudo local, sem custo extra além de uma possível segunda chamada à IA.
"""
import re

REGRAS = (
    "VÍCIOS DE ESCRITA PROIBIDOS:\n"
    "Estrutura:\n"
    "- Não construa ideias por contraste ou oposição ('não é X, é Y', 'não significa X, significa Y', 'sem isso, sem aquilo').\n"
    "- Não anuncie o que vem depois, não faça grande revelação e não use 'esse é o ponto' nem 'acontece que'.\n"
    "- Não faça perguntas em série, não agrupe itens de três em três e não encerre com três verbos ou conceitos.\n"
    "- Não siga o esqueleto contexto, desenvolvimento, validação, frase de impacto e conclusão inspiradora.\n"
    "- Não enfileire frases curtas com cara de citação.\n"
    "Abertura e fechamento:\n"
    "- Não repita o título/tema como frase. Não comece com 'Em um mundo', 'Vivemos em' ou 'Na sociedade atual'.\n"
    "- Não termine com lição, mensagem de superação, esperança ou resumo ('no fim das contas'). Pare quando o assunto acabar.\n"
    "- Não explique de novo o que já foi dito nem repita a ideia com outras palavras.\n"
    "Frase e vocabulário:\n"
    "- Não use travessões. Não termine frases com gerúndio.\n"
    "- Não use 'nesse sentido', 'diante desse cenário', 'vale ressaltar', 'cabe destacar', 'é importante compreender'.\n"
    "- Não anuncie sinceridade ('a verdade é', 'sinceramente', 'na verdade').\n"
    "- Não empilhe adjetivos (transformador, profundo, potente, significativo, essencial, genuíno).\n"
    "- Não banalize 'gatilho', 'processo', 'cura', 'ressignificação', 'autoconhecimento', 'regulação', 'trauma'.\n"
    "- Evite 'talvez' e várias frases começando com 'E' ou 'Mas'.\n"
    "Conteúdo:\n"
    "- Não valide por fórmula ('está tudo bem', 'não há nada de errado', 'você não está sozinho').\n"
    "- Não simule conversa ('talvez você esteja pensando', 'se você chegou até aqui').\n"
    "- Não generalize ('todos nós', 'todo ser humano') nem atribua uma causa psicológica única a quem sente algo.\n"
    "- Não use metáforas de jornada, caminho, ponte, semente ou flor. Não dê voz a sentimentos ('a ansiedade grita').\n"
    "- Não escreva frases vagas que soam profundas.\n"
    "O QUE FAZER:\n"
    "- Escolha um ponto só e tome posição sobre ele.\n"
    "- Mostre uma situação concreta do cotidiano ligada ao tema. Não invente pacientes, atendimentos ou histórias pessoais.\n"
    "- Deixe o texto irregular: frases de tamanhos diferentes, sem simetria.\n"
    "- Leia o tema como está escrito, sem trocar o sentido. Cada frase precisa fazer sentido ao pé da letra.\n"
    "- Não abra com 'Você chega', 'Você já' ou 'Sabe quando'.\n"
    "- Não explique o mecanismo ('essa sensação costuma aparecer quando', 'o cérebro sobrecarrega').\n"
    "- Não termine com conselho, tarefa ('reserve', 'experimente', 'tente') nem promessa ('você vai notar').\n\n"
)

# (nome mostrado à IA na segunda tentativa, expressão)
_PADROES = [
    ("contraste 'não é X, é Y'", r"\bnão (é|significa|se trata)\b[^.!?\n]{0,80}[.,;]\s*(é|significa|mas|e sim|trata-se)\b|\bnão é (só|apenas|sobre)\b"),
    ("'sem isso, sem aquilo'", r"\bsem [^.,!?\n]{2,30}, sem \w+"),
    ("sinceridade anunciada", r"\b(sinceramente|honestamente|para ser sincero|vou ser sincero|a verdade é|na verdade)\b"),
    ("'esse é o ponto' / 'acontece que'", r"\b(es[st]e é o ponto|é aí que|acontece que)\b"),
    ("começo previsível", r"^\W*(em um mundo|num mundo|vivemos|na sociedade|nos dias de hoje|hoje em dia)\b"),
    ("conectivo artificial", r"\b(nesse sentido|neste sentido|diante desse|vale ressaltar|vale lembrar|cabe destacar|é importante (compreender|entender|lembrar|ressaltar))\b"),
    ("validação por fórmula", r"\b((está|tá) tudo bem|nada de errado|não está sozinh[oa])\b"),
    ("generalização universal", r"\b(todos nós|todo ser humano|no fundo, tod[oa])\b"),
    ("fechamento que explica o texto", r"\bno (fim|final) das contas\b|\bporque, no fim\b"),
    ("falsa conversa com o leitor", r"\b(talvez você esteja|se você chegou até aqui|você pode estar (lendo|pensando))\b"),
    ("sentimento personificado", r"\b(a ansiedade|o medo|a dor|a mente|a depressão) (fala|grita|pede|sussurra|avisa|tenta)\b"),
    ("frase terminando em gerúndio", r",\s*(?!quando\b)\w{2,}(ando|endo|indo)\b[^,.!?\n]{0,50}[.!?]"),
    ("grupo de três", r"\b\w{4,}, \w{4,} (e|ou) \w{4,}\b"),
    ("perguntas em série", r"\?\s*[^.!?\n]{0,120}\?"),
    ("abertura com cena genérica em 'você'", r"^\W*(você (chega|acorda|já|sabe|abre|olha|termina|passa)|sabe (quando|aquel))\b"),
    ("conselho ou tarefa no final", r"(?:^|[.!?]\s+|\n)(reserve|experimente|tente|permita-se|comece|lembre-se|respire|procure|que tal)\b"),
    ("promessa de resultado", r"\bvocê vai (notar|perceber|sentir|ver)\b"),
    ("explicação psicológica genérica", r"\b(essa sensação|esse sentimento|isso)\b[^.!?\n]{0,70}\bcostuma\b|\bo (cérebro|corpo) (começa a|pede|avisa|grita)\b|\ba energia se esvai\b"),
    ("lista de três cenas", r"\b(um|uma) [^,.!?\n]{3,35}, (um|uma) [^,.!?\n]{3,35} (ou|e) (um|uma) \w+"),
]


def limpar(texto):
    """Troca travessões por pontuação comum (correção direta, sem IA)."""
    texto = re.sub(r"(?m)^[ \t]*[—–][ \t]*", "", texto)
    texto = re.sub(r"[ \t]*—[ \t]*|[ \t]+–[ \t]+", ", ", texto)
    return texto.strip()


def revisar(texto, tema=""):
    """Devolve a lista de vícios encontrados."""
    t = texto.lower()
    achados = [nome for nome, p in _PADROES if re.search(p, t)]

    tm = tema.lower().strip(" .!?")
    if len(tm.split()) >= 3 and tm in t:
        achados.append("repetição do título")
    if len(re.findall(r"\btalvez\b", t)) > 1:
        achados.append("'talvez' repetido")
    if len(re.findall(r"(?:^|[.!?]\s+|\n)(?:e|mas)\b", t)) > 1:
        achados.append("frases começando com 'E' ou 'Mas'")
    if len(re.findall(r"\b(transformador|profund|potente|significativ|essencial|genuín)\w*", t)) > 1:
        achados.append("adjetivação excessiva")
    jargao = re.findall(r"\b(gatilho|ressignific|cura\b|autoconhecimento)\w*", t)
    if len([j for j in jargao if j not in tm]) > 1:
        achados.append("vocabulário terapêutico banalizado")

    seguidas = 0
    for frase in re.split(r"[.!?\n]+", t):
        n = len(re.findall(r"\w+", frase))
        if not n:
            continue
        seguidas = seguidas + 1 if n <= 5 else 0
        if seguidas >= 3:
            achados.append("frases de efeito em sequência")
            break
    return achados


def gerar_revisada(fn, tema):
    """Gera com fn(tema, extra); se houver vício, pede até 2 reescritas e fica com a melhor."""
    texto = limpar(fn(tema))
    achados = revisar(texto, tema)
    if not achados:
        return texto
    print(f"[legenda] vicios na 1a versao: {achados}")
    for tentativa in (2, 3):
        extra = ("\n\nEste rascunho soa como texto de IA:\n" + texto
                 + "\n\nProblemas encontrados: " + "; ".join(achados)
                 + ". Escreva outra legenda, do zero, com outra abertura e outra estrutura.")
        try:
            novo = limpar(fn(tema, extra))
        except Exception as e:
            print(f"[legenda] reescrita falhou: {e}")
            break
        restantes = revisar(novo, tema)
        print(f"[legenda] vicios na {tentativa}a versao: {restantes}")
        if len(restantes) <= len(achados):
            texto, achados = novo, restantes
        if not achados:
            break
    return texto
