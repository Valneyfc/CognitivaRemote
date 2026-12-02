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

## Auditoria funcional de fechamento — 2026-12-02

**Método:** comparação GitHub `develop...feature/branding` (326 commits à frente, sem commits atrás no momento da consulta), leitura dos módulos essenciais e das restrições registradas em `docs/COGNITIVA_BRANDING.md`. Essa contagem inclui correções, documentação e verificações estáticas; **não** significa funcionalidades concluídas nem aprovação funcional.

### Inventário de implementação, evidência e pendências

| Frente | Evidência de código existente no fork | Estado e ação restante |
| --- | --- | --- |
| Cliente remoto base | Código RustDesk OSS original preservado em Rust/Flutter, incluindo interface e páginas remotas | **Herdado, não homologado como Cognitiva**. Confirmar na compilação e em sessão autorizada com HBBS/HBBR de um assinante |
| Identidade visual | `flutter/lib/common.dart`, `flutter/lib/main.dart`, logotipos e ícone vetorial Cognitiva, `Runner.rc` | **Implementação parcial**. Revisar todas as superfícies Windows, ícones de instalador, títulos e strings de conexão; validar visualmente |
| Identidade técnica/coexistência | `src/common.rs`, `src/core_main.rs`, `src/platform/windows.rs`, `flutter/windows/runner/main.cpp`, manifesto de propriedade e verificações SCM | **Código avançado, não homologado**. Validar separação efetiva de serviço, registro, arquivos, configurações, processos e protocolos contra RustDesk OSS existente |
| Fluxo de integração por URI | `flutter/lib/common/cognitiva_uri_guard.dart`, `flutter/lib/common.dart`, `src/core_main.rs`, `scripts/check_cognitiva_uri_contract.py` | **Contrato estático implementado**. Validar handoff navegador → aplicativo, servidor/ID/chave, autenticação e consentimento em instalação real; não presumir sessão apenas pelo link |
| Administração do serviço Windows | `flutter/windows/runner/service_control.h`, diagnósticos e estado/ACL com controles de assinatura | **Proteções extensas no código, não executadas**. Revisar inconsistências entre códigos de saída/estado observado, homologar permissões e possíveis falhas parciais |
| Instalador EXE, MSI e atualização | `build.py`, `res/msi/`, `src/platform/windows/installer_files.rs`, `staging.rs`, `ownership_manifest.rs`, `src/updater.rs` | **Preparação avançada mas distribuição bloqueada**. Conferir sequência de instalação/upgrade/rollback, publicação e coexistência; ações MSI Cognitiva desativadas |
| Identidade criptográfica | Regras de verificação Authenticode e pins do publicador documentadas no runner | **Bloqueio externo**. Definir certificado autorizado, dados de pinagem, processo de assinatura e procedência dos binários |
| Garantia de qualidade | Scripts `scripts/test_cognitiva_*.py`, auditorias e teste Dart de URI | **Cobertura estática escrita, não executada nesta etapa**. Fechar codificação e então executar testes, build Windows e cenários de ponta a ponta |
| SaaS RemoteSuporte | Plataforma Laravel da VPS e trilha separada `feature/remotesuporte-saas` | **Produto distinto**. Validar integração autorizada do SaaS sem fundir repositórios nem modificar produção; não presumir funcionalidades SaaS só pelo código do fork |
| Licença e distribuição | Licença AGPL-3.0 e atribuições upstream documentadas | **Revisão final necessária** antes de distribuição, incluindo dependências e fonte correspondente |

### Prioridade de conclusão da codificação

