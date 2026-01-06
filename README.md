# Nutri Store API

API de e-commerce de **produtos naturais e suplementos** desenvolvida com **FastAPI** e **PostgreSQL**, com foco em **controle de estoque por lote e validade**, **reserva por FEFO (First Expired, First Out)** e **auditoria completa de movimentações de estoque**.

Este projeto foi desenvolvido com objetivo de **portfólio backend**, simulando regras e fluxos reais utilizados em sistemas corporativos.

---

## Tecnológica

- Python 3.11+
- FastAPI
- PostgreSQL
- SQLAlchemy 2.0
- Alembic (migrations)
- Pydantic v2

---

## Funcionalidades

### Catálogo
- Cadastro de categorias
- Cadastro de produtos

### Estoque por Lote/Validade
- Entrada de estoque por lote
- Controle de validade
- Reserva por **FEFO** (vence primeiro)
- Alocação de múltiplos lotes em um único pedido (quando necessário)

### Pedidos
- Criação de pedidos (`PENDING`)
- Confirmação (`CONFIRMED`) com reserva e auditoria
- Expedição (`SHIPPED`) com baixa definitiva (`qty_fulfilled`)
- Cancelamento (`CANCELLED`) com devolução de reserva (quando aplicável)
- Bloqueio de cancelamento após expedição

### Auditoria de Estoque (`inventory_movements`)
Movimentações auditadas:
- `IN` — Entrada de estoque
- `RESERVE` — Reserva ao confirmar pedido
- `RELEASE` — Devolução ao cancelar pedido confirmado
- `FULFILL` — Baixa definitiva ao expedir pedido

---

## Como Rodar o Projeto

Você pode rodar o projeto **sem Docker (local)** ou **com Docker (recomendado para portfólio)**.

---

###  Opção A — Rodar SEM Docker (local)

### 1) Criar ambiente virtual e instalar dependências

```bash
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
.venv\Scripts\activate     # Windows

pip install -r requirements.txt
```

### 2) Configurar variáveis de ambiente

Crie um arquivo .env:

DATABASE_URL=postgresql+psycopg://USER:PASSWORD@localhost:5432/nutri_store

### 3) Executar migrations

alembic upgrade head

### 4) Alimente com dados prontos (caso queira)

python seed.py --reset

### 4) Iniciar a API

uvicorn app.main:app --reload --host 127.0.0.1 --port 8001

### 5) Acessar a documentação interativa

Swagger UI:
http://127.0.0.1:8001/docs

### Opção B — Rodar COM Docker (recomendado)

Requisitos: Docker e Docker Compose instalados.

### 1) Subir API + PostgreSQL

Na raiz do projeto:

docker compose up -d --build


Isso irá:

subir o PostgreSQL em container

subir a API FastAPI

executar automaticamente as migrations (alembic upgrade head)

### 2) (Opcional) Alimentar com dados iniciais

Rodar o seed dentro do container da API:

docker compose exec api python seed.py --reset

### 3) Acessar a documentação interativa

Swagger UI:
http://127.0.0.1:8001/docs
