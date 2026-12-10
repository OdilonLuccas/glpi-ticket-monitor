# Monitor de chamados GLPI — Nível 1

Aplicativo de área de trabalho para Windows e Debian que acompanha uma fila do GLPI e destaca chamados novos. O usuário entra no GLPI pelo Chromium; o aplicativo consulta a fila, adiciona a conta conectada como executor, registra um acompanhamento pelo modelo escolhido e avisa quando termina. Uma janela mantém a lista dos chamados para classificação manual e fica sobre as demais janelas quando o ambiente gráfico oferece esse recurso.

> **Atenção:** acompanhamentos podem ficar visíveis para o solicitante. Revise o modelo, o texto de contingência e as permissões da conta. Valide o fluxo em um ambiente controlado antes de usar com chamados reais. A classificação continua sendo feita por uma pessoa.

## O que o programa faz

1. Abre um perfil Chromium dedicado para autenticação no GLPI.
2. Consulta uma busca de chamados filtrada por grupo técnico e status.
3. Na primeira execução, registra os IDs já exibidos como linha de base e não os coleta.
4. Quando um ID novo aparece, tenta adicionar a conta conectada como executor.
5. Aplica o modelo de acompanhamento configurado. Se o modelo não estiver disponível, usa `followup_text` quando preenchido.
6. Exibe um aviso após concluir e mantém número, título, status e resultado na janela do programa. Dê duplo clique em uma linha para abrir o chamado.

O programa não classifica, resolve, prioriza nem altera a categoria dos chamados. A busca depende dos campos e códigos de status usados pela versão e configuração do GLPI. A automação atua pela interface web, sem API direta.

## Requisitos

