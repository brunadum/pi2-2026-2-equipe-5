# 06 — Alteração de senhas e chaves

## Objetivo

Orientar os responsáveis pela manutenção do Fiado Control na alteração segura de senhas, credenciais e chaves utilizadas pelo sistema.

## 1. Tipos de credenciais

| Credencial | Finalidade |
|---|---|
| Senha de usuário | Autenticação na aplicação. |
| Senha administrativa | Acesso às funcionalidades administrativas. |
| Código do gerente | Autorização de operações específicas. |
| Senha do PostgreSQL | Autenticação no banco de dados. |
| Chave secreta do Django | Proteção de mecanismos de assinatura utilizados pelo framework. |
| Tokens e chaves externas | Autenticação em serviços e integrações, quando utilizados. |

## 2. Alteração de senhas de usuários

A alteração deve utilizar os mecanismos autorizados da aplicação.

Procedimento geral:

1. Identificar a conta que terá a senha alterada.
2. Acessar a funcionalidade autorizada de gerenciamento de usuários.
3. Utilizar o procedimento de alteração ou redefinição disponível.
4. Definir uma nova senha segura.
5. Salvar a alteração.
6. Validar a autenticação com a nova senha.
7. Verificar se a senha anterior deixou de funcionar.

Caso a interface não disponibilize essa funcionalidade, utilizar um procedimento administrativo implementado no backend que preserve o mecanismo de hash adotado pela aplicação.

Não alterar diretamente o campo senha_hash utilizando uma senha em texto puro.

## 3. Alteração do código do gerente

O código do gerente é utilizado para autorizar determinadas operações do sistema.

A alteração deve ser realizada por um responsável autorizado, utilizando a funcionalidade de configuração do código do gerente.

Após a alteração:

- Verificar se o novo código funciona.
- Verificar se o código anterior não é mais aceito.
- Restringir o compartilhamento do novo código.
- Não registrar seu valor em logs ou evidências.

## 4. Alteração da senha do PostgreSQL

Antes de alterar a senha do banco:

1. Realizar um backup.
2. Identificar o usuário utilizado pela aplicação.
3. Identificar todos os serviços que utilizam a credencial.
4. Planejar uma janela de manutenção.
5. Garantir acesso administrativo ao banco.

No ambiente Docker local, acessar o PostgreSQL com uma conta administrativa autorizada:

```bash
docker compose exec db psql -U admin -d fiadocontrol
```

Ajustar o usuário e o nome do banco conforme o ambiente.

No PostgreSQL, utilizar:

```sql
\password admin
```

O PostgreSQL solicitará a nova senha de forma interativa.

Após a alteração:

1. Atualizar as configurações de conexão utilizadas pelo backend.
2. Atualizar as configurações dos serviços dependentes.
3. Recriar os containers afetados.
4. Validar a comunicação com o PostgreSQL.
5. Consultar os logs.

Para recriar os serviços no ambiente local:

```bash
docker compose up -d --force-recreate
```

Alterar apenas uma variável no arquivo .env não modifica automaticamente a senha de um usuário existente no PostgreSQL.

Em bancos externos, como serviços gerenciados, utilizar o procedimento oficial do provedor.

## 5. Alteração da chave secreta do Django

A chave secreta deve ser exclusiva de cada ambiente e armazenada de forma segura.

Para gerar uma nova chave utilizando o Python e o Django disponíveis no container:

