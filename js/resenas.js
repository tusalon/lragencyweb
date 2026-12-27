/* Reseñas: muestra las aprobadas y envía las nuevas (quedan pendientes hasta que se aprueban).
   El mismo archivo sirve a lragencyweb.com y a lillyreyes.com; cada web pone su HTML y su CSS.
   Lee de <section data-resenas data-api="…" data-sitio="…">. Sin reseñas aprobadas no pinta
   estrellas ni medias: deja solo la invitación que ya viene en el HTML. */
(function () {
  'use strict';
  var sec = document.querySelector('[data-resenas]');
  if (!sec || !window.fetch) return;

  var en = (document.documentElement.lang || 'es').slice(0, 2) === 'en';
  var T = en ? {
    total: function (n) { return n === 1 ? '1 review' : n + ' reviews'; },
    de5: function (v) { return v + ' out of 5 stars'; },
    ig: function (n, u) { return n + ' on Instagram: @' + u + ' (opens in a new tab)'; },
    enviando: 'Sending…',
    revisa: 'Check the highlighted fields.',
    e: {
      estrellas: 'Choose how many stars you give, from 1 to 5.',
      texto: 'Tell us a bit more: at least 10 characters.',
      largo: 'Your review is over 600 characters. Please shorten it a little.',
      enlace: 'Please remove the links from your review.',
      nombre: 'Enter your name.',
      instagram: 'Enter your Instagram username, like @yourname. Letters, numbers, periods and underscores only.',
      acepta: 'Tick the box so we can publish your review.',
      limite: 'Several reviews were already sent from this connection today. Please try again tomorrow.',
      repetida: 'We already have a review from that Instagram account. Message us if you want to change it.',
      red: 'We couldn\'t send your review. Check your connection and try again.'
    }
  } : {
    total: function (n) { return n === 1 ? '1 reseña' : n + ' reseñas'; },
    de5: function (v) { return v + ' de 5 estrellas'; },
    ig: function (n, u) { return 'Instagram de ' + n + ': @' + u + ' (se abre en otra pestaña)'; },
    enviando: 'Enviando…',
    revisa: 'Revisa los campos marcados.',
    e: {
      estrellas: 'Elige cuántas estrellas le das, de 1 a 5.',
      texto: 'Cuenta un poco más: al menos 10 caracteres.',
      largo: 'Tu reseña pasa de 600 caracteres. Acórtala un poco.',
      enlace: 'Quita los enlaces del texto, por favor.',
      nombre: 'Escribe tu nombre.',
      instagram: 'Escribe tu usuario de Instagram, por ejemplo @tunombre. Solo letras, números, puntos y guiones bajos.',
      acepta: 'Marca la casilla para poder publicar tu reseña.',
      limite: 'Hoy ya se enviaron varias reseñas desde esta conexión. Vuelve a intentarlo mañana.',
      repetida: 'Ya hay una reseña de esa cuenta de Instagram. Para cambiarla, escribe por WhatsApp.',
      red: 'No se pudo enviar tu reseña. Revisa tu conexión y vuelve a intentarlo.'
    }
  };

  var api = sec.getAttribute('data-api');
  var sitio = sec.getAttribute('data-sitio');
  // Solo en pruebas locales: permite apuntar al servidor local sin tocar el HTML.
  if (/^(localhost|127\.0\.0\.1)$/.test(location.hostname)) {
    try { api = localStorage.getItem('resenas_api') || api; } catch (e) {}
  }
  if (!api || !sitio) return;

  function $(n) { return sec.querySelector('[data-res="' + n + '"]'); }
  function crear(tag, cls, txt) {
    var el = document.createElement(tag);
    if (cls) el.className = cls;
    if (txt != null) el.textContent = txt;
    return el;
  }

  // ---------- Estrellas de lectura (admite decimales para la media) ----------
  var NS = 'http://www.w3.org/2000/svg';
  var PUNTA = 'M12 2.9l2.8 5.8 6.4.9-4.6 4.5 1.1 6.3L12 17.4l-5.7 3 1.1-6.3-4.6-4.5 6.4-.9z';
  function fila(cls) {
    var s = crear('span', cls);
    for (var i = 0; i < 5; i++) {
      var svg = document.createElementNS(NS, 'svg');
      svg.setAttribute('viewBox', '0 0 24 24');
      svg.setAttribute('aria-hidden', 'true');
      svg.setAttribute('focusable', 'false');
      var p = document.createElementNS(NS, 'path');
      p.setAttribute('d', PUNTA);
      svg.appendChild(p);
      s.appendChild(svg);
    }
    return s;
  }
  function estrellas(valor) {
    var caja = crear('span', 'res-estrellas');
    caja.setAttribute('role', 'img');
    caja.setAttribute('aria-label', T.de5(String(valor).replace('.', en ? '.' : ',')));
    caja.appendChild(fila('res-e-fondo'));
    var llenas = fila('res-e-llenas');
    llenas.style.width = (Math.max(0, Math.min(5, valor)) / 5 * 100) + '%';
    caja.appendChild(llenas);
    return caja;
  }

  // ---------- Mostrar las aprobadas ----------
  var lista = $('lista'), mas = $('mas');
  var visibles = parseInt(lista && lista.getAttribute('data-visibles'), 10) || 6;

  function tarjeta(r) {
    var li = crear('li', 'res-tarjeta');
    li.appendChild(estrellas(r.estrellas));
    var cita = crear('blockquote', 'res-texto');
    String(r.texto).split(/\n+/).forEach(function (t) { if (t.trim()) cita.appendChild(crear('p', null, t.trim())); });
    li.appendChild(cita);
    var pie = crear('div', 'res-autor'); // no <footer>: las webs dan estilo al pie de página por etiqueta
    pie.appendChild(crear('span', 'res-nombre', r.nombre));
    var a = crear('a', 'res-ig', '@' + r.instagram);
    a.href = 'https://www.instagram.com/' + encodeURIComponent(r.instagram) + '/';
    a.target = '_blank';
    a.rel = 'noopener nofollow ugc';
    a.setAttribute('aria-label', T.ig(r.nombre, r.instagram));
    pie.appendChild(a);
    var f = new Date(r.fecha);
    if (!isNaN(f)) {
      var t = crear('time', 'res-fecha', f.toLocaleDateString(en ? 'en-US' : 'es', { month: 'long', year: 'numeric' }));
      t.dateTime = f.toISOString().slice(0, 10);
      pie.appendChild(t);
    }
    li.appendChild(pie);
    return li;
  }

  function pintar(d) {
    if (!d || !d.total || !d.resenas || !d.resenas.length || !lista) return; // sin aprobadas: solo la invitación
    var resumen = $('resumen');
    if (resumen && d.media != null) {
      var media = String(d.media.toFixed(1)).replace('.', en ? '.' : ',');
      $('media').textContent = media;
      var hueco = $('media-estrellas');
      hueco.textContent = '';
      hueco.appendChild(estrellas(d.media));
      $('total').textContent = T.total(d.total);
      resumen.hidden = false;
    }
    lista.textContent = '';
    d.resenas.forEach(function (r, i) {
      var li = tarjeta(r);
      if (i >= visibles) li.hidden = true;
      lista.appendChild(li);
    });
    lista.hidden = false;
    if (mas && d.resenas.length > visibles) {
      mas.hidden = false;
      mas.addEventListener('click', function () {
        var ocultas = lista.querySelectorAll('li[hidden]');
        Array.prototype.forEach.call(ocultas, function (li) { li.hidden = false; });
        mas.hidden = true;
        if (ocultas[0]) { ocultas[0].tabIndex = -1; ocultas[0].focus({ preventScroll: true }); }
      });
    }
    var inv = $('invita-texto');
    if (inv && inv.getAttribute('data-con')) inv.textContent = inv.getAttribute('data-con');
    sec.classList.add('res-con');
  }

  fetch(api + '?sitio=' + encodeURIComponent(sitio))
    .then(function (r) { return r.ok ? r.json() : null; })
    .then(pintar)
    .catch(function () { /* sin conexión con el servicio: queda la invitación */ });

  // ---------- Formulario ----------
  var form = $('form'), abrir = $('abrir'), gracias = $('gracias'), general = $('general');
  if (!form || !abrir) return;
  abrir.hidden = false;

  function quieto() { return window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches; }
  function mostrarForm(si) {
    form.hidden = !si;
    abrir.hidden = si;
    abrir.setAttribute('aria-expanded', si ? 'true' : 'false');
    if (si) {
      if (gracias) gracias.hidden = true;
      var primero = form.querySelector('input[name=estrellas]:checked') || form.querySelector('input[name=estrellas]');
      form.scrollIntoView({ behavior: quieto() ? 'auto' : 'smooth', block: 'start' });
      primero.focus({ preventScroll: true });
    } else {
      abrir.focus();
    }
  }
  abrir.addEventListener('click', function () { mostrarForm(true); });
  var cancelar = $('cancelar');
  if (cancelar) cancelar.addEventListener('click', function () { mostrarForm(false); });

  // Estrellas para elegir: son botones de opción de verdad (dedo, ratón y flechas del teclado).
  var radios = Array.prototype.slice.call(form.querySelectorAll('input[name=estrellas]'));
  function marcar(hasta) {
    radios.forEach(function (r) { r.parentNode.classList.toggle('llena', +r.value <= hasta); });
  }
  function elegida() { var c = form.querySelector('input[name=estrellas]:checked'); return c ? +c.value : 0; }
  radios.forEach(function (r) {
    r.addEventListener('change', function () { marcar(elegida()); limpiar('estrellas'); });
    if (window.matchMedia && matchMedia('(hover:hover) and (pointer:fine)').matches) {
      r.parentNode.addEventListener('mouseenter', function () { marcar(+r.value); });
      r.parentNode.addEventListener('mouseleave', function () { marcar(elegida()); });
    }
  });

  var cuenta = $('cuenta');
  form.texto.addEventListener('input', function () { if (cuenta) cuenta.textContent = form.texto.value.length; limpiar('texto'); });
  form.nombre.addEventListener('input', function () { limpiar('nombre'); });
  form.instagram.addEventListener('input', function () { limpiar('instagram'); });
  form.acepta.addEventListener('change', function () { limpiar('acepta'); });

  function campoDe(n) { return n === 'estrellas' ? radios : [form[n]]; }
  function error(n, msg) {
    var p = form.querySelector('#e-' + n);
    if (p) { p.textContent = msg; p.hidden = false; }
    campoDe(n).forEach(function (c) { c.setAttribute('aria-invalid', 'true'); });
    var caja = form.querySelector('[data-campo="' + n + '"]');
    if (caja) caja.classList.add('mal');
  }
  function limpiar(n) {
    var p = form.querySelector('#e-' + n);
    if (p) { p.hidden = true; p.textContent = ''; }
    campoDe(n).forEach(function (c) { c.removeAttribute('aria-invalid'); });
    var caja = form.querySelector('[data-campo="' + n + '"]');
    if (caja) caja.classList.remove('mal');
    if (general) general.hidden = true;
  }
  function instagram(v) {
    var t = String(v || '').trim().toLowerCase()
      .replace(/^https?:\/\//, '').replace(/^(www\.|m\.)?instagram\.com\//, '')
      .replace(/[?#].*$/, '').replace(/\/+$/, '').replace(/^@+/, '');
    return /^[a-z0-9_](?:[a-z0-9_.]{0,28}[a-z0-9_])?$/.test(t) && t.indexOf('..') < 0 ? t : null;
  }
  function enfocar(n) { (n === 'estrellas' ? (form.querySelector('input[name=estrellas]:checked') || radios[0]) : form[n]).focus(); }

  var boton = form.querySelector('button[type=submit]');
  form.addEventListener('submit', function (ev) {
    ev.preventDefault();
    ['estrellas', 'texto', 'nombre', 'instagram', 'acepta'].forEach(limpiar);
    var texto = form.texto.value.trim(), nombre = form.nombre.value.replace(/\s+/g, ' ').trim(), ig = instagram(form.instagram.value);
    var mal = [];
    if (!elegida()) mal.push(['estrellas', T.e.estrellas]);
    if (texto.length < 10) mal.push(['texto', T.e.texto]);
    else if (texto.length > 600) mal.push(['texto', T.e.largo]);
    else if (/https?:\/\/|www\.[a-z0-9]/i.test(texto)) mal.push(['texto', T.e.enlace]);
    if (nombre.length < 2 || /[<>]|https?:|www\./i.test(nombre)) mal.push(['nombre', T.e.nombre]);
    if (!ig) mal.push(['instagram', T.e.instagram]);
    if (!form.acepta.checked) mal.push(['acepta', T.e.acepta]);
    if (mal.length) {
      mal.forEach(function (m) { error(m[0], m[1]); });
      enfocar(mal[0][0]);
      return;
    }
    var rotulo = boton.textContent;
    boton.disabled = true; boton.textContent = T.enviando;
    function fallo(msg, campo) {
      boton.disabled = false; boton.textContent = rotulo;
      if (campo) { error(campo, msg); enfocar(campo); }
      else if (general) { general.textContent = msg; general.hidden = false; }
    }
    fetch(api, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ sitio: sitio, estrellas: elegida(), texto: texto, nombre: nombre, instagram: ig,
                             idioma: en ? 'en' : 'es', acepta: true, web: form.web.value })
    }).then(function (r) {
      return r.json().catch(function () { return {}; }).then(function (d) { return { ok: r.ok, d: d }; });
    }).then(function (x) {
      if (x.ok) {
        form.reset(); marcar(0); if (cuenta) cuenta.textContent = '0';
        boton.disabled = false; boton.textContent = rotulo;
        form.hidden = true;
        if (gracias) { gracias.hidden = false; gracias.tabIndex = -1; gracias.focus(); }
        return;
      }
      var d = x.d || {};
      if (d.error === 'campo' && T.e[d.campo]) fallo(d.motivo === 'enlace' ? T.e.enlace : T.e[d.campo], d.campo);
      else if (d.error === 'limite') fallo(T.e.limite);
      else if (d.error === 'repetida') fallo(T.e.repetida, 'instagram');
      else fallo(T.e.red);
    }).catch(function () { fallo(T.e.red); });
  });
})();
