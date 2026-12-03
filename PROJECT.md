# Project: Azure AI-200 Preparation Articles Revision

## Architecture
O repositório `azure-ai-200` é uma plataforma de estudo estática e determinística para a certificação Microsoft AI-200 (Engenheiro de IA do Azure). O projeto organiza o conteúdo em:
- `syllabus/ai-200-blueprint.json`: Especificação formal de domínios, capítulos e conceitos cobrados na certificação.
- `chapters/`: 9 diretórios de capítulos (`01-container-hosting/` a `09-observe-and-troubleshoot/`) contendo 35 artigos conceituais em Markdown e 9 `README.md` estruturais.
- `comparisons/`: Matrizes comparativas arquiteturais (ex: `vector-stores-azure.md`).
- `generation/`: Taxonomias canônicas de tags e diretrizes editoriais (`AUTHORING.md`).
- `scripts/`: Ferramentas determinísticas de linting, validação e build (`doctor.mjs`, `validate-site.mjs`, `build-site.mjs`).
- `tests/`: Suíte de testes automatizados com testes estruturais, semânticos e adversariais (`adversarial-*.test.mjs`, `build.test.mjs`, etc.).

## Feature Inventory
| # | Feature | Description | Milestone | Source |
|---|---------|-------------|-----------|--------|
| 1 | Correção de corrupção textual ("rsaída de redeão" em ACA) | Restaurar "regressão" em `chapters/02-container-apps/aca-revisoes-e-trafego.md:92` | M1 | Survey (E1, E2, E3) |
| 2 | Correção de corrupção textual ("rsaída de redeão" em AKS) | Restaurar "regressão" em `chapters/03-aks/aks-aca-troubleshooting-logs-eventos.md:119` | M1 | Survey (E1, E2, E3) |
| 3 | Correção de corrupção textual ("rsaída de redeiva" em Latência/Falhas) | Restaurar "regressiva" em `chapters/09-observe-and-troubleshoot/troubleshooting-latencia-e-falhas-ia.md:105` | M1 | Survey (E1, E2, E3) |
| 4 | Correção de código C# em Cosmos DB SDK Conexão | Corrigir `string import os \n endpoint = os.environ["COSMOS_ENDPOINT"];` para C# idiomático em `chapters/04-cosmos-db-nosql/cosmos-db-sdk-conexao-e-consultas.md:186` | M2 | Survey (E2, E3) |
| 5 | Correção de código C# em Cosmos DB Change Feed | Corrigir `string import os \n endpoint = os.environ["COSMOS_ENDPOINT"];` para C# idiomático em `chapters/04-cosmos-db-nosql/cosmos-db-change-feed-processor.md:171` | M2 | Survey (E2, E3) |
| 6 | Correção de namespace C# em PostgreSQL pgvector | Adicionar `using System.Linq;` para `vector.Select(...)` em `chapters/05-postgresql-pgvector/postgresql-rag-com-filtros.md:93-100` | M2 | Survey (E3) |
| 7 | Equalização de Active Recall em AKS Troubleshooting | Inserir termos proprietários delimitados por `==termo==` em `chapters/03-aks/aks-aca-troubleshooting-logs-eventos.md` | M3 | Survey (E1, E2) |
| 8 | Aprimoramento de clareza e didática de exemplos práticos | Revisar explicações conceituais e exemplos práticos para maximizar precisão e alinhamento com a documentação oficial do Azure | M3 | Survey (E1, E2, E3) |
| 9 | Validação e Verificação Final E2E | Execução e aprovação completa de `npm run doctor`, `npm run validate`, `npm run build` e testes automatizados sem erros | M4 | Survey (E1) |

## Milestones
| # | Name | Scope | Dependencies | Status |
|---|------|-------|-------------|--------|
| 1 | M1: Text & Lexical Integrity | Correção de corrupções textuais causadas por regex ("rsaída de redeão" e "rsaída de redeiva") | none | DONE |
| 2 | M2: Code Snippet Logic & Syntax Fixes | Correção de código C# com vazamento de Python em Cosmos DB e missing LINQ em pgvector | none | IN_PROGRESS |
| 3 | M3: Active Recall & Pedagogical Enrichment | Inserção de clozes e enriquecimento didático em artigos críticos | M1, M2 | PLANNED |
| 4 | M4: Full E2E & Repo Validation | Validação de linters, doctor, build estático e testes unitários/adversariais | M3 | PLANNED |

## Interface Contracts
### Contrato de Edição Markdown
- Todos os arquivos editados devem preservar frontmatter YAML válido (campos: `title`, `slug`, `domain`, `chapter`, `tags`, `questions`, etc.).
- Todo termo de active recall deve seguir o formato estrito `==termo==` e não conter quebras de linha ou caracteres proibidos.
- Todo bloco de código deve possuir identificador de linguagem válido (`csharp`, `python`, `bash`, `yaml`, `json`, `kql`, `sql`).
- Nenhum link interno relativo deve ser quebrado.

## Code Layout
- `chapters/01-container-hosting/` - Artigos de hospedagem de contêineres e App Service.
- `chapters/02-container-apps/` - Artigos de Azure Container Apps (aca-revisoes-e-trafego.md).
- `chapters/03-aks/` - Artigos de Azure Kubernetes Service (aks-aca-troubleshooting-logs-eventos.md).
- `chapters/04-cosmos-db-nosql/` - Artigos de Azure Cosmos DB NoSQL (cosmos-db-sdk-conexao-e-consultas.md, cosmos-db-change-feed-processor.md).
- `chapters/05-postgresql-pgvector/` - Artigos de PostgreSQL e pgvector (postgresql-rag-com-filtros.md).
- `chapters/06-azure-managed-redis/` - Artigos de cache e memória vetorial com Azure Managed Redis.
- `chapters/07-messaging-and-events/` - Artigos de mensageria assíncrona (Service Bus e Event Grid).
- `chapters/08-azure-functions/` - Artigos de computação serverless com Azure Functions.
- `chapters/09-observe-and-troubleshoot/` - Artigos de observabilidade e resolução de problemas (troubleshooting-latencia-e-falhas-ia.md).
