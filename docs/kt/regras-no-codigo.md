# KT — Regras de negócio no código

Este documento diz **onde está cada regra de negócio** do Fiado Control: o arquivo, a função e o teste que a protege. Ele serve para quem precisa mudar uma regra sem a ajuda da equipe. O texto das regras (RF/RN) está no documento de requisitos. A visão geral do backend está em [Arquitetura do backend](arquitetura.md).

- Todos os caminhos são relativos a `fiado-control/back_end/core/`.
- Nos testes, `arquivo::Classe::método` indica o teste. Para rodar um único teste: `python manage.py test core.arquivo.Classe.método`.
- "Sem teste" indica regra que ainda não tem teste automatizado.

## Como mudar uma regra com segurança

1. Encontre a regra na tabela e abra a função indicada.
2. Rode o teste indicado **antes** de mudar, para confirmar que ele passa.
3. Mude o código e ajuste ou crie o teste para o novo comportamento.
4. Se a resposta da API mudou (campos ou códigos de erro), atualize `openapi.py`.
5. Rode a suíte completa: `python manage.py test core --noinput`.

## 1. Crédito do cliente (RF06, RN01, RN02)

| Regra | Arquivo e função | Teste |
|---|---|---|
| A venda é recusada quando o valor passa do **limite disponível** (limite − saldo devedor). Vender exatamente o disponível é permitido | `views.py` → `_registrar_venda` (bloco `motivo = ...`) | `tests.py::RegrasNegocioTests::test_rn01_compara_valor_com_limite_disponivel_apos_venda`, `test_rn01_permite_venda_exatamente_no_limite_disponivel` |
| A venda é recusada quando o cliente tem **parcela vencida** (vencimento anterior a hoje). A parcela que vence hoje não bloqueia | `views.py` → `_registrar_venda`, usando o status de `financeiro.py` → `consultar_parcelas` | `tests.py::RegrasNegocioTests::test_rn02_usa_vencimento_real_mesmo_com_status_pendente`, `test_rn02_parcela_que_vence_hoje_nao_bloqueia_venda`, `test_rn02_parcial_vencida_bloqueia_ate_quitacao` |
| **Crédito bloqueado** recusa qualquer venda, mas ainda permite receber pagamentos | `views.py` → `_registrar_venda`; `credito.py` → `bloqueio` | `test_credito.py::BloqueioCreditoTests::test_bloqueio_impede_venda_e_desbloqueio_permite`, `test_bloqueio_preserva_divida_e_permite_baixa` |
| Ordem dos motivos de recusa: crédito bloqueado → parcela em atraso → limite excedido | `views.py` → `_registrar_venda` | `test_credito.py::BloqueioCreditoTests::test_desbloqueio_nao_ignora_atraso` |
| A venda recusada é gravada com `status = 'rejeitada'` e `motivo_rejeicao`, **sem parcelas** | `views.py` → `_registrar_venda` | `tests.py::VendasTests::test_limite_excedido_devolve_rejeitada` |
| Só o gerente altera limite e bloqueio. O limite pode ficar abaixo da dívida atual. Toda alteração é auditada | `credito.py` → `limite`, `bloqueio`, `_alterar`, `_auditar` | `test_credito.py::AlteracaoCreditoTests::test_gerente_define_limite_que_afeta_novas_vendas`, `test_idempotencia_e_limite_abaixo_da_divida`, `test_auditoria_persiste_ator_valores_motivo_e_horario` |
| Cliente novo nasce com o **limite padrão** da configuração (0 se não configurado) | `views.py` → `_cadastrar_cliente` (`opcoes['limite_padrao_cliente']`) | `test_configuracoes_tela.py::ConfiguracoesTelaTests::test_limite_padrao_aplicado_no_cadastro` |
| Vendas simultâneas não ultrapassam o limite (bloqueio da linha do cliente) | `views.py` → `_registrar_venda` (`_buscar_cliente(..., bloquear=True)`) | `tests.py::Issue46RegressaoTests::test_vendas_simultaneas_nao_excedem_limite` |