1. **P0 — Fechamento funcional do cliente Windows:** verificar identidade visual de todas as telas/fluxos, configuração de servidor do assinante, inicialização de conexão por URI e separação efetiva do RustDesk original; implementar apenas lacunas comprovadas no código.
2. **P0 — Fechamento de instalador e atualização:** revisar o fluxo end-to-end EXE/MSI/atualizador, registros de instalação e rollback, removendo inconsistências que impeçam um build seguro; manter ações perigosas desligadas até homologação.
3. **P1 — Consolidação e integridade:** reduzir verificações duplicadas, harmonizar contratos de erro, resolver conflitos de nomes e remover pendências de código pontuais encontradas na revisão.
4. **P2 — Fase final, após fechamento de código:** compilar Windows, executar verificações e testes, validar conexão real consentida contra servidores OSS, coexistência, instalação, upgrade, remoção, acessibilidade e empacotamento; liberar distribuição apenas quando identidade criptográfica e requisitos de licença estiverem satisfeitos.

### Critérios verificáveis para encerrar a codificação

- Identidade e interface Windows sem superfícies Cognitiva/RustDesk misturadas indevidamente; upstream continua identificável em atribuições.
- Cliente aceita servidor autorizado e mantém mecanismos oficiais de autenticação, permissão e consentimento do RustDesk.
- URI de integração não contorna validações nem inicia acesso sem autorização, e o contrato coincide com o RemoteSuporte.
- Instalador e atualizador Cognitiva não alteram serviços, arquivos ou registros de instalação RustDesk OSS independente.
- Não há placeholders operacionais de certificado assinante ou ações MSI habilitadas sem aprovação; qualquer bloqueio remanescente está explicitamente identificado.
- Código e documentação referenciam fluxos reais; testes, homologação e publicação são reportados separadamente.

**Avaliação:** não há base técnica para declarar um percentual de conclusão do produto. A implementação está concentrada em identidade Windows, coexistência, serviço, instalação e URI; **a revisão integral da experiência funcional, a compilação e a homologação ainda representam trabalho material**. O próximo lote deve priorizar o primeiro item P0, não ampliar novamente a instrumentação de serviço sem necessidade demonstrada.

## Etapa P0 — link de orientação de servidor na interface de conexão (2026-12-02)

Na tela `flutter/lib/desktop/pages/connection_page.dart`, o link do aviso de orientação para configuração de servidor (`onUsePublicServerGuide`) foi separado por identidade da distribuição. Para o nome interno de aplicativo `CognitivaRemote`, a orientação abre `https://suporte.cognitivasoftware.com.br`; para RustDesk original e clientes personalizados, mantém `https://rustdesk.com/pricing`. Esta alteração é exclusivamente de navegação informativa na interface, não configura servidores, não substitui HBBS/HBBR, não inicia conexão e não concede acesso remoto. Foi incluída verificação estática em `scripts/test_cognitiva_uri_contract.py`.

**Pendências reais de P0:** revisar demais textos/links comerciais e telas nativas, validar visualmente o fluxo Windows, verificar apontamento de servidor e autenticação com infraestrutura OSS do assinante e homologar a integração URI no ambiente real. Testes e compilação continuam adiados conforme diretriz de concluir a codificação antes da homologação.

## Etapa P0 — isolamento visual entre Cognitiva, RustDesk e clientes personalizados (2026-12-02)

Na revisão da interface Flutter foi identificada uma inconsistência concreta: `loadLogo()` e `loadIcon()` em `flutter/lib/common.dart` aplicavam a marca Cognitiva a qualquer distribuição que não fosse um cliente personalizado. Isso poderia apresentar marca Cognitiva num build RustDesk original, violando o isolamento de identidade. A correção introduz `isCognitivaRemoteDistribution`, que exige simultaneamente `!bind.isCustomClient()` e `bind.mainGetAppNameSync() == 'CognitivaRemote'`, aplicando os recursos Cognitiva apenas nessa condição; os demais perfis usam os recursos existentes de `_Logo` e `assets/icon.png`, com fallback `assets/icon.svg`.

Atualizada verificação estática em `scripts/test_cognitiva_uri_contract.py`. Fonte gravada e relida; testes Dart/Python, compilação Flutter/Windows, inspeção visual e homologação ainda não executados. A correção não altera sessões remotas, segurança, servidores, instaladores ou comportamento operacional de serviços.

