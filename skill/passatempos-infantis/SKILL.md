---
name: "passatempos-infantis"
description: "Gera automaticamente passatempos infantis estilo Coquetel Picolé (cruzadinha, caça-palavras, criptograma, contas, palavras embaralhadas, labirinto) em PDF A4, com respostas em arquivo separado. Use quando pedirem passatempos ou atividades para criança."
---

# Passatempos infantis

Gera passatempos no estilo dos livros Picolé (Coquetel) e entrega **dois PDFs A4**:
- `passatempos.pdf`: só os jogos, para imprimir.
- `passatempos_respostas.pdf`: as respostas, para o adulto guardar sem precisar imprimir.

Para economizar impressão, os jogos menores dividem a mesma folha:
- **Folha 1:** cruzadinha.
- **Folha 2:** caça-palavras.
- **Folha 3:** criptograma + desafio de contas.
- **Folha 4:** palavras embaralhadas + labirinto.

O gerador mede a altura real de cada jogo. Se a dupla não couber numa folha (por exemplo, um criptograma longo no nível 5), ele separa os dois automaticamente. As folhas não têm campo de nome nem data.

## Modo automático (padrão)

Quando o usuário só chamar a skill, sem detalhes, **não pergunte nada**. Gere com estes padrões:
- **Nível 2** (3º–4º ano). Os outros níveis só são usados quando o usuário pedir ("nível 3", "5º ano").
- **Os seis jogos:** cruzadinha, caça-palavras, criptograma, desafio de contas, palavras embaralhadas e labirinto (4 folhas de jogos).
- **Tema escolhido por você** para o caça-palavras, diferente dos que já estão no histórico.
- **Palavras novas,** que não estejam no histórico.

Se o usuário disser algo junto ("nível 3", "só caça-palavras", "sem contas", "tema dinossauros", "12 palavras"), aplique só o que ele disse e mantenha o resto no padrão. Idade ou série viram nível pelas tabelas. Não gere prévia em PNG, a menos que o usuário peça.

## Cruzadinha: níveis

A cruzadinha é de **grade cheia**, como a do Coquetel: não tem casa vazia, as dicas ficam dentro da grade e cada uma aponta com uma seta para a sua palavra. A linha de cima e a coluna da esquerda alternam dica e letra; as palavras que começam na borda usam seta dobrada (↳). Uma casa de dica pode segurar duas palavras, uma para a direita e outra para baixo; nesse caso ela aparece dividida ao meio.

| Nível | Série / idade | Grade (linhas × colunas) | Maior palavra | Palavras (aprox.) |
|---|---|---|---|---|
| 1 Fácil | 1º–2º ano (6–7) | 9 × 7 | 6 | 24 |
| 2 Médio | 3º–4º ano (8–10) | 12 × 9 | 8 | 40 |
| 3 Intermediário | 5º ano (10–11) | 12 × 9 | 9 | 40 |
| 4 Difícil | 6º ano (11–12) | 13 × 10 | 9 | 50 |
| 5 Desafio | 7º ano+ (12+) | 13 × 10 | 10 | 50 |

As palavras vêm do dicionário `palavras_cruzadinha.tsv`, baixado do GitHub da skill (cópia também nos documentos do projeto): cerca de 4.650 palavras com nível de 1 a 5, tiradas do LexPorBR Infantil (licença CC BY-NC-SA 4.0) e revisadas à mão. O gerador prefere as palavras do nível pedido e usa as de até dois níveis acima só para fechar a grade. As de 2 letras são de dois tipos: palavras de verdade que têm dica que ensina algo (AR, PÉ, PÓ, NÓ, FÉ, RÃ, PÁ, LÃ, UM, EU, TU, OI, IR e as notas DÓ, RÉ, MI, SI) e pares de letras com dica de vogais, consoantes ou sílaba, no máximo seis por grade. Interjeições (ORA, OBA, ALÔ) e palavras que não dá para definir (TÃO, ISSO, ESTE) ficam de fora.

A montagem tem duas etapas: o gerador escolhe as palavras; você escreve uma dica para cada palavra escolhida; o gerador desenha a folha.

