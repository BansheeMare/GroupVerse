// =========================================================
// GroupVerse — busca.js (busca/filtro AJAX na home)
// =========================================================
(function () {
  "use strict";

  const campoBusca = document.getElementById("campoBusca");
  const btnBuscar = document.getElementById("btnBuscar");
  const selectCategoria = document.getElementById("selectCategoria");
  const selectTag = document.getElementById("selectTag");
  const filtrosPlataforma = document.getElementById("filtrosPlataforma");
  const grid = document.getElementById("gridGrupos");
  const resultadoInfo = document.getElementById("resultadoInfo");
  const paginacao = document.getElementById("paginacao");

  if (!grid) return;

  const ICONES_PLATAFORMA = { discord: "🎮 Discord", telegram: "✈️ Telegram", whatsapp: "💬 WhatsApp" };

  let estado = {
    q: campoBusca ? campoBusca.value : "",
    plataforma: (filtrosPlataforma && filtrosPlataforma.querySelector(".ativo")) ?
      filtrosPlataforma.querySelector(".ativo").dataset.plataforma : "",
    categoria: selectCategoria ? selectCategoria.value : "",
    tag: selectTag ? selectTag.value : "",
    pagina: 1,
  };

  let debounceTimer = null;
  let requisicaoAtual = 0;

  function escapeHtml(str) {
    const div = document.createElement("div");
    div.textContent = str || "";
    return div.innerHTML;
  }

  function montarCard(grupo) {
    const banner = grupo.banner_url ? `background-image:url('/static/${grupo.banner_url}')` : "";
    const icone = grupo.imagem_url ? `background-image:url('/static/${grupo.imagem_url}')` : "";
    const inicial = grupo.nome ? grupo.nome.charAt(0).toUpperCase() : "?";
    const tagsHtml = (grupo.tags || []).slice(0, 4).map(function (t) {
      return `<a class="tag" href="/?tag=${encodeURIComponent(t)}">#${escapeHtml(t)}</a>`;
    }).join("");
    const destaque = grupo.prioridade > 0 ? '<span class="card-grupo__prioridade">⭐ Destaque</span>' : "";

    return `
      <article class="card-grupo" data-plataforma="${grupo.plataforma}">
        <div class="card-grupo__banner" style="${banner}">
          <span class="card-grupo__plataforma">${ICONES_PLATAFORMA[grupo.plataforma] || grupo.plataforma}</span>
          ${destaque}
        </div>
        <div class="card-grupo__corpo">
          <div class="card-grupo__topo">
            <div class="card-grupo__icone" style="${icone}">${icone ? "" : inicial}</div>
          </div>
          <div>
            <div class="card-grupo__nome">${escapeHtml(grupo.nome)}</div>
            ${grupo.categoria_nome ? `<div class="card-grupo__categoria">${escapeHtml(grupo.categoria_nome)}</div>` : ""}
          </div>
          <p class="card-grupo__desc">${escapeHtml(grupo.descricao_curta)}</p>
          ${tagsHtml ? `<div class="card-grupo__tags">${tagsHtml}</div>` : ""}
          <div class="card-grupo__rodape">
            <div class="card-grupo__stats"><span>👁 ${grupo.visualizacoes}</span></div>
            <a class="btn-entrar" href="${grupo.url}">Ver grupo →</a>
          </div>
        </div>
      </article>`;
  }

  function renderizarSkeleton() {
    grid.innerHTML = Array.from({ length: 6 }).map(() => '<div class="skeleton"></div>').join("");
  }

  function buscar() {
    const meuId = ++requisicaoAtual;
    renderizarSkeleton();

    const params = new URLSearchParams();
    if (estado.q) params.set("q", estado.q);
    if (estado.plataforma) params.set("plataforma", estado.plataforma);
    if (estado.categoria) params.set("categoria", estado.categoria);
    if (estado.tag) params.set("tag", estado.tag);
    params.set("pagina", estado.pagina);

    fetch("/api/buscar?" + params.toString())
      .then((r) => r.json())
      .then((data) => {
        if (meuId !== requisicaoAtual) return; // resposta obsoleta, ignora

        if (!data.grupos || data.grupos.length === 0) {
          grid.innerHTML = `
            <div class="vazio" style="grid-column: 1/-1;">
              <div class="vazio__icone">🔍</div>
              <p>Nenhum grupo encontrado com esses filtros.</p>
            </div>`;
        } else {
          grid.innerHTML = data.grupos.map(montarCard).join("");
        }

        if (resultadoInfo) resultadoInfo.textContent = `${data.total} grupo(s) encontrado(s)`;
        renderizarPaginacao(data);

        const url = new URL(window.location);
        url.searchParams.set("pagina", estado.pagina);
        estado.q ? url.searchParams.set("q", estado.q) : url.searchParams.delete("q");
        estado.plataforma ? url.searchParams.set("plataforma", estado.plataforma) : url.searchParams.delete("plataforma");
        estado.categoria ? url.searchParams.set("categoria", estado.categoria) : url.searchParams.delete("categoria");
        estado.tag ? url.searchParams.set("tag", estado.tag) : url.searchParams.delete("tag");
        window.history.replaceState({}, "", url);
      })
      .catch(() => {
        if (meuId !== requisicaoAtual) return;
        grid.innerHTML = '<div class="vazio" style="grid-column:1/-1;"><p>Erro ao buscar grupos. Tente novamente.</p></div>';
      });
  }

  function renderizarPaginacao(data) {
    if (!paginacao) return;
    if (data.total_paginas <= 1) {
      paginacao.innerHTML = "";
      return;
    }
    let html = "";
    if (data.pagina > 1) html += `<a href="#" data-pagina="${data.pagina - 1}">‹ Anterior</a>`;
    html += `<span class="atual">${data.pagina} / ${data.total_paginas}</span>`;
    if (data.pagina < data.total_paginas) html += `<a href="#" data-pagina="${data.pagina + 1}">Próxima ›</a>`;
    paginacao.innerHTML = html;

    paginacao.querySelectorAll("a[data-pagina]").forEach((a) => {
      a.addEventListener("click", (e) => {
        e.preventDefault();
        estado.pagina = parseInt(a.dataset.pagina, 10);
        buscar();
        window.scrollTo({ top: document.getElementById("gridGrupos").offsetTop - 100, behavior: "smooth" });
      });
    });
  }

  function agendarBusca() {
    estado.pagina = 1;
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(buscar, 350);
  }

  if (campoBusca) {
    campoBusca.addEventListener("input", function () {
      estado.q = campoBusca.value.trim();
      agendarBusca();
    });
  }
  if (btnBuscar) {
    btnBuscar.addEventListener("click", function () {
      estado.q = campoBusca.value.trim();
      estado.pagina = 1;
      buscar();
    });
  }
  if (filtrosPlataforma) {
    filtrosPlataforma.querySelectorAll(".filtro-chip").forEach((chip) => {
      chip.addEventListener("click", function () {
        filtrosPlataforma.querySelectorAll(".filtro-chip").forEach((c) => c.classList.remove("ativo"));
        chip.classList.add("ativo");
        estado.plataforma = chip.dataset.plataforma;
        estado.pagina = 1;
        buscar();
      });
    });
  }
  if (selectCategoria) {
    selectCategoria.addEventListener("change", function () {
      estado.categoria = selectCategoria.value;
      estado.pagina = 1;
      buscar();
    });
  }
  if (selectTag) {
    selectTag.addEventListener("change", function () {
      estado.tag = selectTag.value;
      estado.pagina = 1;
      buscar();
    });
  }
})();