**Fechamento funcional restante:** revisar títulos e links de outras telas Flutter/nativas, validação real dos links URI/servidores por assinante e concluir lacunas de código do instalador/atualizador antes da fase de build/testes. Não há percentual honesto de conclusão sem executar a validação integrada.

## Etapa P0 — aviso de servidor público limitado ao contexto correto (2026-12-02)

Na página de conexão Flutter `flutter/lib/desktop/pages/connection_page.dart`, o aviso de orientação sobre servidor público agora inicia oculto (`_svcIsUsingPublicServer = false.obs`) e só aparece depois de o cliente reportar servidor público em `bind.mainIsUsingPublicServer()`, com estado de serviço `SvcStatus.ready`, serviço não parado e cliente não personalizado (`!bind.isCustomClient()`). A configuração de servidores próprios HBBS/HBBR permanece intacta e não é inferida a partir da tela. A orientação comercial ainda respeita a identidade Cognitiva/RustDesk. Isso corrige a exibição indevida do aviso em clientes customizados e antes da primeira atualização de estado, sem modificar conectividade ou autorização.

Adicionada verificação estática em `scripts/test_cognitiva_uri_contract.py`. Alterações gravadas e relidas no GitHub; testes Dart/Python, compilação, validação de servidor real e homologação não executados. Ações MSI Cognitiva permanecem desligadas (`Condition="0"`). O próximo P0 é inspecionar os demais controles de servidor/telas e corrigir inconsistências funcionais específicas, evitando ampliar o escopo sem critérios de conclusão.

## Etapa P0 — validação da URL de API no fluxo de servidor individual (2026-12-02)

Foi corrigido o ponto comum `setServerConfig` em `flutter/lib/common.dart`: antes, a validação do formato da URL do servidor API só ocorria quando `errMsgs != null`. Assim, consumidores sem formulário de mensagens, incluindo o caminho de importação de configurações, podiam ignorar a checagem. Agora toda configuração de API não vazia exige `Uri.tryParse`, esquema `http` ou `https`, autoridade e host não vazios, sem credenciais embutidas (`userInfo`) e sem fragmento, **antes** da gravação das opções. Endpoints do próprio assinante continuam permitidos; não foi imposto servidor Cognitiva nem alteração de HBBS/HBBR. O formulário recebe uma mensagem quando disponível; as chamadas sem formulário recebem retorno `false`.

Foi adicionada regressão estática em `scripts/test_cognitiva_uri_contract.py`. Alterações gravadas no GitHub e relidas, mas testes e build não executados. Faltam revisão integral das demais configurações/telas, consistência dos instaladores e atualizador, assinatura e homologação de conexão real com infraestrutura OSS, mantendo consentimento e autenticação.

**Avaliação de conclusão:** a base de código do Windows está avançada, porém a ausência de build/homologação impede afirmar percentual ou prazo preciso. A codificação deve continuar fechando lacunas P0 concretas antes de testes finais.

## Etapa P0 — preservar campos quando importação de servidor é rejeitada (2026-12-02)

A revisão de `setServerConfig` em `flutter/lib/common.dart` identificou outro defeito: os quatro campos visíveis (ID/rendezvous, relay, API e chave pública) eram substituídos antes da conclusão da validação. Uma importação inválida podia deixar a interface exibindo dados que não haviam sido efetivamente persistidos. A gravação dos campos foi deslocada para depois das verificações de ID/relay e URL de API, imediatamente antes da leitura e da persistência das opções. Também foram adicionadas salvaguardas de tamanho mínimo das listas de controllers (4) e mensagens de erro (3), retornando `false` quando a estrutura do formulário é incompatível.

Este ajuste não cria um mecanismo transacional para as quatro chamadas subsequentes de `mainSetOption`; portanto, erros de I/O ocorridos entre gravações ainda exigem revisão e validação de execução. Não foram alterados servidores HBBS/HBBR, credenciais, autenticação ou mecanismos de consentimento. A verificação estática em `scripts/test_cognitiva_uri_contract.py` foi ampliada. Testes, compilação e homologação continuam pendentes.

