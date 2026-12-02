# Controle de importação do RemoteSuporte

- **Origem de referência:** `/www/wwwroot/remotesuporte` na VPS autorizada.
- **Destino:** `Valneyfc/CognitivaRemote` / `feature/remotesuporte-saas` / `saas/remotesuporte/`.
- **Visibilidade do destino:** público.
- **Estado:** integração inicial em andamento; não é publicação nem deploy.

## Lista de exclusão obrigatória

Não publicar `.env` e variantes, chaves de aplicação ou TLS, tokens, senhas, banco SQLite real, snapshots SQL, registros de clientes, uploads, logs, cache, storage, `vendor/`, `node_modules/`, `public/build/` nem backups em `docs/`.

É proibido copiar a árvore inteira sem filtragem e inspeção de segredos. Manter `master` e `develop` sem alterações até um Pull Request revisado.

## Próxima importação

Auditar e copiar seletivamente o código PHP, TypeScript, migrations, configs sem credenciais, testes e documentação pertinente. Confirmar conflitos com nomes existentes na raiz e usar apenas o prefixo `saas/remotesuporte/`.

As migrations de schema staged não devem ser executadas por este processo. Nenhum comando Git deve ser rodado automaticamente na VPS de produção.
