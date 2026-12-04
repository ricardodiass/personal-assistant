# Personal Assistant

Aplicação de organização pessoal e gestão financeira, desenvolvida em Python com FastAPI e PostgreSQL. O projeto reúne gerenciamento de tarefas, controle financeiro e um painel web protegido. A integração com WhatsApp está planejada, mas ainda não foi concluída.

[![CI](https://github.com/ricardodiass/personal-assistant/actions/workflows/ci.yml/badge.svg)](https://github.com/ricardodiass/personal-assistant/actions/workflows/ci.yml)

## Demonstração online

A aplicação está publicada e utiliza PostgreSQL hospedado no Neon.

**[Abrir demonstração do Personal Assistant](https://personal-assistant-demo.onrender.com/dashboard)**

A versão pública funciona em modo somente leitura e utiliza exclusivamente dados fictícios. As operações de criação, edição e exclusão estão bloqueadas.

A integração com WhatsApp ainda não foi implementada.


## Visão geral

O Personal Assistant centraliza operações pessoais e financeiras em uma aplicação modular. A API permite gerenciar tarefas, registrar receitas e despesas, acompanhar orçamentos, metas financeiras e movimentações recorrentes por meio de um painel web.

## Demonstração visual

As imagens abaixo apresentam a interface da aplicação utilizando dados fictícios para demonstração.

### Acesso ao painel

![Tela de acesso do Personal Assistant](docs/personal-assistant-access.webp)

### Painel financeiro

![Dashboard financeiro do Personal Assistant](docs/personal-assistant-dashboard.webp)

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
- Metas financeiras e registro de contribuições.
- Movimentações recorrentes com frequência diária, semanal, mensal ou anual.
- Painel com indicadores e histórico financeiro.

### Integração planejada com WhatsApp

A integração com a Meta WhatsApp Cloud API ainda não foi concluída. O projeto possui componentes iniciais relacionados a webhook e serviços de mensagens, mas o fluxo operacional de comunicação ponta a ponta ainda não está disponível.

Essa funcionalidade permanece no planejamento do projeto.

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
| Webhook | `/webhook` | Estrutura inicial para futura integração com WhatsApp |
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

## Integração futura com WhatsApp

As variáveis relacionadas ao WhatsApp estão documentadas em `.env.example` como preparação para uma futura integração. Não é necessário configurá-las para executar a API e o painel web.

A configuração dessas variáveis, isoladamente, não disponibiliza a integração. A implementação completa com a Meta WhatsApp Cloud API ainda está pendente.

Nunca publique tokens, segredos, números privados ou arquivos `.env` no repositório.

## Estado do projeto

Projeto em desenvolvimento ativo. Atualmente, o foco está na API, no painel web, na organização de tarefas e nos recursos de gestão financeira.

A integração com WhatsApp está planejada, mas ainda não foi concluída.

## Autor

**Ricardo Germano Dias**

- GitHub: [@ricardodiass](https://github.com/ricardodiass)
