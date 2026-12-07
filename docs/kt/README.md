# Transferência de Conhecimento (KT) — Fiado Control

## Objetivo

Esta documentação tem como finalidade facilitar a transferência de conhecimento do Fiado Control, permitindo que novos desenvolvedores e responsáveis técnicos possam instalar, configurar, operar e realizar a manutenção do sistema.

## Público-alvo

- Desenvolvedores.
- Administradores do sistema.
- Responsáveis pela manutenção.
- Equipes responsáveis pela implantação.

## Documentação técnica

| Documento | Descrição |
|---|---|
| [01 — Instalação do zero](01-instalacao.md) | Preparação e execução do sistema utilizando Docker. |
| [02 — Variáveis de ambiente](02-variaveis-ambiente.md) | Descrição das configurações do sistema. |
| [03 — Integração contínua (CI)](03-ci.md) | Execução de testes e verificações automatizadas. |
| [04 — Logs](04-logs.md) | Consulta de registros e diagnóstico de problemas. |
| [05 — Usuários e perfis](05-usuarios-perfis.md) | Criação e gerenciamento de usuários e permissões. |
| [06 — Senhas e chaves](06-senhas-chaves.md) | Alteração e gerenciamento seguro de credenciais. |
| [Banco de dados](banco-de-dados.md) | Modelagem, migrações, seed, backup e restauração. |
| [Arquitetura do backend](arquitetura.md) | Fluxo de uma requisição, módulos, autenticação, perfis e auditoria. |
| [Regras de negócio no código](regras-no-codigo.md) | Arquivo, função e teste de cada regra de negócio. |
| [Testes do backend](testes-backend.md) | Como rodar a suíte de testes a partir de um clone novo. |
| [Adicionar uma rota](adicionar-rota.md) | Passo a passo para criar uma rota: view, URL, permissão, auditoria, migração, teste e Swagger. |
| [07 — Front-end: estrutura](07-frontend-estrutura.md) | Pastas, camada de acesso à API, autenticação e como adicionar uma tela. |
| [08 — Front-end: telas](08-frontend-telas.md) | Cada tela com a rota que consome, o perfil que acessa e o RF que atende. |
| [09 — Front-end: conferência por perfil](09-frontend-conferencia-perfis.md) | Lista de verificação da interface com gerente e funcionário. |
| [10 — Front-end: aparelhos e navegadores](10-frontend-compatibilidade.md) | Aparelhos e navegadores testados, limitações conhecidas e como repetir os testes. |

## Boas práticas

- Utilizar dados fictícios durante testes e validações.
- Não publicar credenciais reais no repositório.
- Realizar backups antes de modificar o banco de dados.
- Validar as alterações antes de integrá-las à branch main.
- Manter a documentação atualizada.
- Preservar o histórico das operações do sistema.

## Navegação

[Voltar ao README principal](../../README.md)
