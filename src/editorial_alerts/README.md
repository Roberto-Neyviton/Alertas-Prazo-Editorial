# Roteiro de Execução — Apresentação ao Vivo (PowerShell)

Use este arquivo como cola rápida durante a demonstração no seu computador. A ordem abaixo segue a divisão entre **Core (você)**, **CLI (Pedro)**, **API (João)** e **Auditoria de Falhas (você/grupo)**.

---

## 0. Antes de começar (Preparação)

1. No **VS Code**, deixe `src/editorial_alerts/` aberto para mostrar a separação em camadas (`core/`, `cli/`, `api/`).
2. No **Terminal 1 (API)**, ative o `.venv`, limpe o banco de testes antigo e suba o servidor:

```powershell
.\.venv\Scripts\Activate.ps1
Remove-Item data\editorial_alerts.db -ErrorAction SilentlyContinue
uvicorn editorial_alerts.api.main:app --reload --port 8000
```

3. No **navegador**, abra `http://127.0.0.1:8000/docs`.

---

## 1. Abertura — Arquitetura e `core/` (Você)

- Mostre rapidamente `core/` no VS Code (sem rodar comando obrigatório):
  - `models.py` (tabelas SQLite com `UUID` e FK).
  - `schemas.py` (validações Pydantic v2, permitindo `hours_until_deadline` negativo).
  - `prediction/predict.py` (uso direto dos 3 valores salvos, sem recálculo).
  - `exceptions.py` (erros de domínio desacoplados).

---

## 2. Demonstração da CLI (Pedro)

No **Terminal 2 (CLI)**, ative o `.venv` e execute na ordem:

```powershell
.\.venv\Scripts\Activate.ps1

# 1. Cadastrar matéria e conferir listagem
editorial-alerts new "Especial: Energia Solar no Piauí"
editorial-alerts ls

# 2. Cenário 1: Prazo confortável (esperado: NO PRAZO)
editorial-alerts up -l -w 400 -t 36.0 -s 1
editorial-alerts eval -l

# 3. Cenário 2: Risco alto perto do prazo (esperado: RISCO DE ATRASO)
editorial-alerts up -l -w 1800 -t 1.5 -s 4
editorial-alerts eval -l

# 4. Cenário 3: Prazo estourado (deixar registrada para o João avaliar na API)
editorial-alerts up -l -w 600 -t -2.5 -s 2
editorial-alerts lu -l
```

Copie o **UUID da 3ª atualização** (a de `-2.5` horas) que apareceu no `lu -l`.

Mostre um erro amigável de validação na CLI:

```powershell
editorial-alerts up -l -w -10 -t 5 -s 1
```

---

## 3. Demonstração da API no Swagger (João)

No navegador (`http://127.0.0.1:8000/docs`):

1. **`POST /updates/{update_uuid}/evaluate`**: clique em *Try it out*, cole o UUID da 3ª atualização e execute (mostra `201` + `origin: "api"`).
2. **`GET /predictions`**: execute para mostrar o histórico unificado (`cli` + `api` + dados originais da leitura).
3. **`GET /articles/{article_uuid}`**: teste com `00000000-0000-0000-0000-000000000000` para mostrar `404`.
4. **`POST /updates`**: envie `remaining_word_count: -5` para mostrar `422`.

---

## 4. Fechamento — Falha do Modelo Auditada no Banco (Você / Grupo)

Volte ao **Terminal 2 (CLI)** e execute:

```powershell
$env:EDITORIAL_ALERTS_MODEL_PATH = "data/modelo_inexistente.joblib"
editorial-alerts eval -l
Remove-Item Env:EDITORIAL_ALERTS_MODEL_PATH

# Confirma que a tentativa com status=failed ficou gravada no SQLite
editorial-alerts hist -l
```

---

## Plano B (Se precisar popular tudo de uma vez)

```powershell
editorial-alerts seed -e
editorial-alerts hist -l
```