**Para concluir o escopo Windows inicialmente proposto:** ainda resta revisão funcional consolidada das telas e do fluxo de conexão, fechamento dos caminhos de instalação/atualização e isolamento, mais execução real de build, testes, assinatura e homologação. Não é possível inferir porcentagem ou prazo com segurança antes desses testes.

## Etapa P0 — confirmação das opções e recuperação limitada na importação (2026-12-02)

O método `setServerConfig` em `flutter/lib/common.dart` foi reforçado **somente no perfil Cognitiva**, identificado por `isCognitivaRemoteDistribution`. Após validar as entradas, o cliente consulta as opções atuais de ID/rendezvous, relay, API e chave, recusa a operação se alguma opção for fixa e grava sequencialmente cada nova opção com `bind.mainSetOption`. Após cada gravação, confere o valor observado por `bind.mainGetOptionSync`. Se ocorrer exceção ou leitura incompatível, faz tentativa **limitada e reversa** de restaurar as opções anteriores, inclusive aquela cuja gravação pode ter falhado depois de persistir. A interface só recebe valores novos após todas as verificações. Os logs não contêm chaves ou endereços; uma recuperação inconclusiva é registrada como tal e o método retorna `false`. Para RustDesk original e clientes personalizados, a implementação mantém a escrita sequencial anterior.

**Limite fundamental:** as APIs disponíveis não oferecem transação atômica entre as opções. Uma falha também durante a restauração pode exigir intervenção do usuário; a ausência de erro não prova estabilidade da rede ou conectividade HBBS/HBBR. Não há mudança de servidor imposta pelo SaaS, uso de credenciais permanentes ou conexão automática.

Atualizados testes-fonte em `scripts/test_cognitiva_uri_contract.py` para validar a ordem das verificações, persistência e tratamento de falhas, **sem executá-los**. Build Windows, testes integrados, homologação de servidores de assinantes e assinatura de distribuição continuam pendentes. Como fechamento de código, ainda será preciso revisar fluxos de conexão e integridade do instalador/atualizador; não há percentual ou prazo confiável sem compilação.

## Etapa P0 — bloqueio de atualização Cognitiva nas entradas manual e de instalação (2026-12-02)

A revisão de `src/updater.rs` constatou que `check_update` já impede consultar/baixar atualizações upstream na distribuição Windows Cognitiva, mas `manually_check_update` ainda enfileirava uma solicitação e retornava sucesso, embora o canal independente não exista; além disso, `update_new_version` não tinha um bloqueio próprio imediatamente antes da possível execução do instalador EXE/MSI. Foram corrigidos ambos os caminhos, com condições exclusivas de `#[cfg(all(windows, feature = "cognitiva-remote"))]` para solicitação manual e `#[cfg(feature = "cognitiva-remote")]` em rotina já exclusiva de Windows. O pedido manual retorna um erro explícito de canal não configurado, antes de enfileirar comandos. A função de lançamento recusa e remove eventual arquivo de atualização baixado antes de copiar, elevar ou executar EXE/MSI, evitando que uma futura chamada inadvertida utilize atualização RustDesk upstream. O fluxo original de RustDesk e clientes personalizados permanece inalterado.

Adicionada verificação estática em `scripts/test_audit_cognitiva_windows_identity.py`. Esta etapa **não habilita** canal de atualização: ainda faltam certificados, pinagem aprovada, metadados e origem Cognitiva verificável, build Windows, execução de testes, homologação e publicação. Os controles MSI para serviços continuam desativados com `Condition="0"`; a inspeção de código não é autorização de instalação ou distribuição.

**Avaliação de fechamento:** o código de identidade, conexões, proteção do serviço, coexistência e atualização dispõe de várias implementações, mas os critérios de execução e homologação real ainda não foram cumpridos. As próximas ações devem priorizar revisão final do empacotamento EXE/MSI e interface, consolidar o código e então realizar o primeiro build/teste Windows, sem criar funcionalidades periféricas indefinidamente.

## Etapa P0 — build Cognitiva exige núcleo Rust recompilado (2026-12-02)