## 2. Exceções de crédito (RF07)

| Regra | Arquivo e função | Teste |
|---|---|---|
| Venda recusada por limite ou atraso abre uma solicitação de exceção pendente. Crédito bloqueado **não** abre | `views.py` → `_registrar_venda` (`MOTIVOS_EXCECAO`) | `test_excecoes.py::ExcecoesTests::test_limite_excedido_abre_solicitacao_pendente`, `test_parcela_em_atraso_abre_solicitacao_e_credito_bloqueado_nao` |
| Aprovar gera as parcelas do plano pedido e aprova a venda. Se o vencimento já passou, a primeira parcela vence hoje | `excecoes.py` → `decidir`, `_gerar_parcelas` | `test_excecoes.py::ExcecoesTests::test_aprovar_gera_parcelas_aprova_venda_e_audita`, `test_vencimento_vencido_na_espera_passa_para_hoje` |
| Negar mantém a venda rejeitada, sem parcelas | `excecoes.py` → `decidir` | `test_excecoes.py::ExcecoesTests::test_negar_mantem_venda_rejeitada_sem_parcelas` |
| Cada solicitação é decidida uma vez só (409) | `excecoes.py` → `decidir` | `test_excecoes.py::ExcecoesTests::test_decisao_unica` |
| Cliente bloqueado depois da solicitação não pode ser aprovado | `excecoes.py` → `decidir` | `test_excecoes.py::ExcecoesTests::test_cliente_bloqueado_depois_da_solicitacao_nao_pode_ser_aprovado` |
| Só o gerente decide; o funcionário só lista (ou decide com o código do gerente) | `excecoes.py` → `decidir` (`_acesso(..., escrita=True, aceita_autorizacao=True)`) | `test_excecoes.py::ExcecoesTests::test_funcionario_lista_mas_nao_decide` |

## 3. Vendas e parcelas (RF01)

| Regra | Arquivo e função | Teste |
|---|---|---|
| Venda **a prazo** exige `quantidade_parcelas`. As parcelas são mensais a partir do primeiro vencimento | `views.py` → `_registrar_venda`, `_somar_meses` | `tests.py::VendasTests::test_a_prazo_gera_parcelas_mensais`, `test_a_prazo_sem_quantidade_parcelas` |
| Venda **fiado** tem exatamente uma parcela | `views.py` → `_registrar_venda` | `tests.py::VendasTests::test_fiado_tem_uma_parcela`; `tests.py::ValidacoesEntradasTests::test_fiado_rejeita_multiplas_parcelas` |
| Valor dividido em centavos iguais; a **última parcela absorve o resto** | `views.py` → `_registrar_venda`; `excecoes.py` → `_gerar_parcelas` | `tests.py::VendasTests::test_ultima_parcela_absorve_centavos` |
| O primeiro vencimento não pode ser anterior a hoje (hoje é permitido) | `views.py` → `_registrar_venda` | `tests.py::ValidacoesEntradasTests::test_vencimento_passado_retorna_422_sem_gravar_venda`, `test_vencimento_hoje_e_permitido` |
| Com `itens`, a soma de quantidade × preço precisa ser igual ao `valor_total` | `views.py` → `_registrar_venda` (bloco de itens) | `test_contrato_v1.py::ContratoV1Tests::test_venda_com_itens_listagem_e_comprovante_seguem_o_schema` (caso válido); recusa por soma diferente: sem teste |
| Venda e parcelas são gravadas juntas: se uma parcela falha, nada fica gravado | `views.py` → `_registrar_venda` (`transaction.atomic`) | `tests.py::Issue46RegressaoTests::test_falha_segunda_parcela_desfaz_venda_inteira` |

## 4. Juros e multa (RF10)

