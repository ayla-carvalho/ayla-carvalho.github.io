// Desenho do nome e visor de obra ampliada. Sem bibliotecas externas.
(function () {
  // ---- nome "desenhado" como uma peça de caneta 3D
  var nome = document.querySelector(".assinatura");
  if (nome) {
    var desenhar = function () {
      nome.classList.remove("desenhar");
      void nome.getBoundingClientRect(); // reinicia a animação
      nome.classList.add("desenhar");
    };
    // Tocar ou clicar no nome desenha de novo.
    nome.addEventListener("click", desenhar);

    // Primeira vez: só quando a fonte carregou e o nome está visível na tela.
    if (document.documentElement.classList.contains("anima")) {
      var fontes = document.fonts && document.fonts.ready ? document.fonts.ready : Promise.resolve();
      fontes.then(function () {
        if (!("IntersectionObserver" in window)) return desenhar();
        var observador = new IntersectionObserver(function (entradas) {
          if (entradas[0].isIntersecting) {
            observador.disconnect();
            setTimeout(desenhar, 250);
          }
        }, { threshold: 0.4 });
        observador.observe(nome);
      });
    }
  }

  // ---- visor
  var visor = document.getElementById("visor");
  if (!visor || typeof visor.showModal !== "function") return; // navegador antigo: o link abre a imagem

  var img = visor.querySelector("img");
  var titulo = visor.querySelector(".visor-titulo");
  var legenda = visor.querySelector(".visor-legenda");
  var descricao = visor.querySelector(".visor-descricao");
  var anterior = visor.querySelector(".visor-anterior");
  var proxima = visor.querySelector(".visor-proxima");
  var atual = [], posicao = 0, origem = null;

  function mostrar(i) {
    posicao = (i + atual.length) % atual.length;
    var link = atual[posicao];
    img.src = link.getAttribute("href");
    img.width = link.dataset.largura;
    img.height = link.dataset.altura;
    img.alt = link.dataset.alt || "";
    titulo.textContent = link.dataset.titulo;
    legenda.textContent = link.dataset.legenda;
    descricao.textContent = link.dataset.descricao;
    anterior.hidden = proxima.hidden = atual.length < 2;
  }

  document.querySelectorAll(".obra-link").forEach(function (link) {
    link.addEventListener("click", function (e) {
      e.preventDefault();
      origem = link;
      // num livro, folheia as páginas dele; senão, navega entre as obras da mesma seção
      var livro = link.closest(".livro");
      atual = Array.prototype.slice.call(
        livro ? livro.querySelectorAll(".pagina") : link.closest(".obras").querySelectorAll(".obra-link")
      );
      mostrar(atual.indexOf(link));
      visor.showModal();
    });
  });

  visor.querySelector(".visor-fechar").addEventListener("click", function () { visor.close(); });
  anterior.addEventListener("click", function () { mostrar(posicao - 1); });
  proxima.addEventListener("click", function () { mostrar(posicao + 1); });
  visor.addEventListener("close", function () { if (origem) origem.focus(); });
  visor.addEventListener("click", function (e) { if (e.target === visor) visor.close(); });

  document.addEventListener("keydown", function (e) {
    if (!visor.open || atual.length < 2) return;
    if (e.key === "ArrowLeft") mostrar(posicao - 1);
    if (e.key === "ArrowRight") mostrar(posicao + 1);
  });

  // deslizar o dedo no celular
  var inicioX = null;
  visor.addEventListener("touchstart", function (e) { inicioX = e.touches[0].clientX; }, { passive: true });
  visor.addEventListener("touchend", function (e) {
    if (inicioX === null) return;
    var dx = e.changedTouches[0].clientX - inicioX;
    if (Math.abs(dx) > 50 && atual.length > 1) mostrar(dx < 0 ? posicao + 1 : posicao - 1);
    inicioX = null;
  });
})();