Só existem dois tipos de dica:
- `figura`: o desenho **é** a resposta (desenho de sapo → SAPO). Use só quando o desenho existir no Fluent Emoji e não houver dúvida sobre o nome. Não use figura com texto para completar.
- `texto`: em MAIÚSCULAS, com palavras de no máximo 6 letras; `___` marca a lacuna. Prefira "OPOSTO DE ALTO" a "CONTRÁRIO DE ALTO".

Quantidade de figuras: no N1, figura sempre que houver desenho; no N2 e no N3, figura nas palavras concretas que têm desenho (por volta de 1/4 das dicas); no N4 e no N5, poucas figuras, de objetos menos comuns (telescópio, ampulheta, ábaco).

Tipos de dica de texto liberados por nível:
- **N1:** completar frases bem simples ("___ DE LEITE") e conhecimento do dia a dia.
- **N2:** contrário, plural, feminino/masculino, palavra composta para completar e conhecimento do dia a dia ("TEM 7 DIAS", "A ABELHA FAZ").
- **N3:** tudo do N2, mais conhecimento escolar simples (por exemplo "CAPITAL DO PAÍS", "TEM 3 LADOS", "DEZ ANOS", "DOZE OVOS").
- **N4:** tudo do N3, mais conhecimento escolar mais amplo (outras capitais, planetas, século, figuras geométricas).
- **N5:** tudo do N4, mais sinônimo, definição, ciências e história do Brasil.

Pares de letras: o relatório da etapa 1 sugere palavras-fonte para cada par. Escolha uma palavra fácil e confira a separação das sílabas.
- Vogais: "VOGAIS DE SAPO" → AO.
- Consoantes: "SAPO SEM VOGAIS" → SP.
- Primeira sílaba: "1ª SÍLABA DE BOLA" → BO; "1ª SÍLABA DE ARCO" → AR.
- Última sílaba: "FIM DE PATO" → TO.

Completar (`___`) só vale quando a lacuna é parte de um nome, expressão fixa ou sequência que a criança conhece: "ÓCULOS DE ___", "BATE-___", "___ UMA VEZ...", "NOTA: ___, RÉ, MI". Frase solta, em que qualquer palavra caberia ("___ BOLA", "___ CHOVER", "___ VOU!"), não vale. Nas outras palavras, prefira dica que ensina: definição, oposto, feminino/masculino, família, conta ("3 + 4") ou adivinha ("TEM 4 PERNAS E NÃO ANDA").

Regras das dicas:
- A dica não pode conter a própria resposta nem outra resposta de 3 letras ou mais da mesma grade (por exemplo, não use "A ABELHA FAZ" se ABELHA também for resposta). Evite dicas ambíguas.
- As respostas já saem sem acento. Na dica, use acento normal.
- Na casa que divide duas dicas, prefira dicas de até três palavras curtas ("FEM. DE SEU", "GIRAR"). O texto encolhe para caber, mas fica pequeno.
- Se uma palavra escolhida for imprópria ou difícil demais de explicar para a idade, acrescente-a ao arquivo de exclusão e monte a grade de novo.

## Caça-palavras: níveis

| Nível | Diagrama | Palavras | Direções | Texto |
|---|---|---|---|---|
| 1 | 12×12 | 5–6 | → ↓ | 3–4 frases |
| 2 | 17×18 | 7–8 | → ↓ ↘ | ~80 palavras |
| 3 | 18×18 | 9 | → ↓ ↘ ↗ | ~95 palavras |
| 4 | 18×19 | 10 | → ↓ ↘ ↗ | ~110 palavras |
| 5 | 19×20 | 11–12 | todas, inclusive de trás para frente | ~140 palavras |

O diagrama é grande para o número de palavras: assim elas ficam mais escondidas. A folha não tem desenhos.

Regras do caça-palavras:
- **Texto original e educativo,** sobre um tema adequado à série: natureza, corpo humano, espaço, animais, sustentabilidade, alimentação, invenções. Tom leve, terminando com uma mensagem ou curiosidade. Título curto e simpático.
- As palavras para procurar ficam marcadas no texto com `**PALAVRA**`, em maiúsculas e com acento normal. O gerador destaca em vermelho e remove os acentos na grade.
- Entre 3 e 9 letras (até 12 no nível 5). Nenhuma palavra pode estar contida em outra (SOL e SOLO, por exemplo), e nenhuma pode ser destacada duas vezes.
- O gerador garante que cada palavra aparece uma única vez e que palavras na mesma direção não se sobrepõem.

