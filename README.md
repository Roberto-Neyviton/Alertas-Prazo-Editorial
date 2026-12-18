# Alertas de Prazo Editorial (`editorial-alerts`)

Sistema de acompanhamento de matérias jornalísticas e avaliação de risco de atraso na publicação, desenvolvido em **Python 3.11+**, **SQLAlchemy 2.0 (SQLite)**, **Pydantic v2**, **scikit-learn** e **FastAPI**.

O sistema permite cadastrar matérias, registrar atualizações editoriais periódicas, avaliar o risco de perda de prazo utilizando o modelo pré-treinado `data/editorial-deadline-risk-v1.joblib` e consultar o histórico completo e rastreável (incluindo tentativas falhas) tanto via **Terminal (CLI)** quanto via **API HTTP**.

## Arquitetura do Projeto

```text
├── data/
│   ├── editorial-deadline-risk-v1.joblib   # Modelo pré-treinado oficial
│   └── editorial_alerts.db                 # Banco SQLite local (gerado automaticamente)
├── src/
│   └── editorial_alerts/
│       ├── api/                            # Interface HTTP (FastAPI)
│       │   ├── __init__.py
│       │   ├── articles_routes.py          # Endpoints de matérias (/articles)
│       │   ├── dependencies.py             # Sessão do banco e resolução do modelo
│       │   ├── handlers.py                 # Tratamento global de erros HTTP (400, 404, 422, 502)
│       │   ├── main.py                     # Ponto de entrada da API e lifespan
│       │   ├── predictions_routes.py       # Endpoints de avaliação e histórico (/predictions)
│       │   └── updates_routes.py           # Endpoints de atualizações editoriais (/updates)
│       ├── cli/                            # Interface de linha de comando (argparse)
│       │   ├── __init__.py
│       │   ├── commands.py                 # Execução dos casos de uso via Services
│       │   ├── config.py                   # Configurações e variáveis de ambiente da CLI
│       │   ├── formatters.py               # Formatação amigável para o terminal
│       │   ├── main.py                     # Ponto de entrada da CLI e captura de erros
│       │   ├── parser.py                   # Definição de comandos, atalhos e flags
│       │   └── resolvers.py                # Suporte a --latest (-l) e prefixos de UUID
│       └── core/                           # Domínio, persistência, validações e inferência
│           ├── article/                    # Gestão de matérias acompanhadas
│           ├── base/                       # Base declarativa e schemas compartilhados
│           ├── connections/                # Sessões e configuração SQLite
│           ├── editorial/                  # Registro de atualizações editoriais
│           ├── prediction/                 # Execução do modelo e registro de tentativas
│           └── exceptions.py               # Exceções de domínio
├── pyproject.toml
├── requirements.txt
└── README.md
```

### Entradas do Modelo

Cada avaliação consome exclusivamente os **três valores armazenados** na atualização editorial selecionada, nesta ordem exata (sem recalcular horas restantes no momento da predição):

| Ordem | Campo | Significado | Tipo / Unidade | Validação | 
| :---: | :--- | :--- | :--- | :--- | 
| 1 | `remaining_word_count` | Palavras que faltam escrever | `int` (palavras) | Finito, `>= 0` | 
| 2 | `hours_until_deadline` | Tempo da atualização até o prazo | `float` (horas) | Finito (aceita negativo se o prazo estourou) | 
| 3 | `remaining_editorial_steps` | Etapas editoriais restantes | `int` (etapas) | Finito, `>= 0` | 

## Instalação e Preparação do Ambiente

Abra o terminal na raiz do projeto e execute:

```powershell
# 1. Criar ambiente virtual (caso ainda não exista)
python -m venv .venv

# 2. Ativar o ambiente virtual
# Windows (PowerShell):
.\.venv\Scripts\Activate.ps1
# Linux / macOS:
# source .venv/bin/activate

# 3. Instalar dependências e registrar o comando editorial-alerts
pip install -r requirements.txt
pip install -e .
```

> **Requisito:** Verifique se o arquivo `editorial-deadline-risk-v1.joblib` está salvo dentro da pasta `data/`.

## Roteiro Rápido para Apresentação ao Vivo (PowerShell)

Para demonstrar a integração completa entre **CLI**, **API** e **SQLite**, abra **dois terminais PowerShell** com o ambiente virtual ativado (`.\.venv\Scripts\Activate.ps1`).

### 1. Terminal 1 — Subir a API e abrir o Swagger

```powershell
# (Opcional) Limpar banco de testes anteriores para começar a apresentação do zero
Remove-Item data\editorial_alerts.db -ErrorAction SilentlyContinue

# Iniciar servidor FastAPI
uvicorn editorial_alerts.api.main:app --reload --port 8000
```

* Abra no navegador: **`http://127.0.0.1:8000/docs`** para exibir a documentação interativa organizada pelas rotas de *Articles*, *Editorial Updates* e *Predictions*.

### 2. Terminal 2 — Demonstrar Cadastro, Atualizações e Predições via CLI

Com os atalhos da CLI (`new`, `ls`, `up`, `lu`, `eval`, `hist`) e a flag `-l` (`--latest`), não é necessário copiar e colar UUIDs manualmente:

```powershell
# 1. Cadastrar uma nova matéria acompanhada
editorial-alerts new "Especial: Energia Solar no Piauí"
editorial-alerts ls

# 2. Cenário 1: Prazo confortável -> Avaliar (esperado: NO PRAZO)
editorial-alerts up -l -w 400 -t 36.0 -s 1
editorial-alerts eval -l

# 3. Cenário 2: Muito trabalho perto do prazo -> Avaliar (esperado: RISCO DE ATRASO)
editorial-alerts up -l -w 1800 -t 1.5 -s 4
editorial-alerts eval -l

# 4. Cenário 3: Prazo já estourado (horas negativas) -> Registrar leitura
editorial-alerts up -l -w 600 -t -2.5 -s 2
editorial-alerts lu -l
```

