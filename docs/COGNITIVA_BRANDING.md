# Cognitiva Remote — identidade e distribuição

Cognitiva Remote é uma distribuição modificada do cliente de acesso remoto RustDesk, desenvolvida pela Cognitiva Software e destinada à integração opcional com a plataforma Cognitiva Remote Support.

## Compatibilidade

- O cliente RustDesk OSS original continua suportado pelo SaaS; não há migração compulsória.
- A infraestrutura HBBS/HBBR pode permanecer sob administração de cada assinante.
- A personalização visual não autoriza acesso remoto automático e não elimina autenticação, autorização ou consentimento.

## Base e licença

- Projeto original: https://github.com/rustdesk/rustdesk
- Fork: https://github.com/Valneyfc/CognitivaRemote
- Licença principal do código-fonte: GNU Affero General Public License v3, disponível no arquivo [LICENCE](../LICENCE).
- Preservar os avisos de terceiros e cumprir as licenças das dependências. Disponibilizar o código-fonte correspondente às versões distribuídas, nos termos aplicáveis.
- Os direitos dos autores originais permanecem com seus respectivos titulares.

## Escopo do branding inicial

- Identidade comercial: Cognitiva Remote
- Empresa responsável pelas modificações: Cognitiva Software
- Portal administrativo: https://suporte.cognitivasoftware.com.br
- Metadados da versão Windows: `flutter/windows/runner/Runner.rc`
- Identificadores internos RustDesk e a biblioteca `librustdesk.dll` permanecem inalterados até auditoria das referências e validação de build.

## Pendências antes de publicar instaladores

1. Identidade da tela principal Flutter implementada em `flutter/lib/common.dart`, título desktop em `flutter/lib/main.dart` e título da janela nativa padrão em `flutter/windows/runner/main.cpp`. O nome interno retornado pelo núcleo (`bind.mainGetAppNameSync()`) e outras telas ainda precisam ser revisados.
2. Logotipos SVG claro/escuro e ícone vetorial Cognitiva aplicados à interface Flutter padrão. O ícone nativo do runner Windows é gerado em múltiplas resoluções pelo script `scripts/generate_cognitiva_windows_icon.py`, invocado pelo CMake. Ainda é necessário validar a compilação e adequar ícones de empacotamentos e instaladores adicionais.
3. Foi identificado que o MSI usa `res/msi/preprocess.py` e define o UpgradeCode em função de `app_name + '.exe'`. Ainda é necessário garantir coexistência, nomes de processo, caminhos, serviços, atualizador, associação de URI e assinaturas.
4. O script `scripts/package_cognitiva_windows_preview.py` prepara um ZIP interno com manifesto SHA-256 e aviso de não distribuição. Ainda é necessário implementar e revisar os empacotamentos finais EXE/MSI, seus nomes, atualização e assinatura sob controle da Cognitiva (não usar credenciais do upstream).
5. Testar compatibilidade com servidores OSS e mecanismos de segurança.
6. Revisar requisitos de distribuição sob AGPL-3.0 e licenças de dependências.

## Registro de alterações

- 2026-12-01: criada a organização de branches `develop` e `feature/branding`; ajustados os metadados Windows do nome comercial e documentados os limites da personalização.
- 2026-12-01: adicionada identidade textual Cognitiva Remote na tela inicial padrão e título Flutter para desktop. Clientes com branding customizado continuam utilizando seu fluxo de logo e nome existente. A interface ainda requer compilação e revisão visual.

- 2026-12-01: adicionados `flutter/assets/cognitiva_remote_logo_light.svg` e `flutter/assets/cognitiva_remote_logo_dark.svg`, usados no cabeçalho padrão via `SvgPicture.asset` com seleção pelo tema. Os recursos de ícone do sistema/instalador seguem os originais e não devem ser distribuídos como identidade final.

- 2026-12-01: a janela nativa Windows usa “Cognitiva Remote” somente quando o nome original resolvido é “RustDesk”; o mesmo título é utilizado na busca de janela existente para não romper o redirecionamento de URI. Nomes de clientes personalizados foram preservados.
- 2026-12-01: criado `flutter/assets/cognitiva_remote_icon.svg` e atualizado `loadIcon()` para usá-lo no cliente padrão. A origem binária de ícones, o nome do executável e as identificações de serviços/instalação permanecem originais por segurança até auditoria e build.

- 2026-12-01: criado gerador de ICO Windows utilizando apenas a biblioteca padrão Python; o CMake do runner gera `flutter/windows/runner/resources/cognitiva_remote.ico` antes de compilar os recursos; `Runner.rc` referencia o novo ícone e o binário gerado é ignorado pelo Git. Mantidos `rustdesk.exe`, `librustdesk.dll`, serviços e diretórios de configuração para revisão específica de coexistência. A geração/compilação não foi executada nesta etapa.

## Preparação local para o runner Windows

O CMake do runner necessita de Python 3 disponível no ambiente de compilação; ele executa automaticamente o gerador de ICO durante a configuração. Para gerar o recurso antecipadamente:

```sh
python3 scripts/generate_cognitiva_windows_icon.py --output flutter/windows/runner/resources/cognitiva_remote.ico
```

A versão compilada com o nome interno original pode colidir com serviços, instalações e configurações do RustDesk no mesmo equipamento. Portanto, **não distribuir nem instalar lado a lado com o RustDesk OSS** até concluir a auditoria de coexistência, empacotamento EXE/MSI, atualizador e serviços. A alteração de ícone não é uma homologação funcional.

## Empacotamento de avaliação Windows (sem instalação)

O empacotador abaixo consome o **diretório Windows já compilado** pelo fluxo original e produz um ZIP para revisão técnica, com manifesto SHA-256 dos arquivos e aviso de não distribuição:

```sh
python3 scripts/package_cognitiva_windows_preview.py --source flutter/build/windows/x64/runner/Release --output-dir dist --version 1.5.3 --arch x64
```

O ZIP mantém `rustdesk.exe` e `librustdesk.dll` exatamente como compilados. Não instala, renomeia ou altera os arquivos e não substitui um instalador MSI/EXE. O script recusa diretórios sem os binários necessários e entradas com links simbólicos. Deve ser executado apenas após existir um build legítimo.

### Riscos identificados no empacotamento original

- `build.py` gera `rustdesk-<versão>-install.exe` e usa o executável `rustdesk.exe` internamente.
- `res/msi/preprocess.py` gera identificadores de upgrade a partir do nome do aplicativo; a coexistência com a instalação RustDesk não pode ser presumida.
- A compilação original também envolve assinaturas, MSI, serviços e atualizador. Não reutilizar chaves de assinatura ou endpoints do RustDesk sem autorização.
- O pacote de avaliação não está liberado para uso em clientes nem instalação lado a lado.

## Registro complementar

- 2026-12-01: criado o empacotador ZIP interno de avaliação com manifesto SHA-256, sem interferir em instalação, serviços ou nomes binários do RustDesk. Build e homologação continuam pendentes.

## Auditoria de coexistência Windows (bloqueio de publicação)

O novo script `scripts/audit_cognitiva_windows_identity.py` inspeciona a identidade do executável, janela, serviço Windows, serviço do MSI, UpgradeCode, registro e preservação da licença. Foi implementado para **falhar por padrão** enquanto existir uma identidade de instalação compartilhada com o RustDesk OSS.

```sh
python3 scripts/audit_cognitiva_windows_identity.py --output dist/windows-identity-audit.json
```

Um retorno diferente de zero significa **distribuição bloqueada**. O relatório é estático e não substitui testes de coexistência. Para liberar o instalador, o desenvolvimento deverá separar de forma consistente os identificadores de executáveis, serviços, caminhos de configuração, registro, URLs e atualizador, sem renomear somente o arquivo final. A revisão deve incluir a cadeia completa de compilação e os scripts de desinstalação.

## Correção de atribuição e licença no MSI

- O preprocessor `res/msi/preprocess.py` deixou de substituir nomes dos autores, nome original do software ou URL de origem dentro de `Package/License.rtf`. A identidade comercial deve ser tratada separadamente da titularidade de direitos autorais.
- O MSI definitivo Cognitiva **não foi criado nem liberado**; permanecem pendentes a análise de GUIDs, assinaturas e interações com o RustDesk original.
- 2026-12-01: acrescentado bloqueio estático de coexistência e preservação explícita da licença original no gerador MSI.

## Estabilidade dos identificadores MSI

O gerador `res/msi/preprocess.py` passou a usar UUID v5 determinístico para os GUIDs dos componentes quando `--app-name` é diferente de `RustDesk`. O identificador combina nome comercial, caminho do componente WiX e GUID original. Antes disso, UUID v4 aleatório era gerado em cada execução, produzindo novas identidades a cada rebuild, o que pode prejudicar reparos e upgrades MSI.

Essa alteração **não** altera o `UpgradeCode` existente, nem resolve a coexistência por conta própria. A instalação definitiva requer configuração integrada de nome do executável, serviço, registro, diretório de dados e protocolos URI, com revisão de atualizações e desinstalação. Não produzir pacote instalável para clientes enquanto o bloqueio de auditoria permanecer.

- 2026-12-01: corrigida a geração de GUIDs dos componentes MSI personalizados para evitar valores aleatórios entre compilações e manter separação por produto.

## Correção de limpeza de processos no MSI

Anteriormente, a ação `TerminateBrokers.SetParam` do MSI apontava incondicionalmente para `RuntimeBroker_rustdesk.exe`, mesmo nas versões com outro nome comercial. O processador MSI agora define `BrokerExecutableStem` a partir do nome do produto, eliminando espaços/caracteres incompatíveis, e usa esse identificador na ação. Para o produto upstream `RustDesk`, o nome permanece `RuntimeBroker_rustdesk.exe`; para `Cognitiva Remote`, passa a `RuntimeBroker_cognitivaremote.exe`.

**Limitação:** essa mudança reduz a possibilidade de um instalador Cognitiva encerrar o broker do RustDesk original, mas não implementa um broker Cognitiva com esse nome e não libera o MSI para instalação. Ainda é necessária a adaptação coordenada dos executáveis, serviços, diretórios, protocolos e desinstalação.

- 2026-12-01: removido o alvo fixo `RuntimeBroker_rustdesk.exe` dos procedimentos MSI personalizados, utilizando um identificador de processo específico do produto.

## Proteção integrada ao pré-processamento MSI

A geração do MSI Cognitiva agora verifica a separação de identidades **antes** de alterar os arquivos WiX. `res/msi/preprocess.py` executa `scripts/verify_cognitiva_msi_safety.py` quando `--app-name` representa `Cognitiva Remote` ou `CognitivaRemote`. Se os identificadores ainda não estiverem separados, encerra com código de erro e não prepara o MSI. O produto upstream RustDesk e outras marcas mantêm o comportamento existente.

```sh
python3 scripts/verify_cognitiva_msi_safety.py
```

A inspeção confirmou que o núcleo ainda usa `crate::get_app_name()` para o dispatcher e registro do serviço, enquanto o MSI recebe um nome comercial configurado separadamente. Também existem referências legadas de registro (`IS1`) e scripts que pressupõem `rustdesk.exe`. Renomear só o executável ou a janela seria insuficiente e poderia afetar instalações existentes. O verificador é uma barreira estática conservadora; passar no verificador **não** comprova compatibilidade operacional ou permissão de distribuição.

- 2026-12-01: adicionado pré-flight obrigatório de identidade para a marca Cognitiva no processo de geração MSI, antes de qualquer mutação dos arquivos do instalador.

## Perfil de identidade Windows opcional (núcleo e runner)

Foi criada a feature Cargo `cognitiva-remote`, restrita ao Windows. Com a variável de ambiente `COGNITIVA_REMOTE_BUILD=1`, `build.py` inclui a feature Cargo e o CMake define o executável do runner como `CognitivaRemote.exe`. O núcleo define `APP_NAME=CognitivaRemote` antes da inicialização das configurações, preservando a possibilidade de o cliente personalizado assinado substituir o nome posteriormente. O nome exibido na janela permanece **Cognitiva Remote**.

No Windows, a resolução da instalação Cognitiva não consulta os atalhos legados de registro `IS1` do RustDesk. A identificação como cliente padrão (`is_custom_client` / `is_rustdesk`) foi adaptada para evitar tratar o fork como cliente personalizado.

O fluxo de compilação específico está limitado a um diretório de build, **sem empacotador de instalação**:

```powershell
$env:COGNITIVA_REMOTE_BUILD = "1"
python build.py --portable --flutter --skip-portable-pack
```

A presença dessa feature não significa que todos os utilitários e serviços auxiliares estejam isolados. A verificação do MSI permanece bloqueada por projeto, inclusive porque os scripts de distribuição, o broker e a cadeia de atualização ainda exigem auditoria. Não executar a instalação em produção nem distribuir esse build sem testes e revisão de segurança.

- 2026-12-01: implementado o perfil Windows `cognitiva-remote` opt-in, título nativo legível, executável de build próprio, proteção contra o empacotamento instalável e desativação de fallback de registro RustDesk neste perfil. **Nenhum build foi executado.**

## Isolamento do broker de privacidade Windows

O broker criado pelo modo de privacidade em `src/privacy_mode/win_topmost_window.rs` utilizava o nome fixo `RuntimeBroker_rustdesk.exe`. A feature Windows `cognitiva-remote` agora seleciona `RuntimeBroker_cognitivaremote.exe`, preservando `RuntimeBroker_rustdesk.exe` nos builds originais e clientes que não usam essa feature. As rotinas nativas existentes que referenciam `WIN_TOPMOST_INJECTED_PROCESS_EXE` passam a receber o nome correspondente ao perfil de compilação.

O script `scripts/verify_cognitiva_msi_safety.py` também confere a presença da identidade de broker específica e das declarações básicas da feature no núcleo e build. Esse verificador permanece **bloqueante** porque ainda existem dependências de serviço, registro, atualizador e empacotamento que precisam de separação e verificação real. A alteração não habilita nem automatiza acesso remoto, nem modifica os mecanismos de consentimento ou autorização.

- 2026-12-01: broker de privacidade Windows isolado por feature de compilação e auditoria estática ampliada; nenhuma compilação ou instalação executada.

## Isolamento do canal de atualização (Windows)

Foi detectado que `src/common.rs::do_check_software_update()` consultava o serviço de versões do RustDesk OSS e que `src/updater.rs::check_update()` poderia processar e executar o instalador retornado por esse fluxo. No perfil `cognitiva-remote`, para a identidade padrão `CognitivaRemote`, a consulta agora limpa o URL de atualização e retorna sem consultar o servidor upstream. O atualizador também retorna sem baixar ou executar instaladores do RustDesk.

