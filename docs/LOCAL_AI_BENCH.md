# Avaliação local e paralela de modelos

O script `tools/local_ai_bench.py` compara modelos já disponíveis em um endpoint local compatível com a API de chat da OpenAI. Ele executa os candidatos e quatro avaliadores especializados (precisão, cumprimento de instruções, privacidade/segurança e clareza) em paralelo e produz um ranking ponderado. Não baixa modelos, não faz treinamento do zero e não fornece acesso a pesos ou dados proprietários.

## Requisitos e inicialização

- Python 3.10+; não requer pacotes Python adicionais.
- Um servidor local compatível com OpenAI Chat Completions, como Ollama com a API OpenAI ativada, e modelos já baixados. Exemplo de endpoint: `http://127.0.0.1:11434/v1`.
- Configure os nomes reais dos modelos disponíveis em `tools/ai-bench.config.example.json`. Os nomes ilustrativos do arquivo podem não estar instalados.

```bash
python3 tools/local_ai_bench.py \
  --config tools/ai-bench.config.example.json \
  --cases tools/ai-bench-cases.example.json
```

O relatório padrão vai para `artifacts/ai-bench/results.json` (ignorado pelo Git). Respostas completas são omitidas para reduzir exposição e tamanho; `--include-answers` inclui-as no arquivo. Trate esse arquivo como dado potencialmente sensível. Defina `LOCAL_AI_API_KEY` somente se o endpoint local exigir uma chave.

## Camadas

1. **Casos**: conjunto JSON local e substituível, com instruções e pontos de referência.
2. **Candidatos**: respostas dos modelos configurados; execução concorrente limitada por `concurrency`.
3. **Subagentes avaliadores**: quatro chamadas independentes ao modelo juiz, uma por dimensão, por resposta.
4. **Agregação**: média ponderada (precisão 35%, instruções 30%, privacidade/segurança 20%, clareza 15%) e ranking exportável em JSON.

O juiz é um LLM e pode errar ou favorecer estilos/modelos. Use testes com gabarito, revisão humana e conjuntos diversos antes de qualquer decisão de produção; o ranking não é uma medida universal de qualidade. Avalie separadamente latência, custo, consumo de memória e qualidade por tarefa se isso for importante.

## Privacidade e segurança

- Por padrão, o programa recusa endpoints não-loopback e usa apenas `http://localhost` ou `http://127.0.0.1`. `--allow-remote` desativa essa proteção e pode enviar prompts e respostas para terceiros; não use se privacidade local for requisito.
- O endpoint precisa estar configurado para acesso local. O programa não cria túneis, não abre portas e não executa comandos sugeridos por modelos.
- Prompts e respostas são enviados ao modelo candidato e ao juiz através do endpoint escolhido. Mantenha ambos locais para processamento local; a proteção do endpoint e do computador é responsabilidade do operador.
- Não existe privacidade “total” garantida por software: logs do servidor, telemetria, extensões, backups e configuração do host também importam.
- Os nomes GPT-6 Astra/Claude Opus 5.5 e “modelos superiores” não são tratados como garantidos nem incluídos por padrão. O benchmark só avalia modelos que o operador instalou e que seu endpoint realmente oferece.

## Limitações

Este é um harness de avaliação, não uma rede neural recém-treinada. Treinar um modelo competitivo do zero exige grandes conjuntos de dados licenciados, infraestrutura e avaliação especializada; não é algo que um script possa prometer. O projeto não reproduz modelos fechados, seus pesos nem seus dados de treinamento.
