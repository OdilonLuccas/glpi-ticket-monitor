# Publicar este projeto no GitHub

Este guia usa a cópia publicável do projeto. Antes de publicar, escolha se o repositório será público ou privado e se deseja anexar uma licença.

## Revisão antes do envio

1. Confira `config.example.json`: mantenha apenas valores genéricos.
2. `config.json` deve existir somente na sua máquina e não será enviado. O `.gitignore` também exclui `.venv/`, `perfil_glpi/`, `estado.json`, logs, caches e artefatos de distribuição.
3. Não inclua chamados reais, nomes de usuários, cookies, credenciais, capturas do GLPI ou conteúdo privado nos exemplos e issues.
4. Confira se o histórico Git não contém arquivos privados de commits anteriores. O `.gitignore` impede novos arquivos ignorados, mas não remove arquivos já versionados.
5. O projeto não tem licença. Sem uma licença, o público pode ver o repositório, mas não recebe automaticamente permissão para reutilizar o código. Adicione uma licença somente após escolher os termos.

## Opção A — GitHub Desktop

1. Instale e abra o GitHub Desktop e entre na sua conta.
2. Use **File → Add Local Repository** se a pasta já tiver Git. Caso contrário, escolha **File → New Repository** e selecione a pasta `glpi-ticket-monitor`.
3. Revise a lista de arquivos. Confirme que não aparecem `config.json`, `perfil_glpi/`, `estado.json` nem informações pessoais ou privadas.
4. Crie o commit inicial com uma mensagem como `Preparação inicial do monitor GLPI`.
5. Escolha **Publish repository**, defina o nome e a visibilidade e revise as opções antes de confirmar.

## Opção B — Git pela linha de comando

Abra um terminal na pasta `glpi-ticket-monitor` e execute um comando por vez:

```text
git init
git add .
git status --short
git check-ignore -v config.json perfil_glpi estado.json
```

Antes do commit, confirme que os três caminhos locais aparecem como ignorados e não como arquivos adicionados em `git status --short`. Revise todos os arquivos staged. Se houver dúvida, pare e remova dados locais da área staged antes de continuar.

Crie um repositório vazio no GitHub pelo site. Como o projeto já contém README, não peça ao GitHub para gerar outro. Substitua `USUARIO` e `REPOSITORIO` nos comandos abaixo:

```text
git commit -m "Preparação inicial do monitor GLPI"
git branch -M main
git remote add origin https://github.com/USUARIO/REPOSITORIO.git
git push -u origin main
```

Autentique-se pelo navegador, GitHub Desktop ou GitHub CLI. Nunca inclua senha ou token nos comandos, arquivos, issues ou capturas de tela.

## Depois da publicação

- Abra a página do repositório como visitante e confirme que só há arquivos destinados à publicação.
- Descrição sugerida: `Monitor de fila GLPI com painel de coleta para Windows e Debian`.
- Se quiser receber relatos privados de segurança, habilite **Private vulnerability reporting** nas configurações de segurança do repositório.
- Se um dado privado for enviado, invalide sessões/credenciais afetadas e remova os dados do histórico; apagar apenas o arquivo na versão mais recente não limpa cópias anteriores.
