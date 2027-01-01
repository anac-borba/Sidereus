# Sidereus

[English](README.en.md)

O Sidereus procura planetas em outras estrelas com os dados abertos do telescópio TESS, e mostra por que acredita, ou não, em cada um.

Inspirado no [ExoMiner++](https://github.com/nasa/ExoMiner), a inteligência artificial do Centro Ames, da NASA. Projeto independente, sem vínculo com a NASA.

## Como funciona

Quando um planeta passa na frente da estrela, a luz dela cai um pouco, sempre no mesmo intervalo.

1. **Limpa** a luz, tirando a variação da própria estrela.
2. **Procura** quedas que se repetem, em milhares de períodos.
3. **Testa** o sinal com sete perguntas que derrubam impostores, como duas estrelas que se cobrem ou uma vizinha que aparece na mesma imagem.
4. **Prevê** as próximas quedas e publica com um lacre, antes de acontecerem.

## Em que pé está

| Prova | Resultado |
|---|---|
| Luz simulada: 40 planetas escondidos | achou o período certo nos 40 |
| Luz simulada: 40 estrelas sem planeta | nenhum alarme falso |
| Reencontro de WASP-18 b, WASP-121 b e Pi Mensae c, sem saber o período | achou os três |
| Às cegas: 100 estrelas sorteadas com planeta confirmado, um mês de luz de cada | achou 80 (intervalo de 95%: 71 a 87) |
| Às cegas: 100 estrelas sem candidato conhecido | 5 tiveram um sinal aprovado nos testes |
| 400 planetas falsos plantados na luz real de Pi Mensae | achou 277; nenhum dos 81 menores que 1,5 raio da Terra |
| Máquina do Tempo, só com o que se sabia até 2025 | ainda não rodou |

Na primeira tentativa, Pi Mensae c não apareceu. O motivo e a correção estão em [docs/decisoes/0003](docs/decisoes/0003-ilhas-e-prova-as-cegas.md). Pi Mensae é muito brilhante, então em estrelas comuns a taxa dos plantados será menor. Os 5 sinais não são planetas descobertos: ninguém os conferiu, e podem ser ruído ou pares de estrelas.

## Como usar

```bash
pip install -r requirements.txt
python -m sidereus reencontro
python -m sidereus cegas
python -m sidereus procurar --tic 261136679 --setor 1 4
python -m sidereus plantar --tic 261136679 --setor 1 --quantidade 200
python -m sidereus conferir
```

## Regras de honestidade

- A mesma estrela nunca entra no treino e na prova. Um teste automático falha se isso acontecer.
- A Máquina do Tempo recusa qualquer informação com data depois do corte.
- Cada arquivo baixado fica registrado com endereço, data e assinatura em `dados/origem.jsonl`.
- Cada previsão carrega a assinatura da anterior. Mudar uma quebra todas as seguintes.
- Um sinal aprovado aqui é um candidato. Só outras observações confirmam um planeta.

## O que ele ainda não faz

Os sete testes não veem tudo: uma vizinha muito próxima no céu pode enganar o programa. O modelo de aprendizado existe no código, mas ainda não foi treinado com estrelas reais. Planetas com uma só passagem nos dados ficam de fora.

## Uso de IA

O projeto foi pensado e dirigido por Ana Clara Alcântara. O código foi escrito com ajuda do Claude, da Anthropic.

## Dados e licenças

Código sob licença MIT. Curvas de luz do TESS, da NASA, pelo arquivo MAST. Estrelas do mapa: [d3-celestial](https://github.com/ofrohn/d3-celestial), BSD. Fontes sob a Open Font License.
