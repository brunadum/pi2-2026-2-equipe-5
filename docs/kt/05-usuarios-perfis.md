# 05 — Criação de usuários e perfis

## Objetivo

Orientar o gerenciamento de usuários, perfis e permissões de acesso ao Fiado Control.

## 1. Controle de acesso

O sistema utiliza perfis de acesso para restringir as funcionalidades disponíveis aos usuários.

Cada usuário deve possuir uma identificação individual e estar associado a um perfil.

## 2. Perfis do sistema

| Perfil | Finalidade |
|---|---|
| ADMIN | Gerenciamento administrativo e acesso às funcionalidades autorizadas para administradores. |
| COMUM | Acesso às operações autorizadas para usuários comuns. |

As permissões efetivas são definidas pelas regras de negócio do backend.

## 3. Estrutura do banco de dados

O gerenciamento de usuários utiliza as tabelas usuario e perfil.

```text
+-------------------+
|      perfil       |
+-------------------+
| id                |
| nome              |
| descricao         |
+---------+---------+
          |
          | 1:N
          |
+---------v---------+
|      usuario      |
+-------------------+
| id_usuario        |
| nome              |
| email             |
| senha_hash        |
| id_perfil         |
| ativo             |
+-------------------+
```

Um perfil pode estar associado a vários usuários.

## 4. Perfis iniciais

Os perfis ADMIN e COMUM são disponibilizados pelos scripts de inicialização do banco de dados.

Arquivo de referência:

`init-scripts/02-seed.sql`

A execução dos scripts ocorre durante a inicialização de um banco novo.

Em bancos existentes, devem ser utilizados procedimentos de atualização compatíveis com a estrutura atual.

## 5. Criação de usuários

A criação de usuários deve ser realizada pela interface administrativa ou pela funcionalidade autorizada da API.

Procedimento geral:

1. Acessar o sistema com um usuário administrador.
2. Acessar a funcionalidade de gerenciamento de usuários.
3. Selecionar a opção de cadastro.
4. Informar o nome do usuário.
5. Informar o e-mail.
6. Definir uma senha segura.
7. Selecionar o perfil de acesso.
8. Salvar o cadastro.
9. Validar a autenticação e as permissões.

## 6. Criação de perfis

Os perfis devem respeitar as regras de autorização implementadas no backend.

Antes de criar um novo perfil:

1. Identificar as permissões necessárias.
2. Verificar os perfis existentes.
3. Analisar as regras de autorização do backend.
4. Implementar as alterações necessárias.
5. Criar uma migração ou procedimento controlado de atualização, quando necessário.
6. Executar testes de autorização.

Apenas adicionar um perfil ao banco de dados não garante que suas permissões sejam reconhecidas pela aplicação.

## 7. Alteração de perfil

O administrador deve utilizar a funcionalidade de gerenciamento de usuários para alterar o perfil associado a uma conta.

Após a alteração, devem ser verificadas as permissões concedidas e removidas.

Evite conceder privilégios administrativos sem necessidade.

## 8. Consulta dos perfis no banco de dados

Para acessar o PostgreSQL no ambiente Docker:

```bash
docker compose exec db psql -U admin -d fiadocontrol
```

Substitua o usuário e o nome do banco caso sejam diferentes no ambiente configurado.

Consultar os perfis:

```sql
SELECT id, nome, descricao
FROM perfil
ORDER BY id;
```

Consultar os usuários sem expor os hashes das senhas:

```sql
SELECT
    u.id_usuario,
    u.nome,
    u.email,
    p.nome AS perfil,
    u.ativo
FROM usuario u
LEFT JOIN perfil p
    ON u.id_perfil = p.id
ORDER BY u.id_usuario;
```

Para sair do PostgreSQL:

```sql
\q
```

Essas consultas devem ser executadas somente por responsáveis autorizados.

## 9. Armazenamento de senhas

As senhas não devem ser armazenadas em texto puro.

O campo senha_hash é destinado ao armazenamento da representação protegida da senha.

A criação e alteração de senhas devem utilizar os mecanismos de autenticação implementados no backend.

Não inserir senhas diretamente no campo senha_hash por comandos SQL.

## 10. Desativação de usuários

Quando uma conta não precisar mais acessar o sistema, recomenda-se utilizar o procedimento de desativação disponibilizado pela aplicação, preservando o histórico das operações.

A exclusão definitiva de registros deve considerar os vínculos existentes com vendas e operações financeiras.

## 11. Validação das permissões

- [ ] Administrador consegue acessar as funções autorizadas.
- [ ] Usuário comum possui acesso restrito.
- [ ] Usuário inativo não consegue autenticar-se.
- [ ] Senhas não são armazenadas em texto puro.
- [ ] Operações administrativas exigem autorização.
- [ ] Alterações de perfil são refletidas nas permissões.

## 12. Boas práticas

- Utilizar contas individuais.
- Evitar o compartilhamento de credenciais.
- Conceder apenas as permissões necessárias.
- Desativar contas que não são mais utilizadas.
- Utilizar dados fictícios durante os testes.
- Preservar o histórico das operações.