- Windows 10 ou 11, ou Debian com ambiente gráfico X11/Wayland.
- Windows: Python 3.10 ou mais recente instalado de [python.org](https://www.python.org/downloads/windows/). Mantenha Tcl/Tk selecionado no instalador para incluir Tkinter.
- Debian: Python 3.10 ou mais recente, `python3-venv`, `python3-tk`, `apt-get` e `sudo` para instalar as bibliotecas do Chromium. Execute o aplicativo como usuário normal, não como root.
- Conta GLPI com permissão para consultar a fila, atribuir executor e criar acompanhamentos.
- Acesso de rede à sua instância GLPI.

## Instalação e primeira execução

1. Baixe ou clone este repositório para uma pasta permanente.
2. Copie `config.example.json` para `config.json`.
3. Edite `config.json` conforme a seção [Configuração](#configuração). O exemplo contém valores genéricos e não permite iniciar o monitor até ser preenchido.
4. Execute `scripts/instalar_windows.bat` uma vez. O script instala Playwright e baixa o Chromium usado pelo aplicativo.
5. Execute `scripts/iniciar_windows.bat`.
6. Na janela do Chromium, entre na sua instância GLPI. O monitor começa quando consegue carregar a busca configurada.
7. Deixe o monitor e o Chromium abertos. O botão **Parar** interrompe as consultas.

Os arquivos `.bat` usam o inicializador `py` do Windows. Se ele não for encontrado, reinstale Python marcando a opção para adicioná-lo ao PATH. A instalação de dependências precisa de acesso à internet ou aos repositórios aprovados pelo seu ambiente.

### Debian

Consulte o guia completo [DEBIAN.md](docs/DEBIAN.md). Em resumo: copie `config.example.json` para `config.json`, execute `./scripts/instalar_debian.sh` uma vez e depois `./scripts/iniciar_debian.sh`. O instalador cria o ambiente virtual Python, instala Tkinter e bibliotecas do Chromium pelos repositórios Debian e instala o navegador Playwright. Ele pode solicitar a senha do `sudo`.

O aplicativo precisa de uma sessão de desktop ativa. Não funciona como serviço de sistema sem interface gráfica. Em Wayland, o recurso de manter a janela sempre no topo depende do compositor e pode não estar disponível.

## Configuração

O arquivo `config.example.json` é um modelo público genérico. `config.json` é local, pode conter dados da sua instalação e está excluído pelo `.gitignore`.

| Chave | Uso |
|---|---|
| `base_url` | URL raiz do GLPI, por exemplo `https://glpi.exemplo.org`; não inclua `/front/...`. |
| `interval_seconds` | Pausa em segundos entre ciclos de consulta. O padrão é 60; o tempo gasto para carregar e processar a fila é adicional. |
| `group_name` | Rótulo informativo do grupo que você está configurando. |
| `group_id` | ID numérico do grupo técnico aplicado no filtro. |
| `current_user_name` | Nome apresentado pelo GLPI, usado para verificar se a conta já aparece como executor. |
| `current_user_id` | ID da conta, exigido pela validação inicial da configuração. O executor é a conta autenticada no Chromium. |
| `followup_template_name` | Nome exato do modelo de acompanhamento existente no GLPI. |
| `followup_text` | Texto alternativo se o modelo não aparecer. Deixe vazio para não usar texto alternativo; configure um modelo válido. |
| `profile_dir` | Diretório local do perfil persistente do Chromium. |
| `state_file` | Arquivo local com os IDs já vistos e o resultado das ações. |

O filtro de status está configurado no código com os valores usuais do GLPI: `1` para Novo e `2` para Em atendimento (atribuído). O campo de grupo também usa um identificador de pesquisa do GLPI. Personalizações, plugins ou versões diferentes podem exigir ajuste em `queue_url()` no `app.py`. Confira a busca resultante antes de habilitar ações.

## Operação diária

- Inicie o aplicativo e autentique-se no Chromium quando necessário.
- Confira o status na janela do monitor.
- Quando a coleta concluir, o aplicativo toca um aviso e informa o número e o título do chamado.
- Use a lista sempre visível para acompanhar o resultado. Dê duplo clique para abrir o chamado e faça a classificação no GLPI.
- Clique em **Parar** para pausar. Fechar o monitor encerra o processo e o Chromium.

## Estado e privacidade

- `estado.json` mantém a linha de base e as etapas concluídas para evitar repetir ações em chamados já processados.
- Para criar uma nova linha de base, pare o aplicativo e apague `estado.json`. A próxima execução tratará os itens já exibidos como antigos.
- `perfil_glpi` contém cookies e dados de autenticação do Chromium. Não compartilhe nem publique essa pasta. Para encerrar a sessão, feche o aplicativo e apague o perfil.
- Senhas e tokens não são solicitados nem salvos pelo projeto. O login é feito diretamente no navegador.
- A verificação de atribuição usa o nome mostrado na página; mantenha `current_user_name` igual ao nome apresentado na sua conta.
- O acompanhamento é enviado usando a sessão autenticada e pode ser público. O projeto não muda automaticamente a visibilidade do acompanhamento.

## Limites conhecidos

- A interface depende de Tkinter e o navegador de Playwright/Chromium. No Debian, é necessária uma sessão gráfica ativa.
- A automação depende da estrutura HTML e dos códigos de busca do GLPI. Uma atualização do GLPI pode exigir manutenção.
- A consulta ocorre depois da pausa configurada; cada ciclo também leva o tempo necessário para carregar e processar a página.
- O programa só vê os resultados exibidos pela busca. Paginação, limite de resultados e filtros precisam cobrir a fila desejada.
- A primeira execução não coleta itens antigos. IDs removidos da busca e depois reapresentados permanecem registrados no estado local.
- O usuário deve revisar os chamados e classificá-los. O programa não substitui análise operacional.

## Solução de problemas

| Sintoma | O que conferir |
|---|---|
| Configuração incompleta | Preencha os campos obrigatórios em `config.json`; não execute diretamente com os valores de exemplo. |
| A fila não carrega | Login no Chromium, `base_url`, conexão de rede e permissão de leitura da busca. |
| Executor não adicionado | Conta autenticada, nome em `current_user_name` e permissão de atribuição no GLPI. |
| Modelo não encontrado | Nome exato, entidade/permissão do modelo e texto alternativo. Confira se o formulário de acompanhamento mostra o modelo. |
| Nenhuma linha aparece | ID do grupo, códigos de status, campos de busca e paginação. Confira a busca diretamente no GLPI. |
| Janela não abre | No Windows, confira Tcl/Tk e rode `scripts/instalar_windows.bat`; no Debian, confira `python3-tk` e rode `./scripts/instalar_debian.sh`. |
| Dependências não instalam | Acesso à internet ou configuração de proxy/repositório da rede. |

## Arquivos do projeto

- `app.py` — interface, consulta da fila, ações e persistência.
- `config.example.json` — configuração de exemplo sem dados particulares.
- `requirements.txt` — dependências Python.
- `scripts/` — instaladores e iniciadores para Windows e Debian.
- `docs/DEBIAN.md` — requisitos, instalação e solução de problemas no Debian.
- `docs/PUBLICAR_NO_GITHUB.md` — passos para publicar o repositório.
- `CONTRIBUTING.md`, `SECURITY.md` e `docs/CREDITS.md` — contribuição, segurança e autoria.
- `.github/` — modelos de issue e pull request.

## Ferramentas e tecnologias

- **Python 3** — lógica do monitor e persistência local.
- **Tkinter/ttk** — janela e lista de chamados.
- **Playwright for Python** — interação automatizada com a interface web.
- **Chromium** — navegador persistente para login e uso do GLPI.
- **GLPI** — sistema de chamados acessado pela interface web.
- **Git/GitHub** — versionamento e publicação sugeridos.

## Autoria e uso de IA

**Autor e responsável pelo projeto:** `Odilon.Oliveira`.

Este projeto foi desenvolvido com assistência de IA generativa (OpenAI Codex/ChatGPT), sob orientação e revisão de `Odilon.Oliveira`. A IA auxiliou na elaboração do código e da documentação. Configuração, validação operacional, permissões e uso ficam sob responsabilidade do mantenedor.

## Licença

Este repositório ainda não contém uma licença de código. Escolha e inclua uma licença antes de conceder permissão de reutilização. Consulte também [o guia de publicação](docs/PUBLICAR_NO_GITHUB.md) antes do primeiro envio.

<!-- portfolio-links -->
---

### 🔗 Faz parte do meu portfólio
Trilha **Suporte e infraestrutura** em [odilonluccas.github.io](https://odilonluccas.github.io/#p-glpi), onde mostro como meus projetos se conectam.

**Projetos relacionados:** [Caderno de Linux](https://github.com/OdilonLuccas/dio-linux-notebooklm) · [Claude no Firefox](https://github.com/OdilonLuccas/claude-firefox)

**Em desenvolvimento (privado):** Sistema de chamados sem login · Home lab (TCC)

[Portfólio](https://odilonluccas.github.io) · [LinkedIn](https://www.linkedin.com/in/odilonluccas) · [GitHub](https://github.com/OdilonLuccas)