Na auditoria do empacotamento Windows, o fluxo `build.py` com `COGNITIVA_REMOTE_BUILD=1` foi reforçado: além de exigir `--flutter --portable --skip-portable-pack` e impedir a criação de instaladores EXE/MSI, agora **recusa `--skip-cargo` antes de qualquer efeito colateral**. O motivo é evitar que uma compilação Flutter com identidade Cognitiva reutilize `target/release/librustdesk.dll` de um build RustDesk anterior. O núcleo Rust do perfil Cognitiva deve ser recompilado com a feature `cognitiva-remote` no próprio fluxo de build. O RustDesk original permanece com suas opções existentes.

A verificação estática foi acrescentada em `scripts/test_audit_cognitiva_windows_identity.py`. Este bloqueio não representa compilação executada nem garante, isoladamente, que outras dependências estejam corretas. Ainda faltam finalizar a revisão do EXE/MSI, estabelecer certificados e assinatura, compilar o Windows, executar testes e homologar instalação, coexistência, conexão remota autorizada e integração com RemoteSuporte. As ações MSI Cognitiva continuam desligadas (`Condition="0"`). O build de desenvolvimento permitido permanece não instalável.

## Etapa P0 — corrigir identidade do empacotador de prévia Windows (2026-12-02)

O empacotador de avaliação `scripts/package_cognitiva_windows_preview.py` exigia `rustdesk.exe`, enquanto o CMake do perfil Cognitiva já define `set(BINARY_NAME "CognitivaRemote")` e produz `CognitivaRemote.exe`. Essa divergência poderia rejeitar um build Cognitiva correto ou rotular como Cognitiva uma compilação RustDesk upstream. A rotina agora exige `CognitivaRemote.exe` e `librustdesk.dll`, sem renomear executáveis, e recusa qualquer `rustdesk.exe` encontrado entre os arquivos de entrada. A prévia segue com manifesto SHA-256 e aviso explícito de **não instalar nem distribuir**; não é um instalador e não prova origem/assinatura do núcleo compilado.

Atualizada a regressão estática em `scripts/test_audit_cognitiva_windows_identity.py`. A anotação histórica inicial de `docs/COGNITIVA_BRANDING.md` sobre ZIP com `rustdesk.exe` descreve o estado original de 2026-12-01 e é substituída por esta decisão de empacotamento. Não foram executados testes, builds ou homologação.

**Pendências prioritárias:** revisão final dos pontos de entrada EXE/MSI e ações condicionais, build Windows real, testes de compatibilidade/coexistência com RustDesk OSS, validação da integração RemoteSuporte e segurança da cadeia de assinatura/atualização. Não há percentual ou prazo confiável sem observar resultados de execução.

## Etapa P0 — bloqueio de geração MSI mesmo após aprovação estática (2026-12-02)

Identificada uma divergência entre a mensagem de `scripts/verify_cognitiva_msi_safety.py` e a semântica de `res/msi/preprocess.py`: se todos os marcadores de segurança da fonte estivessem presentes, o verificador retornava código zero, e o pré-processador tratava esse retorno como autorização para **prosseguir com a geração do MSI**. Como compilação, coexistência, ciclo de instalação/desinstalação, assinatura Authenticode e pinagem de publicador ainda não foram homologados, aprovação somente estática não é suficiente.

Foi corrigido o fluxo **fail-closed**: o verificador continua listando problemas específicos encontrados na fonte; mesmo quando nenhuma divergência de código é encontrada, ele agora retorna código de falha e informa que a geração de MSI Cognitiva continua bloqueada até aprovação operacional e criptográfica. `res/msi/preprocess.py` já interrompe a geração quando o verificador retorna não zero, sem precisar modificar o fluxo RustDesk upstream. Ações de inspeção SCM no MSI continuam com `Condition="0"` e não são habilitadas. Incluída regressão estática em `scripts/test_cognitiva_msi_arp.py` para proteger a separação entre inspeção da fonte e autorização de distribuição.