## Inicialização automática de usuários e perfis

O projeto possui um comando personalizado do Django
responsável pela geração de dados sintéticos para demonstração.

Arquivo de referência:

`fiado-control/back_end/core/management/commands/seed.py`

O comando é executado automaticamente durante a
inicialização do backend pelo Docker Compose.

Também pode ser executado manualmente em um ambiente
de demonstração:

```bash
docker compose exec backend python manage.py seed
```

### Compatibilidade dos perfis

| Perfil preferencial | Perfil alternativo |
|---|---|
| GERENTE | ADMIN |
| FUNCIONARIO | COMUM |

O comando procura os perfis existentes antes de criar
novos registros.

### Usuários de demonstração

| E-mail | Perfil |
|---|---|
| gerente@fiadocontrol.local | Gerente ou administrador |
| funcionario@fiadocontrol.local | Funcionário ou usuário comum |

As senhas são armazenadas utilizando a função
make_password do Django.

Os usuários existentes são identificados pelo e-mail.
A execução do seed não redefine automaticamente
as senhas desses usuários.

### Dados de demonstração

O comando é responsável pela inicialização de:

- Perfis de acesso.
- Usuários de demonstração.
- Configurações iniciais.
- 20 produtos sintéticos.
- 30 clientes sintéticos.
- 48 vendas sintéticas.
- Itens de vendas.
- Parcelas e recebimentos.
- Registros de auditoria de crédito.

### Prevenção de duplicidade

O comando verifica a existência de perfis, usuários
e produtos antes de inserir novos registros.

A geração em massa dos clientes e das vendas é
interrompida quando existem clientes com o prefixo
de CPF sintético utilizado pelo seed.

Essa verificação reduz a criação de registros duplicados,
mas não representa uma validação completa da integridade
dos dados existentes.

### Cuidados em produção

O seed foi desenvolvido para ambientes de demonstração.

Não deve ser executado em bancos de produção.

Antes da implantação em produção, deve-se revisar
o comando de inicialização do Docker Compose para
impedir a criação automática de usuários com senhas
predefinidas e dados de demonstração.

## Gerenciamento de usuários pela API

O gerenciamento de usuários está implementado no arquivo:

`fiado-control/back_end/core/usuarios.py`

### Endpoints disponíveis

| Método | Endpoint | Finalidade |
|---|---|---|
| GET | /api/usuarios | Listar usuários |
| POST | /api/usuarios | Cadastrar usuário |
| GET | /api/usuarios/{id_usuario} | Consultar usuário |
| PUT | /api/usuarios/{id_usuario} | Atualizar usuário |

As operações administrativas são protegidas pelo
controle de acesso do backend.

O cadastro também admite o mecanismo de autorização
do gerente.

### Cadastro de usuário

Exemplo de corpo JSON para uma requisição POST:

```json
{
    "nome": "Usuario de Teste",
    "email": "teste@example.com",
    "senha": "SUBSTITUIR_POR_SENHA_SEGURA",
    "perfil": "COMUM",
    "ativo": true
}
```

Os dados apresentados são fictícios.

### Regras de validação

- O nome deve conter entre 2 e 100 caracteres.
- O e-mail deve possuir formato válido e ser único.
- A senha deve conter no mínimo 6 caracteres.
- O perfil deve ser ADMIN ou COMUM.
- O campo ativo deve possuir valor booleano.
- O perfil padrão é COMUM.
- O estado inicial padrão é ativo.

### Compatibilidade de perfis

| Valor recebido | Perfil normalizado |
|---|---|
| ADMIN | ADMIN |
| GERENTE | ADMIN |
| COMUM | COMUM |
| FUNCIONARIO | COMUM |

O backend procura os registros ADMIN e COMUM na
tabela perfil durante o cadastro e a edição.

Não existe uma rota específica para cadastrar
novos tipos de perfis na implementação analisada.

A criação de perfis adicionais exige alterações
nas regras de autorização e na estrutura de dados
quando necessário.

### Desativação e reativação

A desativação de um usuário pode ser realizada
por meio de uma requisição PUT:

```json
{
    "ativo": false
}
```

Para reativar:

```json
{
    "ativo": true
}
```

O sistema impede que o administrador desative
a própria conta ou remova seu próprio perfil ADMIN.

### Auditoria e segurança

As operações de criação e edição de usuários
são registradas na auditoria do sistema.

As senhas são protegidas pela função make_password
do Django e não são retornadas nas consultas de usuários.

### Códigos de resposta

| Código HTTP | Significado |
|---|---|
| 200 | Consulta ou atualização bem-sucedida |
| 201 | Usuário criado |
| 400 | Dados inválidos ou perfil inexistente |
| 404 | Usuário não encontrado |
| 405 | Método não permitido |
| 409 | E-mail duplicado |
| 422 | Tentativa de autobloqueio |


## Navegação

- [Voltar ao índice do KT](README.md)
- [Anterior: Logs](04-logs.md)
- [Próximo: Senhas e chaves](06-senhas-chaves.md)