## Criptograma: níveis

| Nível | Frase | Letras reveladas na frase | Letras escondidas na chave (?) |
|---|---|---|---|
| 1 | 3–5 palavras | 6 | 0 |
| 2 | 6–9 palavras | 4 | 0 |
| 3 | 7–10 palavras | 3 | 0 |
| 4 | 9–12 palavras | 2 | 0 |
| 5 | 12–15 palavras | 0 | 3 (deduzidas pelo contexto) |

O gerador sorteia as letras reveladas e as escondidas.

Regras do criptograma:
- A frase é uma **curiosidade verdadeira**, divertida e adequada à idade, por exemplo "O polvo tem três corações e sangue azul!". Prefira curiosidades sobre animais, corpo humano, espaço e natureza. Confira se o fato é correto.
- No máximo 22 letras diferentes. Pode ter acento, porque o gerador remove. Pontuação permitida: `, . ! ?`.
- A curiosidade não pode repetir o histórico.
- O criptograma não tem desenhos.

## Desafio de contas (quadrado mágico): níveis

Dois quadrados 3×3 lado a lado (mude com `"quantidade"`), cada um com os números de 1 a 9 sem repetir, as operações entre eles e os resultados de cada linha e coluna. A criança completa as casas vazias.

| Nível | Operações | Casas vazias |
|---|---|---|
| 1 | + − | 3 |
| 2 | + − × ÷ | 5 |
| 3 | + − × ÷ | 6 |
| 4 | + − × ÷ | 7 |
| 5 | + − × ÷ | 7 |

Do nível 2 em diante, cada quadrado usa pelo menos uma vez cada operação, e a divisão é sempre exata.

O gerador cria tudo sozinho e garante três coisas:
- **Solução única.**
- **Contas da esquerda para a direita, sem negativos.** Os resultados ficam entre 1 e 99.
- **Nenhuma ambiguidade de precedência:** × ou ÷ só aparecem na segunda conta da linha se a primeira também for × ou ÷.

Você não precisa escolher nada além do nível.

## Palavras embaralhadas: níveis

São 6 palavras (use `total` para mudar, sempre um número par). Cada palavra aparece com as letras misturadas e espaços para a criança escrever a palavra certa.

| Nível | Tamanho das palavras | Ajuda |
|---|---|---|
| 1 | 3–5 letras | desenho + 1ª letra já preenchida |
| 2 | 5–8 letras | pista curta em texto (categoria) |
| 3 | 6–9 letras | pista curta em texto (categoria) |
| 4 | 7–9 letras | pista curta em texto (categoria) |
| 5 | 7–10 letras | nenhuma |

Regras das palavras embaralhadas:
- **Nível 1:** cada item precisa de `figura` (nome de pasta da biblioteca de desenhos).
- **Níveis 2 a 4:** cada item precisa de `pista`, uma categoria curta que ajude sem entregar a resposta ("ANIMAL", "FRUTA", "MEIO DE TRANSPORTE", "ESTAÇÃO DO ANO", "MATERIAL ESCOLAR"). Varie as categorias entre as palavras.
- **Nível 5:** só a palavra.
- As palavras não podem repetir as da cruzadinha da mesma geração nem as do histórico.
- O gerador embaralha garantindo que o começo e o fim da palavra não fiquem no lugar.
- Mande 2 ou 3 candidatas a mais. Itens sem figura (N1) ou sem pista (N2–4) são ignorados.

## Labirinto: níveis

O labirinto **cresce para ocupar todo o espaço livre da folha**: abaixo das palavras embaralhadas, ou a folha inteira se estiver sozinho. A largura dos túneis define a dificuldade.

| Nível | Largura dos túneis | Tamanho típico junto com as embaralhadas |
|---|---|---|
| 1 | 10 mm | ~15 × 11 casas |
| 2 | 6,5 mm | ~24 × 18 casas |
| 3 | 6 mm | ~26 × 19 casas |
| 4 | 5,5 mm | ~28 × 21 casas |
| 5 | 4,5 mm | ~35 × 26 casas |