Esse bloqueio vale tanto para verificações agendadas quanto para o caminho de solicitação manual que usa `check_update()`. A funcionalidade de atualização Cognitiva permanece **desabilitada** até existir canal específico, verificação criptográfica, assinatura e homologação. Clientes personalizados assinados, com nomes diferentes, preservam o fluxo existente. O verificador `scripts/verify_cognitiva_msi_safety.py` passa a exigir a presença dessas proteções.

- 2026-12-01: bloqueada a utilização do canal de atualização RustDesk upstream no runtime padrão Cognitiva Windows; nenhuma atualização, compilação ou teste foi executado nesta etapa.

## Proteção contra desinstalação de instalação não identificada

O código `src/platform/windows.rs::get_uninstall()` passou a exigir, no perfil `cognitiva-remote` com identidade `CognitivaRemote`, uma entrada de instalação própria com `InstallLocation`, um diretório cujo nome final seja `CognitivaRemote` e a presença de `CognitivaRemote.exe` nesse diretório. Na ausência de qualquer desses elementos, retorna erro sem gerar o script de desinstalação. O fluxo do RustDesk original permanece inalterado.

Esse é um bloqueio conservador específico do comando de desinstalação: **não** comprova propriedade de arquivos ou segurança completa do caminho, e outros fluxos administrativos e MSI ainda precisam de auditoria. `scripts/verify_cognitiva_msi_safety.py` verifica se a proteção permanece no código-fonte. O instalador Cognitiva continua bloqueado até a conclusão das demais dependências de serviço, configuração, registro e limpeza.

- 2026-12-01: implementada checagem de instalação própria antes de gerar comandos destrutivos de desinstalação no perfil Cognitiva; sem compilação ou homologação nesta etapa.

## Proteção do controle nativo de serviços Windows

O runner Windows trata comandos `--service-control` antes de carregar `librustdesk.dll`. No perfil de compilação `COGNITIVA_REMOTE_BUILD=1`, o CMake define `COGNITIVA_REMOTE_DISTRIBUTION=1` para o executável, habilitando uma restrição em `flutter/windows/runner/service_control.h`. Com essa restrição, comandos para criar, iniciar ou remover serviços são aceitos somente com o nome `CognitivaRemote`; comandos de criação também exigem que o executável informado termine em `CognitivaRemote.exe`. Tentativas de atuar sobre `RustDesk` ou outros serviços retornam `ERROR_ACCESS_DENIED` antes de chegar ao Service Control Manager.

A checagem utiliza **o perfil compilado**, e não a renomeação do arquivo executável, evitando ativação acidental por nome. As versões RustDesk ou clientes personalizados compilados sem a feature continuam com o comportamento anterior. O preflight de MSI verifica as definições do runner e a presença da restrição.

**Limitações:** não é um mecanismo de autenticação nem uma barreira contra usuários administradores do Windows; não comprova isolamento de todos os serviços e processos auxiliares. O instalador Cognitiva permanece bloqueado até revisão completa do MSI, identidade do núcleo, caminhos e homologação de coexistência.

- 2026-12-01: adicionada proteção nativa de escopo para criação e remoção de serviço no runner Cognitiva; compilação e testes Windows não executados.

## Identidade comercial separada da identidade técnica no MSI

O pré-processador `res/msi/preprocess.py` passou a aceitar `--display-name` sem alterar a identidade interna `--app-name`. O `Package/Package.wxs` usa `ProductDisplayName` para a identificação do pacote em **Programas e Recursos**, enquanto o executável, o serviço, as referências de registro e o `UpgradeCode` continuam baseados no nome técnico `Product`. O comportamento padrão de RustDesk e outras marcas não muda caso `--display-name` não seja fornecido.

A distribuição Cognitiva define as identidades esperadas como `--app-name CognitivaRemote`, nome comercial `Cognitiva Remote` e fabricante `Cognitiva Software`. O pré-processador rejeita configurações Cognitiva incoerentes, **antes de modificar os arquivos WiX**, e continua chamando o preflight bloqueante enquanto a coexistência não estiver pronta.

Exemplo de parâmetros para a futura etapa de empacotamento **após** a liberação do preflight:

```powershell
python preprocess.py --app-name CognitivaRemote --display-name "Cognitiva Remote" --manufacturer "Cognitiva Software" -d ../../rustdesk
```

O diretório `-d` do exemplo é o padrão da árvore de empacotamento upstream e não implica que uma distribuição compilada Cognitiva esteja presente nele. O MSI Cognitiva **não foi gerado** e não está liberado para distribuição; esse comando atualmente deverá ser interrompido pelo bloqueio preventivo. O verificador `scripts/verify_cognitiva_msi_safety.py` agora confere também as declarações de identidade comercial e técnica.

- 2026-12-01: separados nome técnico e nome comercial do MSI, com validação de fabricante Cognitiva, mantendo o bloqueio preventivo de instalação.

## MSI: ações compartilhadas de drivers e configuração global

A inspeção dos arquivos WiX identificou ações de instalação/desinstalação de **impressora remota**, remoção do **Amyuni IDD** e modificação da política global do Windows **SoftwareSASGeneration**. Essas ações podem afetar recursos utilizados por uma instalação RustDesk OSS existente.

Em `res/msi/Package/Components/RustDesk.wxs`, as ações `InstallPrinter`, `InstallPrinter.SetParam`, `UninstallPrinter`, `UninstallPrinter.SetParam`, `RemoveAmyuniIdd`, `RemoveAmyuniIdd.SetParam` e `AddRegSoftwareSASGeneration` receberam uma condição que as desativa quando o produto técnico é `CognitivaRemote`. Para `RustDesk` e outros produtos, foram preservadas as condições originais. O preflight `scripts/verify_cognitiva_msi_safety.py` verifica que todas continuam condicionadas.

**Restrição funcional:** o instalador Cognitiva não deverá instalar/remover esses drivers compartilhados nem alterar essa configuração SAS por esse fluxo. Funcionalidades dependentes deles precisarão de isolamento e homologação antes de serem ativadas. Ainda há outros procedimentos de instalação/desinstalação a revisar. O MSI continua **bloqueado para geração/distribuição**.

- 2026-12-01: desativadas no MSI Cognitiva as ações de driver compartilhado e alteração global de SAS; validação Windows não executada.

## MSI: GUIDs idempotentes e limpeza genérica desabilitada

A geração dos GUIDs WiX em `res/msi/preprocess.py` foi corrigida para obter UUID v5 a partir de **nome técnico do produto, caminho relativo do arquivo WiX e `Component Id`**. A implementação anterior utilizava o GUID presente no arquivo como entrada; na segunda execução, podia gerar outro GUID em cima do GUID já substituído. Agora a mesma combinação de produto e componente deve produzir a mesma identidade mesmo que o pré-processamento seja executado repetidas vezes. A separação de componentes entre produtos personalizados permanece.

A ação `RemoveRuntimeGeneratedFiles` e sua configuração `RemoveRuntimeGeneratedFiles.SetParam`, em `res/msi/Package/Components/RustDesk.wxs`, foram desabilitadas para `CognitivaRemote`. A rotina de limpeza genérica recursiva ainda não tem escopo de propriedade homologado para coexistência e não deve ser usada no instalador Cognitiva antes de revisão específica. As ações upstream de RustDesk e demais produtos mantêm suas condições originais.

O verificador `scripts/verify_cognitiva_msi_safety.py` exige a condição específica de proteção da limpeza e a derivação de GUID por identidade estável. **Esta é uma revisão de código-fonte, não uma validação de instalação ou um instalador liberado.** A remoção de arquivos residuais no produto Cognitiva ainda precisa de implementação de escopo estrito e validação no Windows.

- 2026-12-01: corrigida a não idempotência dos GUIDs WiX personalizados; desabilitada a ação genérica de limpeza de arquivos para o produto técnico CognitivaRemote; build e homologação não realizados.

## MSI: componentes gerados e migração do registro legado

O pré-processador ainda utilizava `uuid.uuid4()` para os componentes de arquivos gerados a partir do diretório de distribuição. Essa aleatoriedade invalidava a estabilidade dos identificadores em recompilações, mesmo depois da correção dos componentes declarados diretamente nos arquivos WiX. Agora esses componentes usam UUID v5 derivado do **nome técnico do produto** e do **caminho relativo do arquivo de distribuição**, independentemente da ordem em que os arquivos são enumerados.

Os componentes `Product.Registry.RemoveLegacyUninstall64` e `Product.Registry.RemoveLegacyUninstall32`, em `res/msi/Package/Components/Regs.wxs`, foram condicionados para não executar a exclusão de registros legados quando o produto é `CognitivaRemote`. Esse comportamento é deliberado: o instalador Cognitiva não deve assumir propriedade de entradas antigas ou de outra instalação. Para os produtos upstream, as condições anteriores permanecem válidas.

O preflight `scripts/verify_cognitiva_msi_safety.py` verifica a presença dessas condições e da geração estável de GUIDs. A alteração não confirma que todos os registros e arquivos residuais já estão isolados. O MSI permanece bloqueado para publicação e faltam a compilação Windows, a análise de atualização/desinstalação e a homologação de coexistência.

- 2026-12-01: GUIDs estáveis para componentes gerados dinamicamente e bloqueio de migração legada de registros de desinstalação para Cognitiva; sem compilação nem homologação.

## Diretórios auxiliares Windows por distribuição

A inspeção de `src/platform/windows.rs` encontrou dois caminhos ainda fixos do upstream no perfil de compilação Cognitiva:

- `portable_service_logon_helper_paths()`: o caminho de apoio ao serviço portátil usava `%LOCALAPPDATA%/rustdesk-sciter/rustdesk.exe`. O perfil `cognitiva-remote` agora utiliza `%LOCALAPPDATA%/cognitivaremote-sciter/CognitivaRemote.exe`.
- `get_custom_client_staging_dir()`: o diretório de preparação da atualização de cliente personalizado usava `RustDesk/RustDeskCustomClientStaging` sob a área pública. O perfil Cognitiva com a identidade padrão utiliza `CognitivaRemote/CognitivaRemoteCustomClientStaging`.

Essas escolhas se aplicam apenas quando a feature `cognitiva-remote` está ativa e o nome do runtime é `CognitivaRemote`. Builds RustDesk e clientes personalizados com nomes distintos permanecem com os caminhos originais. A separação ajuda a evitar escrita ou limpeza de arquivos auxiliares da instalação upstream, mas não representa isolamento comprovado de **todos** os caminhos de dados nem autoriza o instalador.

O preflight do MSI foi estendido para conferir essas declarações. O instalador continua bloqueado devido às pendências de identidade completa de serviços, registro, fluxos administrativos e homologação Windows. A verificação realizada nesta etapa foi de persistência de código no GitHub, sem compilação.

- 2026-12-01: separados os caminhos do auxiliar portátil e do staging público no perfil Windows Cognitiva, preservando o RustDesk upstream.

## Preflight MSI: validação das condições e repetição segura

A revisão encontrou uma falha na expressão regular usada para localizar os componentes de remoção legada do registro em `scripts/verify_cognitiva_msi_safety.py`: a expressão continha barras invertidas duplicadas para os delimitadores de palavra. O preflight agora localiza os componentes por `Id` e exige a condição explícita que exclui o produto `CognitivaRemote`. Para ações de limpeza e drivers compartilhados, também verifica o operador de desigualdade e o nome técnico, em vez de apenas procurar `$(var.Product)`.

Outro caso identificado foi a **segunda execução** do pré-processamento MSI. Os componentes de arquivos gerados automaticamente não possuem `Component Id` e são reconstruídos pela função `gen_auto_component()`. O código que reescreve GUIDs agora deixa intacta a região gerada entre os marcadores `AutoComonentStart` e `AutoComponentEnd`, tratando os componentes declarados manualmente antes e depois dessa região. Isso evita que uma segunda execução falhe ao tentar usar IDs inexistentes. O preflight exige a presença dessa separação.

Ainda não foi realizado build MSI nem homologação Windows; o preflight permanece bloqueante diante das demais pendências conhecidas. A inspeção do código-fonte não equivale a validar todos os caminhos de configuração em execução.

- 2026-12-01: corrigidas a leitura das condições de remoção legada, a validação explícita das exclusões Cognitiva e a repetição do pré-processamento com componentes gerados.

## Serviço Windows e registro de instalação: identidade comum

O núcleo Windows agora possui `COGNITIVA_SERVICE_NAME=CognitivaRemote` sob a feature `cognitiva-remote` e uma função `windows_service_name()`. A função é usada pelo dispatcher, pelo registro do manipulador de eventos, pela consulta ao estado do serviço e pelos procedimentos nativos e legados de criação/remoção do serviço. Outros nomes personalizados continuam usando a identidade própria, sem impor o nome Cognitiva a distribuições upstream.

O MSI recebe a definição `COGNITIVA_SERVICE_NAME` a partir de `--app-name` em `res/msi/preprocess.py`. As ações WiX de criar/iniciar, parar/excluir e consultar o serviço passam a usar a mesma definição, evitando que o nome comercial exibido no pacote seja interpretado como o nome do serviço.

No mesmo perfil, a constante `COGNITIVA_REGISTRY_ROOT` aponta para `Software\\CognitivaRemote\\InstallState\\CognitivaRemote`, utilizada pela consulta de registro da instalação. A entrada correspondente do MSI continua derivada de `$(var.Product)`, cujo valor técnico validado para Cognitiva é `CognitivaRemote`.

A auditoria estática `scripts/verify_cognitiva_msi_safety.py` confere a concordância explícita das definições entre núcleo e WiX. Os demais bloqueios de empacotamento continuam ativos: **não foi compilado, gerado ou homologado um instalador Cognitiva.**

- 2026-12-01: sincronizadas as identidades técnicas de serviço e registro entre Rust Windows e MSI e reforçado o preflight para detectar divergências.

## EXE Windows: primeira instalação e impressora compartilhada

A revisão de `src/platform/windows.rs::install_me()` detectou que o instalador EXE sempre chamava `get_uninstall(false, false)`, embora a proteção de desinstalação Cognitiva exigisse uma entrada de instalação própria. Em uma máquina sem Cognitiva instalada, isso impediria até a preparação da primeira instalação. A rotina agora utiliza um comando de desinstalação vazio quando o perfil `cognitiva-remote` com identidade `CognitivaRemote` não encontra `InstallLocation` próprio; em atualizações de instalação já registrada, permanece a validação conservadora da remoção existente. O código upstream e demais identidades preservam o fluxo anterior.

Também foi encontrada uma operação independente do MSI: o instalador EXE invocava `--install-remote-printer` ou `--uninstall-remote-printer` conforme opções e versão do Windows. Essa manipulação do driver compartilhado foi desativada para a distribuição padrão `CognitivaRemote`; outras identidades preservam o comportamento prévio. O preflight foi ampliado para conferir a presença dessas proteções no código.

