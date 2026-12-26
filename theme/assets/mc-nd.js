/* mc-nd.js: everything Mafia Camp draws that is not a camera picture (window.MCN; three.js through ND.stage).
     MCN.round(el, onPick)        the home page's one-minute round: five campers round a fire, one of them lying.
                                  -> {deal(props), select(i), reveal(i, liar), dispose()}; onPick(i) after a tap on a camper
     MCN.backdrop(el, opts)       ONE still picture of the same clearing behind a page or a camp. opts {theme, sky, people}.
                                  The scene is built, drawn once, turned into an image and thrown away: a running call never
                                  shares the graphics chip with a 3D loop.
     MCN.reel(canvas, data)       the drawn picture story after a game -> {play(), stop(), poster(), save(cb), seconds}
     MCN.qr(canvas, text)         a QR code (byte mode, level L, up to 106 characters)
   Themes: camp, office, cabin, train. Skies: dusk, night, dawn, day. */
(function () {
  'use strict';
  var MCN = window.MCN = {};
  var SEATS = ['#ff8a3d', '#4fd1a1', '#8fb3ff', '#ff6fae', '#ffd166', '#b58cff', '#5ad1e6', '#ff7a6b', '#a3e36b', '#f4a3ff'];
  var SKIN = ['#f1c9a5', '#8d5a3b', '#d9a066', '#5c3a28', '#f6d7bd', '#b77b52'];
  var LOOK = {
    dusk: { sky: '#8d7bd0', ground: '#3a2a4a', amb: 1.7, sun: '#ff9d6b', sunI: 1.5, fire: 11 },
    night: { sky: '#5672c8', ground: '#10183a', amb: 1.35, sun: '#9db8ff', sunI: 1.1, fire: 9 },
    dawn: { sky: '#ffc9a8', ground: '#5a3a5c', amb: 1.5, sun: '#ffd2a0', sunI: 1.6, fire: 4 },
    day: { sky: '#ffffff', ground: '#8aa86a', amb: 2.1, sun: '#fff3d6', sunI: 2.0, fire: 2 }
  };
  var TINT = {   // ground, far trees, near trees
    camp: { dusk: ['#5a8562', '#2f5a55', '#3f7560'], night: ['#1f3a40', '#0f2230', '#16303a'], dawn: ['#5e6b50', '#3f3f56', '#4a5a4e'], day: ['#8fbf73', '#3f7d57', '#4f9462'] },
    cabin: { dusk: ['#b9bfe0', '#2c4a5c', '#3a5f6a'], night: ['#7f92c8', '#1c3148', '#26425a'], dawn: ['#f1d9da', '#4a5670', '#5a6c7c'], day: ['#ffffff', '#4a7d78', '#5d978c'] }
  };

  // ---------------------------------------------------------------------------------------------- building blocks
  function kit(T) {
    var cache = {};
    function mat(c, more) {
      var key = c + JSON.stringify(more || '');
      return cache[key] || (cache[key] = new T.MeshStandardMaterial(Object.assign({ color: c, roughness: 0.85, metalness: 0, flatShading: true }, more)));
    }
    function mesh(geo, m, x, y, z, to) { var o = new T.Mesh(geo, typeof m === 'string' ? mat(m) : m); o.position.set(x || 0, y || 0, z || 0); if (to) to.add(o); return o; }
    var box = new T.BoxGeometry(1, 1, 1);
    function block(c, w, h, d, x, y, z, to) { var o = mesh(box, c, x, y, z, to); o.scale.set(w, h, d); return o; }
    return { T: T, mat: mat, mesh: mesh, block: block, glow: function (c, i) { return mat(c, { emissive: c, emissiveIntensity: i || 1 }); } };
  }
  function rand(n) { var s = Math.sin(n * 127.1) * 43758.5; return s - Math.floor(s); }

  function tree(K, x, z, s, c, snow, to) {
    var g = new K.T.Group(); g.position.set(x, 0, z); g.scale.setScalar(s); to.add(g);
    K.mesh(new K.T.CylinderGeometry(0.12, 0.17, 0.8, 6), '#4a3328', 0, 0.4, 0, g);
    [[0.95, 1.3, 1.2], [0.75, 1.15, 1.95], [0.5, 1.0, 2.65]].forEach(function (t) {
      K.mesh(new K.T.ConeGeometry(t[0], t[1], 7), c, 0, t[2], 0, g);
      if (snow) K.mesh(new K.T.ConeGeometry(t[0] * 0.6, t[1] * 0.5, 7), '#f4f7ff', 0, t[2] + t[1] * 0.27, 0, g);
    });
  }
  function fire(K, to) {
    var g = new K.T.Group(); to.add(g);
    for (var i = 0; i < 9; i++) K.mesh(new K.T.DodecahedronGeometry(0.17), '#6d6a78', Math.cos(i * 0.698) * 0.72, 0.08, Math.sin(i * 0.698) * 0.72, g);
    for (i = 0; i < 4; i++) { var l = K.mesh(new K.T.CylinderGeometry(0.09, 0.09, 1.0, 7), '#5b3a26', 0, 0.16, 0, g); l.rotation.set(Math.PI / 2 - 0.25, i * 0.785, 0, 'YXZ'); }
    var flames = [[0.38, 1.15, '#ff6a2b'], [0.27, 0.86, '#ffa63b'], [0.15, 0.52, '#fff0a8']].map(function (f, i) {
      var m = K.mesh(new K.T.ConeGeometry(f[0], f[1], 7), new K.T.MeshBasicMaterial({ color: f[2] }), 0, 0.2 + f[1] / 2, i * 0.17, g); m.userData.h = f[1]; return m;
    });
    g.userData.flames = flames;
    return g;
  }
  function flicker(g, t) {
    if (!g || !g.userData.flames) return;
    g.userData.flames.forEach(function (f, i) {
      var k = 1 + 0.12 * Math.sin(t * (7 + i * 2.3) + i); f.scale.set(1 / Math.sqrt(k), k, 1 / Math.sqrt(k)); f.position.y = 0.2 + f.userData.h * k / 2;
      f.rotation.y = t * (0.8 + i * 0.4);
    });
  }

  // a camper sitting on a log, looking at +z
  function camper(K, color, skin, hair) {
    var T = K.T, g = new T.Group(), body = new T.Group(); g.add(body);
    var cloth = K.mat(color, { flatShading: false }), pants = K.mat('#2f3a5c', { flatShading: false }), face = K.mat(skin, { flatShading: false });
    K.mesh(new T.CapsuleGeometry(0.3, 0.42, 5, 14), cloth, 0, 0.98, 0, body);
    var head = new T.Group(); head.position.set(0, 1.62, 0.02); body.add(head);
    K.mesh(new T.SphereGeometry(0.27, 20, 16), face, 0, 0, 0, head);
    var top = K.mesh(new T.SphereGeometry(0.29, 18, 12, 0, Math.PI * 2, 0, Math.PI * 0.52), K.mat(hair, { flatShading: false }), 0, 0.03, -0.035, head); top.rotation.x = -0.28;
    [-1, 1].forEach(function (s) {
      K.mesh(new T.SphereGeometry(0.034, 10, 8), '#1c1626', s * 0.1, 0.02, 0.25, head);
      var leg = K.mesh(new T.CapsuleGeometry(0.115, 0.42, 4, 10), pants, s * 0.15, 0.62, 0.3, body); leg.rotation.x = Math.PI / 2;
      K.mesh(new T.CapsuleGeometry(0.1, 0.36, 4, 10), pants, s * 0.15, 0.32, 0.58, body);
      var shoe = K.mesh(new T.SphereGeometry(0.13, 12, 8), '#3d2a22', s * 0.15, 0.08, 0.66, body); shoe.scale.set(0.9, 0.7, 1.4);
    });
    var mouth = K.mesh(new T.TorusGeometry(0.06, 0.013, 6, 12, Math.PI), '#5a2a2e', 0, -0.075, 0.25, head); mouth.rotation.z = Math.PI;
    var arms = [-1, 1].map(function (s) {
      var a = new T.Group(); a.position.set(s * 0.33, 1.2, 0.02); body.add(a);
      K.mesh(new T.CapsuleGeometry(0.085, 0.4, 4, 10), cloth, 0, -0.22, 0, a);
      K.mesh(new T.SphereGeometry(0.095, 12, 10), face, 0, -0.5, 0, a);
      a.rotation.set(-0.95, 0, s * 0.16); return a;
    });
    var hand = new T.Group(); hand.position.set(0, -0.52, 0); arms[1].add(hand);
    g.userData = { body: body, head: head, mouth: mouth, arms: arms, hand: hand };
    return g;
  }
  var PROPS = {
    light: function (K, h) {
      var g = new K.T.Group(); g.rotation.x = -0.75; h.add(g);
      var b = K.mesh(new K.T.CylinderGeometry(0.07, 0.07, 0.42, 10), '#2b2f45', 0, 0, 0, g); b.rotation.x = Math.PI / 2; b.position.z = 0.12;
      var c = K.mesh(new K.T.CylinderGeometry(0.13, 0.08, 0.16, 12), '#ffd166', 0, 0, 0.38, g); c.rotation.x = Math.PI / 2;
      var beam = K.mesh(new K.T.ConeGeometry(0.34, 1.0, 20, 1, true), new K.T.MeshBasicMaterial({ color: '#fff3b0', transparent: true, opacity: 0.3, side: K.T.DoubleSide, depthWrite: false }), 0, 0, 0.95, g); beam.rotation.x = -Math.PI / 2;
      var lens = K.mesh(new K.T.CircleGeometry(0.12, 14), new K.T.MeshBasicMaterial({ color: '#fffbe0' }), 0, 0, 0.47, g); return lens && g;
    },
    stick: function (K, h) {
      var g = new K.T.Group(); g.rotation.x = 1.9; h.add(g);
      K.mesh(new K.T.CylinderGeometry(0.025, 0.03, 1.5, 6), '#7a5233', 0, 0.6, 0, g);
      [1.12, 1.34].forEach(function (y, i) { K.mesh(new K.T.CylinderGeometry(0.13, 0.13, 0.18, 14), K.mat(i ? '#fffaf0' : '#f3d9b0', { flatShading: false }), 0, y, 0, g); });
      return g;
    },
    guitar: function (K, h) {
      var g = new K.T.Group(); g.position.set(-0.36, 0.34, 0.16); g.rotation.set(0.95, 0, 1.15); h.add(g);
      var wood = K.mat('#c9782f', { flatShading: false });
      var a = K.mesh(new K.T.CylinderGeometry(0.3, 0.3, 0.14, 22), wood, 0, -0.1, 0, g); a.rotation.x = Math.PI / 2;
      var b = K.mesh(new K.T.CylinderGeometry(0.22, 0.22, 0.14, 22), wood, 0, 0.24, 0, g); b.rotation.x = Math.PI / 2;
      var o = K.mesh(new K.T.CylinderGeometry(0.09, 0.09, 0.15, 16), '#2b1a10', 0, 0.12, 0.003, g); o.rotation.x = Math.PI / 2;
      K.block('#4a2c18', 0.09, 0.85, 0.07, 0, 0.82, 0.02, g); K.block('#2b1a10', 0.15, 0.2, 0.07, 0, 1.3, 0.02, g); return g;
    },
    rod: function (K, h) {
      var g = new K.T.Group(); g.rotation.x = 1.45; h.add(g);
      K.mesh(new K.T.CylinderGeometry(0.018, 0.035, 2.2, 6), '#3f6fb5', 0, 0.9, 0, g);
      K.mesh(new K.T.SphereGeometry(0.085, 10, 8), '#ff5c5c', 0, 0.12, 0.09, g);
      K.mesh(new K.T.CylinderGeometry(0.006, 0.006, 0.9, 4), '#f4f4ff', 0, 1.99, 0.45, g).rotation.x = Math.PI / 2;
      var fish = K.mesh(new K.T.SphereGeometry(0.17, 12, 8), K.mat('#6fd0e8', { flatShading: false }), 0, 1.98, 0.95, g); fish.scale.set(0.5, 0.75, 1.3); return g;
    },
    mug: function (K, h) {
      var g = new K.T.Group(); g.rotation.x = 0.95; g.position.set(0, 0.02, 0.1); h.add(g);
      K.mesh(new K.T.CylinderGeometry(0.16, 0.14, 0.3, 18), K.mat('#e6455c', { flatShading: false }), 0, 0.08, 0, g);
      K.mesh(new K.T.CylinderGeometry(0.135, 0.135, 0.02, 18), '#5b3422', 0, 0.23, 0, g);
      K.mesh(new K.T.TorusGeometry(0.09, 0.028, 8, 16), '#e6455c', 0.18, 0.08, 0, g); return g;
    },
    map: function (K, h) {
      var g = new K.T.Group(); g.position.set(-0.3, 0, 0.14); g.rotation.x = 0.55; h.add(g);
      K.block('#f3e6bf', 0.42, 0.52, 0.02, -0.2, 0.15, 0, g).rotation.y = 0.35; K.block('#e8d7a4', 0.42, 0.52, 0.02, 0.2, 0.15, 0, g).rotation.y = -0.35;
      K.block('#d9534f', 0.2, 0.03, 0.03, 0.2, 0.2, 0.03, g).rotation.z = 0.7; K.block('#3f8f5f', 0.24, 0.03, 0.03, -0.2, 0.08, 0.03, g).rotation.z = -0.4; return g;
    }
  };

  // ---------------------------------------------------------------------------------------------- the four places
  function place(K, scene, theme, sky) {
    var T = K.T, L = LOOK[sky] || LOOK.dusk, g = new T.Group(); scene.add(g);
    var hemi = new T.HemisphereLight(L.sky, L.ground, L.amb); scene.add(hemi);
    var sun = new T.DirectionalLight(L.sun, L.sunI); sun.position.set(sky === 'dawn' ? 8 : -6, 7, 6); scene.add(sun);
    var hot = new T.PointLight('#ffb070', L.fire, 14, 1.6); hot.position.set(0, 1.5, 0.3); scene.add(hot);
    var tint = (TINT[theme] || TINT.camp)[sky] || TINT.camp.dusk, i, a, r, out = { group: g, light: hot, fire: null };
    var dark = sky === 'night' || sky === 'dusk', lit = dark ? K.glow('#ffcf7a', 1.1) : K.mat('#8fb6d8');

    if (theme === 'office') {
      K.mesh(new T.CylinderGeometry(9, 9, 0.2, 40), { dusk: '#4a4668', night: '#232a4d', dawn: '#7d6b83', day: '#c9c3b4' }[sky], 0, -0.1, 0, g);
      K.mesh(new T.CylinderGeometry(3.3, 3.3, 0.04, 40), { dusk: '#8a4f5c', night: '#33407a', dawn: '#b8707a', day: '#d98a6a' }[sky], 0, 0.02, 0, g);
      for (i = -4; i <= 4; i++) {   // the city behind the glass
        var h = 3.2 + rand(i + 9) * 4.2, tower = K.block({ dusk: '#2c2850', night: '#121a3c', dawn: '#5a4668', day: '#8fa9bd' }[sky], 1.7, h, 1.2, i * 2.05, h / 2 - 0.5, -9.5 - rand(i) * 2, g);
        for (var fy = 0; fy < Math.floor(h) * 2 - 1; fy++) for (var fx = -1; fx <= 1; fx++) if (rand(i * 31 + fy * 7 + fx) > 0.45) K.block(lit, 0.26, 0.24, 0.05, tower.position.x + fx * 0.5, 0.3 + fy * 0.5, tower.position.z + 0.62, g);
      }
      for (i = -2; i <= 2; i++) K.block('#2d2f45', 0.12, 4.6, 0.12, i * 3.1, 2.3, -6.2, g);
      K.block('#2d2f45', 12.6, 0.14, 0.14, 0, 4.6, -6.2, g);
      [-1, 1].forEach(function (s) {
        K.block('#b98a5c', 2.3, 0.1, 1.1, s * 4.7, 1.0, -3.4, g); K.block('#3a3d55', 0.1, 1, 0.9, s * 5.7, 0.5, -3.4, g); K.block('#3a3d55', 0.1, 1, 0.9, s * 3.7, 0.5, -3.4, g);
        K.block('#22243a', 1.0, 0.62, 0.07, s * 4.7, 1.55, -3.6, g); K.block(K.glow('#8fd0ff', dark ? 0.9 : 0.3), 0.9, 0.52, 0.02, s * 4.7, 1.55, -3.55, g);
        K.mesh(new T.CylinderGeometry(0.28, 0.2, 0.5, 10), '#d8d2c4', s * 6.6, 0.25, -1.6, g); for (a = 0; a < 6; a++) { var leaf = K.mesh(new T.ConeGeometry(0.14, 1.2, 5), '#4f9462', s * 6.6 + Math.cos(a) * 0.2, 1.0, -1.6 + Math.sin(a) * 0.2, g); leaf.rotation.set(Math.sin(a) * 0.5, 0, -Math.cos(a) * 0.5); }
      });
      K.mesh(new T.CylinderGeometry(0.85, 0.85, 0.08, 26), '#b98a5c', 0, 0.62, 0, g); K.mesh(new T.CylinderGeometry(0.1, 0.4, 0.6, 12), '#3a3d55', 0, 0.3, 0, g);
      K.mesh(new T.CylinderGeometry(0.05, 0.05, 0.6, 8), '#3a3d55', 0, 0.95, 0, g); K.mesh(new T.ConeGeometry(0.38, 0.4, 16, 1, true), K.glow('#ffb95e', 1.2), 0, 1.35, 0, g);
    } else if (theme === 'train') {
      K.mesh(new T.CylinderGeometry(9, 9, 0.2, 40), { dusk: '#4b3f55', night: '#222a48', dawn: '#7a6272', day: '#b7ab98' }[sky], 0, -0.1, 0, g);
      var car = { dusk: '#7a2f45', night: '#4a2140', dawn: '#9b4a55', day: '#a63a44' }[sky];
      for (i = -1; i <= 1; i++) {
        var x = i * 6.4; K.block(car, 6, 2.5, 1.8, x, 2.0, -5.4, g); K.block('#2a2338', 6.1, 0.24, 2.0, x, 3.36, -5.4, g); K.block('#e8c26a', 6.02, 0.09, 0.05, x, 1.35, -4.47, g); K.block('#2a2338', 5.6, 0.4, 1.4, x, 0.62, -5.4, g);
        for (a = -2; a <= 2; a++) { K.block(lit, 0.74, 0.86, 0.05, x + a * 1.12, 2.35, -4.48, g); if (i === 0 && a === 1) { K.mesh(new T.SphereGeometry(0.2, 12, 10), '#f4f7ff', x + a * 1.12, 2.33, -4.42, g); [-1, 1].forEach(function (s) { K.mesh(new T.SphereGeometry(0.03, 6, 6), '#1c1626', x + 1.12 + s * 0.07, 2.36, -4.21, g); }); } }
        [-2, -1, 1, 2].forEach(function (w) { var o = K.mesh(new T.CylinderGeometry(0.36, 0.36, 0.16, 14), '#1d1a2b', x + w * 1.1, 0.4, -4.55, g); o.rotation.x = Math.PI / 2; });
      }
      K.block('#8d8396', 20, 0.06, 0.12, 0, 0.05, -3.5, g);
      [-1, 1].forEach(function (s) { K.mesh(new T.CylinderGeometry(0.07, 0.1, 3.2, 8), '#2a2338', s * 5.2, 1.6, -2.2, g); K.mesh(new T.SphereGeometry(0.3, 14, 12), K.glow('#ffd98a', dark ? 1.3 : 0.4), s * 5.2, 3.3, -2.2, g);
        K.block('#7a5233', 0.9, 0.55, 0.5, s * 6.3, 0.28, -0.6, g); K.block('#a06b42', 0.6, 0.4, 0.45, s * 6.3, 0.75, -0.6, g); });
      K.mesh(new T.CylinderGeometry(0.42, 0.3, 0.62, 10), '#3a3345', 0, 0.3, 0, g); out.fire = fire(K, g); out.fire.position.y = 0.42; out.fire.scale.setScalar(0.72);
    } else {
      K.mesh(new T.CylinderGeometry(9.2, 9.6, 0.4, 44), tint[0], 0, -0.2, 0, g);
      for (i = 0; i < 26; i++) { a = Math.PI + (i + rand(i)) / 26 * Math.PI; r = 7.2 + rand(i + 40) * 3.4; tree(K, Math.cos(a) * r * 1.15, Math.sin(a) * r * 0.85, 0.9 + rand(i + 80) * 0.85, i % 2 ? tint[1] : tint[2], theme === 'cabin', g); }
      if (theme === 'cabin') {
        var c = new T.Group(); c.position.set(-3.9, 0, -4.3); c.rotation.y = 0.35; g.add(c);
        for (i = 0; i < 6; i++) { var log = K.mesh(new T.CylinderGeometry(0.2, 0.2, 3.6, 8), i % 2 ? '#7a4a2c' : '#8a5836', 0, 0.25 + i * 0.36, 1.2, c); log.rotation.z = Math.PI / 2; }
        K.block('#6d4228', 3.4, 2.2, 2.2, 0, 1.1, 0, c); K.block(lit, 0.7, 0.6, 0.1, -0.95, 1.25, 1.42, c); K.block('#3a2416', 0.75, 1.5, 0.1, 0.8, 0.78, 1.42, c);
        [-1, 1].forEach(function (s) { var roof = K.block('#f4f7ff', 2.4, 0.22, 3.2, s * 0.98, 2.75, 0, c); roof.rotation.z = -s * 0.62; }); K.block('#6d6a78', 0.45, 1.2, 0.45, 1.0, 3.2, -0.4, c);
        for (i = 0; i < 7; i++) K.mesh(new T.SphereGeometry(0.5 + rand(i) * 0.5, 10, 8), '#ffffff', -7 + i * 2.4, -0.1, -2.6 - rand(i + 3) * 2, g).scale.y = 0.5;
      } else {
        var lake = K.mesh(new T.CircleGeometry(3.4, 34), K.mat({ dusk: '#6d6fb5', night: '#2c4a8c', dawn: '#e0a5a0', day: '#6fc4e0' }[sky], { roughness: 0.25 }), 4.9, 0.03, -4.4, g); lake.rotation.x = -Math.PI / 2; lake.scale.set(1.25, 0.7, 1);
        var canoe = K.mesh(new T.CapsuleGeometry(0.24, 1.2, 4, 10), '#c9483a', 4.6, 0.13, -4.2, g); canoe.rotation.set(0, 0.5, Math.PI / 2); canoe.scale.z = 0.8;
        [[-4.4, -3.4, '#e8743b', 0.5], [-6.2, -1.6, '#3f8fb0', 0.9]].forEach(function (t) {
          var tent = new T.Group(); tent.position.set(t[0], 0, t[1]); tent.rotation.y = t[3]; g.add(tent);
          var shape = new T.Shape(); shape.moveTo(-1.15, 0); shape.lineTo(0, 1.7); shape.lineTo(1.15, 0); shape.closePath();
          K.mesh(new T.ExtrudeGeometry(shape, { depth: 2, bevelEnabled: false }), t[2], 0, 0, -1, tent);
          var door = new T.Shape(); door.moveTo(-0.42, 0); door.lineTo(0, 1.2); door.lineTo(0.42, 0); door.closePath();
          K.mesh(new T.ShapeGeometry(door), dark ? K.glow('#ffcf7a', 0.9) : K.mat('#3a2a34'), 0, 0, 1.02, tent);
        });
      }
      out.fire = fire(K, g);
    }
    return out;
  }
  function seatAt(i, n) {   // an arc on the far side of the fire, so every face looks at us
    var span = Math.min(2.7, 0.62 * (n - 1)), a = -Math.PI / 2 + (n > 1 ? (i / (n - 1) - 0.5) * span : 0), r = 2.75;
    return { x: Math.cos(a) * r * 1.22, z: Math.sin(a) * r * 0.82 + 0.45, turn: Math.cos(a) * -0.45 };
  }
  function sit(K, to, i, n, theme) {
    var at = seatAt(i, n), c = camper(K, SEATS[i % 10], SKIN[i % SKIN.length], ['#2b1c18', '#7a4a22', '#c98d3f', '#15131f', '#8c3b2a'][i % 5]);
    c.position.set(at.x, 0, at.z); c.rotation.y = at.turn; to.add(c); c.userData.at = at;
    if (theme === 'office') K.block('#3f5f8f', 0.8, 0.5, 0.7, 0, 0.27, -0.05, c);
    else if (theme === 'train') K.block('#8a5836', 0.85, 0.5, 0.55, 0, 0.27, -0.05, c);
    else { var log = K.mesh(new K.T.CylinderGeometry(0.25, 0.25, 1.0, 9), '#6d4228', 0, 0.27, -0.05, c); log.rotation.z = Math.PI / 2; }
    return c;
  }

  // ---------------------------------------------------------------------------------------------- the home page's round
  function sky() { return document.documentElement.getAttribute('data-sky') || 'dusk'; }
  MCN.round = function (el, onPick) {
    var hero = null, props = null, picked = -1, seen = null, liar = -1, since = 0, seats = [], made = null, K = null, seenSky = '';
    function fill() {
      seats.forEach(function (c, i) {
        var h = c.userData.hand; while (h.children.length) h.remove(h.children[0]);
        if (props && PROPS[props[i]]) PROPS[props[i]](K, h);
        c.traverse(function (o) { o.userData.seat = i; });
      });
    }
    function build(ctx) {
      K = kit(ctx.THREE); seats = []; seenSky = sky();
      made = place(K, ctx.scene, 'camp', seenSky); made.fire.scale.setScalar(0.72); made.fire.position.z = 0.25;
      for (var i = 0; i < 5; i++) { var c = sit(K, ctx.scene, i, 5, 'camp'); c.scale.setScalar(1.12); seats.push(c); ctx.pickables.push(c); }
      var ring = K.mesh(new ctx.THREE.RingGeometry(0.62, 0.74, 34), new ctx.THREE.MeshBasicMaterial({ color: '#ffd166', side: ctx.THREE.DoubleSide }), 0, 0.04, 0, ctx.scene); ring.rotation.x = -Math.PI / 2;
      fill();
      var cam = ctx.camera, aim = new ctx.THREE.Vector3(0, 1.0, -0.9);
      return {
        resize: function (w, h) { var wide = w / h; cam.position.set(0, 3.1, wide > 1.75 ? 7.6 : wide > 1.25 ? 8.4 : wide > 0.95 ? 8.8 : 10.6); cam.lookAt(aim); },
        frame: function (t) {
          flicker(made.fire, ctx.still ? 0.4 : t);
          if (!ctx.still) { made.light.intensity = (LOOK[seenSky] || LOOK.dusk).fire * (0.9 + 0.1 * Math.sin(t * 9) + 0.05 * Math.sin(t * 23)); cam.position.x = Math.sin(t * 0.22) * 0.35; cam.lookAt(aim); }
          ring.visible = picked >= 0;
          if (picked >= 0) ring.position.set(seats[picked].position.x, 0.05, seats[picked].position.z + 0.25);
          seats.forEach(function (c, i) {
            var u = c.userData, on = i === picked, shown = liar >= 0, k = ctx.still ? 1 : Math.min(1, (t - since) * 2.2);
            var breathe = ctx.still ? 0 : Math.sin(t * 1.7 + i * 1.3);
            u.body.position.y = breathe * 0.018; u.head.rotation.set(0, ctx.still ? 0 : Math.sin(t * 0.5 + i * 2) * 0.28, 0); u.arms[0].rotation.z = -0.16; u.arms[0].rotation.x = -0.95; u.mouth.rotation.z = Math.PI; u.mouth.position.y = -0.075;
            if (on && !shown) { u.body.position.y += 0.1 * k; u.head.rotation.y = 0; u.arms[0].rotation.x = -0.95 - 0.5 * k; }
            if (shown && i === liar) { u.body.position.y = 0.36 * k + (ctx.still ? 0 : Math.abs(Math.sin(t * 6)) * 0.08); u.arms[0].rotation.x = -0.95 - 2.0 * k; u.arms[0].rotation.z = -0.16 - 0.4 * k; u.head.rotation.y = ctx.still ? 0.2 : Math.sin(t * 5) * 0.22; u.mouth.rotation.z = 0; u.mouth.position.y = -0.13; }
            else if (shown) { u.head.rotation.y = (seats[liar].position.x - c.position.x) * 0.24 * k; }
          });
        },
        pick: function (o) { if (o.userData.seat != null && onPick) onPick(o.userData.seat); }
      };
    }
    function start() { hero = window.ND.stage(el, { fov: 36, camera: [0, 3.1, 7.6], look: [0, 1, -0.9], build: build }); }
    start();
    var ob = new MutationObserver(function () { if (sky() !== seenSky && hero && hero.ctx && !document.querySelector('.mc-room')) { hero.dispose(); start(); } });
    ob.observe(document.documentElement, { attributes: true, attributeFilter: ['data-sky'] });
    function again() { since = performance.now() / 1000; if (hero && hero.ctx) hero.redraw(); }
    return {
      deal: function (list) { props = list; picked = liar = -1; if (hero && hero.ctx) fill(); again(); },
      select: function (i) { picked = i; again(); },
      reveal: function (i, who) { picked = i; liar = who; again(); },
      dispose: function () { ob.disconnect(); if (hero) hero.dispose(); }
    };
  };

  // ---------------------------------------------------------------------------------------------- one still picture
  var pictures = {}, order = [];
  MCN.picture = function (opts) {
    var w = opts.w || 1280, h = opts.h || 720, key = [opts.theme, opts.sky, opts.people || 0, w, h].join('|');
    if (pictures[key]) return pictures[key];
    var p = pictures[key] = window.ND.three().then(function (T) {
      var c = document.createElement('canvas'), R = new T.WebGLRenderer({ canvas: c, alpha: true, antialias: true, preserveDrawingBuffer: true });
      R.setSize(w, h, false); R.setClearColor(0, 0);
      var scene = new T.Scene(), cam = new T.PerspectiveCamera(36, w / h, 0.1, 100), K = kit(T);
      cam.position.set(0, 3.0, w > h ? 9.4 : 14); cam.lookAt(0, w > h ? 1.7 : 1.2, -1.2);
      var made = place(K, scene, opts.theme || 'camp', opts.sky || 'dusk'); flicker(made.fire, 0.4);
      for (var i = 0; i < Math.min(10, opts.people || 0); i++) sit(K, scene, i, Math.min(10, opts.people), opts.theme);
      R.render(scene, cam);
      return new Promise(function (ok) {
        c.toBlob(function (b) {
          scene.traverse(function (o) { if (o.geometry) o.geometry.dispose(); [].concat(o.material || []).forEach(function (m) { m.dispose(); }); });
          R.dispose(); if (R.forceContextLoss) R.forceContextLoss();
          ok(URL.createObjectURL(b));
        }, 'image/png');
      });
    });
    order.push(key);
    while (order.length > 14) { var old = order.shift(); pictures[old].then(URL.revokeObjectURL, function () {}); delete pictures[old]; }
    p.catch(function () { delete pictures[key]; });
    return p;
  };
  MCN.backdrop = function (el, optsJson) {
    var o = JSON.parse(optsJson); if (window.innerWidth < 700) { o.w = 720; o.h = 720; }
    var key = JSON.stringify(o); if (el.__mcn === key) return; el.__mcn = key;
    MCN.picture(o).then(function (url) { if (el.__mcn === key) el.style.setProperty('--mcn-scene', 'url("' + url + '")'); }, function () { /* no 3D here: the painted sky stays */ });
  };

  // ---------------------------------------------------------------------------------------------- the picture story
  var SKY2 = { dusk: ['#151233', '#5a2d3c'], night: ['#050818', '#142050'], dawn: ['#2c2a5a', '#f6b26b'], day: ['#8fd0ec', '#f4ead2'] };
  MCN.reel = function (canvas, dataJson) {
    var d = JSON.parse(dataJson), w = window.MC_STORIES[d.variant] || window.MC_STORIES.camp, theme = d.variant === 'camp-safe' ? 'camp' : d.variant;
    var N = 1080, g = canvas.getContext('2d'), raf = 0, t0 = 0, img = {}, calm = window.ND.calm();
    canvas.width = canvas.height = N;
    var parts = [['title', 2.6, 'dusk'], ['cast', 1.6 + d.people.length * 0.32, 'dusk']];
    if (d.moment) parts.push(['moment', 4.2, 'day']);
    parts.push(['reveal', 1.8 + d.people.length * 0.36, 'dawn']);
    if (d.awards.length) parts.push(['awards', 3.6, 'dawn']);
    parts.push(['end', 2.8, 'dusk']);
    var total = parts.reduce(function (s, p) { return s + p[1]; }, 0);
    var ready = Promise.all(['dusk', 'day', 'dawn'].map(function (s) {
      return MCN.picture({ theme: theme, sky: s, people: 0, w: N, h: N }).then(function (url) { return new Promise(function (ok) { var i = new Image(); i.onload = function () { img[s] = i; ok(); }; i.onerror = ok; i.src = url; }); }, function () {});
    }));
    function pop(t) { if (calm) return t > 0 ? 1 : 0; t = Math.max(0, Math.min(1, t * 3)); return t < 1 ? 1 - Math.pow(1 - t, 3) * Math.cos(t * 5) : 1; }
    function words(text, y, size, color, font) {
      g.fillStyle = color || '#fff'; g.textAlign = 'center'; g.textBaseline = 'middle';
      var lines = [], line = ''; g.font = (font || '700 ') + size + 'px Outfit, sans-serif';
      String(text).split(' ').forEach(function (x) { if (g.measureText(line + ' ' + x).width > N - 140 && line) { lines.push(line); line = x; } else line = line ? line + ' ' + x : x; }); lines.push(line);
      lines.forEach(function (l, i) { g.fillText(l, N / 2, y + (i - (lines.length - 1) / 2) * size * 1.22); });
    }
    function big(text, y, size) { g.font = '400 ' + size + 'px "Lilita One", Outfit, sans-serif'; g.fillStyle = '#fff'; g.textAlign = 'center'; g.textBaseline = 'middle'; while (g.measureText(text).width > N - 120 && size > 40) { size -= 4; g.font = '400 ' + size + 'px "Lilita One", Outfit, sans-serif'; } g.fillText(text, N / 2, y); }
    function band(y, h) { g.fillStyle = 'rgba(12,10,31,.82)'; g.fillRect(0, y, N, h); }
    function figure(i, name, x, y, s, k, out, badge) {
      if (k <= 0) return; g.save(); g.translate(x, y); g.scale(s * k, s * k); if (out) g.globalAlpha = 0.55;
      g.fillStyle = SEATS[i % 10]; g.beginPath(); g.moveTo(-58, 74); g.quadraticCurveTo(-60, -8, 0, -8); g.quadraticCurveTo(60, -8, 58, 74); g.closePath(); g.fill();
      g.fillStyle = SKIN[i % SKIN.length]; g.beginPath(); g.arc(0, -46, 42, 0, 7); g.fill();
      g.fillStyle = ['#2b1c18', '#7a4a22', '#c98d3f', '#15131f', '#8c3b2a'][i % 5]; g.beginPath(); g.arc(0, -52, 44, Math.PI, 0); g.quadraticCurveTo(20, -66, 0, -62); g.quadraticCurveTo(-20, -66, -44, -52); g.fill();
      g.fillStyle = '#1c1626'; g.beginPath(); g.arc(-15, -42, 5, 0, 7); g.arc(15, -42, 5, 0, 7); g.fill();
      g.strokeStyle = '#5a2a2e'; g.lineWidth = 4; g.beginPath(); g.arc(0, -34, 13, 0.3, Math.PI - 0.3); g.stroke(); g.globalAlpha = 1;
      if (badge) { g.font = '54px serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(badge, 46, 34); }
      g.fillStyle = '#0c0a1f'; g.font = '700 30px Outfit, sans-serif'; var tw = Math.min(190, g.measureText(name).width + 26); g.fillStyle = 'rgba(12,10,31,.86)'; g.fillRect(-tw / 2, 80, tw, 42);
      g.fillStyle = '#fff'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(name, 0, 102, 180); g.restore();
    }
    function crowd(t, step, badge) {
      var n = d.people.length, per = n > 5 ? Math.ceil(n / 2) : n, rows = Math.ceil(n / per), s = per > 4 ? 1.05 : 1.3;
      d.people.forEach(function (p, i) { var r = Math.floor(i / per), inRow = Math.min(per, n - r * per), x = N / 2 + ((i % per) - (inRow - 1) / 2) * (N - 90) / per, y = 560 + (r - (rows - 1) / 2) * 290; figure(i, p.name, x, y, s, pop(t - i * step), false, badge ? badge(p, t - i * step) : ''); });
    }
    var DRAW = {
      title: function (t) { band(330, 380); big(w.title, 460, 104); words(d.people.length + ' people, one shared secret', 585, 46, '#ffd29c', '600 '); },
      cast: function (t) { band(110, 120); big('Around the circle', 170, 70); crowd(t, 0.32); },
      moment: function (t) {
        var m = d.moment, role = w.roles[m.role], a = d.people.findIndex(function (p) { return p.pid === m.by_pid; }), b = d.people.findIndex(function (p) { return p.pid === m.at_pid; });
        band(110, 120); big('Day ' + m.day, 170, 70); figure(Math.max(0, a), m.by, 310, 520, 1.8, pop(t)); figure(Math.max(0, b), m.at, 770, 520, 1.8, pop(t - 0.3), false, t > 2 && role ? role.icon : '');
        if (t > 0.7) { g.strokeStyle = '#ffd166'; g.lineWidth = 12; g.lineCap = 'round'; var e = 420 + 220 * Math.min(1, (t - 0.7) * 3); g.beginPath(); g.moveTo(420, 530); g.lineTo(e, 530); g.moveTo(e - 26, 506); g.lineTo(e, 530); g.lineTo(e - 26, 554); g.stroke(); }
        band(790, 180); words(t < 2 ? m.by + ' pointed at ' + m.at : (m.right ? 'and was right: ' : 'but no: ') + m.at + (role ? ' was ' + role.icon + ' ' + role.name : ''), 880, 50);
      },
      reveal: function (t) { band(110, 120); big('Who was who', 170, 70); crowd(1, 0, function (p, k) { var r = w.roles[p.role]; return r && t > 0.4 + d.people.indexOf(p) * 0.36 ? r.icon : ''; }); band(900, 110); var bad = d.people.filter(function (p) { return p.role === 'mafia'; }); if (t > 0.4 + d.people.length * 0.36) words(w.roles.mafia.icon + ' ' + bad.map(function (p) { return p.name; }).join(' + '), 955, 46, '#ffb3bf'); },
      awards: function (t) { band(110, 120); big('Tonight’s medals', 170, 70); d.awards.forEach(function (a, i) { if (t < i * 0.7) return; var y = 330 + i * 290; band(y, 230); g.font = '110px serif'; g.textAlign = 'center'; g.fillText(a.icon, 150, y + 115); words(a.title + ': ' + a.name, y + 80, 48); words(a.why, y + 160, 36, '#ffd29c', '500 '); }); },
      end: function (t) { band(330, 420); big(d.win || '', 460, 92); words(w.brand, 600, 52, '#ffd29c'); words('mafiacamp.arvifun.com', 680, 38, '#fff', '500 '); }
    };
    function draw(t) {
      var at = 0, part = parts[parts.length - 1], local = part[1];
      for (var i = 0; i < parts.length; i++) { if (t < at + parts[i][1]) { part = parts[i]; local = t - at; break; } at += parts[i][1]; }
      var grad = g.createLinearGradient(0, 0, 0, N); grad.addColorStop(0, SKY2[part[2]][0]); grad.addColorStop(1, SKY2[part[2]][1]); g.fillStyle = grad; g.fillRect(0, 0, N, N);
      if (img[part[2]]) { var z = calm ? 1.04 : 1.04 + local * 0.012; g.drawImage(img[part[2]], N / 2 * (1 - z), N * (1 - z) * 0.7, N * z, N * z); }
      DRAW[part[0]](local);
    }
    function stop() { cancelAnimationFrame(raf); raf = 0; }
    function play(done) { stop(); return ready.then(function () { t0 = performance.now(); (function step(now) { var t = (now - t0) / 1000; draw(Math.min(t, total - 0.01)); if (t < total && canvas.isConnected) raf = requestAnimationFrame(step); else if (done) done(); })(t0); }); }
    function file(blob, name) { var a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = name; document.body.appendChild(a); a.click(); a.remove(); setTimeout(function () { URL.revokeObjectURL(a.href); }, 30000); }
    var KIND = window.MediaRecorder && canvas.captureStream ? ['video/mp4;codecs=avc1.42E01F', 'video/mp4', 'video/webm;codecs=vp9', 'video/webm'].filter(function (k) { return MediaRecorder.isTypeSupported(k); })[0] : '';
    return {
      seconds: Math.round(total), canFilm: !!KIND, play: play, stop: stop, draw: function (t) { return ready.then(function () { draw(t); }); },
      poster: function () { stop(); var at = 0; for (var i = 0; parts[i][0] !== 'reveal'; i++) at += parts[i][1]; return ready.then(function () { draw(at + parts[i][1] - 0.05); return new Promise(function (ok) { canvas.toBlob(function (b) { file(b, 'camp-story.png'); ok(true); }, 'image/png'); }); }); },
      // allowed(): asked again right before the file is handed over, in case somebody changed their mind meanwhile
      save: function (allowed, done) {
        var chunks = [], rec = new MediaRecorder(canvas.captureStream(30), { mimeType: KIND, videoBitsPerSecond: 5e6 });
        rec.ondataavailable = function (e) { if (e.data.size) chunks.push(e.data); };
        rec.onstop = function () { Promise.resolve(allowed()).then(function (yes) { if (yes) file(new Blob(chunks, { type: KIND.split(';')[0] }), 'camp-story.' + (KIND.indexOf('mp4') > 0 ? 'mp4' : 'webm')); chunks = []; done(!!yes); }); };
        ready.then(function () { rec.start(500); play(function () { if (rec.state !== 'inactive') rec.stop(); }); });
      }
    };
  };

  // ---------------------------------------------------------------------------------------------- times, files, print
  var CITIES = [['Pacific/Honolulu', 'Honolulu'], ['America/Anchorage', 'Anchorage'], ['America/Los_Angeles', 'Los Angeles, Vancouver'], ['America/Denver', 'Denver, Calgary'], ['America/Chicago', 'Chicago, Winnipeg'],
    ['America/New_York', 'New York, Toronto, Montréal'], ['America/Halifax', 'Halifax'], ['America/Sao_Paulo', 'São Paulo'], ['Europe/London', 'London, Dublin'], ['Europe/Paris', 'Paris, Berlin, Madrid'], ['Europe/Riga', 'Riga, Helsinki, Kyiv'],
    ['Africa/Lagos', 'Lagos'], ['Africa/Johannesburg', 'Johannesburg'], ['Europe/Istanbul', 'Istanbul'], ['Asia/Dubai', 'Dubai'], ['Asia/Kolkata', 'Mumbai, Bengaluru'], ['Asia/Bangkok', 'Bangkok, Hanoi'], ['Asia/Singapore', 'Singapore, Manila'],
    ['Asia/Shanghai', 'Shanghai, Taipei'], ['Asia/Tokyo', 'Tokyo, Seoul'], ['Australia/Sydney', 'Sydney, Melbourne'], ['Pacific/Auckland', 'Auckland']];
  function fmt(iso, opts, zone) { return new Intl.DateTimeFormat('en-GB', Object.assign({}, opts, zone ? { timeZone: zone } : {})).format(new Date(iso)); }
  MCN.day = function (iso) { return fmt(iso, { day: 'numeric', month: 'long', year: 'numeric' }); };
  MCN.when = function (iso) { return fmt(iso, { weekday: 'long', day: 'numeric', month: 'long' }) + ', ' + fmt(iso, { hour: '2-digit', minute: '2-digit' }); };
  MCN.clock = function (iso, plus) { return fmt(new Date(iso).getTime() + plus * 60000, { hour: '2-digit', minute: '2-digit' }); };
  MCN.utc = function (day, time) { var d = new Date(day + 'T' + (time || '')); return day && time && !isNaN(d) ? d.toISOString() : ''; };
  MCN.soon = function () { var d = new Date(Date.now() + 14 * 864e5); while (d.getDay() !== 4) d = new Date(d.getTime() + 864e5); return d.getFullYear() + '-' + ('0' + (d.getMonth() + 1)).slice(-2) + '-' + ('0' + d.getDate()).slice(-2); };
  MCN.zoneOptions = function () {
    var all = (Intl.supportedValuesOf ? Intl.supportedValuesOf('timeZone') : []).filter(function (z) { return z.indexOf('/') > 0; });
    function o(v, t) { return '<option value="' + v + '">' + t + '</option>'; }
    return o('', 'Choose a place') + '<optgroup label="Often used">' + CITIES.map(function (c) { return o(c[0], c[1]); }).join('') + '</optgroup><optgroup label="Everywhere">' + all.map(function (z) { return o(z, z.split('/').slice(1).join(', ').replace(/_/g, ' ')); }).join('') + '</optgroup>';
  };
  MCN.zoneRows = function (iso, zonesJson) {
    var mine = Intl.DateTimeFormat().resolvedOptions().timeZone;
    return JSON.stringify([mine].concat(JSON.parse(zonesJson).filter(function (z) { return z !== mine; })).map(function (z, i) {
      var city = CITIES.find(function (c) { return c[0] === z; }), hour = +fmt(iso, { hour: '2-digit', hourCycle: 'h23' }, z).slice(0, 2);
      var note = hour < 7 ? 'In the middle of the night' : hour < 9 ? 'Before most working days' : hour < 18 ? 'During most working days' : hour < 22 ? 'In the evening' : 'Late at night';
      return { title: (city ? city[1] : z.split('/').pop().replace(/_/g, ' ')) + (i ? '' : ' (you)'), text: fmt(iso, { weekday: 'long' }, z) + '. ' + note + '.', end: fmt(iso, { hour: '2-digit', minute: '2-digit' }, z) };
    }));
  };
  function download(name, text, type) { var a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([text], { type: type })); a.download = name; document.body.appendChild(a); a.click(); a.remove(); setTimeout(function () { URL.revokeObjectURL(a.href); }, 30000); }
  MCN.icsText = function (name, iso, minutes, link) {
    function z(t) { return new Date(t).toISOString().replace(/[-:]/g, '').slice(0, 15) + 'Z'; }
    function esc(s) { return String(s).replace(/\\/g, '\\\\').replace(/([,;])/g, '\\$1').replace(/\n/g, '\\n'); }
    var start = new Date(iso).getTime(), text = 'A party game in the browser. It runs by itself: join, say hello, play. You may pass or sit out at any time.' + (link ? '\nJoin here: ' + link : '');
    var lines = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Mafia Camp//Evening//EN', 'BEGIN:VEVENT', 'UID:' + start + '-' + (link ? link.split('/').pop().split('.')[0] : 'plan') + '@mafiacamp.arvifun.com', 'DTSTAMP:' + z(Date.now()), 'DTSTART:' + z(start), 'DTEND:' + z(start + minutes * 60000), 'SUMMARY:' + esc(name), 'DESCRIPTION:' + esc(text)];
    if (link) lines.push('URL:' + link); lines.push('END:VEVENT', 'END:VCALENDAR');
    return lines.map(function (l) { var out = ''; while (l.length > 70) { out += l.slice(0, 70) + '\r\n '; l = l.slice(70); } return out + l; }).join('\r\n') + '\r\n';   // lines longer than 75 bytes must be folded
  };
  MCN.ics = function (name, iso, minutes, link) { download('game-evening.ics', MCN.icsText(name, iso, minutes, link), 'text/calendar'); };
  MCN.sheet = function (el, title, rowsJson) {
    el.textContent = ''; var h = document.createElement('h1'); h.textContent = title; el.appendChild(h);
    JSON.parse(rowsJson).forEach(function (r) { var p = document.createElement('p'), b = document.createElement('b'); b.textContent = r[0]; p.appendChild(b); p.appendChild(document.createTextNode(r[1])); el.appendChild(p); });
    document.documentElement.classList.add('mcn-printing'); window.print(); setTimeout(function () { document.documentElement.classList.remove('mcn-printing'); }, 500);
  };
  MCN.pictures = function (root) {   // the four kinds of night on the home page, drawn when they come near the screen
    var io = new IntersectionObserver(function (es) {
      if (!es.some(function (e) { return e.isIntersecting; })) return; io.disconnect();
      var jobs = Array.from(root.querySelectorAll('[data-theme-pic]')), sky2 = sky() === 'day' ? 'day' : 'dusk';
      (function next() { var f = jobs.shift(); if (!f) return; MCN.picture({ theme: f.getAttribute('data-theme-pic'), sky: sky2, people: 6, w: 900, h: 560 }).then(function (url) { f.querySelector('.mcn-pic').style.backgroundImage = 'url("' + url + '")'; setTimeout(next, 60); }, function () {}); })();
    }, { rootMargin: '300px' });
    io.observe(root);
  };

  // ---------------------------------------------------------------------------------------------- QR code
  // Byte mode, error correction L, versions 1 to 5 (one block each), mask chosen by the standard's penalty rules.
  var DATA = [0, 19, 34, 55, 80, 108], EC = [0, 7, 10, 15, 20, 26];
  MCN.qrMatrix = function (text) {
    var bytes = Array.from(new TextEncoder().encode(text)), v = 1;
    while (v < 6 && bytes.length > DATA[v] - 2) v++;
    if (v > 5) throw new Error('too long for this QR code');
    var bits = []; function put(x, n) { for (var i = n - 1; i >= 0; i--) bits.push((x >> i) & 1); }
    put(4, 4); put(bytes.length, 8); bytes.forEach(function (b) { put(b, 8); }); put(0, Math.min(4, DATA[v] * 8 - bits.length)); while (bits.length % 8) bits.push(0);
    var data = []; for (var i = 0; i < bits.length; i += 8) data.push(parseInt(bits.slice(i, i + 8).join(''), 2)); for (i = 0; data.length < DATA[v]; i++) data.push(i % 2 ? 17 : 236);
    var exp = [], log = [], x = 1; for (i = 0; i < 255; i++) { exp[i] = x; log[x] = i; x <<= 1; if (x > 255) x ^= 285; }
    function mul(a, b) { return a && b ? exp[(log[a] + log[b]) % 255] : 0; }
    var gen = [1]; for (i = 0; i < EC[v]; i++) { var next = gen.concat(0); gen.forEach(function (c, j) { next[j + 1] ^= mul(c, exp[i]); }); gen = next; }
    var rest = data.concat(gen.slice(1).map(function () { return 0; })); for (i = 0; i < data.length; i++) { var f = rest[i]; if (f) gen.forEach(function (c, j) { rest[i + j] ^= mul(c, f); }); }
    var all = data.concat(rest.slice(data.length)), n = 17 + v * 4, m = [], fix = []; for (i = 0; i < n; i++) { m.push(new Array(n).fill(0)); fix.push(new Array(n).fill(false)); }
    function set(r, c, on) { if (r >= 0 && c >= 0 && r < n && c < n) { m[r][c] = on ? 1 : 0; fix[r][c] = true; } }
    [[0, 0], [0, n - 7], [n - 7, 0]].forEach(function (p) { for (var r = -1; r < 8; r++) for (var c = -1; c < 8; c++) { var k = Math.max(Math.abs(r - 3), Math.abs(c - 3)); set(p[0] + r, p[1] + c, k !== 2 && k < 4); } });
    for (i = 8; i < n - 8; i++) { set(6, i, i % 2 === 0); set(i, 6, i % 2 === 0); }
    if (v > 1) { var a = n - 7; for (var r = -2; r < 3; r++) for (var c = -2; c < 3; c++) set(a + r, a + c, Math.max(Math.abs(r), Math.abs(c)) !== 1); }
    function format(mask) {
      var d5 = (1 << 3) | mask, rem = d5; for (var j = 0; j < 10; j++) rem = (rem << 1) ^ ((rem >> 9) * 0x537); var b = ((d5 << 10) | rem) ^ 0x5412; function bit(k) { return (b >> k) & 1; }
      for (j = 0; j < 6; j++) set(j, 8, bit(j)); set(7, 8, bit(6)); set(8, 8, bit(7)); set(8, 7, bit(8)); for (j = 9; j < 15; j++) set(8, 14 - j, bit(j));
      for (j = 0; j < 8; j++) set(8, n - 1 - j, bit(j)); for (j = 8; j < 15; j++) set(n - 15 + j, 8, bit(j)); set(n - 8, 8, 1);
    }
    format(0);
    var k = 0, stream = []; all.forEach(function (b) { for (var j = 7; j >= 0; j--) stream.push((b >> j) & 1); });
    for (var right = n - 1; right > 0; right -= 2) { if (right === 6) right = 5; for (var s = 0; s < n; s++) for (var q = 0; q < 2; q++) { var col = right - q, up = ((right + 1) & 2) === 0, row = up ? n - 1 - s : s; if (!fix[row][col]) m[row][col] = stream[k++] || 0; } }
    var MASK = [function (r, c) { return (r + c) % 2; }, function (r) { return r % 2; }, function (r, c) { return c % 3; }, function (r, c) { return (r + c) % 3; }, function (r, c) { return (Math.floor(r / 2) + Math.floor(c / 3)) % 2; }, function (r, c) { return r * c % 2 + r * c % 3; }, function (r, c) { return (r * c % 2 + r * c % 3) % 2; }, function (r, c) { return ((r + c) % 2 + r * c % 3) % 2; }];
    function flip(id) { for (var r = 0; r < n; r++) for (var c = 0; c < n; c++) if (!fix[r][c] && MASK[id](r, c) === 0) m[r][c] ^= 1; }
    function cost() {
      var p = 0, dark = 0; [m, m[0].map(function (_, c) { return m.map(function (r) { return r[c]; }); })].forEach(function (g) { g.forEach(function (line) { var run = 1; for (var c = 1; c <= n; c++) { if (line[c] === line[c - 1]) run++; else { if (run > 4) p += run - 2; run = 1; } } var s = line.join(''), at = -1; while ((at = s.indexOf('1011101', at + 1)) >= 0) if (s.slice(at - 4, at) === '0000' || s.slice(at + 7, at + 11) === '0000') p += 40; }); });
      for (var r = 0; r < n; r++) for (var c = 0; c < n; c++) { dark += m[r][c]; if (r && c && m[r][c] === m[r - 1][c] && m[r][c] === m[r][c - 1] && m[r][c] === m[r - 1][c - 1]) p += 3; }
      return p + Math.floor(Math.abs(dark * 20 - n * n * 10) / (n * n)) * 10;
    }
    var best = 0, low = Infinity; for (i = 0; i < 8; i++) { flip(i); format(i); var p = cost(); if (p < low) { low = p; best = i; } flip(i); }
    flip(best); format(best);
    return m;
  };
  MCN.qr = function (canvas, text) {
    var m = MCN.qrMatrix(text), n = m.length + 8, s = 8; canvas.width = canvas.height = n * s; var g = canvas.getContext('2d');
    g.fillStyle = '#fff'; g.fillRect(0, 0, n * s, n * s); g.fillStyle = '#120c20';
    m.forEach(function (row, r) { row.forEach(function (on, c) { if (on) g.fillRect((c + 4) * s, (r + 4) * s, s, s); }); });
  };
})();