- Sempre existe exatamente um caminho da entrada até a saída. A resposta mostra esse caminho em laranja.
- Personagem e objetivo: opcionalmente escolha um par temático com `inicio` e `fim` (nomes de figuras) e uma `frase` ("Ajude o coelho a chegar até a cenoura!"). Se não informar, o gerador sorteia um par pronto (ratinho/queijo, coelho/cenoura, cachorro/osso, abelha/flor, macaco/banana, foguete/planeta, pinguim/peixe, urso/mel).

## Histórico (não repetir)

As palavras e os temas usados ficam na memória persistente, no arquivo `/areas/passatempos-historico.md`.

- **Antes de gerar:** leia o arquivo com a ferramenta de leitura de memória. Se ele não existir, o histórico está vazio. Não use nenhuma resposta da cruzadinha, nenhuma palavra do caça-palavras ou das palavras embaralhadas, nenhum tema e nenhuma curiosidade do criptograma que já estejam lá. O desafio de contas e o labirinto não entram no histórico.
- **Depois de entregar:** acrescente uma linha por jogo com o que entrou de fato no PDF (as listas do relatório do gerador). Use a ferramenta de append da memória. Se o arquivo não existir, crie com memory_write e `if_version: new`:
  ```
  ---
  name: passatempos-historico
  description: Temas, palavras e curiosidades já usados nos passatempos da skill passatempos-infantis
  sources: [chat]
  aliases: [histórico cruzadinha, histórico caça-palavras]
  ---
  - [stated] 2026-11-24 | cruzadinha | N2 | PINGUIM, MORCEGO, CHUVA, ...
  - [stated] 2026-11-24 | caça-palavras | N2 | tema: ciclo da água | AGUA, SOL, NUVENS, ...
  - [stated] 2026-11-24 | criptograma | N2 | O POLVO TEM TRES CORACOES E SANGUE AZUL!
  - [stated] 2026-11-24 | embaralhadas | N2 | GIRAFA, BORBOLETA, ELEFANTE, ...
  ```
- **Pedidos do usuário:** com "pode repetir", ignore o histórico só nessa geração. Com "zera o histórico", apague o arquivo. Com "mostra o histórico", liste o que já foi usado.
- **Sem ferramentas de memória** no ambiente: grave `~/passatempos/historico.txt` no mesmo formato e avise o usuário que esse histórico só vale nesta conversa.

## Fluxo

1. **Leia o histórico** e defina o nível, os jogos e o tema (padrões acima).
2. **Prepare o ambiente**, uma vez por sessão. Os geradores, o dicionário e a biblioteca de grades ficam no GitHub da skill; baixe, **não reescreva o código**:
   ```bash
   mkdir -p ~/passatempos && cd ~/passatempos
   BASE=https://raw.githubusercontent.com/eudesscj/claude-skill-passatempos-infantis/main
   for f in skill/passatempos-infantis/scripts/passatempos.py skill/passatempos-infantis/scripts/cruzadinha.py \
            skill/passatempos-infantis/scripts/padroes.json dicionario/palavras_cruzadinha.tsv; do
     curl -fsSL -o "$(basename "$f")" "$BASE/$f" || echo "FALHOU: $f"
   done
   [ -d fe ] || (git clone --depth 1 --filter=blob:none --sparse https://github.com/microsoft/fluentui-emoji fe \
     && cd fe && git sparse-checkout set --no-cone '/assets/*/Color/*.svg' '/LICENSE')
   which google-chrome chromium chromium-browser 2>/dev/null | head -1
   ```
   Se o dicionário falhar, leia o documento do projeto `palavras_cruzadinha.tsv` (`project_read`) e grave em `~/passatempos/palavras_cruzadinha.tsv`. Se um dos geradores falhar, avise o usuário e pare.
   As ilustrações são do Fluent Emoji (Microsoft, licença MIT). Os nomes das pastas estão em inglês, com inicial maiúscula (`Penguin`, `Hot dog`, `Cloud with rain`). Se não houver Chrome nem Chromium, informe o usuário e pare.
