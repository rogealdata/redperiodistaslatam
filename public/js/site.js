/* RPLP · interacción mínima: tema claro/oscuro, filtros, buscador y formularios. */
(function () {
  var root = document.documentElement;

  /* Tema */
  var btn = document.querySelector('[data-theme-toggle]');
  function isDark() {
    var t = root.getAttribute('data-theme');
    if (t) return t === 'dark';
    return window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches;
  }
  function label() {
    if (btn) btn.setAttribute('aria-label', isDark() ? 'Cambiar a modo claro' : 'Cambiar a modo oscuro');
  }
  if (btn) {
    btn.addEventListener('click', function () {
      var next = isDark() ? 'light' : 'dark';
      root.setAttribute('data-theme', next);
      try { localStorage.setItem('rplp-theme', next); } catch (e) {}
      label();
    });
    label();
  }

  /* Filtros por etiqueta */
  document.querySelectorAll('[data-filter-group]').forEach(function (group) {
    var chips = group.querySelectorAll('[data-filter]');
    var items = document.querySelectorAll(group.getAttribute('data-filter-group'));
    var empty = document.querySelector('[data-empty]');
    chips.forEach(function (chip) {
      chip.addEventListener('click', function () {
        var value = chip.getAttribute('data-filter');
        chips.forEach(function (c) { c.setAttribute('aria-pressed', c === chip ? 'true' : 'false'); });
        var shown = 0;
        items.forEach(function (it) {
          var ok = value === '*' || it.getAttribute('data-tipo') === value;
          it.hidden = !ok;
          if (ok) shown++;
        });
        if (empty) empty.hidden = shown !== 0;
      });
    });
  });

  /* Buscador */
  document.querySelectorAll('[data-search]').forEach(function (input) {
    var items = document.querySelectorAll(input.getAttribute('data-search'));
    var empty = document.querySelector('[data-empty]');
    input.addEventListener('input', function () {
      var q = input.value.trim().toLowerCase();
      var shown = 0;
      items.forEach(function (it) {
        var ok = !q || it.textContent.toLowerCase().indexOf(q) !== -1;
        it.hidden = !ok;
        if (ok) shown++;
      });
      if (empty) empty.hidden = shown !== 0;
    });
  });

  /* Formularios: con servicio configurado envía allí; si no, abre el correo ya redactado. */
  document.querySelectorAll('form[data-form]').forEach(function (form) {
    var msg = form.querySelector('.form-msg');
    function say(t) { if (msg) msg.textContent = t; }
    form.addEventListener('submit', function (ev) {
      ev.preventDefault();
      if (!form.checkValidity()) { form.reportValidity(); return; }
      var endpoint = form.getAttribute('data-endpoint');
      var subject = form.getAttribute('data-subject') || 'Mensaje desde el sitio';
      var to = form.getAttribute('data-to');
      var lines = [];
      form.querySelectorAll('input, textarea, select').forEach(function (f) {
        if (!f.id) return;
        var lab = form.querySelector('label[for="' + f.id + '"]');
        var name = lab ? lab.textContent.trim() : f.id;
        var val = f.type === 'checkbox' ? (f.checked ? 'Sí' : 'No') : f.value;
        lines.push(name + ': ' + val);
      });
      if (endpoint) {
        var data = new FormData();
        form.querySelectorAll('input, textarea, select').forEach(function (f) {
          if (!f.id) return;
          data.append(f.id, f.type === 'checkbox' ? (f.checked ? 'sí' : 'no') : f.value);
        });
        var submit = form.querySelector('button[type=submit]');
        if (submit) submit.disabled = true;
        fetch(endpoint, { method: 'POST', body: data, headers: { Accept: 'application/json' } })
          .then(function (r) {
            if (!r.ok) throw new Error('fallo');
            form.reset();
            say('Gracias. Recibimos tu mensaje y te escribiremos.');
          })
          .catch(function () { say('No pudimos enviarlo. Escríbenos a ' + to + '.'); })
          .then(function () { if (submit) submit.disabled = false; });
      } else {
        window.location.href = 'mailto:' + to + '?subject=' + encodeURIComponent(subject) +
          '&body=' + encodeURIComponent(lines.join('\n'));
        say('Se abrió tu programa de correo con el mensaje listo. Si no, escríbenos a ' + to + '.');
      }
    });
  });
})();
