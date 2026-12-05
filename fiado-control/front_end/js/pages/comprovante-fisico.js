// Página "Comprovante físico": anexa depois da venda o comprovante em papel da loja (foto ou PDF).
(function () {
  const FC = window.FC;
  FC.ui.initSidebar();

  // Gerente volta para Configurações; funcionário, para a tela de venda.
  const voltar = document.getElementById("link-voltar");
  if (FC.auth.perfil() === "gerente") {
    voltar.href = "configuracoes.html";
    voltar.setAttribute("aria-label", "Voltar para Configurações");
    voltar.title = "Voltar para Configurações";
  } else {
    voltar.href = "nova-venda.html";
    voltar.setAttribute("aria-label", "Voltar para Nova Venda");
    voltar.title = "Voltar para Nova Venda";
  }

  const alvo = document.getElementById("anexo-form");
  const formulario = FC.anexoFisico.montar(alvo, {
    aoConcluir: () => formulario.limpar(),
  });
})();
