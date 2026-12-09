/* D'ici là — interactions du site. Aucun cookie, aucun stockage, rien n'est envoyé. */
(function () {
  'use strict';
  var calme = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ---------- En-tête et menu ---------- */
  var haut = document.getElementById('haut');
  var burger = document.querySelector('.burger');
  var menu = document.getElementById('menu');
  function surDefilement() { if (haut) haut.classList.toggle('defile', window.scrollY > 8); }
  window.addEventListener('scroll', surDefilement, { passive: true });
  surDefilement();
  function fermerMenu() {
    if (!burger) return;
    burger.setAttribute('aria-expanded', 'false');
    burger.setAttribute('aria-label', 'Ouvrir le menu');
    menu.classList.remove('ouvert');
  }
  if (burger && menu) {
    burger.addEventListener('click', function () {
      var ouvert = burger.getAttribute('aria-expanded') === 'true';
      burger.setAttribute('aria-expanded', String(!ouvert));
      burger.setAttribute('aria-label', ouvert ? 'Ouvrir le menu' : 'Fermer le menu');
      menu.classList.toggle('ouvert', !ouvert);
    });
    menu.addEventListener('click', function (e) { if (e.target.closest('a')) fermerMenu(); });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape') fermerMenu(); });
  }

  /* ---------- Apparitions ---------- */
  var aVoir = document.querySelectorAll('.apparait');
  if ('IntersectionObserver' in window && !calme) {
    var obs = new IntersectionObserver(function (entrees) {
      entrees.forEach(function (en) { if (en.isIntersecting) { en.target.classList.add('vu'); obs.unobserve(en.target); } });
    }, { rootMargin: '0px 0px -8% 0px', threshold: 0.12 });
    aVoir.forEach(function (el) { obs.observe(el); });
  } else {
    aVoir.forEach(function (el) { el.classList.add('vu'); });
  }

  /* ---------- Chiffres qui défilent ---------- */
  var chiffres = document.querySelectorAll('[data-compte]');
  function ecrire(n) { return n.toLocaleString('fr-FR').replace(/ | /g, ' '); }
  if ('IntersectionObserver' in window && !calme) {
    var obsC = new IntersectionObserver(function (entrees) {
      entrees.forEach(function (en) {
        if (!en.isIntersecting) return;
        obsC.unobserve(en.target);
        var el = en.target, fin = +el.dataset.compte, debut = performance.now(), duree = 1400;
        (function pas(t) {
          var k = Math.min(1, (t - debut) / duree), e = 1 - Math.pow(1 - k, 3);
          el.textContent = ecrire(Math.round(fin * e));
          if (k < 1) requestAnimationFrame(pas);
        })(debut);
      });
    }, { threshold: 0.6 });
    chiffres.forEach(function (el) { el.textContent = '0'; obsC.observe(el); });
  }

  /* ---------- Téléphone du héros ---------- */
  var vues = document.querySelectorAll('.ecran .vue');
  var points = document.querySelectorAll('.points-vues button');
  var courant = 0, minuteur = null;
  function montrer(i) {
    courant = (i + vues.length) % vues.length;
    vues.forEach(function (v, j) { v.classList.toggle('active', j === courant); });
    points.forEach(function (p, j) { p.setAttribute('aria-current', String(j === courant)); });
  }
  function lancer() { if (calme || vues.length < 2) return; arreter(); minuteur = setInterval(function () { montrer(courant + 1); }, 4800); }
  function arreter() { if (minuteur) clearInterval(minuteur); minuteur = null; }
  points.forEach(function (p, j) { p.addEventListener('click', function () { montrer(j); lancer(); }); });
  var tel = document.querySelector('.telephone');
  if (tel) { tel.addEventListener('mouseenter', arreter); tel.addEventListener('mouseleave', lancer); }
  lancer();

  /* Lunes de la maquette */
  var lunesDemo = document.querySelector('[data-lunes-demo]');
  if (lunesDemo) for (var l = 0; l < 12; l++) lunesDemo.appendChild(document.createElement('i'));

  /* ---------- Fil rouge le long de la page ---------- */
  var main = document.getElementById('contenu');
  if (main && !calme) {
    var NS = 'http://www.w3.org/2000/svg';
    var svg = document.createElementNS(NS, 'svg');
    svg.setAttribute('class', 'fil-page');
    svg.setAttribute('aria-hidden', 'true');
    var chemin = document.createElementNS(NS, 'path');
    svg.appendChild(chemin);
    main.insertBefore(svg, main.firstChild);
    var longueur = 0;

    function dessinerFil() {
      var l = main.clientWidth, h = main.scrollHeight;
      svg.setAttribute('width', l); svg.setAttribute('height', h);
      svg.setAttribute('viewBox', '0 0 ' + l + ' ' + h);
      var bord = l < 640 ? 10 : Math.max(18, (l - 1180) / 2 + 12);
      var g = bord, d = l - bord;
      var sections = main.querySelectorAll(':scope > section');
      var y0 = sections.length > 1 ? sections[1].offsetTop : 600;
      var p = 'M' + d + ' ' + (y0 - 40);
      var cote = d;
      for (var i = 2; i < sections.length; i++) {
        var y = sections[i].offsetTop;
        var autre = cote === d ? g : d;
        var ym = y - 30;
        // descend le long du bord, petite boucle, puis traverse vers l'autre bord dans l'espace entre deux sections
        p += ' L' + cote + ' ' + (ym - 120);
        var s = cote === d ? -1 : 1;
        p += ' c' + (s * -28) + ' 20 ' + (s * 20) + ' 62 ' + (s * 34) + ' 30';
        p += ' C' + (cote + s * 120) + ' ' + (ym - 70) + ' ' + (autre - s * 120) + ' ' + (ym + 40) + ' ' + autre + ' ' + (ym + 30);
        cote = autre;
      }
      p += ' L' + cote + ' ' + (h - 40);
      chemin.setAttribute('d', p);
      longueur = chemin.getTotalLength();
      chemin.style.strokeDasharray = longueur;
      suivre();
    }
    function suivre() {
      if (!longueur) return;
      var r = main.getBoundingClientRect();
      var k = Math.min(1, Math.max(0, (window.innerHeight * 0.75 - r.top) / main.scrollHeight));
      chemin.style.strokeDashoffset = longueur * (1 - k);
    }
    var attente;
    window.addEventListener('resize', function () { clearTimeout(attente); attente = setTimeout(dessinerFil, 150); });
    window.addEventListener('scroll', function () { requestAnimationFrame(suivre); }, { passive: true });
    window.addEventListener('load', dessinerFil);
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(dessinerFil);
    dessinerFil();
  }

  /* ---------- Démo : dessiner à deux, chacun son tour ---------- */
  var feuilles = Array.prototype.slice.call(document.querySelectorAll('canvas[data-feuille]'));
  if (feuilles.length === 2) {
    var traits = [];          // traits terminés ou en cours, en coordonnées 0..1
    var couleur = '#C8372D';
    var main0 = 0;            // qui a le crayon : 0 = toi, 1 = Lina
    var enCours = null;
    var etats = document.querySelectorAll('[data-etat]');
    var btnPasser = document.querySelector('[data-passer]');
    var noms = ['toi', 'Lina'];

    function majEtats(dessine) {
      etats.forEach(function (e, i) {
        e.textContent = i === main0 ? (dessine ? 'je dessine…' : 'à moi !') : (dessine ? 'regarde…' : 'j’attends');
        e.classList.add('visible');
      });
      feuilles.forEach(function (c, i) { c.style.cursor = i === main0 ? 'crosshair' : 'not-allowed'; c.style.opacity = i === main0 ? '1' : '.92'; });
      if (btnPasser) btnPasser.textContent = 'J’ai fini, à ' + (main0 === 0 ? 'Lina' : 'toi') + ' !';
    }

    function taille(c) {
      var r = c.getBoundingClientRect(), dpr = Math.min(window.devicePixelRatio || 1, 2);
      c.width = Math.round(r.width * dpr); c.height = Math.round(r.height * dpr);
      var ctx = c.getContext('2d'); ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.lineCap = 'round'; ctx.lineJoin = 'round';
    }
    function segment(c, t, a, b) {
      var ctx = c.getContext('2d'), w = c.clientWidth, h = c.clientHeight;
      ctx.strokeStyle = t.couleur; ctx.lineWidth = Math.max(3, w / 90);
      ctx.beginPath(); ctx.moveTo(a[0] * w, a[1] * h); ctx.lineTo(b[0] * w, b[1] * h); ctx.stroke();
    }
    function point(c, t, a) {
      var ctx = c.getContext('2d'), w = c.clientWidth, h = c.clientHeight;
      ctx.fillStyle = t.couleur; ctx.beginPath(); ctx.arc(a[0] * w, a[1] * h, Math.max(1.5, w / 180), 0, Math.PI * 2); ctx.fill();
    }
    function toutRedessiner() {
      feuilles.forEach(function (c) {
        taille(c);
        traits.forEach(function (t) {
          if (t.pts.length === 1) point(c, t, t.pts[0]);
          for (var i = 1; i < t.pts.length; i++) segment(c, t, t.pts[i - 1], t.pts[i]);
        });
      });
    }
    function coord(c, e) {
      var r = c.getBoundingClientRect();
      return [Math.min(1, Math.max(0, (e.clientX - r.left) / r.width)), Math.min(1, Math.max(0, (e.clientY - r.top) / r.height))];
    }
    var LATENCE = 140; // le trait « voyage » jusqu'à l'autre téléphone
    feuilles.forEach(function (c, i) {
      var autre = feuilles[1 - i];
      c.addEventListener('pointerdown', function (e) {
        if (i !== main0) {
          var etat = etats[i];
          if (etat) { etat.textContent = 'c’est à ' + noms[main0] + ' de dessiner'; }
          return;
        }
        e.preventDefault();
        c.setPointerCapture(e.pointerId);
        enCours = { couleur: couleur, pts: [coord(c, e)] };
        traits.push(enCours);
        point(c, enCours, enCours.pts[0]);
        var t = enCours, a0 = enCours.pts[0];
        setTimeout(function () { point(autre, t, a0); }, LATENCE);
        majEtats(true);
      });
      c.addEventListener('pointermove', function (e) {
        if (!enCours || i !== main0) return;
        var p = coord(c, e), t = enCours, prec = t.pts[t.pts.length - 1];
        if (Math.abs(p[0] - prec[0]) + Math.abs(p[1] - prec[1]) < 0.002) return;
        t.pts.push(p);
        segment(c, t, prec, p);
        setTimeout(function () { segment(autre, t, prec, p); }, LATENCE);
      });
      function fin() { if (enCours) { enCours = null; setTimeout(function () { majEtats(false); }, LATENCE + 200); } }
      c.addEventListener('pointerup', fin);
      c.addEventListener('pointercancel', fin);
    });

    if (btnPasser) btnPasser.addEventListener('click', function () {
      main0 = 1 - main0;
      couleur = main0 === 0 ? '#C8372D' : '#2F7D5B';
      document.querySelectorAll('.couleur').forEach(function (b) { b.setAttribute('aria-pressed', String(b.dataset.couleur === couleur)); });
      majEtats(false);
    });
    document.querySelectorAll('.couleur').forEach(function (b) {
      b.addEventListener('click', function () {
        couleur = b.dataset.couleur;
        document.querySelectorAll('.couleur').forEach(function (x) { x.setAttribute('aria-pressed', String(x === b)); });
      });
    });
    var btnEffacer = document.querySelector('[data-effacer]');
    if (btnEffacer) btnEffacer.addEventListener('click', function () { traits = []; toutRedessiner(); });

    var attenteF;
    window.addEventListener('resize', function () { clearTimeout(attenteF); attenteF = setTimeout(toutRedessiner, 120); });
    toutRedessiner();
    majEtats(false);
  }

  /* ---------- Compte à rebours des dodos ---------- */
  var champ = document.getElementById('date-visite');
  if (champ) {
    var nombre = document.querySelector('[data-nombre]');
    var unite = document.querySelector('[data-unite]');
    var phrase = document.querySelector('[data-phrase]');
    var nuits = document.querySelector('[data-nuits]');
    var lune = '<svg viewBox="0 0 24 24"><path d="M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5z" fill="currentColor"/></svg>';
    function aujourdhui() { var d = new Date(); d.setHours(0, 0, 0, 0); return d; }
    function iso(d) { return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); }
    var dans12 = aujourdhui(); dans12.setDate(dans12.getDate() + 12);
    champ.value = iso(dans12);
    champ.min = iso(aujourdhui());
    function calculer() {
      if (!champ.value) return;
      var morceaux = champ.value.split('-');
      var cible = new Date(+morceaux[0], +morceaux[1] - 1, +morceaux[2]);
      var n = Math.round((cible - aujourdhui()) / 86400000);
      nuits.innerHTML = '';
      if (isNaN(n)) return;
      if (n <= 0) {
        nombre.textContent = n === 0 ? '0' : '—';
        unite.textContent = n === 0 ? 'dodo' : '';
        phrase.textContent = n === 0 ? 'C’est aujourd’hui ! Profitez bien.' : 'Choisis une date à venir.';
        return;
      }
      nombre.textContent = n;
      unite.textContent = n > 1 ? 'dodos' : 'dodo';
      var semaines = Math.floor(n / 7);
      phrase.textContent = n === 1 ? 'Demain, on se retrouve !' : 'avant de se retrouver' + (semaines >= 1 ? ', soit ' + semaines + ' semaine' + (semaines > 1 ? 's' : '') + (n % 7 ? ' et ' + (n % 7) + ' jour' + (n % 7 > 1 ? 's' : '') : '') : '') + '.';
      var max = Math.min(n, 42);
      for (var i = 0; i < max; i++) {
        var s = document.createElement('span');
        s.innerHTML = lune;
        s.firstChild.style.animationDelay = (calme ? 0 : i * 0.025) + 's';
        nuits.appendChild(s.firstChild);
      }
      if (n > max) { var plus = document.createElement('span'); plus.className = 'plus'; plus.textContent = '+ ' + (n - max); nuits.appendChild(plus); }
    }
    champ.addEventListener('input', calculer);
    champ.addEventListener('change', calculer);
    calculer();
  }
})();
