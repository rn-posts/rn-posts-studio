"""Regras contra vícios de texto de IA nas legendas automáticas.

REGRAS entra no prompt; revisar() confere o que dá para detectar por código.
Tudo local, sem custo extra além de possíveis reescritas pela IA.
"""
import random
import re

REGRAS = (
    "VOZ:\n"
    "- Simples e inteligente: palavras do dia a dia, curiosidade e leveza, sem pose de especialista. Nem maçante, nem rasa.\n"
    "- Não crie cenas nem exemplos do cotidiano (fila, celular, agenda, fim do dia). Vá direto à leitura psicológica do tema.\n"
    "- Não invente senso comum: nada de afirmar como as pessoas vivem, o que todo mundo faz ou o que a sociedade acha.\n\n"
    "NÍVEL DO TEXTO:\n"
    "- Quem assina é um psicólogo. O leitor precisa sair com uma distinção ou explicação que não teria feito sozinho.\n"
    "- O centro é a experiência interna da pessoa: o que ela sente, conclui sobre si e tenta suportar. Não substitua isso por redes sociais, telas, rotina ou uma cena inventada.\n"
    "- Antes de escrever, decida em silêncio: que função esse comportamento cumpre, o que o mantém, o que ele custa e qual ideia comum sobre ele está errada. Escolha UMA dessas respostas como tese.\n"
    "- Sustente a tese até o fim, com precisão. Não se alongue descrevendo a rotina.\n"
    "- Sem autoajuda: nada de conselho, tarefa, promessa, consolo, lição ou frase inspiradora no final.\n"
    "- Leia o tema como está escrito, sem trocar o sentido. Cada frase precisa fazer sentido ao pé da letra.\n\n"
    "ESCRITA:\n"
    "- Sem travessões, sem listas de três, sem contraste do tipo 'não é X, é Y', sem perguntas em série.\n"
    "- Sem metáforas, sem dar voz a sentimentos ou ao cérebro, sem conectivos de redação e sem adjetivos empilhados.\n"
    "- Não repita o título, não anuncie o que vai dizer e não resuma no fim.\n"
    "- Não generalize para todo mundo e não invente pacientes, pesquisas ou histórias.\n"
    "- Não invente redes sociais, internet, comparação de perfis, mensagens, sorrisos observados ou hábitos externos quando eles não aparecem no título ou no texto-base.\n"
    "- Não anuncie sinceridade, não faça grande revelação, não use 'esse é o ponto', 'acontece que' nem 'sem isso, sem aquilo'.\n"
    "- Não termine frases com gerúndio. Não enfileire frases curtas de efeito nem várias frases começando com 'E' ou 'Mas'.\n"
    "- Nada de frase que soa profunda e diz pouco, palavra abstrata sem explicação concreta, a mesma ideia dita de novo ou 'talvez' repetido.\n"
    "- Não comece com 'Em um mundo', 'Vivemos em' ou 'Na sociedade atual'. Não simule conversa com o leitor.\n"
    "- Não banalize termos de terapia (gatilho, processo, cura, ressignificação, autoconhecimento, regulação, trauma).\n\n"
)

# sorteado a cada legenda, para os textos não saírem com o mesmo formato
ANGULOS = [
    "o que esse comportamento evita que a pessoa sinta ou perceba",
    "o que a pessoa ganha a curto prazo e por isso repete",
    "uma ideia comum sobre o tema que a psicologia não confirma",
    "a diferença entre duas experiências que costumam ser confundidas",
    "o que muda na relação com as outras pessoas",
    "o que isso faz com a percepção que a pessoa tem de si",
]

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
    ("abertura genérica", r"^\W*(a gente|acho que a correria|no dia a dia|na correria)\b"),
    ("clichê de autoajuda", r"\b(vira (luxo|culpa)|ruído de fundo|espaço (para|de) (respirar|recarga)|passa(r)? despercebido|modo automático|suspiro de alívio|lacuna silenciosa|é sinal de que)\b"),
    ("cérebro personificado", r"\bo cérebro\b[^.!?\n]{0,40}\b(tenta|entra|começa|procura|pede|sinaliza)\b"),
    ("fechamento 'no fim'", r"(?:^|[.!?]\s+|\n)no (fim|final)( do dia)?\b"),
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
    angulo = "\n\nÂNGULO DESTA LEGENDA: " + random.choice(ANGULOS) + "."
    texto = limpar(fn(tema, angulo))
    achados = revisar(texto, tema)
    if not achados:
        return texto
    print(f"[legenda] vicios na 1a versao: {achados}")
    for tentativa in (2, 3):
        extra = (angulo + "\n\nEste rascunho soa como texto de IA:\n" + texto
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