**Limites:** as alterações não liberam o instalador, não provam isolamento de arquivos/diretórios nem impedem outros procedimentos administrativos de instalar/remover drivers. Ainda faltam a revisão global dos pontos de entrada, a conclusão do empacotamento e a homologação no Windows. Nenhum build ou teste de execução foi realizado.

- 2026-12-01: corrigida a preparação da primeira instalação EXE e bloqueada a manipulação do driver de impressora compartilhado pelo instalador padrão Cognitiva.

## Windows: isolamento das operações administrativas de drivers

A revisão dos pontos de entrada de `src/core_main.rs` identificou comandos executáveis diretamente, sem passar pelas ações de empacotamento MSI: `--install-idd`, `--uninstall-amyuni-idd`, `--install-remote-printer` e `--uninstall-remote-printer`. A distribuição compilada com `cognitiva-remote` e identidade `CognitivaRemote` agora recusa esses quatro comandos, registra um aviso e retorna sem modificar os recursos compartilhados. Outros produtos e identidades mantêm o fluxo original.

Também foram corrigidos os caminhos do instalador EXE em `src/platform/windows.rs`: `get_after_install()` não emite o comando persistente que configura `SoftwareSASGeneration` no perfil Cognitiva; `get_uninstall()` não gera comandos para remoção da impressora remota nem do Amyuni IDD nesse perfil; e o fluxo de atualização `update_me()` não gera comandos de reinstalação/remoção da impressora compartilhada. Isso complementa os bloqueios já implementados no MSI e na preparação da primeira instalação EXE.

A verificação estática `scripts/verify_cognitiva_msi_safety.py` foi estendida para exigir a presença dessas proteções. Essas mudanças **não implementam drivers Cognitiva próprios**, nem substituem auditoria dos demais pontos de entrada; uma ação operacional que dependa desses drivers pode permanecer indisponível até que seja implementado isolamento apropriado. A rotina `send_sas()`, que pode alterar temporariamente a política global durante uma solicitação operacional, permanece para análise específica. O bloqueio de publicação/instalação definitiva continua ativo.

- 2026-12-01: bloqueados quatro comandos administrativos de drivers compartilhados e removidas do perfil Cognitiva as ações persistentes de SAS e os comandos de drivers nos fluxos EXE de instalação, atualização e desinstalação; sem compilação ou homologação.

## Windows: SAS sem alteração de política e proteção de certificados

A rotina operacional `send_sas()` em `src/platform/windows.rs` tinha permissão para alterar temporariamente a política global `SoftwareSASGeneration`, inclusive quando seu valor era ausente ou não permitia o envio por serviços. O perfil `cognitiva-remote` com identidade `CognitivaRemote` agora apenas **consulta** a política atual com `KEY_READ` e chama `SendSAS(FALSE)` somente se o valor já permitir serviços (1 ou 3). Nos demais casos, registra o impedimento e retorna sem alterar o Registro do Windows. O fluxo upstream mantém o comportamento anterior.

Também foi protegido `uninstall_cert()`, que invoca uma API nativa responsável por excluir certificados de teste identificados como RustDesk. Quando a execução pertence à distribuição Cognitiva, a função registra um aviso e não aciona a remoção. Isso também cobre o comando administrativo `--uninstall-cert` e o comando de limpeza emitido durante a desinstalação EXE.

A verificação preventiva `scripts/verify_cognitiva_msi_safety.py` passou a exigir as duas restrições. **Limitação:** a disponibilidade efetiva de SAS continua dependente da política configurada pelo administrador do Windows e dos controles de segurança do sistema; não é realizado qualquer contorno. Certificados exclusivos Cognitiva ainda requerem implementação de ciclo de vida próprio. MSI/EXE definitivos permanecem bloqueados e não foram compilados ou homologados.

- 2026-12-01: isolado o envio de SAS por política preexistente e bloqueada a exclusão dos certificados de teste RustDesk no perfil Cognitiva.

## Windows: validação comum de propriedade antes de ações administrativas

A proteção de desinstalação estava concentrada em `get_uninstall()`, mas `run_before_uninstall()` e `update_me()` geravam ou executavam comandos sobre serviço e arquivos sem exigir a mesma validação. Em `src/platform/windows.rs`, a checagem foi centralizada em `verify_cognitiva_own_installation()` (somente com a feature `cognitiva-remote` e nome técnico `CognitivaRemote`). A função exige `InstallLocation` registrado na instalação do próprio produto, diretório final denominado `CognitivaRemote` e a existência de `CognitivaRemote.exe` nesse diretório. Para outras identidades, preserva-se o caminho anterior.

Os pontos `get_uninstall()`, `run_before_uninstall()` e `update_me()` agora consultam essa função antes da preparação de comandos destrutivos. As entradas independentes `install_service()` e `uninstall_service()` também recusam a ação sem a instalação própria registrada. A primeira instalação EXE continua podendo avançar sem desinstalar uma versão Cognitiva inexistente, conforme proteção anterior.

O preflight `scripts/verify_cognitiva_msi_safety.py` inspeciona a presença dessas chamadas nos cinco pontos. **Limite de segurança:** checar nomes e presença de arquivos não comprova a posse criptográfica, não elimina riscos de substituição de caminhos por junções/reparse points e não equivale à homologação de instalação/desinstalação. O instalador permanece bloqueado e não foi compilado.

- 2026-12-01: centralizada a validação da instalação Cognitiva e aplicada às operações de atualização, pré-desinstalação, remoção e instalação de serviço.

## Windows: rejeição de redirecionamentos no diretório de instalação

A função `verify_cognitiva_own_installation()` foi reforçada para não confiar apenas no nome final do diretório e na presença do executável. Ela agora exige caminho absoluto sem componentes relativos `.` ou `..`, verifica o registro de instalação próprio e rejeita pontos de nova análise (*reparse points*, incluindo redirecionamentos por junção/symlink) em cada ancestral do diretório. A verificação do executável `CognitivaRemote.exe` passou a utilizar `symlink_metadata` e a recusar um executável redirecionado.

As verificações são executadas antes da preparação das ações administrativas já protegidas: atualização, pré-desinstalação, desinstalação e gestão do serviço. Em caso de falha de leitura de metadados, a operação não continua. O preflight estático do MSI exige a presença desses controles.

**Limite importante:** essa validação de caminhos é uma defesa preventiva, mas não elimina uma corrida de troca de diretório entre a verificação e comandos posteriores (`TOCTOU`). É necessária uma revisão do fluxo de exclusão por handles e a homologação Windows para comprovar a segurança da remoção. Nenhum instalador foi liberado, compilado ou testado nesta etapa.

- 2026-12-01: adicionada rejeição de caminhos não absolutos, componentes relativos e reparse points antes das ações administrativas Cognitiva.

## EXE Windows: desinstalação sem exclusão recursiva insegura

O procedimento `get_uninstall()` utilizava `rd /s /q` para excluir a árvore de instalação e o diretório de atalhos do Menu Iniciar. A validação anterior de `InstallLocation`, reparse points e executável não elimina a possibilidade de substituição do diretório entre a checagem e a execução do script (TOCTOU), especialmente porque a exclusão ocorre posteriormente por `cmd.exe`.

Para o perfil compilado `cognitiva-remote`, quando a identidade é `CognitivaRemote`, o script **não emite mais a exclusão recursiva dessas duas árvores**. Em vez disso, registra um aviso e preserva os arquivos para uma rotina futura de limpeza que verifique propriedade e trabalhe com referências de diretório seguras. A remoção de registros, serviço e atalhos específicos do produto segue o fluxo previsto; o RustDesk upstream e demais identidades conservam o comportamento anterior.

**Consequência funcional conhecida:** a desinstalação EXE Cognitiva pode deixar o executável e outros arquivos residuais no disco. A limpeza automática completa não está implementada, e não se deve interpretar a remoção do registro como prova da exclusão desses arquivos. O verificador `scripts/verify_cognitiva_msi_safety.py` exige a manutenção desse bloqueio. A compilação, testes de execução e homologação permanecem pendentes.

- 2026-12-01: desabilitada a exclusão recursiva via `rd /s /q` dos diretórios de instalação e Menu Iniciar no desinstalador EXE Cognitiva, preservando o upstream.

## Windows EXE: inventário não destrutivo dos arquivos residuais

O instalador EXE ainda utiliza `XCOPY` para copiar o conteúdo completo da distribuição, sem um manifesto que identifique individualmente os arquivos pertencentes ao Cognitiva Remote. Por isso, o desinstalador não deve apagar automaticamente todo o conteúdo do diretório apenas por encontrar o executável próprio.

Foi implementada a função `inventory_cognitiva_residual_files()` em `src/platform/windows.rs` para o perfil `cognitiva-remote`. Antes de preparar a desinstalação EXE, ela valida o registro e o diretório da instalação própria, enumera os arquivos e subdiretórios, verifica metadados sem seguir links, rejeita reparse points e tipos de entrada não suportados e limita a 100.000 o número de entradas inspecionadas. A função registra apenas a quantidade de entradas residuais; **não apaga arquivos** e não toma a presença deles como evidência de propriedade. Em caso de erro de leitura ou de uma entrada redirecionada, impede a preparação do script.

O preflight foi atualizado para exigir essa auditoria não destrutiva. A próxima implementação deverá registrar a posse dos arquivos no momento da instalação e associá-la a uma rotina de exclusão segura; a limpeza integral do produto ainda não está concluída. O inventário também não elimina condições de corrida posteriores ao percurso, razão pela qual a exclusão recursiva continua desabilitada.

- 2026-12-01: implementado inventário conservador dos arquivos residuais do EXE, com limite de entradas e rejeição de redirecionamentos; compilação e homologação continuam pendentes.

## Manifesto de origem dos arquivos do instalador EXE

Foi adicionado `src/platform/windows/ownership_manifest.rs` com a rotina `build_source_manifest()`, compilada somente para o perfil `cognitiva-remote`. A função percorre o diretório da distribuição antes da instalação, sem seguir redirecionamentos, e gera um documento JSON com `schema_version=1`, produto `CognitivaRemote`, tipo `source-payload-snapshot`, quantidade de arquivos, total de bytes e, para cada arquivo, caminho relativo, tamanho e SHA-256. O algoritmo impõe limite de 100.000 arquivos e 20 GiB de conteúdo, recusa entradas não regulares e não aceita que o pacote forneça seu próprio manifesto.

A função `install_me()`, em `src/platform/windows.rs`, utiliza o mecanismo já existente de `ProtectedInstallFile` e `InstallCommands` para preparar o manifesto antes da elevação e copiar o arquivo `.cognitivaremote-install-manifest.json` para o diretório de instalação depois de `XCOPY` e antes da criação da entrada administrativa da aplicação. Se a cópia do manifesto falhar, o script interrompe a sequência. Outras identidades não passam a gerar ou instalar esse manifesto.

**O que este manifesto comprova:** apenas quais arquivos foram lidos no diretório de origem no momento da preparação do EXE. Ele **não é comprovante de propriedade** dos arquivos já presentes no destino, nem atesta que todos os arquivos foram copiados ou que os hashes permaneceram iguais. Arquivos preexistentes, mudanças entre a geração e a cópia, atualizações subsequentes e manipulação local continuam sendo possibilidades. O fluxo `update_me()` ainda não atualiza o manifesto. Portanto, a exclusão automática e recursiva permanece desabilitada e a inspeção de resíduos não utiliza o manifesto como permissão para apagar arquivos.

**Próxima pendência de codificação:** verificação dos arquivos efetivamente instalados, persistência de um registro de versão/atualização e rotina segura de limpeza por arquivo baseada em propriedade comprovada, preferencialmente com handles e validações resistentes a corridas de substituição. Nenhum instalador foi compilado, executado, homologado ou liberado nesta etapa.

- 2026-12-01: integrado um manifesto JSON SHA-256 da origem do pacote ao handoff protegido do EXE Cognitiva, ainda sem limpeza automática.

## Windows EXE: conferência SHA-256 dos arquivos instalados

Foi implementada uma verificação não destrutiva `verify_installed_payload()` no módulo `src/platform/windows/ownership_manifest.rs`. A função lê o manifesto JSON do diretório instalado, valida seu esquema, identidade técnica e contagens, rejeita caminhos duplicados, absolutos ou inseguros e compara tamanho e SHA-256 de cada arquivo da distribuição com o conteúdo efetivamente encontrado no destino. A inspeção utiliza `symlink_metadata` e recusa pontos de nova análise em componentes e ancestrais dos caminhos. São aplicados limites de quantidade e tamanho total.

Em `install_me()`, a verificação é executada depois do retorno bem-sucedido do instalador EXE e antes de informar sucesso à rotina chamadora. Uma divergência de conteúdo passa a causar erro de instalação. **Esse erro não significa rollback automático:** o script já pode ter copiado arquivos ou registrado serviços antes da verificação. A comparação é de leitura e não autoriza nenhuma exclusão automática.

Limitações conhecidas: o manifesto é um retrato da **origem**, não um atestado independente de quem é proprietário do destino; o instalador ainda utiliza `XCOPY`, e o fluxo de atualização `update_me()` ainda precisa atualizar o manifesto para a nova versão. A verificação também não elimina substituições concorrentes após a leitura (TOCTOU). A exclusão recursiva dos diretórios Cognitiva continua desabilitada. O preflight estático foi reforçado; não foram executados build, testes Windows ou homologação.

- 2026-12-01: adicionada conferência pós-instalação de arquivos, tamanhos e hashes SHA-256, sem exclusão nem rollback automático.

## Windows EXE: atualização do manifesto SHA-256

O procedimento `update_me()` agora prepara um novo manifesto do diretório de origem do atualizador por meio de `ownership_manifest::build_source_manifest()` e o entrega ao script elevado como `ProtectedInstallFile`. Para o perfil `CognitivaRemote`, o script copia primeiro os arquivos da nova versão, realiza a renomeação de executável prevista no fluxo e instala o manifesto atualizado antes de gravar os metadados de versão no Registro.

Depois do retorno do script, `verify_installed_payload()` compara os arquivos de destino com o novo manifesto e informa a quantidade de arquivos e bytes verificados. Falhas na conferência são retornadas como erros, não como atualização concluída. O modo de atualização EXE Cognitiva exige `is_msi_installed() == Ok(false)` para não sobrepor o controle de componentes de uma instalação MSI. O comportamento original de outras distribuições permanece.

**Limitações e pendências:** a criação do manifesto exige uma distribuição de origem válida e sem um manifesto já incorporado; uma execução cujo diretório não cumpra esse requisito é recusada. A operação continua usando `XCOPY`, não há rollback automático quando uma cópia ou conferência falha e a verificação posterior não demonstra propriedade dos arquivos instalados. Não foram implementados remoção automática de arquivos residuais, restauração transacional ou homologação de atualizações MSI. O instalador final continua bloqueado. Nenhuma compilação ou execução de testes foi realizada.