```bash
docker compose exec backend python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

O comando gera uma chave que deve ser tratada como informação confidencial.

Procedimento:

1. Identificar a configuração utilizada para fornecer SECRET_KEY ao Django.
2. Gerar uma nova chave em ambiente autorizado.
3. Atualizar o mecanismo seguro de configuração.
4. Recriar ou reiniciar os serviços necessários.
5. Validar a autenticação e as funcionalidades dependentes.

A alteração da chave pode invalidar sessões, assinaturas e outros valores que dependam dela.

Em produção, avaliar os impactos antes de realizar a substituição.

## 6. Alteração de tokens e chaves externas

Quando houver integrações com serviços externos:

1. Identificar a credencial utilizada.
2. Gerar uma nova credencial no serviço responsável.
3. Atualizar as configurações seguras da aplicação.
4. Validar o funcionamento da integração.
5. Revogar a credencial antiga.
6. Registrar a realização da manutenção sem incluir os valores secretos.

## 7. Credenciais no GitHub

Quando as automações utilizarem GitHub Actions, os segredos devem ser armazenados nas configurações autorizadas do repositório ou do ambiente.

Caminho habitual:

```text
Settings
  |
  +-- Secrets and variables
       |
       +-- Actions
```

Não inserir senhas ou tokens diretamente nos arquivos de workflow.

## 8. Credenciais comprometidas

Caso uma senha, chave ou token seja publicado indevidamente:

1. Revogar ou substituir a credencial imediatamente.
2. Atualizar os serviços dependentes.
3. Verificar os registros de acesso.
4. Avaliar possíveis acessos indevidos.
5. Comunicar os responsáveis pelo sistema.
6. Remover a informação dos arquivos e avaliar a necessidade de tratamento do histórico Git.

Excluir uma credencial de um arquivo não garante sua remoção do histórico do repositório.

## 9. Boas práticas de segurança

- Utilizar senhas fortes e exclusivas.
- Não compartilhar credenciais por canais públicos.
- Não versionar arquivos .env com valores reais.
- Não armazenar senhas em texto puro.
- Utilizar credenciais diferentes para desenvolvimento e produção.
- Restringir o acesso administrativo.
- Realizar backups antes de alterações críticas.
- Não publicar credenciais em prints, documentos ou logs.

## 10. Validação após alterações

- [ ] Nova credencial configurada corretamente.
- [ ] Credencial anterior revogada ou invalidada, quando aplicável.
- [ ] Containers em funcionamento.
- [ ] Conexão com o banco validada.
- [ ] Autenticação funcionando.
- [ ] Permissões preservadas.
- [ ] Logs sem exposição de informações sensíveis.

## Procedimentos de alteração de credenciais pela API

### Alteração da senha de um usuário

Endpoint:

PUT /api/usuarios/{id_usuario}

Exemplo de corpo JSON:

```json
{
    "senha": "SUBSTITUIR_POR_NOVA_SENHA_SEGURA"
}
```

A senha deve conter no mínimo 6 caracteres.

O backend utiliza a função make_password do Django
para gerar o hash da nova senha.

Caso o campo senha não seja informado ou esteja
vazio, a senha existente será preservada.

A operação exige autorização administrativa.

### Gerenciamento do código do gerente

Arquivo responsável:

`fiado-control/back_end/core/codigo_gerente.py`

| Método | Endpoint | Finalidade |
|---|---|---|
| GET | /api/configuracoes/codigo-gerente | Verificar se existe um código definido |
| PUT | /api/configuracoes/codigo-gerente | Definir ou alterar o código |
| POST | /api/autorizacoes/gerente | Validar o código e emitir uma autorização temporária |

### Primeira definição do código

Utilizar o método PUT com o campo codigo_novo.

O código deve ser uma sequência de exatamente
6 dígitos, enviada como texto no JSON.

A primeira definição não exige um código anterior.

### Alteração do código existente

Utilizar o método PUT com os campos:

- codigo_atual: código atualmente configurado.
- codigo_novo: novo código de 6 dígitos.

A alteração exige autorização administrativa.

O código anterior deve ser validado antes que
o novo código seja armazenado.

### Mecanismos de proteção

- O código é armazenado como hash.
- Cinco tentativas incorretas provocam bloqueio.
- O bloqueio possui duração de 60 segundos.
- Uma validação correta limpa o contador de falhas.
- O código e seu hash não são registrados na auditoria.
- A autorização emitida possui duração limitada.

### Operações que utilizam autorização do gerente

- Cadastro de usuários.
- Cancelamento de vendas por funcionários.
- Estorno de pagamentos por funcionários.
- Alteração de limites de crédito por funcionários.

### Códigos de resposta

| Código HTTP | Significado |
|---|---|
| 200 | Operação realizada com sucesso |
| 400 | Dados ou formato inválidos |
| 405 | Método não permitido |
| 409 | Código do gerente ainda não definido |
| 422 | Código incorreto ou código atual obrigatório |
| 429 | Bloqueio temporário por excesso de tentativas |

### Credenciais de demonstração

O comando seed possui usuários com senhas
predefinidas para demonstração.

Essas credenciais não devem ser utilizadas
em produção.

A alteração das senhas deve ser realizada pelos
mecanismos autorizados do sistema.

A execução repetida do seed não redefine
automaticamente a senha dos usuários existentes.

## Autenticação e gerenciamento de tokens JWT

O Fiado Control utiliza a biblioteca PyJWT para
emissão e validação de tokens de autenticação e
autorização.

### Token de autenticação

O token de autenticação é emitido durante o login.

| Configuração | Valor |
|---|---|
| Endpoint | POST /api/login/ |
| Algoritmo | HS256 |
| Validade | 24 horas |
| Chave | SECRET_KEY |
| Cabeçalho HTTP | Authorization: Bearer |

O token contém as seguintes informações:

- Identificador do usuário.
- E-mail.
- Perfil de acesso.
- Data e horário de expiração.

O middleware verifica a assinatura do token e consulta
o banco de dados para confirmar se o usuário permanece
ativo.

A senha do usuário é validada por meio da função
check_password do Django.

### Token de autorização do gerente

O token de autorização é emitido após a validação
do código do gerente.

| Configuração | Valor |
|---|---|
| Endpoint | POST /api/autorizacoes/gerente |
| Algoritmo | HS256 |
| Validade | 120 segundos |
| Cabeçalho HTTP | X-Autorizacao-Gerente |
| Tipo | autorizacao_gerente |

O token utiliza uma chave derivada da SECRET_KEY,
separando a assinatura da autorização do gerente
da assinatura utilizada no token de login.

A autorização é vinculada ao identificador do usuário
e possui verificação obrigatória de expiração.

### Impactos da alteração da SECRET_KEY

A alteração da SECRET_KEY provoca a invalidação
dos tokens de login e dos tokens de autorização
do gerente emitidos com a chave anterior.

Após a substituição da chave:

1. Atualizar a configuração do ambiente.
2. Recriar os containers que utilizam a chave.
3. Realizar novamente a autenticação.
4. Validar as funcionalidades protegidas.
5. Validar a autorização de operações restritas.

No ambiente Docker local, executar:

```bash
docker compose config --quiet
docker compose up -d --force-recreate backend
docker compose ps
```

Em produção, realizar a substituição da chave
durante uma manutenção planejada.

### Alteração da senha e tokens existentes

A alteração da senha de um usuário não invalida
automaticamente os tokens JWT anteriormente emitidos,
conforme a implementação atual.

A desativação da conta impede sua autenticação
pelo middleware.

Como melhoria futura, recomenda-se implementar
um mecanismo de revogação individual de tokens.

### Arquivos de referência

- [Configurações do Django](../../fiado-control/back_end/config/settings.py)
- [Autenticação JWT](../../fiado-control/back_end/core/middleware.py)
- [Emissão do token de login](../../fiado-control/back_end/core/views.py)
- [Autorização do gerente](../../fiado-control/back_end/core/autorizacao_gerente.py)
- [Código do gerente](../../fiado-control/back_end/core/codigo_gerente.py)
- [Gerenciamento de usuários](../../fiado-control/back_end/core/usuarios.py)

## Navegação

- [Voltar ao índice do KT](README.md)
- [Anterior: Usuários e perfis](05-usuarios-perfis.md)
