# Docker - Guia de Referência Rápida

## Dockerfile Boas Práticas

Use imagens oficiais como base (ex: python:3.11-slim).
Defina WORKDIR no início do Dockerfile.
Copie apenas arquivos necessários (use .dockerignore).
Execute o container como usuário não-root (USER).
Use multi-stage build para reduzir o tamanho da imagem final.
Defina HEALTHCHECK para monitorar o container.

## Docker Compose

Use versões fixas de imagens.
Defina redes separadas para serviços diferentes.
Use volumes persistentes para dados de banco de dados.
Configure variáveis de ambiente via .env arquivo.
Defina restart policy (unless-stopped).

## Segurança em Containers

Não rode containers como root.
Use read-only filesystem quando possível.
Limite recursos (memória, CPU) no docker-compose.
Escaneie imagens em busca de vulnerabilidades.
Use secrets do Docker ou similar para dados sensíveis.