- 2026-12-01: integrada a renovação do manifesto no atualizador EXE Cognitiva, com conferência pós-atualização e separação explícita de instalação MSI.

## Windows EXE: falha fechada nas cópias e registro de versão após verificação

O caminho `copy_exe_cmd()` utilizava `XCOPY /C`, que permite continuar mesmo após erros de cópia, e não examinava o resultado da cópia do executável broker. No perfil `cognitiva-remote` com identidade `CognitivaRemote`, a sequência agora remove `/C` e interrompe o script em caso de erro no `XCOPY` (código 21), na cópia do broker (22) e na renomeação do executável (23). O comportamento dos clientes upstream permanece inalterado.

Também foi corrigida a ordem dos metadados na atualização EXE. `update_me()` prepara uma primeira execução elevada para substituir os arquivos e o manifesto, mas **não grava ainda a nova versão no Registro**. Somente depois do retorno bem-sucedido e da conferência SHA-256 `verify_installed_payload()` a atualização executa um segundo handoff elevado para gravar os metadados de versão. Cada comando `reg add` desse segundo handoff retorna erro (código 25) se falhar. A interface já distinguia o resultado `Err` de `Ok`, portanto a atualização não deve ser apresentada como concluída quando uma dessas verificações retorna erro. O preflight estático exige as novas proteções e a ordem correta.

**Limitações:** persistem riscos de instalação parcialmente modificada, sem rollback transacional, e uma segunda elevação é necessária para concluir os metadados. O manifesto continua sendo uma descrição da origem, não prova independente de propriedade dos arquivos instalados. A limpeza recursiva continua desativada para Cognitiva. A segurança final depende de compilação, execução e homologação futuras; nenhum desses procedimentos foi realizado nesta etapa.

- 2026-12-01: adicionadas checagens de falha nas cópias e renomeação de arquivos EXE Cognitiva; o Registro só recebe a versão nova após a verificação do manifesto.

## Windows EXE: estado persistente de atualização interrompida

O atualizador EXE Cognitiva agora registra `UpdatePending=1` na chave de instalação própria antes de interromper serviços e iniciar a cópia de arquivos. A falha na gravação desse estado aborta a operação (código 26). Se a cópia de arquivos, a renomeação do executável, o manifesto SHA-256 ou o segundo handoff elevado falhar, o marcador permanece para diagnóstico. Em uma nova tentativa, `update_me()` registra um aviso de atualização anterior incompleta e prossegue somente pelo fluxo de atualização novamente verificado.

Após a conferência SHA-256 do destino, o segundo handoff grava os metadados da versão e remove `UpdatePending`. Uma falha na exclusão do marcador também é tratada como erro (código 27). Esses comandos se aplicam exclusivamente à identidade `CognitivaRemote` com a feature `cognitiva-remote`; RustDesk OSS e outras identidades mantêm seu comportamento original.

**Limites:** o marcador é somente um indicador administrativo de estado incompleto, não um backup, rollback, assinatura criptográfica ou recuperação automática do conteúdo anterior. Operações parciais ainda podem deixar versões misturadas ou serviços parados. O fluxo de recuperação disponível nesta fase é tentar novamente a atualização com um pacote válido e conferir o resultado; não se declara uma atualização concluída enquanto `UpdatePending` não for removido. A compilação e os testes Windows permanecem adiados e o instalador não está liberado.

- 2026-12-01: implementado marcador persistente `UpdatePending` na chave Cognitiva, com gravação prévia à atualização e limpeza após integridade e metadados confirmados.

## Windows EXE: diagnóstico de atualização incompleta na inicialização

O `bootstrap()` da distribuição `cognitiva-remote` agora chama `inspect_cognitiva_pending_update()`. A rotina somente consulta a chave de instalação específica de `CognitivaRemote`. Sem o marcador `UpdatePending`, não executa inventário adicional. Quando o valor é `1`, registra um aviso, valida o registro e o caminho da instalação e tenta comparar o manifesto SHA-256 com os arquivos instalados. Se a comparação passar, informa que os arquivos atuais são consistentes, mas os metadados da atualização ainda não foram confirmados. Se falhar, registra que o estado do pacote não foi validado. Outros valores não vazios são tratados como estado desconhecido, para revisão administrativa.

A inspeção **não apaga, substitui, reinicia serviços, atualiza metadados nem remove o marcador**. Não equipara integridade atual à conclusão da atualização. Uma nova tentativa em `update_me()` aceita somente o valor ausente ou `1`; valores inesperados bloqueiam a atualização antes dos comandos de alteração do sistema. O comportamento de RustDesk OSS e de outras identidades permanece inalterado.

**Pendências:** o diagnóstico é registrado em logs, não representa recuperação automática nem rollback. Quando há arquivos inconsistentes, a reparação exige uma atualização controlada com origem válida e homologada. A verificação poderá ser custosa em pacotes grandes, pois calcula hashes durante inicializações com atualização pendente. É necessário validar comportamento, permissões, desempenho e comunicação ao usuário durante homologação. Nenhum build ou teste Windows foi executado nesta etapa.

- 2026-12-01: incluído diagnóstico somente de leitura de `UpdatePending` na inicialização e recusa de valores persistentes inesperados durante novas tentativas de atualização.

## Windows EXE: recuperação controlada e normalização do executável no manifesto

Ao revisar a recuperação por nova tentativa, foi identificada uma incompatibilidade entre o manifesto e o instalador EXE: `rename_exe_cmd()` pode renomear o executável da distribuição de origem para `CognitivaRemote.exe`, mas o manifesto era gerado com o nome da origem. Por isso, a conferência pós-instalação ou pós-atualização poderia falhar mesmo quando o executável foi copiado e renomeado corretamente.

A geração `build_source_manifest(source_dir, source_exe)` agora exige que o executável de origem seja um arquivo regular, sem redirecionamento, situado diretamente no diretório de origem do pacote. Se o nome de origem for diferente de `CognitivaRemote.exe`, o registro correspondente no manifesto utiliza o nome **de destino**. Colisões de caminhos resultantes, inclusive apenas por diferenças de maiúsculas/minúsculas, bloqueiam a preparação do manifesto antes da atualização. Ambos os caminhos `install_me()` e `update_me()` fornecem explicitamente o executável de origem. Os hashes são calculados a partir dos bytes reais desse arquivo.

A correção viabiliza uma nova tentativa de atualização com pacote corretamente identificado sem desabilitar `UpdatePending`, sem ignorar falhas de integridade e sem modificar o RustDesk OSS. **Não foi implementado rollback nem exclusão de resíduos nesta etapa.** Uma atualização parcial exige nova tentativa com pacote válido e supervisão; o marcador só é removido depois das verificações e da gravação da versão. O preflight estático foi atualizado, mas compilação e homologação Windows permanecem pendentes.

- 2026-12-01: corrigido o mapeamento do executável renomeado no manifesto da instalação/atualização Cognitiva, com rejeição de colisões de caminhos antes da execução.

## Windows EXE: pré-verificação de conflitos no destino da atualização

A atualização EXE Cognitiva passou a chamar `ownership_manifest::preflight_update_destination()` **antes de preparar o handoff elevado**. O procedimento recebe o novo manifesto de origem, valida sua identidade, contagem e caminhos relativos, inspeciona o diretório da instalação existente e todos os componentes de caminho dos arquivos previstos. Ele recusa pontos de nova análise (*reparse points*), arquivos comuns onde deveria haver diretórios, diretórios onde deveria haver arquivos e entradas de manifesto duplicadas ou inseguras.

A inspeção é estritamente de leitura: não cria arquivos, não remove conteúdo existente, não altera serviços e não modifica registros. Um alvo ainda inexistente pode ser criado posteriormente pelo instalador; o pré-verificador não interpreta isso como autorização de propriedade. O manifesto existente deve ser um arquivo regular. Quando a verificação encontra um conflito, `update_me()` retorna erro **antes de parar o serviço ou marcar `UpdatePending`**.

**Limite de segurança:** essa análise é preventiva, mas não impede que outro processo substitua um diretório depois da inspeção e antes do `XCOPY` (TOCTOU). Não há rollback transacional nem limpeza automática. O fluxo de recuperação de atualizações incompletas ainda exige pacote de origem válido; os mecanismos de proteção por handles e a homologação Windows permanecem pendentes. Nenhuma compilação ou execução de testes foi realizada.

- 2026-12-01: adicionada validação não destrutiva de conflitos e redirecionamentos no destino antes da atualização EXE Cognitiva.

## Windows EXE: proteção dos destinos auxiliares durante atualização

A revisão do `copy_exe_cmd()` identificou dois destinos de gravação que não eram inspecionados pelo manifesto normalizado: o executável de origem, gravado inicialmente sob seu nome original pelo `XCOPY` e depois renomeado, e o arquivo broker copiado separadamente do Windows para o diretório da aplicação.

Foi incluída `preflight_update_auxiliary_destinations()` em `src/platform/windows/ownership_manifest.rs`. Antes de preparar o script elevado, `update_me()` verifica ambos os destinos, seus ancestrais, possíveis reparse points, conflitos entre arquivo e diretório e nomes auxiliares inválidos ou coincidentes. Esta função não lê conteúdo sensível nem modifica arquivos. A verificação anterior dos arquivos relacionados ao manifesto continua ativa. O preflight estático foi reforçado para exigir a presença e a chamada dessa proteção.

**Limite:** por ser uma inspeção antes do handoff, ainda não elimina uma substituição concorrente dos caminhos após a checagem (TOCTOU). A cópia continua por `XCOPY` e `copy`; uma proteção completa exigirá uma estratégia de escrita vinculada a handles seguros e validação do destino no próprio processo elevado. Não há rollback automático nem liberação do instalador. Compilação, execução e homologação permanecem pendentes.

- 2026-12-01: adicionada verificação não destrutiva dos destinos intermediários de EXE e broker antes da elevação do atualizador Cognitiva.

## Windows EXE: preservação da interface antes da elevação na atualização

A revisão do fluxo `update_me()` constatou que a integração do manifesto de atualização, sua validação de destinos, o registro `UpdatePending`, a conferência pós-atualização e a atualização posterior dos metadados já existiam na branch. A lacuna corrigida nesta etapa foi a interrupção prematura de processos da interface: chamadas Rust a `kill_process_by_pids()` podiam encerrar janelas antes do preparo completo do manifesto e da aprovação de elevação pelo UAC.

Agora, no perfil `cognitiva-remote` com identidade `CognitivaRemote`, as chamadas Rust de encerramento antecipado são ignoradas. O comando `taskkill` permanece no script de atualização elevado, depois da preparação protegida do manifesto e após a elevação. O RustDesk original mantém sua sequência anterior. O preflight estático em `scripts/verify_cognitiva_msi_safety.py` exige essa ordem.

Limitações: ainda há possível interrupção caso o script elevado inicie e uma etapa de cópia falhe, sem rollback transacional; a existência do manifesto não autoriza exclusão e verificações prévias de caminhos não eliminam ataques de substituição concorrente (TOCTOU). Nenhum build, teste de execução, homologação ou publicação foi realizado nesta alteração.

- 2026-12-01: atualização Cognitiva adia o encerramento dos processos da interface até o script elevado, protegendo contra falha prévia ou cancelamento do UAC.

## Windows EXE: reinicialização controlada após atualização verificada

A atualização Cognitiva já registrava `UpdatePending=1`, copiava o manifesto e verificava hashes antes de confirmar a versão. Entretanto, o serviço era reiniciado pelo primeiro script elevado, ainda antes da conferência do pacote instalado; além disso, a guarda de restauração das janelas podia executar mesmo em erro. A alteração atual separa a reinicialização da Cognitiva do caminho original RustDesk:

- O primeiro handoff elevado encerra processos e substitui arquivos, mas **não reinicia o serviço Cognitiva**.
- O código verifica o novo pacote instalado com `verify_installed_payload()`; uma falha mantém `UpdatePending=1` e retorna erro.
- O segundo handoff elevado atualiza a versão com verificação de erros, reinicia o serviço **somente se ele estava ativo antes da atualização** e, se o reinício for bem-sucedido, remove `UpdatePending`. Falha no reinício mantém o marcador e interrompe a conclusão.
- A guarda de restauração das janelas Cognitiva só permite relançá-las depois que o segundo handoff retorna com sucesso. Para RustDesk original, o fluxo de restauração permanece inalterado.

O preflight estático passa a exigir essa sequência. Não há rollback transacional: arquivos já copiados podem permanecer parcialmente alterados e exigirão uma nova atualização verificada ou procedimento de recuperação manual. Além disso, continua pendente uma mitigação baseada em handles contra substituições concorrentes de diretórios e arquivos (TOCTOU). Não foram executados compilação, testes Windows nem homologação nesta etapa.

- 2026-12-01: reinício do serviço e recuperação de sessões Cognitiva condicionados à conferência SHA-256, gravação de metadados e conclusão do marcador de atualização.

## Windows EXE: diagnóstico não destrutivo de cópias interrompidas

O módulo `src/platform/windows/ownership_manifest.rs` recebeu `diagnose_partial_update()` e o resumo `RecoveryDiagnosis`. Quando o marcador de Registro próprio `UpdatePending=1` está presente e a verificação completa de integridade encontra uma divergência, a rotina de inicialização `inspect_cognitiva_pending_update()` realiza uma inspeção adicional **somente de leitura** do manifesto instalado e de seus arquivos.

O diagnóstico apresenta apenas totais de arquivos esperados, verificados, ausentes, divergentes (tipo, tamanho ou SHA-256) e ilegíveis por permissão. São exigidos esquema e identidade do manifesto, caminhos relativos seguros e únicos, limites de 100 mil arquivos e 20 GiB e rejeição de pontos de nova análise nos caminhos. Manifestos ausentes, malformados ou entradas redirecionadas interrompem a análise; o log informa que o diagnóstico foi recusado. Não são apagados arquivos nem modificado o Registro, serviço ou estado do atualizador.

**Recuperação:** a ferramenta já permite uma nova tentativa de atualização com pacote verificado mantendo `UpdatePending=1`; a inspeção fornece subsídios para identificar cópia parcial, mas **não implementa restauração automática ou rollback**. O manifesto de origem não prova propriedade de arquivos residuais, e verificações por caminho não impedem corridas de substituição (TOCTOU). Os logs não equivalem a homologação. Compilação, testes e homologação continuam pendentes.

- 2026-12-01: diagnóstico limitado e somente de leitura de conteúdo parcial, acionado na inicialização de atualizações incompletas.

