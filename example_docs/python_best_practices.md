# Boas Práticas Python - Guia de Referência

## PEP 8 - Estilo de Código

Use 4 espaços para indentação. Nunca use tabs.
Limite linhas a 79 caracteres quando possível.
Use nomes de variáveis em snake_case.
Use nomes de classes em CamelCase.
Use nomes de constantes em UPPER_SNAKE_CASE.

## Tratamento de Erros

Nunca use `except:` vazio. Sempre especifique a exceção.
Use `try/except/else/finally` de forma apropriada.
Faça logging de erros em vez de apenas print.

## Type Hinting

Use type hints em todas as funções públicas.
Use `typing` module para tipos complexos (List, Dict, Optional, etc.).
Use `TypedDict` para dicionários com chaves conhecidas.

## Testes

Escreva testes unitários para cada função pública.
Use pytest como framework de teste.
Mantenha cobertura de teste acima de 80%.
Use fixtures para dados de teste comuns.

## Segurança

Never trust user input.
Use `secrets` module para tokens e senhas, não `random`.
Valide todos os inputs de entrada.
Use prepared statements para queries SQL.
Nunca armazene senhas em texto plano - use bcrypt ou argon2.

## Performance

Use list comprehensions em vez de loops quando apropriado.
Use generators para grandes volumes de dados.
Cache resultados de funções caras com `functools.lru_cache`.
Profile antes de otimizar.
