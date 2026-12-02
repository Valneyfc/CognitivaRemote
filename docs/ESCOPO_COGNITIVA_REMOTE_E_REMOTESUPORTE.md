# Escopo integrado — Cognitiva Remote e RemoteSuporte

> Registro de alinhamento em 2026-12-02. Documento de arquitetura e priorização; não comprova compilação, homologação ou distribuição.

## Objetivo original preservado

Desenvolver **Cognitiva Remote**, um aplicativo de acesso remoto próprio, derivado do código RustDesk OSS, com identidade da Cognitiva Software e comportamento semelhante ao cliente RustDesk, mantendo segurança, autenticação, consentimento e conformidade de licenças.

Desenvolver em paralelo **Cognitiva Remote Support (RemoteSuporte)**, plataforma SaaS multi-tenant de administração comercial e operacional de prestadoras de suporte técnico, hospedada atualmente em Laravel/PHP/Vue. A plataforma não substitui o motor de conexão remota e não deve simular sessões.

O aplicativo Cognitiva Remote pode ser usado com o RemoteSuporte; o RemoteSuporte deve aceitar também clientes RustDesk OSS compatíveis, sem forçar migração. Cada assinante pode operar sua própria infraestrutura HBBS/HBBR.

## Separação arquitetural

| Produto | Código principal | Finalidade |
| --- | --- | --- |
| Cognitiva Remote (cliente) | raiz do repositório, Rust + Flutter | Interface e mecanismos nativos de conexão remota |
| RemoteSuporte (SaaS) | diretório independente saas/remotesuporte e VPS | Planos, assinantes, tenants, inventário, técnicos, chamados, permissões, auditoria |
| Infraestrutura RustDesk do assinante | HBBS/HBBR do assinante | Rendezvous/relay, preservando instalação e controles existentes |

**Não fundir a aplicação Laravel com a aplicação Flutter ou tratar uma como substituta da outra.** O módulo SaaS não deve reimplementar protocolo remoto, criar conexão oculta, capturar credenciais ou presumir que registrar um ID equivale a conectar a um equipamento.

## Branches atuais e decisões

- `master`: base do RustDesk OSS, mantida intacta até revisão.
- `feature/branding`: **frente principal de desenvolvimento do Cognitiva Remote**. Contém branding e trabalho de separação do Windows; continuar aqui as modificações do cliente, com revisões e commits por objetivo.
- `feature/remotesuporte-saas`: importação de código do SaaS em `saas/remotesuporte/`, criada a partir de master. Não contém automaticamente as mudanças do branding. **Não fazer merge direto** dessa branch em master nem em branding sem comparar históricos, licença, privacidade, escopo e estrutura.

O repositório é **público**. Revisar licença e confidencialidade do SaaS antes de publicar novos arquivos ou abrir PR. Não inserir .env, tokens, dados de clientes, bancos, backups ou logs.

## Prioridade de implementação do aplicativo

1. **Identidade Windows independente e coexistência segura:** revisar nomes de executáveis, serviços, tarefas, registros, configurações, protocolos URI, instaladores e desinstaladores; não alterar proteção ou instalar ao lado do RustDesk original sem validação.
2. **Experiência do cliente:** branding consistente Cognitiva em Flutter desktop, telas e recursos; funcionalidades de acesso remoto compatíveis com RustDesk e infraestrutura individual do assinante.
3. **Distribuição controlada:** instaladores e atualização com assinatura e origem próprias; manter atualizações automáticas bloqueadas enquanto não houver canal seguro homologado.
4. **Integração opcional com o SaaS:** configuração autorizada do servidor de cada assinante; fluxo explícito para abrir o cliente remoto a partir do SaaS, sem contornar consentimento/autenticação. Eventual provisionamento e cadastro requerem revisão de interfaces e licenças oficiais OSS/Pro.
5. **Qualidade e conformidade:** revisar atribuições upstream, obrigações AGPL-3.0 e dependências; testes multiplataforma, segurança, acessibilidade e homologação end-to-end antes de distribuir.

## Fora de escopo / critérios de bloqueio

- Não implantar mecanismos de acesso escondido, coleta de credenciais, autenticação contornada ou controle remoto sem autorização explícita.
- Não confundir status administrativo do dispositivo com conexão confirmada ou presença online.
- Não copiar funcionalidades exclusivas de licenciamento Pro para o OSS sem autorização.
- Não assumir compatibilidade com o RustDesk original apenas porque o nome ou o ícone foram alterados.
- Não instalar, atualizar ou distribuir artefatos Windows antes da auditoria de coexistência e das verificações de assinatura/atualização.
- Não executar migration, build, deploy ou alteração de produção nesta etapa.

## Próximo trabalho de código

Concentrar o próximo lote de alterações em `feature/branding`, começando pela revisão e correção das pendências de identidade de instalador/serviço Windows descritas em `docs/COGNITIVA_BRANDING.md` e verificadas pelos scripts de auditoria. Preservar os bloqueios fail-closed existentes e não gerar pacote de distribuição prematuramente.

A importação do SaaS pode continuar em uma trilha distinta após revisão do risco de publicação de seu código em um repositório público.
