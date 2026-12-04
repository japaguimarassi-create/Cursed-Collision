# IA privada local — robustez da seleção de 250 agentes

O seletor executa candidatos e avaliadores exclusivamente por um endpoint loopback por padrão. Esta revisão acrescenta tolerância a falhas transitórias sem confundir falha de infraestrutura com reprovação de qualidade.

## Alterações

- Até três tentativas por chamada de inferência ou avaliação, com espera exponencial curta.
- Cada agente é isolado: uma falha de modelo ou juiz marca apenas aquele agente como ERROR; os demais continuam.
- Os relatórios separam candidatos aprovados, eliminados e com erro. Falha de endpoint nunca vira pontuação zero nem eliminação.
- A concorrência máxima foi reduzida para 32 chamadas simultâneas para evitar sobrecarregar o servidor local.
- timeout_seconds aceita apenas valores entre 1 e 600.
- Se nenhuma configuração sobreviver, a evolução para imediatamente e registra early_stop, sem fabricar descendentes.
- Os nomes de modelos precisam ser strings não vazias.

## Execução

\`\`\`bash
python3 tools/procedural_250_agents.py \\
  --config tools/procedural-250.config.example.json \\
  --output artifacts/agent-selection/results.json
\`\`\`

O exemplo usa 250 agentes e concorrência 8. Ajuste a concorrência à memória e à capacidade real do dispositivo. Em celular, comece com 1–2; em uma máquina com mais memória, aumente gradualmente até 32.

## Testes locais sem modelo

\`\`\`bash
python3 tools/tests/test_local_private_ai.py
python3 -m py_compile tools/procedural_250_agents.py tools/local_ai_bench.py
\`\`\`

Esses testes não iniciam modelos nem enviam prompts. Para uma avaliação real, o servidor compatível com OpenAI precisa estar instalado e os modelos configurados precisam existir localmente.

## Limites

Os 250 agentes são variações de prompts e temperaturas, não 250 redes neurais independentes. A seleção otimiza configurações; não altera pesos nem treina um modelo. A avaliação por LLM continua sujeita a viés e deve ser complementada por casos com gabarito e revisão humana. O modo remoto não é oferecido por este seletor: endpoints externos são recusados para preservar o requisito de privacidade local.