| Regra | Arquivo e função | Teste |
|---|---|---|
| **Cálculo único** de saldo, juros, multa e valor atualizado, usado por saldo, parcelas, pagamentos, dashboard e relatórios | `financeiro.py` → `consultar_parcelas` | `tests.py::Issue46RegressaoTests::test_saldo_e_dashboard_incluem_mesmos_encargos` |
| Modo `mensal_diaria` (salvo pela tela de configurações): **juros simples mensais proporcionais aos dias** (dias/30) e **multa diária**, só sobre o principal ainda em aberto em cada dia | `financeiro.py` → `consultar_parcelas` (ramo `modo == 'mensal_diaria'`) | `test_configuracoes_tela.py::ConfiguracoesTelaTests::test_salva_payload_da_tela_e_calcula_encargos_proporcionais`, `test_pagamento_parcial_reduz_base_dos_dias_seguinte` |
| Modo `unica` (legado de `/configuracoes/cobranca`): juros e multa aplicados uma vez sobre o principal vencido | `financeiro.py` → `consultar_parcelas` (ramo `else`) | `test_financeiro_sprint5.py::ConfiguracoesTests::test_consulta_e_alteracao_persistem_e_afetam_encargos` |
| Encargos só correm depois do vencimento. Pagar antes do vencimento reduz a base | `financeiro.py` → `consultar_parcelas` | `tests.py::Issue46RegressaoTests::test_pagamento_antes_do_vencimento_reduz_base_dos_encargos` |
| As taxas são validadas e a alteração é auditada; só o gerente altera | `configuracoes.py` → `cobranca`, `sistema`, `_persistir`, `auditar` | `test_financeiro_sprint5.py::ConfiguracoesTests::test_taxas_invalidas_nao_alteram_configuracao`, `test_funcionario_nao_consulta_nem_altera`; `test_configuracoes_tela.py::ConfiguracoesTelaTests::test_precisao_de_taxa_fracionaria_preserva_033_porcento` |

## 5. Pagamentos (RF05)

| Regra | Arquivo e função | Teste |
|---|---|---|
| Baixa total ou parcial. O valor não pode passar do devido atualizado; parcela paga não recebe nova baixa | `views.py` → `_registrar_pagamento` | `tests.py::PagamentosTests::test_baixa_total`, `test_baixa_parcial`, `test_valor_acima_do_devido`, `test_parcela_ja_paga` |
| O valor recebido quita primeiro os **juros**, depois a **multa**, depois o principal | `views.py` → `_registrar_pagamento` (`juros_pagos`, `multa_paga`) | `tests.py::Issue46RegressaoTests::test_pagar_principal_nao_perdoa_encargos`, `test_quita_valor_atualizado_com_encargos`, `test_baixas_pequenas_nao_reaplicam_encargos` |
| Baixa parcial pode ser desligada na configuração (`permitir_venda_parcial`) | `views.py` → `_registrar_pagamento` | `test_configuracoes_tela.py::ConfiguracoesTelaTests::test_configuracao_impede_baixa_parcial_e_desconto_acima_teto` |
| Pagamentos simultâneos não ultrapassam a dívida | `views.py` → `_registrar_pagamento` (bloqueio cliente → parcela) | `tests.py::Issue46RegressaoTests::test_pagamentos_simultaneos_nao_excedem_divida` |
| O recebimento grava a forma de pagamento e o usuário logado | `views.py` → `_registrar_pagamento` | `test_integracao_jwt.py::JWTIntegracaoTests::test_recebimento_persiste_forma_e_autor_do_login` |

## 6. Desconto (RF10, RN03, RN04)

