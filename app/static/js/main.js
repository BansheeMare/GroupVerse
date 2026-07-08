// =========================================================
// GroupVerse — main.js (comportamentos globais)
// =========================================================
(function () {
  "use strict";

  window.GH = window.GH || {};

  GH.getCsrfToken = function () {
    const meta = document.querySelector('meta[name="csrf-token"]');
    return meta ? meta.getAttribute("content") : "";
  };

  // ------------------------------------------------- Tema claro/escuro
  function initTema() {
    const html = document.documentElement;
    const salvo = localStorage.getItem("gh_tema") || "escuro";
    html.setAttribute("data-tema", salvo);
    atualizarIconeTema(salvo);

    const btn = document.getElementById("btnTema");
    if (btn) {
      btn.addEventListener("click", function () {
        const atual = html.getAttribute("data-tema") === "escuro" ? "claro" : "escuro";
        html.setAttribute("data-tema", atual);
        localStorage.setItem("gh_tema", atual);
        atualizarIconeTema(atual);
      });
    }
  }

  function atualizarIconeTema(tema) {
    const lua = document.getElementById("iconeLua");
    const sol = document.getElementById("iconeSol");
    if (!lua || !sol) return;
    if (tema === "escuro") {
      lua.style.display = "block";
      sol.style.display = "none";
    } else {
      lua.style.display = "none";
      sol.style.display = "block";
    }
  }

  // ------------------------------------------------- Menu mobile + dropdown usuário
  function initMenus() {
    const toggle = document.getElementById("menuToggle");
    const nav = document.getElementById("navPrincipal");
    if (toggle && nav) {
      toggle.addEventListener("click", function () {
        const aberto = nav.classList.toggle("aberto");
        toggle.setAttribute("aria-expanded", aberto ? "true" : "false");
      });
    }

    const btnUsuario = document.getElementById("btnUsuario");
    const dropdown = document.getElementById("dropdownUsuario");
    if (btnUsuario && dropdown) {
      btnUsuario.addEventListener("click", function (e) {
        e.stopPropagation();
        dropdown.classList.toggle("aberto");
      });
      document.addEventListener("click", function (e) {
        if (!dropdown.contains(e.target)) dropdown.classList.remove("aberto");
      });
    }
  }

  // ------------------------------------------------- Toasts (auto-dismiss + fechar)
  function initToasts() {
    document.querySelectorAll("[data-toast]").forEach(function (toast) {
      const fechar = toast.querySelector(".toast__fechar");
      const remover = () => {
        toast.style.opacity = "0";
        toast.style.transform = "translateX(30px)";
        setTimeout(() => toast.remove(), 220);
      };
      if (fechar) fechar.addEventListener("click", remover);
      setTimeout(remover, 5000);
    });
  }

  GH.toast = function (mensagem, tipo) {
    tipo = tipo || "info";
    const container = document.getElementById("toasts");
    if (!container) return;
    const el = document.createElement("div");
    el.className = "toast toast--" + tipo;
    el.setAttribute("data-toast", "");
    el.innerHTML = '<span></span><button class="toast__fechar" aria-label="Fechar">&times;</button>';
    el.querySelector("span").textContent = mensagem;
    container.appendChild(el);
    initToasts();
  };

  // ------------------------------------------------- Modal de confirmação genérico
  function initConfirmacoes() {
    let formPendente = null;
    const overlay = document.getElementById("overlayConfirmacao");
    if (!overlay) return;
    const msgEl = overlay.querySelector("[data-modal-mensagem]");
    const btnConfirmar = overlay.querySelector("[data-modal-confirmar]");
    const btnCancelar = overlay.querySelector("[data-modal-cancelar]");

    document.querySelectorAll("form[data-confirmar]").forEach(function (form) {
      form.addEventListener("submit", function (e) {
        if (form.dataset.confirmado === "1") return;
        e.preventDefault();
        formPendente = form;
        msgEl.textContent = form.getAttribute("data-confirmar") || "Tem certeza?";
        overlay.classList.add("aberto");
      });
    });

    btnConfirmar.addEventListener("click", function () {
      overlay.classList.remove("aberto");
      if (formPendente) {
        formPendente.dataset.confirmado = "1";
        formPendente.submit();
      }
    });
    btnCancelar.addEventListener("click", function () {
      overlay.classList.remove("aberto");
      formPendente = null;
    });
    overlay.addEventListener("click", function (e) {
      if (e.target === overlay) {
        overlay.classList.remove("aberto");
        formPendente = null;
      }
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    initTema();
    initMenus();
    initToasts();
    initConfirmacoes();
  });
})();
