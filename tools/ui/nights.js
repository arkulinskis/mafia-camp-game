/* What came on 2026-12-26, in the real app with one tab and test campers (tools/ui/camp.js): the home page's round, the
   practice round with robots, themes + a scan of every visible word in the work-safe nights, passing in the hot seat,
   twists of the ones who are out, the picture story and its consent, the season score, the automatic evening, a phone and
   a shared screen in one room, the planner and a company evening. Resolves to {ok, log}. Keep log lines ASCII. */
(async function () {
  /*CAMP*/
  const C = window.__camp, log = [], t0 = Date.now(), until = C.until;
  const say = (m) => log.push(((Date.now() - t0) / 1000).toFixed(1) + 's ' + m);
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const $ = (s) => document.querySelector(s), $$ = (s) => Array.from(document.querySelectorAll(s));
  const vis = (e) => !!e && e.getBoundingClientRect().width > 0;
  const text = (s) => ($(s) ? $(s).textContent.replace(/\s+/g, ' ').trim() : '');
  const ok = (cond, msg) => { if (!cond) throw new Error('FAILED: ' + msg); say('ok   ' + msg); };
  const btn = (re, root) => $$((root || '') + ' button').find((b) => vis(b) && re.test(b.textContent));
  const press = async (re, root) => { (await until(() => btn(re, root), 'button ' + re)).click(); await sleep(250); };
  const page = async (hash, sel) => { window.UI_READY = location.hash === hash; location.hash = hash; await until(() => window.UI_READY && $(sel), hash, 30000); await sleep(300); };
  const S = () => window.MafiaCamp._S;
  const UNSAFE = /\b(kill\w*|murder\w*|dead|death|die[sd]?|dying|blood\w*|knife|knives|stab\w*|victim\w*|corpse\w*|mafia|ghosts?|attack\w*|assassin\w*|weapon\w*|gun|shot|haunt\w*|lynch\w*)\b|🔪|👻|💀|🩸/iu;
  const seen = new Set();
  function scan(where) {   // every word on the screen, titles and labels included
    const root = $('.mc-room'); if (!root) return;
    const parts = [root.innerText, document.title].concat(Array.from(root.querySelectorAll('[title],[aria-label]')).filter(vis).map((e) => (e.title || '') + ' ' + (e.getAttribute('aria-label') || '')));
    const hit = parts.join('\n').replace(/Haunted train/g, '').match(UNSAFE);
    if (hit) throw new Error('FAILED: work-safe ' + where + ' shows "' + hit[0] + '" in ' + parts.join(' ').slice(Math.max(0, parts.join(' ').indexOf(hit[0]) - 60), parts.join(' ').indexOf(hit[0]) + 60));
    seen.add(where.split(' ')[0] + ':' + C.phase());
  }
  try {
    // ---- the round on the home page
    await until(() => window.UI_READY && $('.mcn-round'), 'home', 60000);
    $$('.mcn-names button')[0].click(); await sleep(300);
    ok(/tent/.test(text('.mcn-line')) && /flashlight/.test(text('.mcn-say .fine')), 'home round: an excuse and what they hold');
    $$('.mcn-names button')[2].click(); await sleep(300);
    await press(/Accuse Cleo/);
    ok(/Caught/.test(text('.mcn-line')), 'home round: the liar is caught');
    await press(/Another round/);
    ok(/canoe/.test(text('.mcn-q')), 'home round: another one');

    // ---- practice
    await page('#practice', '.mcn-page');
    await press(/Summer camp, work-safe/); await press(/Start practising/);
    await until(() => C.phase() === 'roles', 'practice roles');
    ok($$('.tile').length === 5 && $$('.tile .cv-t').filter((x) => /Robot/.test(x.textContent)).length === 4, 'practice: four tiles say Robot');
    ok(!vis($('.dock .mic')) && !vis($('.camp-code')) && S().stream === null, 'practice: no camera, no microphone, no code');
    scan('practice');
    let said = false;
    for (let k = 0; k < 160 && C.phase() !== 'over'; k++) {
      scan('practice'); said = said || $$('.mcn-coach .mcn-row').some(vis);
      const pick = $$('.tile.pickable .pick').filter(vis);
      if (pick.length && C.phase() !== 'day' && !$('.tile.chosen')) pick[k % pick.length].click();
      const s = C.phase() === 'day' && C.view().hot && C.view().hot.pid === C.view().me ? btn(/^Pass$/) : null; if (s) s.click();
      await sleep(1000);
      if (k > 60 && k % 4 === 0) { const b = $$('.host-row button').find(vis); if (b) b.click(); }
    }
    ok(C.phase() === 'over' && said, 'practice: a whole round, the robots talked');
    ok(vis($('.mcn-practice')) && !vis($('.mcn-reel')) && !vis($('.mcn-team')), 'practice: ends with "Start a real camp"');
    await press(/Start a real camp/); await until(() => window.UI_READY && $('.join-card') && !$('.mc-room'), 'home');

    // ---- three kinds of work-safe night, scanned in every phase
    await C.start('Ana'); await C.addBots(4);
    ok(!$$('.p-lobby details canvas').some((c) => c.width < 100), 'lobby: the QR code for phones is drawn');
    let first = true;
    for (const [name, theme] of [['Summer camp', 'camp'], ['Late at the office', 'office'], ['Winter cabin', 'cabin'], ['Haunted train', 'train']]) {
      await press(new RegExp(name), '.mcn-themes');
      await until(() => C.view().settings.theme === theme, theme);
      if (theme === 'camp') { $$('.p-lobby .switch')[0].click(); await until(() => C.view().settings.safe, 'safe'); }
      await sleep(500);
      $$('.p-lobby details').forEach((d) => { d.open = true; }); await sleep(150); scan(theme + ' lobby');
      await press(/Start the game/); await until(() => C.phase() === 'roles', 'roles'); await sleep(500); scan(theme);
      await C.go('night'); await sleep(500); scan(theme);
      ok(document.documentElement.getAttribute('data-night') === theme, theme + ': its own look');
      // the bad side picks a good one, so the morning has news
      await C.refresh(); const roles = C.roles(), bad = Object.keys(roles).filter((p) => roles[p] === 'mafia'), good = Object.keys(roles).filter((p) => roles[p] === 'camper');
      const bot = C.bots.find((b) => roles[b.pid] === 'mafia'), mark = good.find((p) => p !== C.view().me) || good[0];
      if (bot) await C.raw('act', { token: bot.token, code: S().code, target: mark }); else { $(".tile[data-pid='" + mark + "'] .pick").click(); await sleep(400); }
      await C.go('dawn'); await sleep(400); scan(theme);
      if (C.phase() === 'dawn') {
        await C.go('day'); await sleep(500); scan(theme);
        const out = C.bots.find((b) => b.pid === mark && b.view);
        if (first && out) {
          await C.raw('twist', { token: out.token, code: S().code, twist: 'secret' }); await C.refresh();
          ok(C.view().twist == null, 'twist: chosen for tomorrow, not today');
        }
        for (let k = 0; k < 70 && !(C.view().hot && C.view().hot.pid === C.view().me) && first && !(C.view().hot || {}).open; k++) await sleep(1000);
        if (first && C.view().hot && C.view().hot.pid === C.view().me) {
          const used = C.view().hot.n; await press(/10 seconds more/); await until(() => !btn(/10 seconds more/), 'only once'); await press(/^Pass$/);
          await until(() => !C.view().hot || C.view().hot.pid !== C.view().me, 'passed on'); ok(true, 'hot seat: ten seconds more, then a pass (turn ' + used + ')');
        }
        await C.go('vote'); await sleep(400); scan(theme); await C.vote(bad[0]); await sleep(2200); scan(theme);
        await C.go('verdict'); await sleep(400); scan(theme);
      }
      if (C.phase() !== 'over') { for (let k = 0; k < 12 && C.phase() !== 'over'; k++) { const at = C.phase() + C.view().day; $$('.host-row button').find(vis).click(); await sleep(400); $$('.anvil-modal-footer button').filter(vis).pop().click(); if (C.phase() === 'vote') await C.vote(bad[0]); await until(() => C.phase() + C.view().day !== at, 'on'); await sleep(400); } }
      await sleep(400); scan(theme);
      if (first) {   // the picture story: only when everybody agreed
        await press(/Fine with me/); await sleep(500);
        ok(!btn(/Watch and save it/), 'picture story: one yes of five opens nothing');
        for (const b of C.bots) await C.raw('reel_ok', { token: b.token, code: S().code, ok: true });
        await press(/Watch and save it/, '.p-over'); await until(() => $('.mcn-reel-c') && $('.mcn-reel-c').width === 1080, 'the story');
        const drawn = [], made = [], fill = CanvasRenderingContext2D.prototype.fillText, url = URL.createObjectURL;
        CanvasRenderingContext2D.prototype.fillText = function (t) { drawn.push(String(t)); return fill.apply(this, arguments); };
        URL.createObjectURL = function (b) { if (b.type && b.type.indexOf('video') === 0) made.push(b); return url.call(URL, b); };
        await press(/Save as a film/, '.mcn-dlg'); await until(() => made.length, 'the film', 60000);
        CanvasRenderingContext2D.prototype.fillText = fill; URL.createObjectURL = url;
        ok(made[0].size > 50000 && /mp4|webm/.test(made[0].type), 'picture story: saved as a film (' + made[0].type + ', ' + Math.round(made[0].size / 1024) + ' kB)');
        ok(!drawn.some(t => /undefined|null|NaN|None/.test(t)) && drawn.some(t => /pointed/.test(t)), 'picture story: every line in it is filled in');
        await until(() => btn(/Save the last picture/, '.mcn-dlg') && !btn(/Save the last picture/, '.mcn-dlg').disabled, 'the buttons back');
        await C.raw('reel_ok', { token: C.bots[0].token, code: S().code, ok: false });
        await press(/Save the last picture/, '.mcn-dlg'); await until(() => !$('.mcn-reel-c'), 'closed after a no');
        ok(true, 'picture story: a no in the last second closes it, nothing saved');
        await until(() => /Somebody said no/.test(text('.mcn-reel')), 'the note'); ok(!btn(/Watch and save it/), 'picture story: and it stays shut');
        // season score
        await press(/Keep a season score/); C.type(await until(() => $('.mcn-dlg input'), 'name'), 'Friday campers'); await press(/Make the score page/);
        const links = await until(() => { const i = $$('.mcn-dlg input').filter(vis); return i.length === 2 && i.map((x) => x.value); }, 'two links');
        window.__team = links; ok(links[1].indexOf(links[0]) === 0, 'season: two links'); await press(/^Done$/);
        await until(() => /added to your season/.test(text('.mcn-team')), 'team note');
      }
      first = false;
      await press(/Back to the campfire/); await until(() => C.phase() === 'lobby' && $('.p-lobby'), 'lobby again'); await sleep(300);
    }
    ok(true, 'work-safe words in ' + Array.from(seen).length + ' screens: ' + Array.from(seen).join(' '));

    // ---- the automatic evening
    await press(/1 round, 20 min/); await until(() => C.view().evening, 'evening'); await sleep(400);
    ok(/running by itself/.test(text('.p-lobby')) && /\d:\d\d/.test(text('.ph-timer')), 'evening: a countdown, nothing to press');
    await press(/Start now/); await until(() => C.phase() === 'warmup' && $('.p-warmup'), 'practice vote'); scan('evening');
    $$('.tile .pick').filter(vis)[0].click(); await until(() => C.view().my.warm, 'my practice vote'); ok(true, 'evening: the practice vote');
    await C.go('roles'); ok(C.view().evening.round === 1, 'evening: round 1');
    C.stop(); await sleep(300); $('.dock .leave').click(); (await until(() => $$('.anvil-modal-footer button').filter(vis).pop(), 'leave?')).click();
    await until(() => window.UI_READY && $('.join-card') && !$('.mc-room'), 'home');

    // ---- season page
    await page('#' + window.__team[1].split('#')[1], '.mcn-page');
    ok(/Friday campers/.test(text('h1')) && $$('.anvil-role-mcn-rows .mcn-row').length === 5, 'season page: five nicknames');
    $$('.mcn-forget')[0].click(); (await until(() => $$('.anvil-modal-footer button').filter(vis).pop(), 'sure?')).click();
    await until(() => $$('.anvil-role-mcn-rows .mcn-row').length === 4, 'one less'); ok(true, 'season page: a nickname can be removed');
    await press(/Delete this season/); (await until(() => $$('.anvil-modal-footer button').filter(vis).pop(), 'sure?')).click();
    await until(() => location.hash === '#team', 'deleted'); await page('#' + window.__team[0].split('#')[1], '.mcn-page'); ok(/gone/.test(text('h1')), 'season page: deleted for good');

    // ---- the big screen and a phone in one room
    await page('#home', '.join-card'); $('.mcn-how').open = true; await press(/This is the big screen/); C.type($('.join-card input'), 'Board room');
    $('.join-card .anvil-role-big button').click(); await until(() => S().code && $('.p-lobby'), 'room');
    ok(C.view().my.kind === 'screen' && /0 of 10/.test(text('.p-lobby')) && $('.mcn-qr').open, 'big screen: not a player, shows the QR code');
    const code = S().code; C.stop(); $('.dock .leave').click(); (await until(() => $$('.anvil-modal-footer button').filter(vis).pop(), 'leave?')).click(); await until(() => $('.join-card'), 'home');
    await page('#' + code + '/phone', '.join-card'); await sleep(300);
    ok($('.code-row input').value === code && $$('.mcn-choices button.on')[0].textContent.indexOf('phone') > 0, 'phone link: code and "with my phone" are filled in');

    // ---- the planner and an evening for 20 people
    await page('#plan', '.mcn-plan'); const size = $('.mcn-plan input[type=number]'); size.value = '20'; size.dispatchEvent(new Event('input', { bubbles: true })); await sleep(300);
    ok(/3 camps side by side/.test(text('.mcn-make')), 'planner: 20 people are 3 camps');
    const zone = $('.mcn-plan select'); zone.value = 'Asia/Tokyo'; zone.dispatchEvent(new Event('change', { bubbles: true })); await sleep(300);
    ok(/Tokyo/.test(text('.mcn-plan')) && $$('.mcn-plan .mcn-row').length >= 8, 'planner: another time zone, the agenda');
    const ics = window.MCN.icsText('Team, game', '2027-01-14T21:00:00.000Z', 45, 'https://x/#event/abc.def');
    ok(/DTSTART:20270114T210000Z\r\nDTEND:20270114T214500Z/.test(ics) && /SUMMARY:Team\\, game/.test(ics) && ics.split('\r\n').every((l) => l.length < 76), 'planner: a proper calendar file');
    const d = new Date(Date.now() + 10 * 60000), two = (n) => ('0' + n).slice(-2); const f = $$('.mcn-plan input[type=date], .mcn-plan input[type=time]');
    f[0].value = d.getFullYear() + '-' + two(d.getMonth() + 1) + '-' + two(d.getDate()); f[1].value = two(d.getHours()) + ':' + two(d.getMinutes()); f.forEach((x) => x.dispatchEvent(new Event('change', { bubbles: true }))); await sleep(300);
    await press(/Create the evening/); const ev = await until(() => { const i = $$('.mcn-dlg input').filter(vis); return i.length === 2 && i.map((x) => x.value); }, 'event links'); await press(/Open the page/);
    await until(() => window.UI_READY && $('.mcn-event'), 'event page'); await sleep(400);
    ok(vis($('.mcn-event input[type=date]')) && $$('.mcn-event .anvil-role-mcn-rows .mcn-row').length === 3, 'evening page: the organiser sees three camps and can move the start');
    const link = ev[0].split('#event/')[1], seat = [];
    for (let i = 0; i < 4; i++) seat.push((await C.raw('event_join', { token: 'event-camper-' + i + Math.random().toString(36).slice(2, 12), link: link, name: 'P' + i })).evening.camp);
    ok(new Set(seat).size === 3, 'evening: people are spread over the camps (' + seat.join(', ') + ')');
    C.type($('.mcn-event .field-wrap input'), 'Ana'); await press(/Join the evening/); await until(() => S().code && $('.p-lobby'), 'inside');
    ok(/You are in camp/.test(text('.p-lobby')) && !btn(/Stop the automatic evening/), 'evening: inside a camp, it starts by itself'); scan('event');
    say('PASSED'); return { ok: true, log: log };
  } catch (e) { say(String(e && e.message || e)); return { ok: false, log: log }; }
})();