| Regra | Arquivo e função | Teste |
|---|---|---|
| Desconto reduz a dívida **sem contar como recebimento**. O desconto total quita a parcela | `descontos.py` → `desconto` | `test_financeiro_sprint5.py::DescontosTests::test_desconto_reduz_divida_sem_contar_como_recebimento`, `test_desconto_total_quita_parcela_sem_fabricar_recebimento` |
| O desconto não passa do devido nem do **percentual máximo** configurado, somando os descontos anteriores | `descontos.py` → `desconto` (`teto`, `politicas()['desconto_maximo_percentual']`) | `test_configuracoes_tela.py::ConfiguracoesTelaTests::test_descontos_repetidos_nao_ultrapassam_teto_da_parcela` |
| Exige motivo, só o gerente concede e é auditado (`desconto_pagamento`) | `descontos.py` → `desconto` | `test_financeiro_sprint5.py::DescontosTests::test_desconto_valida_valor_motivo_e_parcela`, `test_funcionario_nao_concede_desconto`, `test_falha_da_auditoria_desfaz_desconto` |

## 7. Cancelamento e estorno (RF13, RF14)

| Regra | Arquivo e função | Teste |
|---|---|---|
| Só venda **aprovada** e **sem recebimentos** pode ser cancelada (estorne antes). Motivo obrigatório; auditado | `operacoes_financeiras.py` → `cancelar_venda` | `test_cancelamento_estorno.py::CancelamentoEstornoTests::test_cancelar_venda_sem_pagamentos_libera_saldo_e_audita`, `test_nao_permite_cancelar_venda_com_pagamento_ativo_e_estorna_depois` |
| O estorno apaga o recebimento e reabre a parcela como `pendente` ou `atrasado`, conforme o vencimento. Motivo obrigatório; auditado | `operacoes_financeiras.py` → `estornar_pagamento` | `test_cancelamento_estorno.py::CancelamentoEstornoTests::test_nao_permite_cancelar_venda_com_pagamento_ativo_e_estorna_depois` |
| Só o gerente cancela e estorna (ou o funcionário com o código do gerente) | `operacoes_financeiras.py` (`_acesso(..., escrita=True, aceita_autorizacao=True)`) | `test_cancelamento_estorno.py::CancelamentoEstornoTests::test_permissao_e_validacao_motivo`; `test_codigo_gerente_auditoria.py::UsoDaAutorizacaoTests::test_token_libera_cancelamento_e_estorno_ao_funcionario` |

## 8. Código do gerente

| Regra | Arquivo e função | Teste |
|---|---|---|
| Código de **6 dígitos**; só o hash fica salvo e ele nunca vai para a auditoria | `codigo_gerente.py` → `codigo` (`FORMATO`, `make_password`) | `test_codigo_gerente_auditoria.py::DefinirCodigoTests::test_formato_do_codigo`, `test_primeira_definicao_guarda_so_o_hash_e_audita_sem_o_codigo` |
| Trocar o código exige o código atual | `codigo_gerente.py` → `codigo` | `test_codigo_gerente_auditoria.py::DefinirCodigoTests::test_troca_exige_codigo_atual_correto` |
| **5 erros seguidos bloqueiam por 60 s**, mesmo com o código certo; um acerto zera o contador | `codigo_gerente.py` → `MAX_FALHAS`, `BLOQUEIO_SEGUNDOS`, `_registrar_falha`, `_zerar_falhas` | `test_codigo_gerente_auditoria.py::AutorizarTests::test_bloqueio_apos_cinco_falhas_mesmo_com_codigo_certo`, `test_acerto_zera_falhas_anteriores` |
| A autorização vale **120 s**, só para quem digitou o código, e não serve como login | `autorizacao_gerente.py` → `emitir`, `valido` (`VALIDADE_SEGUNDOS`) | `test_codigo_gerente_auditoria.py::UsoDaAutorizacaoTests::test_token_de_outro_usuario_nao_serve`, `test_token_invalido_expirado_ou_de_outra_natureza_nao_serve`, `test_token_nao_funciona_como_login` |
| A autorização libera **somente**: alterar limite, cadastrar usuário, cancelar venda, estornar pagamento e decidir exceção | `credito.py` → `_acesso(aceita_autorizacao=True)`, nas funções `credito.limite`, `usuarios.usuarios` (POST), `operacoes_financeiras.*` e `excecoes.decidir` | `test_codigo_gerente_auditoria.py::UsoDaAutorizacaoTests::test_token_nao_libera_operacoes_fora_da_lista`, `test_token_libera_cadastro_de_usuario_mas_nao_a_listagem` |

