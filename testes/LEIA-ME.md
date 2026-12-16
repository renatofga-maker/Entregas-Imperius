# Testes do Roteador de Entregas

Antes de publicar qualquer versão nova:

    python3 testes/regressao.py

Cada linha protege uma correção que já foi feita (com a versão em que entrou).
Se alguma der FALHOU, a mudança nova quebrou algo que funcionava: corrigir antes de publicar.

- harness.py abre o app no Chrome sem internet e imita TomTom, Firebase e a IA.
- linhas12.txt imita as 12 entregas de 16/12/2026 (nomes e números trocados) que travavam o "Registrar todas".
- Ao corrigir um problema novo, acrescentar um teste com teste(...) em regressao.py.
- Sem dados reais de clientes aqui: o repositório é público.
