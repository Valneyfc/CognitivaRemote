# Cognitiva RemoteSuporte — SaaS (integração em preparação)

Este diretório é reservado ao **SaaS multi-tenant Laravel + Vue** que hoje existe na VPS em `/www/wwwroot/remotesuporte`.

**Atenção:** esta branch contém somente a estrutura inicial e manifestos selecionados. **Não representa um espelho completo e executável da aplicação na VPS.**

## Separação de componentes

- Raiz do repositório: aplicativo de acesso remoto RustDesk / Rust e Flutter já existente.
- `saas/remotesuporte/`: aplicação administrativa Laravel/Inertia/Vue, isolada de `Cargo.toml` e `flutter/`.

## Política de publicação

O repositório **Valneyfc/CognitivaRemote é público**. Nunca adicionar diretamente arquivos `.env`, chaves, tokens, dumps de banco, arquivos de sessão, storage, backups `.bak`, logs ou dados de clientes.

A configuração da VPS deve permanecer privada e isolada. Revisar nomes e conteúdo de cada arquivo antes de importá-lo. O arquivo `.gitignore` é proteção auxiliar, não substitui revisão de segredos nem inspeção do histórico.

## Integração pendente

1. Inventariar código versionável no projeto da VPS, excluindo artefatos locais.
2. Importar código-fonte por lotes revisados, mantendo as pastas sob `saas/remotesuporte/`.
3. Validar build e testes em ambiente isolado quando for autorizada a etapa de homologação.
4. Criar Pull Request após a revisão de segurança e comparar com `master`.
5. Sincronizar a VPS somente por processo autorizado de deploy, com backup e plano de reversão.

A presença deste diretório não implica integração RustDesk OSS/Pro operacional nem alteração nas permissões e no consentimento do aplicativo remoto.
