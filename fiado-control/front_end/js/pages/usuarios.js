// Tela Usuários: lista a equipe e permite cadastrar, editar e inativar usuários.
(function () {
  const FC = window.FC;
  const { escapeHtml } = FC.format;
  const $ = (id) => document.getElementById(id);
  const PERFIS = FC.usuarios.PERFIS;

  const el = {
    corpo: $("usuarios-corpo"), wrap: $("tabela-wrap"), carregando: $("estado-carregando"), erro: $("estado-erro"),
    erroTexto: $("erro-texto"), tentar: $("btn-tentar"), aviso: $("aviso-local"), avisoTexto: $("aviso-local-texto"),
    novo: $("btn-novo"),
  };

  const state = { usuarios: [], editando: null, salvando: false };
  FC.ui.initSidebar();

  const iniciais = (nome) => {
    const p = nome.trim().split(/\s+/).filter(Boolean);
    return ((p[0]?.[0] || "") + (p.length > 1 ? p[p.length - 1][0] : "")).toUpperCase() || "?";
  };

  function mostrarAviso() {
    const t = FC.usuarios.aviso();
    el.aviso.hidden = !t;
    el.avisoTexto.textContent = t;
  }

  function renderLista() {
    el.corpo.innerHTML = state.usuarios.map((u) => `
      <tr class="${u.ativo ? "" : "inativo"}">
        <td><div class="usuario-cel"><span class="usuario-avatar" aria-hidden="true">${escapeHtml(iniciais(u.nome))}</span>
          <div><strong>${escapeHtml(u.nome)}</strong><small>${escapeHtml(u.email)}</small></div></div></td>
        <td class="cell-ink">${escapeHtml(u.rotuloPerfil)}</td>
        <td><span class="badge ${u.ativo ? "badge-ok" : "badge-muted"}">${u.ativo ? "Ativo" : "Inativo"}</span></td>
        <td class="cell-right"><span class="acoes-linha">
          <button type="button" data-editar="${escapeHtml(u.id)}">Editar</button>
          ${u.ativo ? `<button type="button" class="perigo" data-inativar="${escapeHtml(u.id)}">Inativar</button>` : `<button type="button" data-reativar="${escapeHtml(u.id)}">Reativar</button>`}
          <button type="button" class="perigo" data-excluir="${escapeHtml(u.id)}">Excluir</button>
        </span></td>
      </tr>`).join("");
    el.wrap.hidden = false;
  }

  async function carregar() {
    el.carregando.hidden = false; el.erro.hidden = true; el.wrap.hidden = true;
    try {
      state.usuarios = await FC.usuarios.listar();
      el.carregando.hidden = true;
      renderLista();
      mostrarAviso();
    } catch (e) {
      el.carregando.hidden = true;
      el.erro.hidden = false;
      el.erroTexto.textContent = e.mensagem || "Erro inesperado.";
    }
  }

  el.corpo.addEventListener("click", async (ev) => {
    const ed = ev.target.closest("[data-editar]");
    if (ed) return abrirModal(ed.dataset.editar);
    const rea = ev.target.closest("[data-reativar]");
    if (rea) {
      try {
        await FC.usuarios.reativar(rea.dataset.reativar);
        FC.ui.toast("Usuário reativado.");
        await carregar();
      } catch (e) { FC.ui.toast(e.mensagem || "Não foi possível reativar o usuário.", "erro"); }
      return;
    }
    const exc = ev.target.closest("[data-excluir]");
    if (exc) {
      const alvo = state.usuarios.find((x) => String(x.id) === String(exc.dataset.excluir));
      if (!alvo) return;
      const confirmou = await FC.ui.confirmar({
        titulo: "Excluir usuário?",
        mensagem: `${alvo.nome} será removido definitivamente e não poderá mais ser recuperado. Se ele já registrou vendas ou pagamentos, a exclusão não é permitida e o ideal é inativá-lo.`,
        rotuloConfirmar: "Excluir", perigo: true,
      });
      if (!confirmou) return;
      try {
        await FC.usuarios.excluir(alvo.id);
        FC.ui.toast("Usuário excluído.");
        await carregar();
      } catch (e) {
        const msg = e.status === 409
          ? "Este usuário já tem histórico no sistema e não pode ser excluído. Use \"Inativar\"."
          : e.status === 422
            ? "Você não pode excluir a sua própria conta."
            : (e.naoImplementado ? "A exclusão de usuários ainda não está disponível no servidor." : (e.mensagem || "Não foi possível excluir o usuário."));
        FC.ui.toast(msg, "erro");
      }
      return;
    }
    const inat = ev.target.closest("[data-inativar]");
    if (!inat) return;
    const u = state.usuarios.find((x) => String(x.id) === String(inat.dataset.inativar));
    if (!u) return;
    const sim = await FC.ui.confirmar({
      titulo: "Inativar usuário?",
      mensagem: `${u.nome} não poderá mais fazer login no sistema. Esta ação mantém o histórico de vendas e pagamentos.`,
      rotuloConfirmar: "Inativar", perigo: true,
    });
    if (!sim) return;
    try {
      await FC.usuarios.inativar(u.id);
      FC.ui.toast("Usuário inativado.");
      await carregar();
    } catch (e) { FC.ui.toast(e.mensagem || "Não foi possível inativar o usuário.", "erro"); }
  });


  // ----------------------------------------------------- modal: cadastrar e editar
  const m = {
    overlay: $("modal-usuario"), form: $("form-modal"), alerta: $("m-alerta"), salvar: $("m-salvar"), titulo: $("modal-usuario-titulo"),
    nome: $("m-nome"), cpf: $("m-cpf"), usuario: $("m-usuario"), email: $("m-email"), senha: $("m-senha"), senha2: $("m-senha2"),
    perfil: $("m-perfil"), perfilDesc: $("m-perfil-desc"), rotuloSenha: $("m-rotulo-senha"), reqSenha: $("m-req-senha"), dicaSenha: $("m-dica-senha"),
    blocoCpf: $("m-bloco-cpf"), blocoUsuario: $("m-bloco-usuario"),
  };
  m.perfil.innerHTML = Object.entries(PERFIS).map(([k, p]) => `<option value="${k}">${escapeHtml(p.rotulo)}</option>`).join("");
  FC.masks.mascaraCpf(m.cpf);
  const modal = FC.ui.criarModal(m.overlay);
  const CAMPOS = ["nome", "cpf", "usuario", "email", "senha", "senha2"];
  const editando = () => state.editando !== null;

  function erroModal(c, msg) {
    const e = $("m-e-" + c);
    e.textContent = msg || ""; e.hidden = !msg;
    m[c].closest(".form-field").classList.toggle("has-error", !!msg);
  }
  CAMPOS.forEach((c) => m[c].addEventListener("input", () => erroModal(c, "")));
  const descreverPerfil = () => { m.perfilDesc.textContent = PERFIS[m.perfil.value].descricao; };
  m.perfil.addEventListener("change", descreverPerfil);

  // Sem id = novo usuário; com id = edita o usuário escolhido na lista.
  function abrirModal(id) {
    const u = id !== undefined ? state.usuarios.find((x) => String(x.id) === String(id)) : null;
    state.editando = u ? u.id : null;
    m.form.reset(); CAMPOS.forEach((c) => erroModal(c, "")); m.alerta.hidden = true;
    const edicao = !!u;
    m.titulo.textContent = edicao ? "Editar usuário" : "Cadastro de Usuário";
    m.salvar.textContent = edicao ? "Salvar alterações" : "Cadastrar Usuário";
    // CPF e nome de usuário só existem no cadastro (o servidor ainda não os devolve para edição).
    m.blocoCpf.hidden = edicao;
    m.blocoUsuario.hidden = edicao;
    m.blocoUsuario.parentElement.classList.toggle("campo-unico", edicao);
    m.rotuloSenha.textContent = edicao ? "Nova senha" : "Senha";
    m.reqSenha.hidden = edicao;
    m.dicaSenha.hidden = !edicao;
    m.senha.placeholder = edicao ? "Manter senha atual" : "Mínimo de 6 caracteres";
    m.senha2.placeholder = edicao ? "Repita a nova senha" : "Repita a senha";
    m.perfil.value = u ? u.chavePerfil : "funcionario";
    if (u) { m.nome.value = u.nome; m.email.value = u.email; }
    descreverPerfil();
    modal.abrir();
  }

  function validarModal() {
    CAMPOS.forEach((c) => erroModal(c, ""));
    let ok = true;
    const falha = (c, t) => { erroModal(c, t); ok = false; };
    const edicao = editando();
    if (m.nome.value.trim().split(/\s+/).filter(Boolean).length < 2 || m.nome.value.trim().length < 5) falha("nome", "Informe o nome completo.");
    if (!edicao) {
      if (!FC.validators.validarCpf(m.cpf.value)) falha("cpf", m.cpf.value.trim() ? "CPF inválido." : "Informe o CPF.");
      if (m.usuario.value.trim().length < 3) falha("usuario", "Mínimo de 3 caracteres.");
    }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(m.email.value.trim())) falha("email", "Informe um e-mail válido.");
    if (!edicao || m.senha.value) {
      if (m.senha.value.length < 6) falha("senha", "Mínimo de 6 caracteres.");
      else if (m.senha2.value !== m.senha.value) falha("senha2", "As senhas não conferem.");
    }
    return ok;
  }

  m.form.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    if (state.salvando || !validarModal()) return;
    state.salvando = true; m.salvar.disabled = true; m.alerta.hidden = true;
    const edicao = editando();
    try {
      // Cadastrar exige o código do gerente (pedido com o formulário já validado); editar não.
      let autorizacao = "";
      if (!edicao) {
        const auth = await FC.autorizacao.exigir({ forcar: true });
        if (!auth.ok) return;
        autorizacao = auth.autorizacao;
      }
      await FC.usuarios.salvar(edicao ? state.editando : null, {
        nome: m.nome.value, email: m.email.value, senha: m.senha.value, chavePerfil: m.perfil.value,
        ...(edicao ? {} : { cpf: m.cpf.value, nomeUsuario: m.usuario.value }),
      }, { autorizacao });
      modal.fechar();
      FC.ui.toast(edicao ? "Usuário atualizado com sucesso." : "Usuário cadastrado com sucesso.");
      state.editando = null;
      state.salvando = false; m.salvar.disabled = false; // libera antes de recarregar a lista
      await carregar();
    } catch (e) {
      if (e.codigo === "email_duplicado") erroModal("email", e.mensagem);
      else { m.alerta.textContent = e.mensagem || (edicao ? "Não foi possível salvar o usuário." : "Não foi possível cadastrar o usuário."); m.alerta.hidden = false; }
    } finally { state.salvando = false; m.salvar.disabled = false; }
  });

  el.novo.addEventListener("click", () => abrirModal());
  el.tentar.addEventListener("click", carregar);

  carregar();
})();