3. **Monte a cruzadinha (etapa 1).** Grave em `~/passatempos/excluir.txt` as respostas de cruzadinha que já estão no histórico e rode:
   ```bash
   cd ~/passatempos && python3 cruzadinha.py montar --nivel 2 --excluir excluir.txt --saida grade.json
   ```
   Leva de 40 segundos a 1,5 minuto: o gerador testa grades nos processadores em paralelo e para quando a melhor grade passa 30 segundos sem melhorar (`--paciencia` e `--tempo` mudam isso). O relatório mostra a grade e a lista de palavras, marcando as que vêm de nível acima e as que dividem a casa com outra dica, e sugere palavras-fonte para os pares de letras. Se alguma palavra for imprópria ou difícil demais de explicar, acrescente-a ao `excluir.txt` e rode de novo.
4. **Confira as figuras** que pretende usar antes de montar a entrada:
   ```bash
   ls ~/passatempos/fe/assets | grep -i -E 'penguin|owl|umbrella|droplet'
   ```
5. **Grave `~/passatempos/entrada.json`.** Omita a chave do jogo que não for gerar. Na cruzadinha, escreva uma dica para cada palavra da grade (etapa 2).
   ```json
   {
     "cruzadinha": {
       "nivel": 2, "titulo": "Cruzadinha", "grade": "grade.json",
       "dicas": {
         "SAPO": {"tipo": "figura", "figura": "Frog"},
         "BAIXO": {"tipo": "texto", "texto": "OPOSTO DE ALTO"},
         "RARO": {"tipo": "texto", "texto": "OPOSTO DE COMUM"},
         "EA": {"tipo": "texto", "texto": "VOGAIS DE PERA"}
       }
     },
     "caca_palavras": {
       "nivel": 2, "titulo": "A viagem da água",
       "texto": "Quando o **SOL** esquenta os **RIOS**, a água vira **VAPOR** ..."
     },
     "criptograma": {
       "nivel": 2, "frase": "O polvo tem três corações e sangue azul!"
     },
     "contas": {"nivel": 2},
     "embaralhadas": {
       "nivel": 2,
       "itens": [{"resposta": "Girafa", "pista": "Animal"}, {"resposta": "Bicicleta", "pista": "Meio de transporte"}]
     },
     "labirinto": {"nivel": 2, "inicio": "Rabbit", "fim": "Carrot", "frase": "Ajude o coelho a chegar até a cenoura!"}
   }
   ```
   Na cruzadinha, `titulo` e `instrucao` são opcionais.
6. **Gere os PDFs:**
   ```bash
   cd ~/passatempos && python3 passatempos.py entrada.json passatempos.pdf --assets fe/assets
   ```
   Saem dois arquivos: `passatempos.pdf` (jogos) e `passatempos_respostas.pdf` (respostas).
   - **Cruzadinha:** um `ERRO` indica palavra da grade sem dica ou figura que não existe. `AVISO dica com palavra longa` pede uma dica mais curta.
   - **Caça-palavras:** um `ERRO` indica palavra contida em outra, palavra repetida ou palavras que não couberam. Ajuste o texto e rode de novo.
   - **Criptograma:** um `ERRO` indica letras diferentes demais. Encurte a frase.
   - **Embaralhadas:** itens em `SEM DESENHO` ou `SEM PISTA` foram ignorados. Confira se ficaram 6 palavras.
7. **Confira** as respostas listadas: estão corretas e adequadas à série? Corrija e gere de novo se precisar.
8. **Entregue os dois PDFs**, os jogos e as respostas, com uma linha de resumo: nível, jogos incluídos, número de folhas e tema do caça-palavras.
9. **Registre no histórico** (seção "Histórico").

## Código

Os scripts ficam em `skill/passatempos-infantis/scripts/` no repositório [eudesscj/claude-skill-passatempos-infantis](https://github.com/eudesscj/claude-skill-passatempos-infantis):
- `passatempos.py`: monta os seis jogos e gera os dois PDFs (`python3 passatempos.py entrada.json passatempos.pdf --assets fe/assets`).
- `cruzadinha.py`: monta a grade da cruzadinha (`montar`) e desenha a folha. O comando `padroes` gera de novo a biblioteca de desenhos de grade (`padroes.json`); só é preciso se mudar o tamanho da grade de algum nível.
- `padroes.json`: 150 desenhos de grade prontos por nível, para a montagem não perder tempo sorteando onde ficam as dicas.

O dicionário fica em `dicionario/palavras_cruzadinha.tsv` (licença CC BY-NC-SA 4.0).
