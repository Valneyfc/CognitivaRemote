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
2. Logotipos SVG claro/escuro e ícone vetorial Cognitiva aplicados à interface Flutter padrão; ainda produzir e substituir os ícones binários do executável (ICO/PNG) e recursos de instalador.
3. Auditar referências a nomes de processo, caminhos, serviços, atualizador, associação de URI e assinaturas.
4. Configurar a compilação e assinatura dos artefatos sob controle da Cognitiva.
5. Testar compatibilidade com servidores OSS e mecanismos de segurança.
6. Revisar requisitos de distribuição sob AGPL-3.0 e licenças de dependências.

## Registro de alterações

- 2026-12-01: criada a organização de branches `develop` e `feature/branding`; ajustados os metadados Windows do nome comercial e documentados os limites da personalização.
- 2026-12-01: adicionada identidade textual Cognitiva Remote na tela inicial padrão e título Flutter para desktop. Clientes com branding customizado continuam utilizando seu fluxo de logo e nome existente. A interface ainda requer compilação e revisão visual.

- 2026-12-01: adicionados `flutter/assets/cognitiva_remote_logo_light.svg` e `flutter/assets/cognitiva_remote_logo_dark.svg`, usados no cabeçalho padrão via `SvgPicture.asset` com seleção pelo tema. Os recursos de ícone do sistema/instalador seguem os originais e não devem ser distribuídos como identidade final.

- 2026-12-01: a janela nativa Windows usa “Cognitiva Remote” somente quando o nome original resolvido é “RustDesk”; o mesmo título é utilizado na busca de janela existente para não romper o redirecionamento de URI. Nomes de clientes personalizados foram preservados.
- 2026-12-01: criado `flutter/assets/cognitiva_remote_icon.svg` e atualizado `loadIcon()` para usá-lo no cliente padrão. A origem binária de ícones, o nome do executável e as identificações de serviços/instalação permanecem originais por segurança até auditoria e build.