**Condição de avanço:** após o encerramento do código, criar e validar build de desenvolvimento Windows, compatibilidade com RustDesk OSS e servidores próprios, coexistência e ciclo EXE/MSI, identidade do publicador/assinatura e canal de atualização próprio. Somente em uma revisão posterior com evidências de homologação será possível substituir conscientemente esse bloqueio. Testes, compilação, instalação, homologação e publicação não foram executados nesta etapa. Não há prazo ou porcentagem confiável de conclusão do produto sem validação integrada.

## Etapa P0 — recursos nativos Windows isolados por perfil (2026-12-02)

A revisão consolidada identificou que `flutter/windows/runner/Runner.rc` aplicava ícone, empresa, descrição e produto Cognitiva **sem verificar a distribuição**. Isso afetaria também o build RustDesk original, apesar do isolamento já realizado na interface Flutter. Corrigido mediante pré-processamento `COGNITIVA_REMOTE_DISTRIBUTION`: no perfil Cognitiva, utiliza `resources/cognitiva_remote.ico` e metadados próprios (inclusive `InternalName=CognitivaRemote`, `OriginalFilename=CognitivaRemote.exe`); nos demais perfis, restaura o ícone original `resources/app_icon.ico` e os metadados RustDesk da branch-base. As referências ao RustDesk original permanecem nas atribuições aplicáveis. Em `flutter/windows/runner/CMakeLists.txt`, a geração do ícone Cognitiva e a exigência de Python para essa geração agora ocorrem somente com `COGNITIVA_REMOTE_BUILD=1`. Foi adicionada regressão estática em `scripts/test_audit_cognitiva_windows_identity.py`.

**Revisão consolidada do fechamento do código:** há trabalho realizado nos quatro eixos críticos de identidade visual/nativa, configuração autorizada de servidores e contrato URI, isolamento Windows/serviço, e build/instalador/atualização. Ainda não é possível declarar o código definitivamente fechado sem inspeção de execução: não houve compilação Windows, execução das verificações, testes de sessão OSS autorizada nem homologação de coexistência/instalação. O MSI e atualizador Cognitiva seguem bloqueados; inspeções SCM no MSI continuam `Condition="0"`. O próximo marco efetivo deve ser o **primeiro build Windows de desenvolvimento (sem instalação)** e a correção de quaisquer erros reais que ele revele, seguido de validação funcional e da preparação da cadeia de assinatura. Não se deve confundir a aprovação estática da fonte com autorização para publicar.

## Etapa P0 — validação dos artefatos do primeiro build Windows (2026-12-02)

Foi consultada a disponibilidade de máquinas remotas: o único dispositivo do Desktop Commander encontrado é a VPS Linux, que estava offline nessa conexão. Não havia máquina Windows autorizada disponível para executar a compilação real. Portanto, nenhum build foi iniciado ou declarado bem-sucedido.

Para preparar o próximo marco sem alterar o ambiente, `build_flutter_windows` em `build.py` agora verifica, ao concluir a compilação Flutter com `COGNITIVA_REMOTE_BUILD=1`, a presença de `CognitivaRemote.exe` e `librustdesk.dll` no diretório de saída. Rejeita também a presença de `rustdesk.exe` residual, sinalizando que o bundle deve ser limpo antes de avaliação. As verificações ocorrem antes da cópia de recursos adicionais e antes do retorno pelo modo `--skip-portable-pack`. A política é exclusiva para build Windows Cognitiva, preservando o fluxo upstream. Adicionada regressão estática em `scripts/test_audit_cognitiva_windows_identity.py`, ainda não executada.

**Bloqueios efetivos:** obter ambiente de compilação Windows autorizado com toolchain Rust/Flutter; executar o primeiro build de desenvolvimento não instalável; corrigir erros de compilação e de integração que aparecerem; validar conexão autorizada a HBBS/HBBR OSS e contrato URI; homologar coexistência, instalação/desinstalação e serviço; providenciar certificados, assinatura e canal de atualização próprio. MSI e atualização Cognitiva seguem bloqueados. Não é possível estabelecer percentual ou prazo confiável sem evidências desse ciclo.