## Windows EXE: retomada limitada da instalação anterior após falha da cópia

A etapa de recuperação adicionou `verified_installed_baseline_digest()` ao módulo `src/platform/windows/ownership_manifest.rs`. A função só gera um identificador SHA-256 do manifesto depois de conferir todos os arquivos de destino contra seus tamanhos e hashes. Antes de uma atualização Cognitiva que não tem `UpdatePending`, `update_me()` tenta registrar esse identificador da instalação íntegra. Instalações legadas sem manifesto válido ainda podem receber atualização, mas **não qualificam** para retomada automática em caso de falha.

Se a primeira execução elevada falhar, inclusive por divergência na conferência SHA-256 pós-cópia, a rotina verifica novamente todos os arquivos instalados e exige que o manifesto ainda tenha o mesmo digest de antes. **Somente se toda a instalação anterior permanecer idêntica**, tenta reativar o serviço Cognitiva que estava ativo antes; a guarda da interface pode então restaurar as sessões anteriores. Uma falha de serviço ou uma diferença de conteúdo bloqueia a retomada automática. O erro original continua sendo retornado, e `UpdatePending` não é apagado nessa recuperação limitada.

Esta implementação **não restaura arquivos alterados** e **não é rollback transacional**. Também não resolve a interrupção durante a segunda etapa de gravação de metadados nem substituições concorrentes de caminhos (TOCTOU). A possibilidade de recuperação só existe se o pacote antigo estiver completamente íntegro; para uma instalação parcialmente substituída, é necessária uma atualização de reparação verificada. A auditoria estática foi atualizada; compilação, testes no Windows e homologação permanecem pendentes.

- 2026-12-01: introduzida a verificação da linha de base anterior e a retomada restrita do serviço após falha, sem autorizar exclusões nem limpar o marcador de atualização.

## Windows EXE: referência persistente da instalação anterior após interrupção

Na atualização EXE da identidade `CognitivaRemote`, quando a instalação existente está íntegra e não há transação anterior marcada como pendente, `update_me()` agora registra o SHA-256 de seu manifesto previamente verificado no valor `UpdatePreviousManifestSha256` da chave administrativa **própria** antes de gravar `UpdatePending=1` e antes da substituição dos arquivos. Uma nova tentativa com `UpdatePending=1` **não sobrescreve** essa referência: a versão anterior não pode ser confundida com um diretório parcialmente atualizado. Caso não exista linha de base válida no começo de uma nova transação, não é registrada uma referência fictícia.

Na inicialização, `inspect_cognitiva_pending_update()` consulta a referência persistida, valida seu formato e compara o identificador ao manifesto e a **todos os arquivos ainda instalados**, usando `verified_installed_baseline_digest()`. O resultado é apenas diagnóstico em log: distingue um conteúdo que ainda corresponde exatamente à linha de base anterior de uma instalação alterada, inconsistente ou não verificável. O fluxo não exclui arquivos, não altera o registro, não reinicia serviços e não considera a atualização concluída. Após sucesso na atualização e confirmação de `UpdatePending`, a referência anterior é descartada como metadado obsoleto.

A funcionalidade não constitui rollback: se a cópia tiver sobrescrito arquivos, o SHA-256 antigo não recupera seu conteúdo. Uma recuperação transacional completa exigirá cópias verificadas e protegidas dos arquivos, política de posse e substituição segura no Windows, com prevenção de corridas de caminhos (TOCTOU). Não houve compilação, execução de verificações estáticas, testes Windows ou homologação nesta etapa.

- 2026-12-01: adicionada referência persistente do manifesto original e diagnóstico somente de leitura após atualização EXE interrompida.

## Windows EXE: cópias temporárias verificadas para recuperação

A preparação da atualização EXE Cognitiva agora tenta criar duas cópias de segurança *temporárias* do estado anterior: `CognitivaRemote.exe` e `.cognitivaremote-install-manifest.json`. A operação só é considerada quando existe uma linha de base anterior integralmente validada por SHA-256 e sem `UpdatePending` anterior. A nova rotina `verified_original_exe_sha256()` extrai o hash esperado do executável após revalidar o conjunto de arquivos instalados.

As cópias são criadas pelo mecanismo já existente `ProtectedInstallFile::copy_verified()`, que verifica SHA-256 e grava em área temporária protegida por ACL/handles. Elas são retidas no conjunto `InstallCommands.files` durante a execução elevada e seguem o ciclo normal de limpeza do handoff. Caso os arquivos antigos não possam ser lidos ou copiados, o sistema registra a indisponibilidade e segue com a atualização previamente validada, sem declarar proteção de rollback. Nenhuma cópia é aplicada automaticamente sobre a instalação.

**Limite essencial:** essas cópias não são persistentes após o handoff. Ainda não permitem recuperar arquivos após queda de energia ou interrupção definitiva do atualizador, nem representam backup completo dos componentes distribuídos. Para um rollback durável será necessário implementar armazenamento de recuperação persistente protegido, cobertura integral dos arquivos, identificação de propriedade, promoção atômica e validação do conteúdo antes de restaurá-lo. A exclusão recursiva segue desabilitada. Nenhuma compilação, execução de testes ou homologação foi realizada.

- 2026-12-01: criada preparação não destrutiva de cópias temporárias SHA-256 verificadas do EXE e manifesto anteriores, sem restauração automática.

## Windows EXE: repositório persistente de recuperação restrita

Adicionado `installer_files::preserve_verified_recovery_pair()`, que cria um diretório de recuperação aleatório usando a infraestrutura de staging do Windows, com ACL de proteção e criação exclusiva. Uma extensão explícita `StagingDirectory::persist()` preserva esse diretório após o encerramento do processo, sem mudar o comportamento dos staging temporários comuns. A rotina aceita **somente** o executável `CognitivaRemote.exe` e o manifesto anterior, impõe limites de tamanho e verifica o SHA-256 de ambas as cópias antes de declarar o conjunto preparado.

O fluxo `update_me()` tenta criar esse par persistente apenas em uma nova atualização que disponha de uma instalação anterior íntegra. O caminho é registrado no valor `UpdateRecoveryPath` da chave exclusiva da Cognitiva **antes** de `UpdatePending=1`; uma atualização pendente não substitui a referência antiga. Se a criação não for possível, a falha é registrada e o atualizador não declara que existe backup de recuperação. O diagnóstico da inicialização utiliza `verify_persisted_recovery_pair()` para confirmar o manifesto persistido em relação ao digest original e o executável contra o hash que consta nesse manifesto; não substitui arquivos nem inicia serviços.

**Limites fundamentais:** o backup persistente cobre **apenas EXE e manifesto**, não o conjunto de bibliotecas e arquivos distribuídos. Não é um rollback completo e não é usado automaticamente para restauração. O repositório usa staging protegido por ACL, mas ainda não implementa substituição segura baseada em handles, não resolve corridas TOCTOU ou comprometimento por administrador, e não dispõe de política de retenção/limpeza dos arquivos persistidos. Podem restar diretórios de recuperação órfãos em falhas ou após atualizações concluídas; limpeza automática não está habilitada. A criação de cópias também pode falhar se o EXE estiver em uso. **Nenhuma compilação, teste de execução, homologação ou publicação foi realizada**; tudo permanece pendente.

- 2026-12-01: criado armazenamento persistente e restrito de cópias SHA-256 verificadas do executável e manifesto anteriores, com diagnóstico de leitura após interrupção.

## Auditoria Windows — distinção entre verificação estática e autorização de publicação (2026-12-02)

Revisado `scripts/audit_cognitiva_windows_identity.py` na branch `feature/branding`. A auditoria anterior poderia considerar uma identidade independente simplesmente porque uma chamada antiga não aparecia no arquivo, ou porque um marcador textual existia, sem demonstrar correspondência entre o serviço do núcleo e o serviço MSI.

O diagnóstico foi reforçado para ler explicitamente as definições de CMake/runner, serviço Rust, MSI e Registro, perfil de compilação, bloqueio do atualizador original e script de segurança do MSI. Fontes ausentes ou ilegíveis agora geram bloqueios explícitos no relatório JSON, sem publicar caminhos absolutos da máquina no diagnóstico. A chave `static_checks_passed` representa apenas o estado dos marcadores de código.

**A chave `release_ready` permanece `false` por política**, mesmo se todos os marcadores estáticos passarem, pois não houve comprovação de compilação, funcionamento do instalador, assinatura, coexistência, atualização ou desinstalação no Windows. O comando retorna erro enquanto a distribuição não estiver homologada; não oferece flag para ignorar essa restrição. O auditor não altera programas instalados.

Adicionado `scripts/test_audit_cognitiva_windows_identity.py` (unittest) com cobertura de fontes ausentes, falsa aprovação por branding somente visual e impossibilidade de autorizar publicação a partir de marcadores textuais. **Os testes, a compilação, o instalador e a homologação não foram executados nesta etapa.** Esta correção não resolve os riscos de TOCTOU, rollback do atualizador, assinatura de pacotes nem os demais bloqueios de distribuição documentados.

## Windows MSI — metadados de suporte por produto (2026-12-02)

Identificada lacuna de identidade comercial em `res/msi/preprocess.py`: o conjunto padrão de propriedades do Windows **Aplicativos instalados / Programas e Recursos** (`ARPCONTACT`, `ARPHELPLINK`, `ARPREADME`) apontava para links do projeto RustDesk mesmo sob `--app-name CognitivaRemote`. Isso não alterava o mecanismo de conexão, mas confundiria suporte e identificação do fornecedor ao usuário após uma eventual instalação.

O pré-processador agora usa um modelo base inalterável por invocação (`BASE_ARP_PROPERTIES`) e seleciona valores exclusivos da Cognitiva Remote apenas quando o nome técnico é exatamente `CognitivaRemote`: portal de suporte `https://suporte.cognitivasoftware.com.br` para contato e ajuda, e `https://github.com/Valneyfc/CognitivaRemote` para leitura do código-fonte. O RustDesk original e outros clientes personalizados conservam seus padrões anteriores, salvo propriedades explicitamente recebidas por `--custom-arp`. O processamento limpa e reconstrói as propriedades antes de aplicar valores personalizados, impedindo contaminação entre invocações dentro do mesmo processo.

O verificador `scripts/verify_cognitiva_msi_safety.py` ganhou uma checagem estática obrigatória da seleção por produto; `scripts/test_cognitiva_msi_arp.py` contém casos fonte para metadados Cognitiva, preservação do upstream, isolamento de chamadas e demais clientes. **Testes não executados.**

Esta alteração **não modifica autoria, Copyright, licença AGPL-3.0, atribuição de terceiros, identidade de assinatura nem o produto RustDesk original**. Não resolve os bloqueios de coexistência, atualização e segurança, nem autoriza gerar/instalar/distribuir o MSI. Homologação do instalador Windows permanece pendente.

## Windows MSI — restrição de propriedades de desinstalação e suporte (2026-12-02)

Avaliadas as propriedades ARP do Windows em `res/msi/preprocess.py`, o fragmento `Package/Fragments/AddRemoveProperties.wxs` e o registro do produto. O argumento `--custom-arp` permitia incluir propriedades de instalador não relacionadas à identificação comercial. O perfil técnico `CognitivaRemote` agora valida esse objeto **antes de alterar os arquivos WiX**: só aceita as propriedades informativas explícitas (`ARPCOMMENTS`, `ARPCONTACT`, `ARPHELPLINK`, `ARPREADME`, `ARPURLINFOABOUT` e `ARPURLUPDATEINFO`), com nomes de campos correspondentes, valores de texto delimitados e sem caracteres de controle/expressões de expansão MSI. Os links de contato, ajuda e fonte definidos para Cognitiva não podem ser substituídos por links de outro produto.

Valores que poderiam ocultar o programa ou restringir a remoção, como `ARPSYSTEMCOMPONENT` e `ARPNOREMOVE`, bem como chaves arbitrárias de estado no Registro, são rejeitados nesse perfil. O tratamento anterior para RustDesk OSS e outros clientes personalizados permanece inalterado. A validação não altera credenciais, serviços, Registro ou políticas do Windows durante a edição do código.

Atualizado `scripts/verify_cognitiva_msi_safety.py` para exigir a proteção, e adicionados dois casos de regressão em `scripts/test_cognitiva_msi_arp.py`, abrangendo rejeições e propriedades informativas permitidas. **Testes, build e instalador não executados.** A verificação é estática, não resolve assinatura, coexistência ou desinstalação e **não autoriza distribuir o MSI**.

## Windows runner — identidade da janela exclusiva do perfil Cognitiva (2026-12-02)

Na revisão de `flutter/windows/runner/main.cpp` foi encontrada uma alteração que substituía indiscriminadamente o título `RustDesk` pelo título `Cognitiva Remote`, inclusive em executáveis compilados **sem** o perfil Cognitiva. Isso poderia modificar a identidade do cliente original, o encontro da janela existente e o destino do encaminhamento de argumentos e URIs de conexão.

A substituição passou a existir somente sob `#if defined(COGNITIVA_REMOTE_DISTRIBUTION) && COGNITIVA_REMOTE_DISTRIBUTION`, macro definida no CMake do runner exclusivamente quando `COGNITIVA_REMOTE_BUILD=1`. No perfil Cognitiva, o título comercial é apresentado apenas quando o núcleo retorna a identidade técnica `CognitivaRemote`. Se o executável Cognitiva carregar inesperadamente um núcleo que se identifique como `RustDesk`, o launcher encerra antes de buscar janelas ou encaminhar URIs, em vez de assumir a identidade de outro aplicativo. Identidades de clientes personalizados diferentes permanecem inalteradas.

O verificador de código `scripts/verify_cognitiva_msi_safety.py` ganhou a condição estática, e `scripts/test_cognitiva_runner_identity.py` contém regressões de isolamento da marca, recusa de núcleo incompatível, macro CMake opt-in e ausência de guarda. **Nenhum teste, compilação C++, instalação ou sessão remota foi executado.** Não houve mudança no protocolo, hbbs/hbbr, autenticação ou consentimento.

**Limite:** inspeção estática não comprova que as DLLs distribuídas correspondem ao executável, nem evita todas as colisões de URI, processo e registro; a verificação em Windows real e a assinatura de binários continuam obrigatórias antes de publicar.

## Integração URI — Cognitiva Remote e RemoteSuporte (2026-12-02)

Confrontados o código do SaaS em `/www/wwwroot/remotesuporte/app/Services/DirectRemoteAccessService.php`, o componente `resources/js/DirectRemoteAccess.vue`, o registro de protocolo Windows `res/msi/Package/Components/Regs.wxs`, a variável `ProductLower` gerada no MSI, a conversão de URI no Flutter e o encaminhamento de janela pelo runner. O SaaS atual só gera `rustdesk://connect/{id}@{servidor}?key={chave_publica}`, mediante clique explícito no botão **Abrir no RustDesk**.