*(Dica para a apresentação: avalie esta 3ª atualização pelo navegador no Swagger em `POST /updates/{update_uuid}/evaluate` copiando o UUID exibido, mostrando que a API e a CLI compartilham o mesmo banco!)*

### 3. Terminal 2 — Demonstrar Rastreabilidade e Histórico Unificado

```powershell
# Exibe todas as avaliações da última matéria (mostrando origem=cli e origem=api + dados de entrada)
editorial-alerts hist -l
```

*(No navegador, execute também `GET /predictions` no Swagger para mostrar o JSON rastreável completo contendo `prediction`, `editorial_update` e `article`.)*

### 4. Terminal 2 — Demonstrar os 3 Cenários de Tratamento de Erro

```powershell
# Erro 1: Dado inválido (palavras negativas -> bloqueado pela validação)
editorial-alerts up -l -w -50 -t 5.0 -s 1

# Erro 2: Recurso inexistente (mensagem clara na CLI e 404 na API)
editorial-alerts get-article 00000000-0000-0000-0000-000000000000
curl.exe -i "http://127.0.0.1:8000/articles/00000000-0000-0000-0000-000000000000"

# Erro 3: Falha ao executar o modelo (simula modelo ausente e grava tentativa com status=failed no SQLite)
$env:EDITORIAL_ALERTS_MODEL_PATH = "data/modelo_inexistente.joblib"
editorial-alerts eval -l
Remove-Item Env:EDITORIAL_ALERTS_MODEL_PATH

# Confirmar no histórico que a falha ficou registrada e auditável no banco
editorial-alerts hist -l
```

> **Atalho extra:** Caso precise recriar dados rapidamente durante uma pergunta, rode `editorial-alerts seed -e` para criar automaticamente 1 matéria com 3 atualizações já avaliadas.

## Referência Completa de Comandos (CLI)

Além dos atalhos curtos, todos os subcomandos explícitos e prefixos curtos de UUID (primeiros 4 a 8 caracteres) são suportados:

| Ação | Comando Curto (Apresentação) | Comando Explícito | 
| :--- | :--- | :--- | 
| Criar matéria | `editorial-alerts new "Título"` | `editorial-alerts create-article --title "Título" --deadline "2026-12-20T18:00:00Z"` | 
| Listar matérias | `editorial-alerts ls` | `editorial-alerts list-articles` | 
| Ver matéria | `editorial-alerts get-article -l` | `editorial-alerts get-article --article-uuid <UUID_OU_PREFIXO>` | 
| Nova leitura | `editorial-alerts up -l -w 500 -t 10 -s 2` | `editorial-alerts add-update --article-uuid <UUID> --words 500 --hours 10 --steps 2` | 
| Listar leituras | `editorial-alerts lu -l` | `editorial-alerts list-updates --article-uuid <UUID>` | 
| Ver leitura | `editorial-alerts get-update -l` | `editorial-alerts get-update --update-uuid <UUID_OU_PREFIXO>` | 
| Avaliar risco | `editorial-alerts eval -l` | `editorial-alerts evaluate --update-uuid <UUID_OU_PREFIXO>` | 
| Ver predição | `editorial-alerts get-prediction <UUID>` | `editorial-alerts get-prediction --prediction-uuid <UUID>` | 
| Ver histórico | `editorial-alerts hist -l` | `editorial-alerts history --article-uuid <UUID>` | 

## Endpoints da API HTTP

| Método | Rota | Módulo | Status | Descrição | 
| :--- | :--- | :--- | :---: | :--- | 
| `POST` | `/articles` | `articles_routes.py` | `201` | Cadastra uma nova matéria (`title`, `deadline` opcional) | 
| `GET` | `/articles` | `articles_routes.py` | `200` | Lista todas as matérias cadastradas | 
| `GET` | `/articles/{article_uuid}` | `articles_routes.py` | `200` | Consulta uma matéria específica pelo UUID | 
| `GET` | `/articles/{article_uuid}/updates` | `articles_routes.py` | `200` | Lista todas as atualizações de uma matéria | 
| `POST` | `/updates` | `updates_routes.py` | `201` | Registra atualização editorial (`article_uuid`, `remaining_word_count`, `hours_until_deadline`, `remaining_editorial_steps`) | 
| `GET` | `/updates/{update_uuid}` | `updates_routes.py` | `200` | Consulta uma atualização editorial específica | 
| `POST` | `/updates/{update_uuid}/evaluate` | `updates_routes.py` | `201` | Solicita avaliação do modelo informando o UUID da atualização na URL | 
| `POST` | `/predictions` | `predictions_routes.py` | `201` | Solicita avaliação do modelo enviando `{"editorial_update_uuid": "..."}` | 
| `GET` | `/predictions` | `predictions_routes.py` | `200` | Lista histórico rastreável completo (aceita filtro `?article_uuid=...`) | 
| `GET` | `/predictions/{prediction_uuid}` | `predictions_routes.py` | `200` | Consulta uma avaliação específica com atualização e matéria de origem | 

### Códigos de Erro Padronizados na API

* **`400 Bad Request` / `422 Unprocessable Entity`:** Dados de entrada inválidos (ex.: palavras/etapas negativas, valores não finitos, título vazio ou UUID malformado).
* **`404 Not Found`:** Matéria, atualização editorial ou predição não encontrada no banco.
* **`502 Bad Gateway`:** Falha ao carregar ou executar o modelo `.joblib` — a tentativa é salva no SQLite com `status="failed"` e o JSON de erro retorna o `prediction_uuid` registrado para auditoria.