## 9. Clientes (RF03)

| Regra | Arquivo e função | Teste |
|---|---|---|
| CPF obrigatório, válido (dígitos verificadores) e único, com ou sem máscara | `views.py` → `_cadastrar_cliente`; `validacoes.py` → `normalizar_cpf`, `cpf_valido` | `tests.py::ValidacoesEntradasTests::test_cpf_invalido_nao_cadastra`, `test_cpf_valido_com_e_sem_mascara_tem_mesma_identidade`; `tests.py::ClientesTests::test_cadastro_cpf_duplicado` |
| Telefone fixo ou celular com DDD (DDI 55 opcional); duplicados são removidos | `validacoes.py` → `normalizar_telefone` | `tests.py::ValidacoesEntradasTests::test_telefone_invalido_nao_cadastra`, `test_normaliza_telefones_validos_e_remove_duplicados` |
| Excluir é **lógico** (`ativo = false`) e só é permitido sem dívida | `views.py` → `cliente_detalhe` (método DELETE) | Exclusão sem dívida: `test_cliente_reativacao.py`. Recusa com dívida (`cliente_com_divida`): sem teste |
| Recadastrar o CPF de um cliente excluído **reativa** o mesmo cadastro (mantém histórico, limite e bloqueio) | `views.py` → `_cadastrar_cliente` | `test_cliente_reativacao.py::ReativacaoClienteTests::test_recadastrar_cliente_excluido_reativa_o_mesmo_registro`, `test_reativacao_preserva_bloqueio_e_limite_definidos_pelo_gerente` |
| Endereço opcional (`logradouro_bairro` até 255, `numero` até 20) | `views.py` → `_validar_endereco` | `test_cliente_reativacao.py::ReativacaoClienteTests::test_cadastro_novo_grava_endereco_e_rejeita_endereco_invalido` |
| Cadastro de cliente pelo funcionário pode ser desligado (`operador_cadastrar_cliente`) | `views.py` → `_cadastrar_cliente` | `test_configuracoes_tela.py::ConfiguracoesTelaTests::test_permissoes_de_operador_sao_aplicadas` |

## 10. Usuários, perfis e políticas fixas (RF08, RNF02)

| Regra | Arquivo e função | Teste |
|---|---|---|
| Perfis do banco `ADMIN`/`COMUM` viram `gerente`/`funcionario` na API | `models.py` → `Usuario.perfil` | `test_integracao_jwt.py::JWTIntegracaoTests::test_nomes_gerente_e_funcionario_do_seed_tambem_funcionam`, `test_perfil_desconhecido_nao_recebe_permissoes` |
| O perfil e o status ativo são relidos do banco a cada pedido (desativar vale na hora) | `credito.py` → `_usuario_atual`, `_acesso` | `test_integracao_jwt.py::JWTIntegracaoTests::test_usuario_inativo_nao_entra_e_token_existente_perde_acesso`, `test_perfil_atual_do_banco_prevalece_sobre_perfil_do_token` |
| Toda rota de `/api/` exige login (401 sem token válido); só login e documentação são públicos | `middleware.py` → `ExigirAutenticacaoMiddleware`, `ROTAS_PUBLICAS` | `test_autenticacao_rotas.py::RotasExigemLoginTests::test_toda_rota_recusa_requisicao_sem_token`, `test_token_invalido_ou_de_outra_chave_e_recusado` |
| Só o gerente gerencia usuários; ele não pode desativar a si mesmo nem tirar o próprio perfil `ADMIN` | `usuarios.py` → `usuarios`, `usuario_detalhe` (`auto_bloqueio_nao_permitido`) | `test_usuarios.py::GestaoUsuariosTests::test_bloqueia_acesso_comum_e_auto_bloqueio_admin` |
| E-mail único; senha com no mínimo 6 caracteres | `usuarios.py` → `usuarios` | `test_usuarios.py::GestaoUsuariosTests::test_criar_listar_e_login_novo_usuario` |
| **Políticas fixas** que a tela não pode desligar: bloquear venda com atraso, CPF obrigatório, sem senha na venda, relatórios só para o gerente | `configuracoes.py` → `POLITICAS_FIXAS`, `sistema` | `test_configuracoes_tela.py::ConfiguracoesTelaTests::test_politicas_obrigatorias_nao_sao_desativadas_por_configuracao` |
| Dashboard e relatórios só para o gerente | `relatorios.py` → `_acesso_leitura` | `test_dashboard_permissoes.py::DashboardPermissoesTests::test_funcionario_nao_pode_acessar_dashboard`; `test_financeiro_sprint5.py::RelatoriosTests::test_funcionario_nao_acessa_consolidado` |
| A exportação CSV impede fórmulas (proteção contra injeção em planilha) | `relatorios.py` → `_celula` | `test_financeiro_sprint5.py::RelatoriosTests::test_csv_preserva_acentos_e_impede_formulas` |