O MSI do fork registra um protocolo **próprio por nome técnico do produto**: `cognitivaremote://` para `CognitivaRemote`, sem tomar posse do esquema `rustdesk://` do cliente original. O Flutter reconhece a autoridade `connect` e a chave pública `key` na URI; não é necessário adicionar senha ou alterar a autenticação no destino. Assim, a integração futura deve apresentar seleção explícita do cliente a abrir, mantendo `rustdesk://` para o aplicativo original e permitindo `cognitivaremote://` **somente quando instalado e homologado**. Não associar ambos os esquemas indiscriminadamente ao mesmo executável.

Foram adicionados `scripts/check_cognitiva_uri_contract.py`, com verificações somente leitura de pontos de integração do código, formato ilustrativo de URI sem senha e indicadores `runtime_verified=false` e `session_started=false`; e `scripts/test_cognitiva_uri_contract.py`, com quatro testes de regressão escritos. O script não registra protocolos nem inicia sessões.

**Limitações:** o SaaS **não foi alterado nesta etapa**, portanto continua oferecendo somente a abertura RustDesk original; a existência do contrato de código não confirma associação de protocolo no Windows, instalação do fork, abertura por navegador nem conexão real. Antes de habilitar a opção Cognitiva no SaaS, confirmar o prefixo URI efetivamente exposto pela versão compilada do núcleo, a associação no Windows, o destino selecionado pelo operador e os mecanismos de autenticação e consentimento. Nenhum teste, compilação, acesso remoto ou instalador foi executado.

## Windows Flutter — validação de links externos do Cognitiva Remote (2026-12-02)

A revisão de `flutter/lib/common.dart::urlLinkToCmdArgs()` mostrou que o conversor herdado do RustDesk aceita diferentes autoridades URI (`connect`, `config`, `password`, `terminal`, `file-transfer`, etc.). Essa flexibilidade é preservada no RustDesk original, mas **não deve ser aplicada automaticamente aos links recebidos do navegador pelo perfil Cognitiva**.

Criado `flutter/lib/common/cognitiva_uri_guard.dart` com `isAllowedCognitivaConnectionUri(Uri)`, exigindo o esquema exclusivo `cognitivaremote`, autoridade `connect`, um único alvo canônico `ID@servidor[:porta]` e exatamente uma chave pública `key`, com limites de tamanho e sem fragmentos, parâmetros extras, credenciais ou comandos de configuração. A validação é chamada **antes** de qualquer comportamento de `urlLinkToCmdArgs` quando `isWindows` e a identidade técnica do núcleo é `CognitivaRemote`. Links incompatíveis retornam `null`; não iniciam nova sessão por esse caminho.

O tratamento padrão de outras distribuições do RustDesk é preservado. Chamadas internas e argumentos administrativos existentes não foram reescritos por este filtro de URI, e a aplicação continua exigindo autenticação/autorização e consentimento segundo os mecanismos existentes. O filtro não confirma se um dispositivo remoto está acessível nem configura automaticamente o servidor do usuário.

Adicionado `flutter/test/cognitiva_uri_guard_test.dart` para casos permitidos e rejeitados e reforçado `scripts/check_cognitiva_uri_contract.py` para verificar a presença do filtro no ponto de entrada. **Testes não executados; build Flutter/Windows, instalador e homologação pendentes.** O SaaS em produção continua gerando `rustdesk://`; a opção Cognitiva somente deverá ser habilitada após homologação do binário e de sua associação no Windows.

## Auditoria Windows — fontes verificadas sem redirecionamentos (2026-12-02)

O pré-flight de identidade `scripts/audit_cognitiva_windows_identity.py` agora rejeita arquivos-fonte ou diretórios intermediários que sejam links simbólicos, fontes não regulares, fontes ausentes e arquivos acima de 2 MiB. As leituras são limitadas e arquivos rejeitados entram em `source_unavailable`, mantendo `static_checks_passed=false` e `release_ready=false`. O relatório não inclui caminhos absolutos do host.

Foram adicionados testes de regressão para links simbólicos e fontes excessivamente grandes em `scripts/test_audit_cognitiva_windows_identity.py`, **sem execução nesta etapa**. A checagem continua sendo estática e não elimina possíveis corridas de troca de arquivo (TOCTOU) durante a leitura, nem substitui a homologação do instalador, serviço, coexistência, atualização, assinatura e desinstalação no Windows. **Distribuição continua bloqueada.**

## Windows runner — escopo estrito da macro de controle de serviço (2026-12-02)

Corrigida a verificação `IsCognitivaRunner()` em `flutter/windows/runner/service_control.h`: o controle de identidade do serviço passa a reconhecer o perfil somente quando `COGNITIVA_REMOTE_DISTRIBUTION` está **definida e habilitada**, coerente com o runner principal, em vez de tratar uma definição com valor zero como perfil Cognitiva. A verificação de nome `CognitivaRemote` e do executável de instalação continua restrita ao perfil Cognitiva; outras distribuições preservam o fluxo anterior. Acrescentado teste-fonte em `scripts/test_cognitiva_runner_identity.py` para prevenir regressão da condição de compilação. Arquivos relidos na branch; nenhum teste, build, instalação, operação de serviço ou homologação Windows executados. Ainda não há autorização de distribuição.

## Windows — reutilização de serviço Cognitiva existente (2026-12-02)

Corrigido `flutter/windows/runner/service_control.h`: no perfil compilado `COGNITIVA_REMOTE_DISTRIBUTION=1`, o fluxo `InstallService` não inicia simplesmente qualquer registro chamado `CognitivaRemote` quando `CreateServiceW` retorna `ERROR_SERVICE_EXISTS`. Antes de `StartServiceW`, a rotina consulta `QueryServiceConfigW` com permissão `SERVICE_QUERY_CONFIG` e compara a linha de execução do serviço existente com o caminho de executável explicitamente solicitado e a opção `--service`. Configuração divergente, ausente, excessiva ou ilegível bloqueia a reutilização (fail-closed). O perfil RustDesk original mantém o fluxo anterior.

Adicionado teste de regressão estático em `scripts/test_cognitiva_runner_identity.py`. Código gravado e relido na branch; **não foram executados testes, build C++, operação de serviço, instalador ou homologação Windows**. A comparação textual de caminho não comprova propriedade ou assinatura do arquivo e não elimina substituições concorrentes/TOCTOU; a remoção de serviço existente permanece sujeita a revisão de identidade específica. Não distribuir o cliente até concluir a homologação.

## Windows — remoção de serviço condicionada à identidade (2026-12-02)

A desinstalação Cognitiva passa a exigir um argumento explícito com o executável esperado ao invocar `--service-control remove` no runner Windows. Antes de parar ou excluir o serviço `CognitivaRemote`, `flutter/windows/runner/service_control.h` lê a configuração registrada via `QueryServiceConfigW`, confere a linha executável e o argumento `--service` e recusa divergência ou falha de consulta. Uma falha ao parar o serviço também interrompe a exclusão nesse perfil. O comando de remoção sem o quinto argumento não é mais aceito pelo runner Cognitiva.

Em `src/platform/windows.rs`, `service_control_command` fornece o argumento para a desinstalação Cognitiva e rejeita o fallback legado `sc stop`/`sc delete` quando o executável em execução não é o instalado. A compatibilidade anterior do RustDesk OSS não foi intencionalmente modificada. Criados dois testes estáticos em `scripts/test_cognitiva_runner_identity.py` para documentar a ordem verificação → parada → exclusão e a montagem do comando Rust; **não executados**.

O controle evita uma classe de remoções por nome, mas **não autentica a assinatura nem a propriedade criptográfica do executável**, não elimina condições de corrida na configuração do serviço e não protege contra outras rotas de desinstalação fora do runner. A passagem para testes e homologação Windows continua pendente; **instalação e publicação permanecem bloqueadas**.

## Windows MSI — bloqueio de ações de serviço e encerramento sem verificação de propriedade (2026-12-02)

Ao revisar `res/msi/Package/Components/RustDesk.wxs`, foram identificadas ações personalizadas que criam/iniciam, param/excluem serviços e encerram processos/brokers pelo nome, sem comprovação suficiente da identidade da instalação. Na variante `CognitivaRemote`, as ações `CreateStartService`, `TryStopDeleteService`, `TerminateProcesses`, `TerminateBrokers` e suas correspondentes ações `.SetParam` foram condicionadas para **não executar**. Para o produto RustDesk original, as condições anteriores são mantidas.

O preflight `scripts/verify_cognitiva_msi_safety.py` agora exige a exclusão explícita das oito ações, e `scripts/test_cognitiva_msi_arp.py` possui uma regressão de inspeção da programação WiX. Nenhum teste foi executado. Essa proteção é intencionalmente restritiva: **um eventual MSI Cognitiva não criaria nem iniciaria seu serviço por essas ações**. Antes de homologar o MSI, será necessário implementar ações próprias com verificação robusta de identidade e propriedade do serviço, processos e binários, além de revisão de rollback, manutenção e atualização; não basta retirar as condições para restaurar o funcionamento.

A auditoria é estática; não comprova execução de ações customizadas, coexistência com RustDesk, assinatura, proteção contra condições de corrida ou segurança do instalador. **Não gerar, instalar ou distribuir o MSI até homologação**. O mecanismo de sessão remota e o RemoteSuporte Laravel não foram modificados nesta etapa.

## Windows MSI — inspeção independente e somente leitura do serviço (2026-12-02)

O runner `flutter/windows/runner/service_control.h` recebeu duas operações restritas ao perfil compilado Cognitiva: `--service-control inspect-for-install "CognitivaRemote" "<caminho do executável>"` e `inspect-for-removal`. Ambas consultam o Service Control Manager usando somente `SERVICE_QUERY_CONFIG` e comparam a linha `"CognitivaRemote.exe" --service` correspondente ao caminho esperado. A primeira aceita que o serviço ainda não exista; a segunda exige registro existente e correspondente. Divergências, erros de acesso, entrada inválida ou consulta impossível são recusados. Nenhuma dessas operações inicia, para, cria, configura ou exclui serviços.

A verificação usa a lógica preexistente `VerifyExistingServiceBinaryPath` e é uma preparação do contrato operacional para um instalador MSI Cognitiva próprio. **Não foi conectada ao sequenciamento WiX** e não habilita as ações genéricas de serviço/processo bloqueadas na etapa anterior. O preflight estático em `scripts/verify_cognitiva_msi_safety.py` exige a presença dos pontos de inspeção; `scripts/test_cognitiva_runner_identity.py` ganhou um caso de regressão, ainda **não executado**.

**Limites:** a comparação textual de configuração não autentica o executável, não resolve links/reparse points nem corridas de substituição (TOCTOU), e não verifica assinatura, ACL, origem de pacote ou ownership de arquivos. Portanto, não é suficiente para autorizar criação/remoção de serviços pelo MSI, compilação, instalação ou publicação. A integração real e homologação Windows seguem pendentes.

## Windows MSI — pontos de integração com inspeção de serviço (2026-12-02)

O componente WiX `res/msi/Package/Components/RustDesk.wxs` passou a declarar duas ações customizadas de inspeção do serviço `CognitivaRemote`, executadas pelo binário de runner `App.exe` e com retorno verificado (`Return="check"`). Os comandos previstos são `--service-control inspect-for-install` e `--service-control inspect-for-removal`, ambos com o caminho esperado `[INSTALLFOLDER_INNER]CognitivaRemote.exe`. A sequência foi **preparada mas explicitamente desabilitada com `Condition="0"`**, após `InstallFiles` para a eventual inspeção de instalação e antes de `RemoveFiles` para a eventual inspeção de remoção.

Nenhuma ação é executada pelo MSI nesta etapa: a definição é apenas um ponto de integração futura e não cria, inicia, para ou exclui serviços. As ações genéricas `CreateStartService`, `TryStopDeleteService` e encerramento de processos continuam desabilitadas para o produto Cognitiva. `scripts/verify_cognitiva_msi_safety.py` exige tanto a presença das declarações quanto sua condição inativa, e `scripts/test_cognitiva_msi_arp.py` inclui regressão fonte ainda **não executada**.

**Pendências para habilitação futura:** validar que a ação customizada funciona em MSI real com a identidade correta, inclusive privilégios e contexto das ações, cópia e disponibilidade do binário, cancelamento, rollback, reparo, upgrade e desinstalação, sem interferência na instalação RustDesk OSS. O mecanismo de consulta não valida assinatura/ownership dos binários e está sujeito a condições de corrida (TOCTOU). **Não habilitar as ações, compilar, instalar ou distribuir o MSI sem homologação.**

## Windows MSI — validação preventiva do executável da inspeção (2026-12-02)

A operação somente leitura `InspectCognitivaService` do runner em `flutter/windows/runner/service_control.h` passou a exigir que o caminho esperado do executável Cognitiva seja um caminho absoluto de unidade Windows, com tamanho delimitado, nome final `CognitivaRemote.exe` e correspondência com o módulo realmente em execução (`GetModuleFileNameW`). Rejeita componentes de caminho vazios, `.` e `..`, bem como atributos `FILE_ATTRIBUTE_REPARSE_POINT` nos componentes consultados com `GetFileAttributesW`. A falha em qualquer etapa impede a consulta ao SCM. O comportamento do RustDesk original não foi alterado.

Foram adicionados marcador no auditor `scripts/verify_cognitiva_msi_safety.py` e teste de regressão fonte em `scripts/test_cognitiva_runner_identity.py`, ainda **não executados**. As ações de inspeção WiX continuam explicitamente desativadas com `Condition="0"`; o fluxo não efetua instalação, criação, parada nem exclusão de serviço.

**Limites de segurança:** essa verificação é baseada em caminho e atributos em momentos distintos, portanto não elimina corrida TOCTOU, substituição de conteúdo, alteração de configuração após leitura, nem comprova assinatura Authenticode, cadeia de confiança ou titularidade do executável. A habilitação do MSI exige implementação e homologação desses controles, avaliação do comportamento de reparo/upgrade/rollback e verificação real de coexistência com RustDesk OSS. **Distribuição permanece bloqueada.**

## Windows MSI — verificação de confiança Authenticode no runner (2026-12-02)

A inspeção somente leitura do serviço, em `flutter/windows/runner/service_control.h`, passou a exigir a verificação do executável `CognitivaRemote.exe` com `WinVerifyTrust` e `WINTRUST_ACTION_GENERIC_VERIFY_V2`, depois da inspeção de caminho e antes de consultar o Service Control Manager. A operação utiliza `WTD_UI_NONE`, verificação de revogação da cadeia e rejeição de MD2/MD4; aceita somente o retorno exato `ERROR_SUCCESS`, fecha o estado da política de confiança com `WTD_STATEACTION_CLOSE` e bloqueia a inspeção se houver falha. O `flutter/windows/runner/CMakeLists.txt` vincula `wintrust` somente quando o perfil `COGNITIVA_REMOTE_BUILD=1` é selecionado.

