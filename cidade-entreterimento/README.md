# Cidade Entretenimento

Painel local para organizar a produção de canais em salas e setores.

## Como abrir

Execute `Abrir Cidade.bat`. O painel abre no navegador em `127.0.0.1:4790`.

## Estrutura inicial

- **Núcleo** — Niche Finder, Angulista e Viabilista.
- **Servidor** — servidor local, memória dos canais e energia de uso da IA.
- **Produção** — Pauteiro, Roteirista, Narrador, Editor, Designer e Auditor.

Os papéis são cadastrados em `funcionarios/catalogo.json`. Novos papéis podem ser adicionados sem redesenhar o painel.

## Dados

As configurações ficam em `config.json`. Memórias e relatórios ficam em `memoria`, `relatorios` e `dados`. O Garimpo YouTube copiado de `GARIMPO_YOUTUBE` fica em `ferramentas/garimpo_youtube`.

## Instalações pendentes

Python 3.12, FFmpeg, FFprobe, Node.js e Git foram encontrados no computador. Claude Code não foi encontrado. O protótipo usa apenas Python padrão e não exige instalação adicional.

## Motor do operário

O operário usa o Antigravity CLI instalado no computador. Ele chama `agy -p` em modo headless, passa o prompt do papel e lê a resposta em JSON. A primeira execução exige autenticação do Antigravity na própria janela dele.
