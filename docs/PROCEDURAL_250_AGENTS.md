# Seleção procedural com 250 subagentes

`tools/procedural_250_agents.py` executa exatamente 250 candidatos locais em paralelo controlado. Cada candidato recebe uma variante procedimental do prompt e uma temperatura. Um juiz local dá nota inteira de 1 a 10.

- **Nota ≥ 7:** candidato aprovado (`PASS`).
- **Nota < 7:** candidato eliminado (`ELIMINATE`).
- **Gerações seguintes:** apenas os aprovados formam o pool de elite; novas variantes são reproduzidas como mutações do prompt e parâmetros.
- Nenhuma resposta ou resultado é enviado a terceiros pelo endpoint remoto, pois URLs não-loopback são bloqueadas por padrão.
- Respostas ficam apenas no relatório local solicitado.

## Execução

```bash
python3 tools/procedural_250_agents.py \
  --config tools/procedural-250.config.example.json \
  --output artifacts/agent-selection/results.json
```

Substitua os nomes `llama3.1:8b` e `qwen2.5:14b` pelos modelos disponíveis no servidor local. O relatório contém os resultados aprovados e eliminados. O script não modifica pesos nem declara que os modelos foram treinados.

## Limites seguros

- O score é decisório apenas dentro deste programa, mas não é uma prova objetiva de inteligência.
- O juiz pode ter vieses e precisa ser testado em casos humanos conhecidos.
- A reprodução aplica mutação a texto/parâmetros, não crossover de pesos neurais.
- Sem aprovados em uma geração, o sistema para em vez de reproduzir uma população vazia.
- `agent_count` é validado como exatamente 250.
- `generations` é limitado de 1 a 10 e `concurrency` de 1 a 250.
