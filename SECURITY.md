# Segurança

## Relato de vulnerabilidades

Não publique detalhes de vulnerabilidades junto com dados de chamados, endereços de servidores, cookies ou credenciais. Se **Private vulnerability reporting** estiver habilitado no repositório, use esse recurso. Caso contrário, contate o mantenedor por um canal privado, sem expor segredos em issues públicas.

## Cuidados de operação

- Use uma conta GLPI individual com o menor conjunto de permissões necessário.
- Não armazene senha, token ou cookie no código ou em `config.json`.
- Nunca publique `config.json`, `perfil_glpi/`, `estado.json` ou logs locais.
- Revise os modelos e textos de acompanhamento: eles podem ser visíveis ao solicitante.
- Teste em uma instância ou fila controlada antes de habilitar ações automáticas.
- Se dados sensíveis forem enviados ao GitHub por engano, invalide sessões/credenciais afetadas e remova os dados do histórico; apagar apenas o arquivo na versão mais recente não remove cópias anteriores.
