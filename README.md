# Personal Assistant

Assistente pessoal integrado ao WhatsApp, desenvolvido em Python com FastAPI e PostgreSQL. O projeto reúne organização de tarefas e recursos de gestão financeira em uma API com painel web protegido.

[![CI](https://github.com/ricardodiass/personal-assistant/actions/workflows/ci.yml/badge.svg)](https://github.com/ricardodiass/personal-assistant/actions/workflows/ci.yml)

## Visão geral

O Personal Assistant centraliza operações pessoais e financeiras em uma aplicação modular. A API permite gerenciar tarefas, registrar receitas e despesas, acompanhar orçamentos e metas financeiras e consultar informações por meio do WhatsApp, quando a integração com a WhatsApp Cloud API está configurada.

## Funcionalidades

### Organização pessoal
- Cadastro, listagem, conclusão e exclusão de tarefas.

### Gestão financeira
- Registro e gerenciamento de receitas e despesas.
- Filtros por tipo, categoria e período.
- Paginação e resumo financeiro mensal.
- Importação e exportação de transações em CSV.
- Gerenciamento de categorias.
- Orçamentos mensais por categoria.
- Alertas de orçamento via WhatsApp, quando configurados.
- Metas financeiras e registro de contribuições.
- Movimentações recorrentes com frequência diária, semanal, mensal ou anual.
- Painel com indicadores e histórico financeiro.

### Integração com WhatsApp
- Webhook para verificação e recebimento de eventos.
- Validação de assinatura das requisições.
- Lista configurável de números autorizados.
- Interpretação de mensagens para registrar receitas e despesas.
- Consultas financeiras por mensagens.
- Respostas automáticas configuráveis.

A integração depende de credenciais válidas da Meta WhatsApp Cloud API. Ela não fica ativa apenas por instalar a aplicação.

### Segurança
- Sessões assinadas e cookies HTTP-only no painel.
- Tokens de acesso ao painel com validade configurável.
- Verificação de assinatura do webhook.
- Controle de remetentes autorizados.
- Operações financeiras vinculadas ao usuário autenticado.
- Testes executados em banco PostgreSQL separado do banco principal.

## Tecnologias

| Área | Tecnologias |
|---|---|
| Linguagem | Python 3.12 |
| API | FastAPI |
| Validação e configuração | Pydantic, Pydantic Settings |
| Banco de dados | PostgreSQL |
| ORM e migrations | SQLAlchemy, Alembic |
| Integração HTTP | HTTPX |
| Painel web | Jinja2, HTML, CSS e JavaScript |
| Sessões | itsdangerous |
| Testes | Pytest |
| Qualidade | Ruff |
| CI | GitHub Actions |

## Arquitetura

A aplicação utiliza uma organização modular para separar rotas, regras de negócio, persistência e configuração.

```text
.
├── app/
│   ├── api/
│   │   └── routes/
│   │       ├── budgets.py
│   │       ├── dashboard.py
│   │       ├── dashboard_access.py
│   │       ├── financial_goals.py
│   │       ├── financial_profile.py
│   │       ├── health.py
│   │       ├── recurring_transactions.py
│   │       ├── tasks.py
│   │       ├── transactions.py
│   │       └── webhook.py
│   ├── core/
│   │   ├── auth.py
│   │   ├── database.py
│   │   └── settings.py
│   ├── services/
│   ├── templates/
│   ├── static/
│   ├── main.py
│   └── models.py
├── migrations/
├── scripts/
├── tests/
├── .env.example
├── alembic.ini
└── requirements.txt
```

## Executar localmente

### Pré-requisitos

- Python 3.12
- PostgreSQL
- Git

### 1. Clonar o repositório

```bash
git clone https://github.com/ricardodiass/personal-assistant.git
cd personal-assistant
```

### 2. Criar e ativar o ambiente virtual

```bash
python3.12 -m venv .venv
source .venv/bin/activate
```

### 3. Instalar as dependências

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configurar as variáveis de ambiente

```bash
cp .env.example .env
```

Edite o arquivo `.env` e configure, no mínimo, a conexão com o PostgreSQL:

```env
APP_NAME=Personal Assistant
APP_ENV=development
APP_DEBUG=true
DATABASE_URL=postgresql+psycopg://usuario:senha@localhost:5432/personal_assistant
```

Crie previamente o banco `personal_assistant` no PostgreSQL.

Para habilitar o acesso ao painel, configure também `SESSION_SECRET_KEY` com um segredo aleatório. Gere um valor com:

```bash
openssl rand -hex 32
```

As configurações da integração WhatsApp estão documentadas no arquivo `.env.example`. Preencha-as somente quando tiver as credenciais correspondentes da Meta WhatsApp Cloud API.

### 5. Aplicar as migrations

```bash
alembic upgrade head
```

### 6. Iniciar a aplicação

```bash
uvicorn app.main:app --reload
```

A aplicação ficará disponível em `http://localhost:8000`.

- API: `http://localhost:8000`
- Documentação interativa: `http://localhost:8000/docs`
- Verificação de saúde: `http://localhost:8000/health`

## Principais rotas da API

As rotas de dados pessoais e financeiros exigem uma sessão autenticada.

| Recurso | Prefixo | Finalidade |
|---|---|---|
| Tarefas | `/tasks` | Criar, listar, concluir e excluir tarefas |
| Transações | `/transactions` | Gerenciar receitas e despesas, consultar resumos e importar/exportar CSV |
| Orçamentos | `/budgets` | Definir limites mensais por categoria |
| Metas financeiras | `/financial-goals` | Gerenciar metas e contribuições |
| Perfil financeiro | `/financial-profile` | Consultar e atualizar parâmetros financeiros |
| Recorrências | `/recurring-transactions` | Gerenciar movimentações recorrentes |
| Painel | `/dashboard` | Consultar indicadores e histórico financeiro |
| WhatsApp | `/webhook` | Verificar e receber eventos do WhatsApp |
| Saúde | `/health` | Verificar disponibilidade da aplicação |

A lista completa de operações, parâmetros e modelos está disponível em `/docs`.

## Testes automatizados

**Atenção:** os testes utilizam exclusivamente um banco PostgreSQL chamado `personal_assistant_test`. Não aponte `TEST_DATABASE_URL` para o banco de desenvolvimento ou para qualquer banco com dados importantes.

Configure um arquivo local `.env.test` com a URL do banco de testes:

```env
TEST_DATABASE_URL=postgresql+psycopg://usuario:senha@localhost:5432/personal_assistant_test
```

Execute os testes:

```bash
pytest -q
```

Verifique a qualidade do código:

```bash
ruff check app tests migrations
```

## Integração contínua

O GitHub Actions executa automaticamente:

1. Inicialização de um serviço PostgreSQL 16.
2. Instalação das dependências.
3. Verificação estática com Ruff.
4. Execução dos testes automatizados com Pytest.

O workflow é executado em pushes e em pull requests direcionados à branch `main`.

## Configuração do WhatsApp

Para utilizar a integração, configure as variáveis correspondentes no `.env`, incluindo:

- `WHATSAPP_VERIFY_TOKEN`
- `WHATSAPP_ACCESS_TOKEN`
- `WHATSAPP_PHONE_NUMBER_ID`
- `WHATSAPP_APP_SECRET`
- `WHATSAPP_API_VERSION`
- `WHATSAPP_ALLOWED_SENDERS`
- `WHATSAPP_AUTO_REPLY_ENABLED`

As variáveis para alertas e acesso ao painel também estão disponíveis em `.env.example`.

Nunca publique tokens, segredos, números privados ou arquivos `.env` no repositório.

## Estado do projeto

Projeto em desenvolvimento ativo. A aplicação possui módulos de tarefas, gestão financeira, painel web e integração com WhatsApp.

Recursos que dependem de serviços externos, como o envio de mensagens pela WhatsApp Cloud API, exigem configuração e credenciais próprias.

## Autor

**Ricardo Germano Dias**

- GitHub: [@ricardodiass](https://github.com/ricardodiass)
