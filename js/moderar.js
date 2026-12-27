/* Moderación de reseñas: se abre desde el enlace firmado del correo (…/resenas/moderar/#id.firma).
   Enseña la reseña y deja aprobarla o rechazarla. Sin un enlace válido no muestra ni cambia nada. */
(function () {
  'use strict';
  var caja = document.querySelector('.moderar');
  var api = caja.getAttribute('data-api');
  if (/^(localhost|127\.0\.0\.1)$/.test(location.hostname)) {
    try { api = localStorage.getItem('resenas_api') || api; } catch (e) {}
  }
  function $(id) { return document.getElementById(id); }
  var estado = $('mod-estado'), ficha = $('mod-ficha'), aprobar = $('mod-aprobar'), rechazar = $('mod-rechazar');
  var partes = location.hash.replace(/^#/, '').split('.');
  var id = partes[0], firma = partes[1];
  var NOMBRES = { pendiente: 'Pendiente', aprobada: 'Publicada', rechazada: 'Rechazada' };

  function pedir(accion) {
    return fetch(api, { method: 'POST', headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ accion: accion, id: id, firma: firma }) })
      .then(function (r) { return r.json().catch(function () { return {}; }).then(function (d) { return { status: r.status, d: d }; }); });
  }
  function pintar(r) {
    $('mod-web').textContent = r.web;
    $('mod-pill').textContent = NOMBRES[r.estado] || r.estado;
    $('mod-pill').className = 'mod-pill mod-' + r.estado;
    var e = $('mod-estrellas');
    e.textContent = '★★★★★'.slice(0, r.estrellas) + '☆☆☆☆☆'.slice(0, 5 - r.estrellas);
    e.setAttribute('aria-label', r.estrellas + ' de 5 estrellas');
    $('mod-texto').textContent = r.texto;
    $('mod-nombre').textContent = r.nombre;
    $('mod-usuario').textContent = '@' + r.instagram;
    $('mod-perfil').href = 'https://www.instagram.com/' + encodeURIComponent(r.instagram) + '/';
    aprobar.hidden = r.estado === 'aprobada';
    rechazar.hidden = r.estado === 'rechazada';
    rechazar.textContent = r.estado === 'aprobada' ? 'Quitar de la web' : 'Rechazar';
    $('mod-ver').hidden = r.estado !== 'aprobada';
    $('mod-enlace').href = r.enlace;
    ficha.hidden = false;
  }
  function respuesta(x, hecho) {
    aprobar.disabled = rechazar.disabled = false;
    if (x.status === 200 && x.d.resena) { pintar(x.d.resena); estado.textContent = hecho(x.d.resena); return; }
    ficha.hidden = true;
    estado.textContent = x.status === 403 ? 'Este enlace no es válido. Abre el del correo de aviso, completo.'
      : x.status === 404 ? 'Esta reseña ya no existe.'
      : 'No se pudo cargar. Vuelve a intentarlo en un momento.';
  }
  function sinRed() { aprobar.disabled = rechazar.disabled = false; estado.textContent = 'Sin conexión. Vuelve a intentarlo en un momento.'; }
  function decidir(accion) {
    aprobar.disabled = rechazar.disabled = true;
    estado.textContent = 'Guardando…';
    pedir(accion).then(function (x) {
      respuesta(x, function (r) {
        return r.estado === 'aprobada' ? 'Aprobada. Ya se ve en ' + r.web + ' (puede tardar un minuto).' : 'Rechazada. No se muestra en ' + r.web + '.';
      });
    }).catch(sinRed);
  }

  if (!id || !firma) { estado.textContent = 'Abre esta página desde el enlace del correo de aviso.'; return; }
  aprobar.addEventListener('click', function () { decidir('aprobar'); });
  rechazar.addEventListener('click', function () { decidir('rechazar'); });
  pedir('ver').then(function (x) {
    respuesta(x, function (r) { return r.estado === 'pendiente' ? 'Pendiente: todavía no se ve en la web.' : 'Ya la revisaste. Puedes cambiar la decisión.'; });
  }).catch(sinRed);
})();