Foi adicionado teste de regressão em `scripts/test_cognitiva_runner_identity.py` e condição de auditoria em `scripts/verify_cognitiva_msi_safety.py`. **Nenhum teste ou build Windows foi executado nesta etapa.** A disponibilidade da checagem ainda não confirma que o Windows SDK, o compilador e o ambiente de assinatura estejam homologados.

**Limitação crítica:** uma assinatura Authenticode considerada confiável pelo Windows **não comprova que o certificado pertence à Cognitiva Software**. Ainda faltam a identificação e validação explícitas do publicador autorizado, uma política de cadeia/rotação de certificados, proteção contra troca de arquivo após a checagem, verificação da identidade do pacote MSI e testes em Windows real. Os binários atuais de desenvolvimento podem não estar assinados e, nessa hipótese, a inspeção falhará por segurança. As duas ações WiX `CognitivaInspectServiceForInstall` e `CognitivaInspectServiceForRemoval` permanecem com `Condition="0"`, e ações genéricas de serviço/processo continuam bloqueadas para a Cognitiva. **Instalação e distribuição do MSI não estão liberadas.**

## Windows MSI — identificação explícita do certificado assinante (2026-12-02)

O runner Windows `flutter/windows/runner/service_control.h` foi reforçado com uma política de identidade do certificado assinante, adicional à validação Authenticode. Após o sucesso de `WinVerifyTrust`, consulta-se o estado da política por meio das funções auxiliares exportadas pelo Windows (`WTHelperProvDataFromStateData`, `WTHelperGetProvSignerFromChain`, `WTHelperGetProvCertFromChain`) e calcula-se/obtém-se a propriedade `CERT_SHA256_HASH_PROP_ID` do certificado selecionado como assinante. O SHA-256 desse certificado é comparado com valores autorizados no **build**: `COGNITIVA_SIGNER_SHA256_PRIMARY` e, para uma janela controlada de renovação, `COGNITIVA_SIGNER_SHA256_NEXT`. A ausência de ambas as identidades ou qualquer incompatibilidade resulta em recusa, antes do acesso ao SCM.

No `flutter/windows/runner/CMakeLists.txt`, o perfil `COGNITIVA_REMOTE_BUILD=1` vincula `wintrust` e `crypt32`, valida os valores fornecidos por ambiente como 64 caracteres hexadecimais, não aceita configuração apenas de `NEXT` sem `PRIMARY` e inclui somente os hashes explicitamente fornecidos. Nenhuma impressão digital real foi definida pelo projeto nesta alteração. **Sem pin aprovado, a inspeção sempre falha por segurança.** Os hashes de certificado não são senhas nem chaves privadas, mas a aprovação, emissão e rotação precisam seguir processo de segurança.

Atualizados o teste-fonte `scripts/test_cognitiva_runner_identity.py` e o pré-flight `scripts/verify_cognitiva_msi_safety.py`. As ações WiX de inspeção continuam com `Condition="0"`, e as ações genéricas de serviço/processo permanecem desabilitadas para Cognitiva. **Nenhum teste, compilação, assinatura, instalação, execução MSI ou homologação foi realizado.**

**Pendências para liberar o instalador:** confirmar o certificado e titular reais por processo independente, aprovar e registrar SHA-256 do(s) certificado(s), revisar a verificação de assinatura em binários com múltiplas assinaturas e carimbos de tempo, validar a cadeia/revogação em Windows suportado, impedir substituição do arquivo entre checagem e uso, verificar a origem/identidade do MSI e homologar reparo, upgrade, rollback e coexistência com RustDesk. A lista de pins não comprova isoladamente propriedade de arquivos ou autorização de instalação. **Distribuição continua bloqueada.**

## Windows MSI — handle de arquivo retido durante inspeção de identidade (2026-12-02)

A inspeção somente leitura do runner Windows em `flutter/windows/runner/service_control.h` passou a abrir `CognitivaRemote.exe` com `CreateFileW(..., GENERIC_READ, FILE_SHARE_READ, ..., FILE_FLAG_OPEN_REPARSE_POINT, ...)` antes de verificar a assinatura. O handle permanece aberto por todo o escopo de `InspectCognitivaService`, incluindo o acesso de leitura ao Service Control Manager (SCM). A abertura não permite compartilhamento para escrita ou exclusão; a checagem por `GetFileInformationByHandle` recusa alvo de diretório ou reparse point. `WINTRUST_FILE_INFO.hFile` usa o mesmo handle durante `WinVerifyTrust`, junto com a política de certificado assinante aprovada previamente. Falhas ao abrir ou validar interrompem a inspeção.

Os testes estáticos de `scripts/test_cognitiva_runner_identity.py` e o preflight `scripts/verify_cognitiva_msi_safety.py` foram atualizados para exigir esses elementos. **Testes não executados.** Nenhuma ação MSI foi habilitada: as duas ações de inspeção no WiX permanecem com `Condition="0"`, e as ações genéricas de criação/remoção de serviços e encerramento de processos continuam bloqueadas para Cognitiva.

**Limites:** o handle reduz determinadas substituições concorrentes do arquivo, mas não resolve toda condição TOCTOU (por exemplo, mutações privilegiadas, alterações na configuração do SCM, diferenças entre assinaturas verificadas e outras vias de execução), não atesta a propriedade do arquivo e não substitui testes com arquivos assinados em Windows real. As impressões digitais SHA-256 autorizadas ainda precisam ser fornecidas e homologadas. A criação, instalação e publicação do MSI seguem bloqueadas.

## Windows MSI — consistência de configuração SCM em duas leituras (2026-12-02)

O comando de inspeção somente leitura `InspectCognitivaService`, no runner Windows `flutter/windows/runner/service_control.h`, passou a chamar `VerifyStableCognitivaServiceConfig`. O mecanismo coleta duas amostras independentes da configuração `QueryServiceConfigW` do mesmo handle de serviço e confronta caminho do executável, conta de execução, grupo de carregamento, dependências, tipo do serviço, início e política de erros. A primeira leitura também exige o executável registrado esperado com o argumento `--service` e tipo `SERVICE_WIN32_OWN_PROCESS`. Inconsistências entre as amostras retornam `ERROR_RETRY` em vez de autorizar a inspeção. Para preservar o alinhamento estrutural, o buffer de leitura do snapshot utiliza `std::vector<QUERY_SERVICE_CONFIGW>`.

A verificação ocorre enquanto a inspeção mantém o handle do executável aberto, após a verificação de assinatura Authenticode e pin do certificado. O fluxo não chama `ChangeServiceConfigW`, `StartServiceW`, `ControlService` ou `DeleteService`. O caminho de instalação/removal do RustDesk original e as ações MSI genéricas não foram habilitados ou alterados nesta etapa. O pré-flight `scripts/verify_cognitiva_msi_safety.py` e a regressão fonte `scripts/test_cognitiva_runner_identity.py` foram atualizados.

**Importante:** leituras repetidas não travam a configuração do SCM, não garantem estabilidade após a última amostra e não substituem autorização, controles de acesso, identidade do pacote, rollback nem verificação de arquivo por handle. Os testes, a compilação e a homologação Windows permanecem não executados. O MSI Cognitiva continua bloqueado, incluindo as ações de inspeção WiX com `Condition="0"`.

## Windows MSI — auditoria somente leitura do proprietário e DACL do serviço (2026-12-02)

O runner Windows `flutter/windows/runner/service_control.h` recebeu `ReadCognitivaServiceSecurity` e `VerifyStableCognitivaServiceSecurity`. A inspeção do serviço `CognitivaRemote` abre o handle com `SERVICE_QUERY_CONFIG | READ_CONTROL`, consulta o descritor de segurança com `QueryServiceObjectSecurity`, exige proprietário `LocalSystem` ou grupo `Administrators`, DACL presente e válida, e examina as ACEs de permissão. Qualquer ACE permissiva não reconhecida é rejeitada; concessões a identidades diferentes dessas duas para alterar a configuração, interromper/controlar o serviço, alterar a DACL/proprietário ou excluir o serviço também são rejeitadas, considerando os direitos genéricos por `MapGenericMask`. A inspeção compara duas amostras do descritor, retornando `ERROR_RETRY` quando diferem. O fluxo **não altera a DACL**, não reinicia serviços e não cria/remove contas ou permissões.

Foi corrigida também uma referência inválida a `data_start` no leitor de dependências de `ReadCognitivaServiceSnapshot`, descoberta durante a inspeção dos arquivos existentes. Foram adicionadas verificações fonte em `scripts/test_cognitiva_runner_identity.py` e no pré-flight `scripts/verify_cognitiva_msi_safety.py`.

**Limitações:** esta é uma política conservadora e pode rejeitar configurações de serviço legítimas que precisem de análise explícita; examinar uma DACL por amostragem não trava as permissões nem protege contra usuários privilegiados ou alterações após a verificação. A identidade do executável e seu certificado seguem sujeitas à homologação e aos pins reais do publicador. Compilação, testes e execução em Windows **não foram realizados**. As ações MSI permanecem desativadas (`Condition="0"`) e a publicação do instalador continua bloqueada. O RustDesk original e o código Laravel do RemoteSuporte não foram modificados.

## Windows — identidade e permissões nas operações efetivas de serviço (2026-12-02)

O runner `flutter/windows/runner/service_control.h` agora utiliza `PrepareCognitivaServiceMutation` e `VerifyCognitivaMutableService` nos caminhos que modificam serviços Windows quando o perfil `COGNITIVA_REMOTE_DISTRIBUTION` está ativo. Antes de criar ou reutilizar o serviço, exige que o executável informado corresponda ao runner em execução, retenha um handle aberto para o arquivo e passe a verificação Authenticode e os pins explícitos de certificado. Para reutilizar um serviço existente, verifica configuração SCM em duas leituras e política de proprietário/DACL antes de iniciar o serviço. Um serviço recém-criado também passa por essas verificações antes de `StartServiceW`; em caso de falha, o runner tenta reverter somente o registro criado nesta chamada, sem apagar serviços preexistentes pelo mesmo nome.

Na remoção da distribuição Cognitiva, o executável passa pelos mesmos requisitos antes de iniciar qualquer ação sobre o SCM. O serviço existente é verificado quanto à identidade, configuração e DACL antes de `StopService`; após a parada, as verificações são repetidas antes de `DeleteService`. Falhas na parada ou verificações impedem a exclusão. As condições novas são aplicadas exclusivamente quando `verify_existing` está ativo; a lógica legada do RustDesk original permanece separada. Foram adaptados os testes-fonte `scripts/test_cognitiva_runner_identity.py` e a auditoria `scripts/verify_cognitiva_msi_safety.py`.

**Limitações e bloqueios:** a verificação de arquivo por caminho/handle e as consultas repetidas ao SCM reduzem riscos, mas não garantem bloqueio de alterações privilegiadas posteriores nem transação atômica de serviço. A criação ainda exige tratamento e homologação do ciclo de vida, inclusive falha de rollback; a identificação do certificado autorizado permanece sem os pins reais aprovados. Isso pode impedir operações em builds de desenvolvimento não assinados, intencionalmente. Nenhum teste foi executado e nenhuma compilação Windows ocorreu. O MSI Cognitiva mantém as ações genéricas de serviço desativadas e as inspeções declaradas com `Condition="0"`: esta implementação **não autoriza instalação nem publicação**.

## Windows — rollback de serviços com identidade verificada (2026-12-02)

O runner em `flutter/windows/runner/service_control.h` distingue explicitamente serviço preexistente, reutilizado e recém-criado. Na distribuição Cognitiva, uma falha de validação de configuração ou DACL após `CreateServiceW` **não** dispara mais `DeleteService`: o registro permanece intacto para recuperação administrativa e a operação falha. Isso evita excluir um serviço cuja identidade não foi comprovada, mesmo que a chamada de criação tenha retornado um handle.

Se o início falhar e o operador solicitar `create-service-with-rollback`, a rotina `RollbackCreatedCognitivaService` só tenta remover o serviço se ele foi **criado nesta chamada** e se a identidade e a DACL passarem novamente pelas verificações. Em caso de divergência, a exclusão não ocorre; a falha de rollback é relatada. Registros preexistentes/reutilizados nunca entram nesse fluxo de rollback. O ramo de rollback legado para RustDesk permanece separado e com sua lógica anterior.

A regressão fonte `scripts/test_cognitiva_runner_identity.py` e o pré-flight `scripts/verify_cognitiva_msi_safety.py` foram atualizados para rejeitar remoção em caso de validação falha e para exigir o vínculo ao indicador `created`. Não houve execução de testes ou compilação.

**Pendências:** validar a semântica do SCM em ambientes Windows suportados, tratamento de falha parcial, recuperação de serviço recém-criado que não passou na validação, reversão de MSI e race conditions envolvendo administradores. Certificados reais aprovados ainda ausentes e ações MSI continuam desativadas (`Condition="0"`). Nenhum fluxo de publicação foi liberado.

## Windows — diagnósticos de falhas de serviço sem dados sensíveis (2026-12-02)

O runner `flutter/windows/runner/service_control.h` recebeu `CognitivaServiceFailure`, que escreve no fluxo de erro apenas uma etapa fixa da operação e o código numérico de erro do Windows, no formato `COGNITIVA_SERVICE stage=<etapa> windows_error=<código>`. A rotina não formata caminho do executável, parâmetros de linha de comando, contas, certificados, nomes fornecidos externamente ou informações de autenticação.

O caminho Cognitiva de criação/reutilização identifica falhas nas etapas `install.preflight`, `install.scm_open`, `install.create`, `install.reuse_open`, `install.reuse_verify`, `install.created_verify`, `install.start` e `install.rollback`. A remoção possui `remove.preflight`, `remove.scm_open`, `remove.service_open`, `remove.before_stop`, `remove.stop`, `remove.before_delete` e `remove.delete`. A emissão por etapa fica restrita ao ramo Cognitiva, mantendo o tratamento legado do RustDesk original. O tratamento seguro de rollback e a proibição de excluir registros preexistentes foram preservados.

Foram acrescentadas verificações estáticas em `scripts/test_cognitiva_runner_identity.py` e `scripts/verify_cognitiva_msi_safety.py`. **A saída no stderr não é um registro persistente, auditoria centralizada ou comprovação de evento na VPS.** Nenhum teste, compilação ou instalação foi executado. As ações MSI Cognitiva continuam desativadas, o certificado autorizado continua pendente e não houve publicação.