## 11. Auditoria (RF11)

| Regra | Arquivo e função | Teste |
|---|---|---|
| A auditoria é gravada na mesma transação; se ela falhar, a alteração é desfeita | `configuracoes.py` → `auditar`; `credito.py` → `_auditar` | `test_credito.py::AlteracaoCreditoTests::test_falha_de_auditoria_desfaz_limite`; `test_financeiro_sprint5.py::DescontosTests::test_falha_da_auditoria_desfaz_desconto` |
| A consulta junta as duas trilhas, da mais recente à mais antiga; só o gerente consulta | `auditoria.py` → `listar` | `test_codigo_gerente_auditoria.py::AuditoriaTests::test_reune_as_duas_trilhas_do_mais_recente_ao_mais_antigo`, `test_acesso_e_metodos` |

## 12. Comprovante físico (RF01)

| Regra | Arquivo e função | Teste |
|---|---|---|
| O tipo do arquivo vem do conteúdo (JPG, PNG, WEBP, HEIC, PDF), não do nome; outro conteúdo é recusado (415) | `comprovantes_fisicos.py` → `tipo_pelo_conteudo` | `test_comprovantes_fisicos.py::ComprovantesFisicosTests::test_tipo_vem_do_conteudo_e_nao_do_nome` |
| Arquivo acima de 10 MB (413), vazio ou ausente (400) é recusado | `comprovantes_fisicos.py` → `_anexar` | `test_arquivo_grande_vazio_ou_ausente_e_recusado` |
| Com `id_venda`, a venda precisa existir (404) e estar aprovada (422) | `comprovantes_fisicos.py` → `_anexar` | `test_venda_rejeitada_ou_cancelada_recusa`, `test_data_e_venda_invalidas` |
| Funcionário anexa; só o gerente lista e baixa | `comprovantes_fisicos.py` → `_anexar`, `_listar`, `arquivo` | `test_funcionario_anexa_mas_nao_lista_nem_baixa` |
| O arquivo fica no bucket privado; se o banco falhar, o arquivo é apagado; sem armazenamento, nada é gravado (503) | `comprovantes_fisicos.py` → `_anexar`; `armazenamento.py` | `test_falha_no_banco_remove_o_arquivo_enviado`, `test_armazenamento_fora_do_ar_nao_grava_registro` |
| O anexo é auditado (`anexo_comprovante_fisico`) na mesma transação | `comprovantes_fisicos.py` → `_anexar` | `test_anexar_sem_venda_guarda_no_bucket_e_audita` |

## Regras ainda sem teste

- Recusa de exclusão de cliente com dívida (`cliente_com_divida`, `views.py` → `cliente_detalhe`).
- Recusa de venda cujos itens não somam o `valor_total` (`valor_total_invalido`, `views.py` → `_registrar_venda`).

Para cobrir uma delas, use como modelo um teste da mesma tabela acima.
