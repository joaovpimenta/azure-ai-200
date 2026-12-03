# Plano de Síntese e Publicação de TTS (Kokoro Dora) — Azure AI-200

**Data:** 2026-11-09  
**Repositório Alvo:** Azure AI-200 Study Hub (`joaovpimenta/azure-ai-200`)  
**Escopo:** 36 artigos (35 conceitos nos capítulos 01–09 + 1 comparativo de vector stores)  
**Motor de Áudio:** Kokoro ONNX v1.0 (`pf_dora`), PT-BR, velocidade 1.00  
**Destino de Publicação:** GitHub Releases individuais (`tts-<slug>`) + espelho local em `dist/audio/`  

---

## 1. Contexto e Diagnóstico do Ambiente

### 1.1 Recursos para executar
- **Ambiente Python e modelo:** use o ambiente local de Kokoro configurado para o projeto irmão `tech-topics`; informe caminhos alternativos com `--model` e `--voices`.
- **Binários de áudio:** `ffmpeg` e `ffprobe` devem estar no `PATH`. No Windows, o diretório do Stremio em `%LOCALAPPDATA%\Programs\LNV\Stremio-4` é usado quando existe; configure `FFMPEG_BIN_DIR` para outro local.
- **Dados do eSpeak:** por padrão, o script copia os dados necessários para `%TEMP%\azure-ai-200-tts\espeak-ng-data`, evitando caminhos de usuário. Configure `AZURE_AI200_TTS_SCRATCH` ou `ESPEAK_DATA_DIR` para alterar o destino.
### 1.2 Autenticação do GitHub CLI
- A publicação usa o `gh` CLI já autenticado no repositório. Confira `gh auth status` antes de publicar; não salve nem inclua tokens neste projeto.

---
## 2. Etapas de Execução

```mermaid
flowchart TD
    A["1. Validação do Catálogo (dist/data/catalog.json - 36 artigos)"] --> B["2. Configuração do Script de Síntese Local"]
    B --> C["3. Síntese em Lote com Kokoro Dora (pf_dora, 1.00x)"]
    C --> D["4. Verificação de Integridade (kokoro_release.py verify)"]
    D --> E["5. Cópia dos Áudios para dist/audio/ (Player Web)"]
    E --> F{"6. GitHub CLI Autenticado?"}
    F -- Não --> G["Solicitar gh auth login ao Usuário"]
    G --> H["7. Publicação dos Releases (gh release create tts-slug)"]
    F -- Sim --> H
    H --> I["8. Conclusão e Relatório de Cobertura"]
```

### Fase 1: Preparação do Executor de Síntese
1. Criar script helper de síntese local (`tools/tts/synthesize_local.py`) incorporando:
   - Configuração do `EspeakConfig` apontando para o diretório de dados ASCII.
   - Detecção automática de FFmpeg/FFprobe (`Stremio-4` ou PATH).
   - Síntese sequencial com barra de progresso e métricas de tempo.
   - Geração de notas de release em Markdown com marcadores de timestamps de sentenças para cada artigo.

### Fase 2: Síntese dos 36 Artigos
1. Ler os 36 artigos a partir de `dist/data/catalog.json`.
2. Para cada slug:
   - Dividir o roteiro técnico em sentenças.
   - Sintetizar com Kokoro Dora (PT-BR, 1.00x).
   - Gerar WAV intermediário e codificar em MP3 mono 24 kHz.
   - Calcular timestamps medidos por amostras e produzir `chapters.json` (schema v2).
   - Salvar em `tools/tts/output/<slug>/`.
3. Executar `python tools/tts/kokoro_release.py verify` contra o catálogo.
4. Sincronizar os artefatos com `dist/audio/<slug>/` para permitir reprodução imediata no site.

### Fase 3: Publicação dos Releases no GitHub
1. Verificar status de autenticação `gh auth status`.
2. Caso o token esteja expirado, instruir o usuário a executar `gh auth login` ou configurar `GITHUB_TOKEN`.
3. Para cada artigo sintetizado:
   - Tag: `tts-<slug>`
   - Título: `Azure AI-200 Áudio — <title>`
   - Arquivos: `<slug>.mp3`, `chapters.json`
   - Release Notes: Título, metadados (capítulo, duração, contagem de sentenças) e lista de capítulos.
   - Comando: `gh release create "tts-$slug" "$mp3" "$chapters" --title "..." --notes-file "..." --clobber`

---

## 3. Matriz de Artigos Alvo (36)

| Capítulo | Slugs |
|---|---|
| **01 - Container Hosting** | `acr-registro-imagens-versionamento`, `acr-tasks-build-na-nuvem`, `app-service-conteineres-configuracao` |
| **02 - Container Apps** | `aca-ambientes-e-implantacao`, `aca-escala-keda`, `aca-revisoes-e-trafego`, `aca-segredos-e-registro-privado`, `aca-sessoes-dinamicas` |
| **03 - AKS** | `aks-aca-troubleshooting-logs-eventos`, `aks-manifestos-deployments`, `aks-rede-services-ingress` |
| **04 - Cosmos DB** | `cosmos-db-busca-vetorial`, `cosmos-db-change-feed-processor`, `cosmos-db-indexacao-consistencia-rus`, `cosmos-db-modelo-de-recursos-e-particionamento`, `cosmos-db-sdk-conexao-e-consultas` |
| **05 - PostgreSQL pgvector** | `pgvector-indices-hnsw-ivfflat`, `postgresql-conexao-sdk-e-autenticacao`, `postgresql-modelagem-e-tipos`, `postgresql-pool-de-conexoes-pgbouncer`, `postgresql-rag-com-filtros`, `postgresql-recursos-para-cargas-vetoriais` |
| **06 - Managed Redis** | `redis-cache-expiracao-invalidacao`, `redis-indexacao-vetorial` |
| **07 - Backend Integration** | `event-grid-eventos-filtros-retentativas`, `functions-configuracao-e-implantacao`, `functions-triggers-e-bindings`, `service-bus-dead-letter-e-processamento`, `service-bus-filas-topicos-assinaturas` |
| **08 - Secrets & Config** | `app-configuration-chaves-rotulos-feature-flags`, `identidade-gerenciada-defaultazurecredential`, `key-vault-segredos-rotacao` |
| **09 - Observe & Troubleshoot** | `kql-consultas-logs-metricas`, `opentelemetry-azure-monitor`, `troubleshooting-latencia-e-falhas-ia` |
| **Comparativo** | `vector-stores-azure` |
