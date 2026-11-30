# Customer Management Dashboard

![CI](https://github.com/valeskaandressa27-ai/api-clientes-fastapi/actions/workflows/ci.yml/badge.svg)

🚀 **Aplicação em produção na Vercel:** [https://api-clientes-fastapi.vercel.app](https://api-clientes-fastapi.vercel.app)

📚 **Documentação da API (Swagger):** [https://api-clientes-fastapi.vercel.app/docs](https://api-clientes-fastapi.vercel.app/docs)

Sistema SaaS multiempresa de gestão de clientes: back-end **FastAPI + PostgreSQL** e front-end **Vue 3 + TypeScript**, publicados como **uma única aplicação** na Vercel. Cada empresa possui seu próprio espaço de dados, usuários e clientes. O cadastro de novas empresas é público; colaboradores entram por convite.


## Sumário

- [Visão geral](#visão-geral)
- [Captura de tela](#captura-de-tela)
- [Tecnologias](#tecnologias)
- [Arquitetura](#arquitetura)
- [Funcionalidades](#funcionalidades)
- [Endpoints da API](#endpoints-da-api)
- [Rodando localmente](#rodando-localmente)
- [Variáveis de ambiente](#variáveis-de-ambiente)
- [Banco de dados e migrations](#banco-de-dados-e-migrations)
- [Testes](#testes)
- [Docker](#docker)
- [Deploy na Vercel](#deploy-na-vercel)
- [Segurança](#segurança)
- [Decisões técnicas](#decisões-técnicas)

## Captura de tela

![Dashboard do sistema de gestão de clientes](screenshots/Screenshot_20261130_182242_Chrome.jpg)

## Visão geral

O projeto nasceu como uma API de clientes (FastAPI) e foi expandido para um
sistema completo com interface web: dashboard com métricas, listagem de
clientes com busca e paginação, cadastro, edição, detalhes e exclusão — tudo
consumindo a API REST real, sem dados mockados.

## Tecnologias

**Back-end**
- Python 3.12+, FastAPI, Uvicorn
- PostgreSQL, SQLAlchemy 2.x, Alembic, psycopg
- Pydantic 2.x
- pytest + HTTPX

**Front-end**
- Vue 3 (Composition API) + TypeScript
- Vite
- Vue Router 4
- CSS puro (design system próprio, sem framework de UI)

## Arquitetura

```
/
├── app/                    # Back-end FastAPI
│   ├── core/               # Configurações e exceções de domínio
│   ├── database/           # Engine e sessão do SQLAlchemy
│   ├── models/              # Modelos ORM
│   ├── repositories/       # Acesso a dados
│   ├── routes/             # Rotas REST (clientes, dashboard, health)
│   ├── schemas/            # Schemas Pydantic
│   ├── services/           # Regras de negócio
│   └── main.py             # App FastAPI + serve o build do Vue em produção
│
├── frontend/               # Front-end Vue 3 + TypeScript
│   ├── src/
│   │   ├── components/     # Sidebar, modal de confirmação, toasts
│   │   ├── views/           # Dashboard, Clientes, Detalhe, Formulário
│   │   ├── router/          # Vue Router
│   │   ├── services/        # Cliente HTTP centralizado (api.ts)
│   │   ├── composables/     # useToast (feedback de ações)
│   │   ├── utils/           # Formatação de CPF, telefone, datas
│   │   └── styles/          # Design tokens e estilos globais
│   ├── package.json
│   ├── vite.config.ts       # Proxy de /api para o back-end em dev
│   └── dist/                # Gerado pelo build (não versionado)
│
├── tests/                   # Testes automatizados (pytest + HTTPX)
├── alembic/                 # Migrations
├── Dockerfile                # Multi-stage: build do Vue + runtime Python
├── requirements.txt
└── .env.example
```

Fluxo de uma requisição da API: **routes → services → repositories → models**.
O front-end nunca acessa o banco diretamente — tudo passa pela API REST.

```mermaid
flowchart LR
  U[Usuário] --> FE[Vue 3 + TypeScript]
  FE --> API[FastAPI REST /api]
  API --> R[Routes]
  R --> S[Services]
  S --> REP[Repositories]
  REP --> DB[(PostgreSQL)]
  API --> AUTH[Autenticação]
```

## Funcionalidades

**Dashboard**
- Total de clientes, novos cadastros nos últimos 7 e 30 dias
- Gráfico de cadastros nos últimos 6 meses
- Lista de clientes recentes
- Todos os números vêm de um endpoint dedicado (`/api/dashboard/resumo`),
  calculados a partir dos dados reais — nenhuma métrica é inventada no
  front-end.

**Clientes**
- Listagem com busca por nome (debounce), paginação, tabela responsiva
- Cadastro e edição com validação client-side (CPF, e-mail, telefone) e
  tratamento dos erros retornados pelo back-end (422 e 409)
- Página de detalhes com dados completos do cliente
- Exclusão com modal de confirmação
- Estados de carregamento, erro, vazio e sucesso (toasts) em todas as telas
- Layout responsivo: sidebar recolhível em telas pequenas, tabela adaptada
  em cards em telas estreitas

## Endpoints da API

Todas as rotas de clientes e dashboard estão sob o prefixo `/api` — isso
evita colisão com as rotas do front-end (por exemplo, `/clientes` é uma
página do Vue, enquanto `/api/clientes` é o endpoint da API). Veja mais em
[Decisões técnicas](#decisões-técnicas).

| Método | Endpoint                  | Descrição                          |
|--------|----------------------------|-------------------------------------|
| POST   | /api/clientes              | Criar cliente                       |
| GET    | /api/clientes              | Listar clientes (busca + paginação) |
| GET    | /api/clientes/{id}         | Buscar cliente                      |
| PUT    | /api/clientes/{id}         | Atualizar cliente                   |
| DELETE | /api/clientes/{id}         | Excluir cliente                     |
| GET    | /api/dashboard/resumo      | Métricas agregadas para o dashboard |
| POST   | /api/auth/login             | Iniciar sessão                         |
| GET    | /api/auth/me                | Verificar sessão ativa                  |
| POST   | /api/auth/register          | Cadastrar empresa e primeira conta admin |
| POST   | /api/auth/forgot-password   | Solicitar recuperação de senha       |
| POST   | /api/auth/reset-password    | Redefinir senha com token             |
| POST   | /api/auth/invitations       | Convidar colaborador (admin)          |
| POST   | /api/auth/register-invitation | Concluir cadastro por convite       |
| POST   | /api/auth/logout            | Encerrar sessão                     |
| GET    | /health                    | Verificar API                       |
| GET    | /docs                       | Swagger UI                          |
| GET    | /redoc                      | ReDoc                               |

Códigos de status preservados: `201` (criação), `200` (sucesso), `204`
(exclusão), `404` (não encontrado), `409` (e-mail/CPF duplicado), `422`
(dados inválidos), `401` (não autenticado), `503` (credenciais de autenticação ainda não configuradas) e `500` (erro inesperado, sem detalhes internos expostos).

## Rodando localmente

Você pode rodar back-end e front-end separadamente (recomendado para
desenvolver) ou testar o build de produção completo.

### 1. Back-end

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# edite o .env com os dados do seu PostgreSQL local

alembic upgrade head
uvicorn app.main:app --reload
```

A API sobe em `http://localhost:8000` (Swagger em `/docs`).

### 2. Front-end (modo desenvolvimento)

Em outro terminal:

```bash
cd frontend
npm install
npm run dev
```

O Vite sobe em `http://localhost:5173` e encaminha automaticamente qualquer
chamada a `/api/*` para `http://localhost:8000` (configurado em
`vite.config.ts`), então não é preciso configurar CORS manualmente em
desenvolvimento nem definir `VITE_API_URL`.

### 3. Build de produção completo (opcional, para testar localmente)

```bash
cd frontend && npm install && npm run build && cd ..
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Acesse `http://localhost:8000` — o FastAPI vai servir o Vue já compilado a
partir de `frontend/dist`.

## Variáveis de ambiente

**Back-end** (`.env`, veja `.env.example`)

| Variável       | Descrição                                          |
|----------------|------------------------------------------------------|
| `DATABASE_URL` | String de conexão do PostgreSQL                      |
| `CORS_ORIGINS` | Origens extras permitidas (útil em dev, opcional em produção same-origin) |
| `ENVIRONMENT`  | `development` ou `production`                        |
| `ADMIN_USERNAME` | Usuário administrativo definido pelo responsável pelo deploy |
| `ADMIN_PASSWORD` | Senha administrativa forte e exclusiva; configurar como secret |
| `AUTH_SECRET` | Segredo aleatório longo para assinar sessões; configurar como secret |
| `APP_BASE_URL` | URL pública usada nos links de recuperação e convite |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM`, `SMTP_STARTTLS` | Configuração de envio de e-mails; necessária para recuperação de senha e convites |

**Front-end** (`frontend/.env`, veja `frontend/.env.example`)

| Variável        | Descrição                                                        |
|------------------|--------------------------------------------------------------------|
| `VITE_API_URL`   | Opcional. Deixe vazio para usar a própria origem (produção) ou o proxy do Vite (dev). |

Nunca versione `.env` — ambos já estão no `.gitignore`.

## Banco de dados e migrations

PostgreSQL + Alembic, como no projeto original.

```bash
alembic upgrade head                                  # aplicar migrations
alembic revision --autogenerate -m "descrição"        # criar nova migration
alembic downgrade -1                                  # reverter a última
```

## Testes

```bash
export DATABASE_URL="postgresql+psycopg://postgres:postgres@localhost:5432/clientes_test"
pytest -v
```

Testes cobrindo: CRUD de clientes, validação, paginação, busca, duplicidade,
dashboard, login válido/inválido, bloqueio sem sessão, logout e health check público.

## Docker

O `Dockerfile` é multi-stage:

1. **Stage `frontend-build`** (`node:20-slim`): instala as dependências do
   Vue com `npm ci` e roda `npm run build`, gerando `frontend/dist`.
2. **Stage `runtime`** (`python:3.12-slim`): instala as dependências
   Python, copia o código do back-end e copia o `frontend/dist` gerado no
   stage anterior. Ao iniciar, roda `alembic upgrade head` e depois
   `uvicorn`, respeitando a variável `PORT` do ambiente (com fallback para
   `8000` fora do ambiente de deploy).

Build e execução local (requer Docker instalado):

```bash
docker build -t customer-management-dashboard .
docker run -p 8000:8000 --env-file .env customer-management-dashboard
```

## Deploy na Vercel

A aplicação está publicada em produção em https://api-clientes-fastapi.vercel.app. O endpoint `/health` confirma a disponibilidade da API e a conexão com o PostgreSQL; a documentação interativa fica em `/docs`.

A aplicação é publicada na Vercel em uma única origem (interface Vue e API FastAPI):

- **Aplicação:** https://api-clientes-fastapi.vercel.app
- **Health check:** https://api-clientes-fastapi.vercel.app/health
- **Swagger:** https://api-clientes-fastapi.vercel.app/docs

As variáveis de ambiente de produção e a conexão com o PostgreSQL devem ser configuradas nas configurações do projeto na Vercel. Não versione credenciais ou arquivos `.env`.

## Segurança

- A área administrativa e os endpoints de clientes/dashboard exigem sessão autenticada.
- O login valida `ADMIN_USERNAME` e `ADMIN_PASSWORD` no servidor; as credenciais
  nunca são enviadas ao bundle JavaScript nem armazenadas no navegador.
- A sessão usa cookie assinado, `HttpOnly`, `SameSite=Strict`, validade de 8 horas
  e atributo `Secure` em produção (HTTPS).
- `AUTH_SECRET` deve ser um segredo aleatório longo e exclusivo, armazenado como
  variável secreta na plataforma de deploy. Nunca reutilize uma chave de exemplo.
- Se qualquer uma das três variáveis de autenticação estiver ausente, a API
  administrativa responde com `503` (fail closed); não existe fallback de senha.
- `/health` permanece público para monitoramento e não retorna dados de clientes.
- CORS deve permanecer limitado às origens necessárias. Em produção, front-end e
  API são same-origin.
- Toda entrada é validada pelo Pydantic no back-end; mensagens de erro não expõem
  stack traces, queries ou detalhes internos.
- A autenticação é de administrador único, adequada para uma demonstração/portfólio
  protegida; não substitui controle de acesso multiusuário, MFA, auditoria ou
  política corporativa para dados sensíveis.

## Decisões técnicas

**Por que a API ficou sob `/api`?**
No projeto original, os endpoints de clientes viviam em `/clientes`. Ao
adicionar um front-end com Vue Router, a página de listagem de clientes
também precisa de uma rota `/clientes`. Se a API mantivesse o mesmo
caminho, uma pessoa recarregando a página `/clientes` no navegador cairia
na resposta JSON da API em vez de na aplicação Vue. Prefixar a API com
`/api` resolve esse conflito sem alterar nenhum comportamento, validação ou
contrato de dados — apenas o caminho base mudou.

**Como o FastAPI serve o Vue?**
Em produção, `app/main.py` monta os arquivos de `frontend/dist/assets` como
arquivos estáticos e usa uma rota "catch-all" que devolve `index.html` para
qualquer caminho que não seja uma rota de API conhecida — é o padrão usual
para servir uma SPA (Single Page Application) a partir de um back-end,
permitindo que o Vue Router controle a navegação no navegador enquanto o
FastAPI apenas entrega o arquivo inicial.

**Por que não usei Vuex/Pinia?**
O estado da aplicação é simples o bastante (dados por página, buscados sob
demanda) para não precisar de uma store global — cada view busca o que
precisa diretamente do `services/api.ts`. Isso mantém o projeto enxuto sem
abrir mão de organização.
