# Instalação e uso no Debian

Este aplicativo precisa de uma sessão gráfica aberta. Ele não é um serviço de segundo plano do systemd: a janela Tkinter e o Chromium precisam estar acessíveis ao usuário.

## Requisitos

- Debian com ambiente de desktop X11 ou Wayland.
- Python 3.10 ou mais recente disponível como `python3`.
- `apt-get`, `python3-venv` e `python3-tk`.
- `sudo` para instalar dependências do sistema.
- Acesso à internet ou a repositórios configurados para baixar dependências Python e Chromium.
- Conta GLPI com permissão de consultar a fila, atribuir executor e criar acompanhamentos.

## Instalar

Abra um terminal na raiz da pasta `glpi-ticket-monitor` (a pasta que contém `app.py` e `config.example.json`).

1. Crie a configuração local e edite-a:

   ```bash
   cp config.example.json config.json
   nano config.json
   ```

   Configure endereço GLPI, grupo, usuário e modelo de acompanhamento. `config.json` está ignorado pelo Git; não o force para o repositório.

2. Permita a execução dos scripts e instale as dependências:

   ```bash
   chmod +x scripts/instalar_debian.sh scripts/iniciar_debian.sh
   ./scripts/instalar_debian.sh
   ```

   O script atualiza o índice de pacotes, instala `python3-venv` e `python3-tk`, cria `.venv`, instala Playwright, instala as bibliotecas de sistema exigidas pelo Chromium e baixa o navegador Playwright. O `sudo` pode solicitar sua senha.

O instalador não deve ser executado como root: ele precisa criar `.venv` e o perfil do navegador com as permissões da sua conta. Se você não tem `sudo`, peça ao administrador acesso para instalar as dependências do sistema e do Chromium.

## Iniciar e parar

Na sessão gráfica do usuário:

```bash
./scripts/iniciar_debian.sh
```

O Chromium abrirá com um perfil dedicado. Faça login no GLPI nessa janela. Mantenha o monitor e o navegador abertos enquanto estiver usando a automação. Clique em **Parar** para interromper as consultas; feche a janela do monitor para encerrar o aplicativo.

Para iniciar novamente, abra um terminal na raiz do projeto e execute `./scripts/iniciar_debian.sh`. A instalação inicial não precisa ser repetida, exceto se mudar o Python, a versão das dependências ou o ambiente do sistema.

## Configuração e arquivos locais

- `config.json`: sua configuração, criada a partir do exemplo genérico.
- `.venv/`: ambiente Python isolado do sistema.
- `perfil_glpi/`: perfil Chromium com cookies/sessão da conta.
- `estado.json`: linha de base e registros de chamados vistos.

Os três últimos diretórios/arquivos locais estão ignorados pelo Git. Não compartilhe o perfil Chromium nem publique o arquivo de configuração. Para redefinir quais itens contam como novos, pare o programa e apague `estado.json`.

## Janela sempre visível

O aplicativo tenta manter a janela sobre as demais. Alguns compositores Wayland não permitem que aplicativos definam essa propriedade; nesses ambientes a janela pode não ficar no topo. Você ainda pode deixá-la lado a lado com o Chromium ou usar a opção de “sempre no topo” do seu ambiente de desktop, se disponível.

## Solução de problemas

### Tkinter ausente

O instalador instala `python3-tk` usando `apt-get`. Se o Python usado não for o Python padrão do Debian, confira se a versão de `python3-tk` corresponde à versão de Python:

```bash
python3 --version
python3 -c 'import tkinter; print(tkinter.TkVersion)'
```

### Chromium não inicia

Repita `./scripts/instalar_debian.sh` para instalar dependências do sistema e o navegador. Se estiver atrás de proxy, configure o acesso de rede antes da instalação. Não execute o monitor com `sudo`, pois isso criaria um perfil de autenticação pertencente ao root.

### Aplicativo inicia, mas a fila não aparece

Confira o login no Chromium, a URL e os IDs de grupo/usuário em `config.json`, as permissões da conta e os filtros de status descritos no [README](../README.md#configuração). Confirme primeiro a busca manualmente no GLPI.

### Script não executável

Execute `chmod +x scripts/instalar_debian.sh scripts/iniciar_debian.sh` e tente novamente.

## Desinstalar

Feche o aplicativo. Apague a pasta `.venv` para remover o ambiente e o diretório `perfil_glpi` para remover a sessão local. Os pacotes do sistema instalados por `apt` permanecem instalados e podem ser removidos pelo administrador se não forem mais necessários.