## Windows — classificação conservadora de falhas do serviço (2026-12-02)

O runner Windows em `flutter/windows/runner/service_control.h` agora classifica os erros registrados por `CognitivaServiceFailure` como `recoverable`, `authorization` ou `administrative`. O formato do stderr inclui somente `COGNITIVA_SERVICE stage=<etapa> category=<categoria> windows_error=<código>`, sem caminhos, argumentos ou contas. A classificação é **orientativa** e preserva o código Windows usado como retorno da operação.

Erros explicitamente reconhecidos como temporários incluem `ERROR_RETRY`, `ERROR_TIMEOUT`, `ERROR_SERVICE_REQUEST_TIMEOUT`, `ERROR_SERVICE_DATABASE_LOCKED` e `ERROR_SHARING_VIOLATION`. Falhas de permissão `ERROR_ACCESS_DENIED` e `ERROR_PRIVILEGE_NOT_HELD` são classificadas como `authorization`. Erros não reconhecidos e falhas nas etapas `install.created_verify` e `install.rollback` são `administrative`. A classificação não efetua retries, não eleva privilégios, não modifica o SCM e não suprime falhas.

Adicionadas as verificações fonte em `scripts/test_cognitiva_runner_identity.py` e `scripts/verify_cognitiva_msi_safety.py`. Os diagnósticos continuam emitidos apenas em `stderr`, não constituindo uma trilha persistente de auditoria. Não foram executados testes, compilação ou homologação. As ações MSI Cognitiva seguem com `Condition="0"`, e a configuração do certificado autorizado permanece pendente.

## Windows — resultado estruturado de comandos de serviço (2026-12-02)

O runner em `flutter/windows/runner/service_control.h` passou a produzir **um registro final versionado** por comando Cognitiva interpretado, no formato `COGNITIVA_RESULT version=1 operation=<operation> status=<status> category=<category> windows_error=<code>`. O tipo `CognitivaServiceOutcome`, a fábrica `MakeCognitivaServiceOutcome` e a rotina `EmitCognitivaServiceOutcome` definem o contrato. As operações são mapeadas por `CognitivaServiceOperationLabel` para uma lista fixa (`inspect_install`, `inspect_removal`, `create`, `create_rollback`, `remove`, `invalid`), nunca reproduzindo dados arbitrários de parâmetros.

Sucesso gera `status=success category=none windows_error=0`; falhas geram `status=failure` e categoria de erro `recoverable`, `authorization` ou `administrative`, com o código Windows original. Este registro final representa exclusivamente o retorno principal do comando; uma falha intermediária de rollback continua documentada separadamente no diagnóstico por etapa e pode demandar análise administrativa mesmo quando o erro original é recuperável. A rotina `HandleCommand` emite o registro **antes** de liberar os argumentos e **preserva o retorno DWORD** para compatibilidade com WiX e chamadas existentes. A mensagem legada de erro do RustDesk permanece somente no perfil original.

O contrato estruturado **não** é JSON, não é auditoria persistente, não concede autorização, não executa correção automática e não deve ser interpretado como evidência de instalação concluída apenas por conter sucesso. O MSI Cognitiva mantém as ações de serviço e inspeção inativas (`Condition="0"`). Não foram executados testes, compilação ou homologação; ainda faltam a assinatura e os pins autorizados reais, revisão de rollback e avaliação de transações MSI. Acrescentados testes-fonte em `scripts/test_cognitiva_runner_identity.py` e exigências de auditoria em `scripts/verify_cognitiva_msi_safety.py`.

## Windows — estados parciais de criação/inicialização/rollback de serviço (2026-12-02)

O runner `flutter/windows/runner/service_control.h` passou a registrar situações intermediárias exclusivamente no ramo Cognitiva, no formato `COGNITIVA_PARTIAL version=1 state=<estado_fixo> windows_error=<código>`. Os estados possíveis nessa etapa incluem `created_unverified` (serviço criado, mas validação de identidade/DACL falhou; registro preservado), `created_start_failed` (criado e não iniciado), `reused_start_failed` (registro preexistente reutilizado, início falhou), `rollback_refused` (verificações impediram solicitar a exclusão), `rollback_delete_failed` (tentativa de exclusão rejeitada/falhou) e `rollback_requested` (SCM aceitou o pedido de exclusão; remoção completa **não** confirmada).

O auxiliar `RollbackCreatedCognitivaService` agora expõe, sem alterar seu retorno Win32, um sinal opcional `delete_attempted` que diferencia recusa por verificação de identidade/permissões de falha após a chamada `DeleteService`. A verificação permanece anterior a qualquer solicitação de exclusão, e rollback continua restrito a registros que `CreateServiceW` criou na operação atual. A falha de inicialização mantém seu código de saída original; erros secundários de rollback permanecem separados nos diagnósticos por etapa e no estado parcial. A distribuição RustDesk original não recebe esses registros.

Essa instrumentação **não** confirma uma instalação, remoção ou reversão concluída e não é trilha persistente de auditoria. Foram adicionados marcadores em `scripts/test_cognitiva_runner_identity.py` e `scripts/verify_cognitiva_msi_safety.py`. Testes, compilação e homologação continuam adiados. Ações de serviço e inspeção MSI Cognitiva permanecem desativadas (`Condition="0"`); assinaturas e certificados aprovados para distribuição seguem pendentes.

## Windows — observação de RUNNING e estados pendentes no SCM (2026-12-02)

O runner Cognitiva em `flutter/windows/runner/service_control.h` agora possui `VerifyCognitivaServiceRunning`, uma verificação somente leitura de `QueryServiceStatusEx(SC_STATUS_PROCESS_INFO)`, com prazo limitado por `kStopTimeoutMilliseconds`. Após a aceitação de `StartServiceW`, o caminho Cognitiva apenas retorna sucesso se observar `SERVICE_RUNNING`. Se a consulta apresentar estado incompatível, falhar ou exceder o limite, retorna o erro correspondente e emite `COGNITIVA_PARTIAL state=start_unconfirmed`. Quando `StartServiceW` informa que o serviço já estava em execução, a versão Cognitiva observa novamente o estado antes de confirmar sucesso; uma observação não conclusiva gera `existing_run_unconfirmed`. A verificação exige `SERVICE_QUERY_STATUS` nos handles de serviço Cognitiva.

Na remoção, `StopService` continua aguardando `SERVICE_STOPPED`. Após sucesso nesse ponto, o runner emite `stopped_confirmed`. A solicitação `DeleteService` aceita produz `delete_requested`, e a resposta `ERROR_SERVICE_MARKED_FOR_DELETE` produz `delete_pending`. Nenhum desses estados declara que a exclusão do registro já foi concluída — o SCM pode concluir somente após o encerramento dos handles e de outras dependências. A lógica de remoção não tenta forçar a liberação do serviço ou contornar os mecanismos de acesso do Windows.

**Segurança e limites:** se a inicialização tiver sido aceita mas não confirmada por consulta posterior, a Cognitiva **não** realiza exclusão automática por esse motivo, pois o serviço pode estar em transição. A confirmação de `SERVICE_RUNNING` é uma fotografia do momento e não garante continuidade da execução, autorização de acesso remoto ou conclusão de instalação MSI. Somente a distribuição Cognitiva recebe esta camada; o RustDesk original permanece com o comportamento anterior. Atualizados os testes estáticos `scripts/test_cognitiva_runner_identity.py` e `scripts/verify_cognitiva_msi_safety.py`, sem executá-los. As ações MSI continuam desativadas (`Condition="0"`), sem compilação, testes Windows, homologação ou publicação; também permanecem pendentes os certificados do publicador autorizados.

## Windows — monitoramento limitado das transições SCM (2026-12-02)

O runner `flutter/windows/runner/service_control.h` passou a usar `WaitForCognitivaServiceState` no perfil Cognitiva para observar inicialização (`SERVICE_RUNNING`) e parada (`SERVICE_STOPPED`). Essa rotina consulta `QueryServiceStatusEx`, admite somente estados intermediários esperados, usa `dwCheckPoint` para detectar progresso e limita o tempo sem avanço usando `dwWaitHint` normalizado. Mesmo quando o serviço comunica dicas de espera excessivas, há um limite absoluto de `kStopTimeoutMilliseconds` (30 segundos), com intervalos de consulta limitados. Falhas de consulta, estados incompatíveis, estagnação e timeout encerram a espera sem tentar alterar automaticamente o serviço.

A função `VerifyCognitivaServiceRunning` passou a usar esse observador. A rotina `StopCognitivaService` consulta a situação atual, solicita `SERVICE_CONTROL_STOP` uma vez quando necessário e espera a confirmação do estado parado com o mesmo mecanismo, sem repetir comandos de parada. O caminho original do RustDesk ainda chama `StopService`; o novo caminho é exclusivo do perfil Cognitiva. Solicitação de exclusão de serviço permanece identificada como pendente, sem confundir aceite do SCM com remoção concluída.

Foram atualizados `scripts/test_cognitiva_runner_identity.py` e `scripts/verify_cognitiva_msi_safety.py` com verificações fonte sobre progresso, limites de espera, isolamento de operações e comunicação de exclusão pendente. **Testes e compilação não foram executados.** Dependem de homologação real as variações de `dwWaitHint`, serviços em transição, falhas do SCM, encerramento de processo, autorização e coexistência com RustDesk. Ações MSI Cognitiva continuam desativadas (`Condition="0"`) e não existe autorização para publicação.

## Windows — inspeção de recuperação somente leitura (2026-12-02)

O runner Windows `flutter/windows/runner/service_control.h` passou a aceitar a operação Cognitiva `--service-control inspect-recovery CognitivaRemote <executável>`. O despacho continua restrito ao perfil compilado `COGNITIVA_REMOTE_DISTRIBUTION`, nome fixo `CognitivaRemote`, executável esperado e caminho válido. A rotina `InspectCognitivaRecovery` exige aprovação prévia dos controles de identidade do binário, Authenticode/pins, configuração do serviço e ACL. A consulta posterior usa apenas `SERVICE_QUERY_CONFIG | SERVICE_QUERY_STATUS | READ_CONTROL` e observa `QueryServiceStatusEx`.

A inspeção produz no stderr um registro `COGNITIVA_RECOVERY version=1 state=<estado> action=<orientação> checkpoint=<número> wait_hint_ms=<número>`. Os estados são provenientes de uma lista fixa (`running`, `stopped`, `start_pending`, `stop_pending`, `continue_pending`, `pause_pending`, `paused`, `unknown`) e a ação é exclusivamente `observe_or_review` ou `manual_review`. Não imprime caminhos, contas, identificadores do dispositivo nem dados sensíveis; não chama `StartServiceW`, `DeleteService`, `ControlService`, `ChangeServiceConfigW` ou repetição automática de comandos.

**Limites:** a fotografia única do SCM não prova que o serviço está travado, tampouco comprova a integridade futura ou uma recuperação efetiva; um estado pendente deve ser interpretado apenas como necessidade de observação/revisão. A falta do serviço retorna erro; não é tratada como recuperação concluída. Ações MSI Cognitiva continuam desligadas (`Condition="0"`), e a inspeção não está conectada a uma ação MSI ativa. Atualizados testes estáticos em `scripts/test_cognitiva_runner_identity.py` e auditoria em `scripts/verify_cognitiva_msi_safety.py`. Compilação, testes e homologação Windows não executados; certificado real do publicador ainda depende de definição.

## Windows — comparação de amostras para inspeção de recuperação (2026-12-02)

A operação `inspect-recovery` no runner `flutter/windows/runner/service_control.h` passou a coletar **duas amostras somente leitura** do estado SCM, com intervalo fixo e limitado de 200 ms. A saída versionada `COGNITIVA_RECOVERY version=2` informa `state`, `previous_state`, `trend`, `action`, `checkpoint`, `previous_checkpoint`, `wait_hint_ms` e `observation_ms`. `trend=state_changed` identifica estados distintos, `checkpoint_changed` identifica avanço/mudança de checkpoint no mesmo estado e `unchanged` informa que nenhuma dessas duas diferenças foi observada nesse intervalo. Os nomes de estado, tendência e orientação são literais limitados pelo código; não são incluídos nomes de contas, caminhos, tokens ou argumentos.

Antes da primeira amostra, o runner valida executável, certificado autorizado, registro e ACL do serviço. Depois da segunda amostra, **refaz a validação de configuração e ACL** no handle de SCM antes de emitir um resultado de observação bem-sucedido. Não executa comandos para alterar, iniciar, interromper ou excluir o serviço; a pequena espera somente intercala duas consultas. Registros gerados em execuções distintas podem ser comparados por um operador ou ferramenta externa, mas não há persistência, correlação automática ou afirmação de recorrência. A tendência `unchanged` **não comprova travamento**, pois o intervalo de observação é curto.

Foram atualizados `scripts/test_cognitiva_runner_identity.py` e `scripts/verify_cognitiva_msi_safety.py`. Compilação, testes e homologação Windows não executados. Ações MSI Cognitiva permanecem desligadas (`Condition="0"`) e a definição dos pins de assinatura aprovados continua pendente.

## Windows — consolidação do contrato de resultado e evidência (2026-12-02)

O resultado final dos comandos de serviço na distribuição Cognitiva foi atualizado para `COGNITIVA_RESULT version=2`, que distingue `status` (sucesso/falha do comando), `category` (classificação do erro) e `evidence` (qual observação foi efetivamente confirmada). Esse campo assume valores de uma lista fixa: `running_observed` para criação/reutilização que passou pela observação de `SERVICE_RUNNING`, `preflight_only` para as inspeções de instalação/remoção, `snapshot_only` para `inspect-recovery` e `not_confirmed` quando o retorno não comprova estado final. O código Win32 original continua sendo a saída do processo, sem mudança de semântica para os consumidores.

Uma operação `remove` pode retornar sucesso tanto quando o serviço já está ausente quanto quando `DeleteService` apenas aceita o pedido de exclusão. Por isso, mesmo nesse caso, o resultado utiliza `evidence=not_confirmed` e **não** declara remoção concluída. O `COGNITIVA_PARTIAL` continua distinguindo `delete_requested` de `delete_pending`. Falhas secundárias de rollback permanecem registradas separadamente, sem mascarar o erro principal.

Esta etapa consolida os diagnósticos, mas não comprova que o executável foi compilado, testado, instalado ou homologado. Foram atualizados os marcadores em `scripts/test_cognitiva_runner_identity.py` e `scripts/verify_cognitiva_msi_safety.py`, sem executá-los. O MSI Cognitiva permanece com ações de serviço desativadas (`Condition="0"`). Como próxima prioridade, revisar integralmente o escopo funcional do cliente remoto e fechar pendências de produto; não ampliar indefinidamente a instrumentação de serviço sem evidência de necessidade.
