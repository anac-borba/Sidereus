# Sidereus

[English](README.en.md)

O Sidereus procura planetas em outras estrelas com os dados abertos do telescópio TESS, e mostra por que acredita, ou não, em cada um.

Inspirado no [ExoMiner++](https://github.com/nasa/ExoMiner), a inteligência artificial do Centro Ames, da NASA. Projeto independente, sem vínculo com a NASA.

## Como funciona

Quando um planeta passa na frente da estrela, a luz dela cai um pouco, sempre no mesmo intervalo.

1. **Limpa** a luz, tirando a variação da própria estrela.
2. **Procura** quedas que se repetem, em milhares de períodos.
3. **Testa** o sinal com oito perguntas que derrubam impostores, como duas estrelas que se cobrem ou uma vizinha que aparece na mesma imagem.
4. **Prevê** as próximas quedas e publica com um lacre, antes de acontecerem.

## Em que pé está

| Prova | Resultado |
|---|---|
| Luz simulada: 40 planetas escondidos | achou o período certo nos 40 |
| Luz simulada: 40 estrelas sem planeta | nenhum alarme falso |
| Reencontro de WASP-18 b, WASP-121 b e Pi Mensae c, sem saber o período | achou os três |
| Às cegas: 100 estrelas sorteadas com planeta confirmado, um mês de luz de cada | achou o período de 90; 69 passaram em todos os testes |
| Às cegas: 100 estrelas sem candidato conhecido | 1 alarme falso |
| 800 planetas falsos plantados na luz real de 40 estrelas | achou 536 (67%); quase nenhum menor que 1,5 raio da Terra |
| Os mesmos 600 planetas pequenos em um mês e em quatro meses de luz (11 estrelas) | entre 1,25 e 1,75 raio da Terra, subiu de 12% para 53% |
| Modelo, em 368 sinais de estrelas nunca vistas | 95% do que chama de planeta é planeta (regras fixas: 80%) |
| Máquina do Tempo, só com o que se sabia até 2025 | apontou 46 dos 74 planetas confirmados em 2026; aceitou por engano 21 de 153 impostores (modo exigente: 45 e 11) |
| Previsão no passado: esconder o último mês de dados e prever as quedas dele | 10 estrelas, diferença de 0,03 a 2,5 minutos, até 3 anos depois |
| Contra o ExoMiner++, da NASA, em 12 estrelas | os dois concordam nas 12 |
| Varredura: 63.409 estrelas sem planeta conhecido | dois [candidatos novos](https://anac-borba.github.io/Sidereus/candidatos.html), sem confirmação: TIC 594723 e TIC 322705950; reencontrou sozinho KOI-531.01 e KOI-1465.01, candidatos do telescópio Kepler |
| A mesma peneira em 296 estrelas com planeta confirmado | 149 chegaram ao fim |

O ExoMiner++ roda sem mudança, na imagem oficial, e as notas dele nunca entram no treino do Sidereus. Os 11 planetas da comparação são famosos e podem ter feito parte do treino dele, então a concordância não mede qual dos dois é melhor. A 12ª estrela é a anã vermelha TIC 413162396: 3% para o ExoMiner++ e 7% para o Sidereus.

As [primeiras previsões](https://anac-borba.github.io/Sidereus/previsoes.html) foram lacradas em 1º de janeiro de 2027: 72 quedas em 12 estrelas. LHS 3844 ficou de fora porque o ano dela dura 11 horas, abaixo do limite de 12 horas da busca.

A primeira prova às cegas deu 80 planetas e 5 alarmes falsos. Os cinco foram [investigados](docs/decisoes/0004-destaque-e-nova-prova.md): quatro eram ruído e um era uma estrela anã vermelha. A prova foi refeita com outro sorteio. A subida de 80 para 90 é variação do sorteio, porque o teste novo não muda a busca, e 41 das 100 estrelas com planeta aparecem nos dois.

Na primeira tentativa, Pi Mensae c não apareceu. O motivo e a correção estão em [docs/decisoes/0003](docs/decisoes/0003-ilhas-e-prova-as-cegas.md).

## Como usar

```bash
pip install -r requirements.txt
python -m sidereus reencontro
python -m sidereus cegas
python -m sidereus procurar --tic 261136679 --setor 1 4
python -m sidereus plantar --tic 261136679 --setor 1 --quantidade 200
python -m sidereus investigar --tic 413162396
python -m sidereus treinar
python -m sidereus conferir
python -m sidereus varrer --quantas 100
python -m sidereus peneirar
python -m sidereus vigiar
```

## Regras de honestidade

- A mesma estrela nunca entra no treino e na prova. Um teste automático falha se isso acontecer.
- A Máquina do Tempo recusa qualquer informação com data depois do corte.
- Cada arquivo baixado fica registrado com endereço, data e assinatura em `dados/origem.jsonl`.
- Cada previsão carrega a assinatura da anterior. Mudar uma quebra todas as seguintes.
- Toda segunda-feira, um programa compara as previsões com os dados novos do TESS e publica o resultado, certo ou errado.
- Um sinal aprovado aqui é um candidato. Só outras observações confirmam um planeta.

## Artigo técnico

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25898303.svg)](https://doi.org/10.5281/zenodo.25898303)

O método, os resultados e os limites estão em [docs/artigo/sidereus.pdf](docs/artigo/sidereus.pdf), em inglês. Os números saem direto dos arquivos em `resultados/`, com `python ferramentas/artigo.py`. Não passou por revisão por pares.

## O que ele ainda não faz

A varredura não procura planetas em estrelas acima de 6.800 K, porque muitas pulsam e imitam a queda de um planeta. 
Os oito testes não veem tudo. Uma estrela anã tem o tamanho de um planeta grande e passa por todos: só a velocidade da estrela, medida pelo Gaia ou por telescópios em terra, separa os dois. O modelo aprendeu com estrelas que os astrônomos já tinham escolhido olhar, e pode acertar menos em estrelas comuns. Planetas com uma só passagem nos dados ficam de fora.

## Uso de IA

O projeto foi pensado e dirigido por Ana Clara Alcântara.

## Dados e licenças

Código sob licença MIT. Curvas de luz do TESS, da NASA, pelo arquivo MAST. Posições e medidas de estrelas: missão Gaia, da ESA. Cidades: GeoNames, CC BY. Estrelas da viagem: [HYG](https://github.com/astronexus/HYG-Database), CC BY-SA. Estrelas do mapa: [d3-celestial](https://github.com/ofrohn/d3-celestial), BSD. Fonte Hanken Grotesk, sob a Open Font License. Fotos: Sol e Vênus, NASA/SDO, AIA, [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/deed.pt-br); HR 8799, NASA, ESA, CSA, STScI, W. Balmer, L. Pueyo, M. Perrin; céu do sul, NASA/MIT/TESS e Ethan Kruse (USRA); Terra, NASA; Netuno, NASA/JPL; Júpiter, NASA, ESA e A. Simon. Céu inteiro: ESO/S. Brunier, CC BY 4.0. M24: ESO/TIMER survey, CC BY 4.0. Vênus: NASA/JPL-Caltech. Júpiter de perto: NASA/JPL-Caltech/SwRI/MSSS/Kevin M. Gill. TESS: NASA/Kim Shiflett. As fotos ficam fora da licença MIT.
