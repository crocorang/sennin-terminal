/* Sennin's Hidden Hunt, Layers 2 and 3 (terminal.sennin.me).
   Temporary and self-contained. To remove the contest: delete this file and
   the single <script defer src="hidden-hunt.js"><\/script> line in index.html.
   No answers or links are stored here, only an encrypted blob that opens
   with the three correct answers (PBKDF2 + AES-GCM, in the browser). */
(function () {
  "use strict";
  var WORD = "aura";
  var ENC = { salt: "Qr3s3B09WjGjNmlrHu9VSA==", iv: "bU/rQF6aoSTpwMLf", ciphertext: "FKcJ73QgOTYEzMYB5/c2aO2ikNSQ9+gdGPMs0037zxf8GIpwT86xKUE=" };
  var CLUE2 =
    "Inside Sennin Terminal live over a hundred tools. One is named after a number you dial in panic, " +
    "built by guardians who step in while the thieves are still inside the vault. " +
    "No category hint. Write down its full name.";
  var CLUE3 =
    "Final lock is on @huseyin1tekin on X, just a short scroll down. " +
    "One of Sennin's bots recently made the Grok Bot Directory leaderboard. " +
    "Take its exact rank number, and add it to the number of inactive followers he deleted two days earlier. " +
    "What is the final number?";
  var WRONG = [
    "Not quite. The vault remains unimpressed.",
    "Nothing happened. The vault heard you and chose silence.",
    "Denied. Have you tried being right?",
    "The lock is not even mad. Just disappointed.",
    "Wrong combination. The vault yawned."
  ];
  var REMINDER = "Reply \"Solved\" (no spoilers) under @huseyin1tekin's announcement post on X. 5 winners get $10 each on Solana.";

  var CSS = [
    ".hh-back{position:fixed;inset:0;z-index:2147483001;display:flex;align-items:center;justify-content:center;padding:16px;",
    "background:rgba(6,6,8,.82);backdrop-filter:blur(6px);-webkit-backdrop-filter:blur(6px);animation:hh-fade .25s ease both}",
    "@keyframes hh-fade{from{opacity:0}to{opacity:1}}",
    ".hh-modal{position:relative;width:min(440px,100%);max-height:calc(100dvh - 32px);overflow:auto;padding:22px 20px 14px;",
    "border-radius:18px;background:#1b1d22;border:1px solid rgba(242,107,29,.4);color:#F5F1EA;font:400 15px/1.5 Inter,system-ui,sans-serif;",
    "box-shadow:0 0 0 1px rgba(242,107,29,.12),0 24px 70px rgba(0,0,0,.65),0 0 60px rgba(242,107,29,.16);",
    "animation:hh-pop .55s cubic-bezier(.34,1.56,.64,1) both}",
    "@keyframes hh-pop{0%{opacity:0;transform:scale(.7) translateY(24px)}100%{opacity:1;transform:none}}",
    ".hh-screen{animation:hh-in .35s ease both}",
    "@keyframes hh-in{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}",
    ".hh-prog{display:inline-block;padding:3px 10px;border-radius:999px;background:rgba(242,107,29,.16);color:#FF9A3C;",
    "font:700 11px/1.4 'JetBrains Mono',ui-monospace,monospace;letter-spacing:.12em}",
    ".hh-title{margin:12px 0 10px;font:700 22px/1.2 'Space Grotesk',Inter,system-ui,sans-serif;letter-spacing:-.02em}",
    ".hh-clue{margin:0 0 18px;color:#d9d4ca;font-size:15px;line-height:1.55}",
    ".hh-btn{display:flex;align-items:center;justify-content:center;width:100%;min-height:48px;padding:12px 16px;border:0;border-radius:12px;",
    "background:#F26B1D;color:#140b05;font:700 15px/1.2 Inter,system-ui,sans-serif;text-decoration:none;cursor:pointer;",
    "touch-action:manipulation;box-shadow:0 6px 22px rgba(242,107,29,.35);transition:transform .15s ease,filter .15s ease}",
    ".hh-btn:hover{filter:brightness(1.08);transform:translateY(-1px)}.hh-btn:active{transform:scale(.98)}.hh-btn[disabled]{opacity:.6;cursor:progress}",
    ".hh-btn:focus-visible,.hh-x:focus-visible,.hh-sneak:focus-visible,.hh-in:focus-visible{outline:2px solid #fff;outline-offset:2px}",
    ".hh-x{position:absolute;top:8px;right:8px;width:44px;height:44px;border:0;border-radius:50%;background:transparent;color:#B7B1A6;",
    "font:400 26px/1 Inter,system-ui,sans-serif;cursor:pointer;touch-action:manipulation}.hh-x:hover{color:#fff;background:rgba(255,255,255,.06)}",
    ".hh-center{text-align:center}",
    ".hh-trophy{display:block;margin:6px auto 0;width:84px;height:84px;animation:hh-wob 1.2s ease-in-out infinite}",
    "@keyframes hh-wob{0%,100%{transform:rotate(-6deg) scale(1)}50%{transform:rotate(6deg) scale(1.08)}}",
    ".hh-sneak{display:flex;align-items:center;justify-content:center;min-width:44px;min-height:44px;margin:14px auto 0;padding:10px 12px;",
    "border:0;background:transparent;color:#8A857C;opacity:.55;font:400 11px/1.3 Inter,system-ui,sans-serif;cursor:pointer;touch-action:manipulation;",
    "text-decoration:underline;text-underline-offset:3px}.hh-sneak:hover{opacity:.9}",
    ".hh-haha{position:absolute;inset:0;z-index:2;display:flex;align-items:center;justify-content:center;border-radius:18px;background:#1b1d22;",
    "font:700 26px/1.2 'Space Grotesk',Inter,sans-serif;color:#FF9A3C;animation:hh-haha .9s ease both}",
    "@keyframes hh-haha{0%{opacity:0;transform:scale(.6) rotate(-4deg)}25%{opacity:1;transform:scale(1.12) rotate(3deg)}45%{transform:scale(1) rotate(0)}85%{opacity:1}100%{opacity:0}}",
    ".hh-field{display:block;margin:0 0 12px}.hh-field span{display:block;margin:0 0 4px;color:#B7B1A6;font:600 12px/1.3 Inter,sans-serif;letter-spacing:.04em;text-transform:uppercase}",
    ".hh-in{width:100%;min-height:46px;padding:10px 12px;border-radius:10px;border:1px solid #3a3e46;background:#0E0E10;color:#F5F1EA;font:500 16px/1.2 Inter,system-ui,sans-serif}",
    ".hh-in:focus{border-color:#F26B1D;outline:none;box-shadow:0 0 0 3px rgba(242,107,29,.25)}",
    ".hh-msg{min-height:22px;margin:4px 0 10px;color:#e8a07a;font-size:14px;text-align:center}",
    ".hh-shake{animation:hh-shake .45s ease}",
    "@keyframes hh-shake{0%,100%{transform:translateX(0)}15%{transform:translateX(-10px)}30%{transform:translateX(9px)}45%{transform:translateX(-7px)}60%{transform:translateX(5px)}75%{transform:translateX(-3px)}}",
    ".hh-vault{display:block;margin:4px auto 0;width:110px;height:110px}",
    ".hh-door{transform-box:fill-box;transform-origin:0 50%;animation:hh-door 1s .15s cubic-bezier(.5,0,.2,1) forwards}",
    "@keyframes hh-door{to{transform:perspective(300px) rotateY(-70deg)}}",
    ".hh-glow{opacity:0;animation:hh-glow .8s .5s ease forwards}@keyframes hh-glow{to{opacity:1}}",
    ".hh-note{margin:14px 0 6px;padding:12px;border-radius:12px;background:rgba(242,107,29,.1);border:1px solid rgba(242,107,29,.3);color:#F5F1EA;font-size:14px;line-height:1.5}",
    ".hh-confetti{position:fixed;inset:0;width:100%;height:100%;z-index:2147483002;pointer-events:none}",
    "@media (prefers-reduced-motion:reduce){.hh-back,.hh-modal,.hh-screen,.hh-trophy,.hh-haha,.hh-shake,.hh-door,.hh-glow{animation-duration:.01s!important;animation-iteration-count:1!important}}"
  ].join("");

  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text != null) n.textContent = text;
    return n;
  }
  function norm(s) { return String(s).toLowerCase().replace(/[^a-z0-9]/g, ""); }
  function b64(s) {
    var b = atob(s), u = new Uint8Array(b.length);
    for (var i = 0; i < b.length; i++) u[i] = b.charCodeAt(i);
    return u;
  }

  /* Returns the unlocked link, or null for a wrong combination. */
  function unlock(answers) {
    var subtle = window.crypto && window.crypto.subtle;
    if (!subtle) return Promise.reject(new Error("nocrypto"));
    var enc = new TextEncoder();
    var secret = answers.map(norm).join("|");
    return subtle.importKey("raw", enc.encode(secret), "PBKDF2", false, ["deriveKey"])
      .then(function (mat) {
        return subtle.deriveKey(
          { name: "PBKDF2", salt: b64(ENC.salt), iterations: 150000, hash: "SHA-256" },
          mat, { name: "AES-GCM", length: 256 }, false, ["decrypt"]);
      })
      .then(function (k) { return subtle.decrypt({ name: "AES-GCM", iv: b64(ENC.iv) }, k, b64(ENC.ciphertext)); })
      .then(function (buf) {
        var out = new TextDecoder().decode(buf);
        return /^https:\/\/[a-z0-9.-]+\.so\/r\//.test(out) ? out : null;
      })
      .catch(function (e) { if (e && e.message === "nocrypto") throw e; return null; });
  }

  var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  function confetti(count) {
    if (reduce) return;
    var cv = el("canvas", "hh-confetti");
    cv.setAttribute("aria-hidden", "true");
    var w = (cv.width = window.innerWidth), h = (cv.height = window.innerHeight);
    document.body.appendChild(cv);
    var ctx = cv.getContext("2d");
    var colors = ["#F26B1D", "#FF9A3C", "#F5F1EA", "#7dba74", "#e07070", "#ffd166"];
    var ps = [];
    for (var i = 0; i < count; i++) {
      var a = Math.random() * Math.PI * 2, sp = 4 + Math.random() * 9;
      ps.push({ x: w / 2, y: h * 0.42, vx: Math.cos(a) * sp, vy: Math.sin(a) * sp - 6, s: 5 + Math.random() * 6,
        r: Math.random() * 6, vr: (Math.random() - 0.5) * 0.4, c: colors[i % colors.length] });
    }
    var t0 = performance.now();
    (function frame(t) {
      var age = t - t0;
      ctx.clearRect(0, 0, w, h);
      ps.forEach(function (p) {
        p.vy += 0.28; p.vx *= 0.99; p.x += p.vx; p.y += p.vy; p.r += p.vr;
        ctx.save(); ctx.globalAlpha = Math.max(0, 1 - age / 2600);
        ctx.translate(p.x, p.y); ctx.rotate(p.r); ctx.fillStyle = p.c;
        ctx.fillRect(-p.s / 2, -p.s / 4, p.s, p.s / 2); ctx.restore();
      });
      if (age < 2600) requestAnimationFrame(frame);
      else if (cv.parentNode) cv.parentNode.removeChild(cv);
    })(t0);
  }

  var SVG = "http://www.w3.org/2000/svg";
  function svg(cls, html, vb) {
    var s = document.createElementNS(SVG, "svg");
    s.setAttribute("viewBox", vb);
    s.setAttribute("class", cls);
    s.setAttribute("aria-hidden", "true");
    s.innerHTML = html;
    return s;
  }
  var TROPHY = '<path d="M20 8h24v16c0 9-5 15-12 15S20 33 20 24z" fill="#FF9A3C"/><path d="M20 12H9c0 10 4 16 12 18M44 12h11c0 10-4 16-12 18" fill="none" stroke="#F26B1D" stroke-width="4" stroke-linecap="round"/><rect x="29" y="38" width="6" height="9" fill="#F26B1D"/><rect x="21" y="47" width="22" height="7" rx="2" fill="#FF9A3C"/><path d="M27 14v10" stroke="#F5F1EA" stroke-width="3" stroke-linecap="round" opacity=".7"/>';
  var VAULT = '<rect x="6" y="6" width="88" height="88" rx="12" fill="#0E0E10" stroke="#F26B1D" stroke-width="3"/><circle class="hh-glow" cx="50" cy="50" r="30" fill="#FF9A3C" opacity=".9"/><g class="hh-door"><rect x="12" y="12" width="76" height="76" rx="9" fill="#2a2d33" stroke="#F5F1EA" stroke-width="2"/><circle cx="50" cy="50" r="17" fill="none" stroke="#FF9A3C" stroke-width="4"/><path d="M50 36v28M36 50h28" stroke="#FF9A3C" stroke-width="3" stroke-linecap="round"/></g>';

  function init() {
    var search = document.getElementById("q");
    if (!search) return;
    var style = document.createElement("style");
    style.id = "hh-style";
    style.textContent = CSS;
    document.head.appendChild(style);

    var open = false, armed = true, lastFocus = null, wrongIdx = 0;
    var back, modal, xBtn, closeFn;

    function isTrigger(v) { return String(v).trim().toLowerCase() === WORD; }

    function setScreen(node, focusSel) {
      Array.prototype.slice.call(modal.children).forEach(function (c) { if (c !== xBtn) modal.removeChild(c); });
      node.classList.add("hh-screen");
      modal.appendChild(node);
      modal.scrollTop = 0;
      var f = focusSel && node.querySelector(focusSel);
      if (f) f.focus({ preventScroll: true });
    }

    function layer2() {
      var s = el("div");
      s.appendChild(el("span", "hh-prog", "LAYER 2 / 3"));
      s.appendChild(el("h2", "hh-title", "You found the terminal"));
      s.appendChild(el("p", "hh-clue", CLUE2));
      var b = el("button", "hh-btn", "Submit Answers");
      b.type = "button";
      b.addEventListener("click", fakeOut);
      s.appendChild(b);
      s.appendChild(el("div", "", "")).style.height = "10px";
      setScreen(s, ".hh-btn");
    }

    function fakeOut() {
      confetti(140);
      var s = el("div", "hh-center");
      s.appendChild(el("span", "hh-prog", "ALL DONE"));
      s.appendChild(svg("hh-trophy", TROPHY, "0 0 64 64"));
      s.appendChild(el("h2", "hh-title", "Congrats, you finished!"));
      s.appendChild(el("p", "hh-clue", "You cracked the terminal! Your prize is practically yours... Pack up, go home, nothing more to see here."));
      var sneak = el("button", "hh-sneak", "not done yet, tap here for Layer 3");
      sneak.type = "button";
      sneak.addEventListener("click", function () {
        var h = el("div", "hh-haha", "Haha, nice catch!");
        modal.appendChild(h);
        setTimeout(function () { layer3(); }, 650);
        setTimeout(function () { if (h.parentNode) h.parentNode.removeChild(h); }, 950);
      });
      s.appendChild(sneak);
      setScreen(s);
    }

    function layer3() {
      var s = el("div");
      s.appendChild(el("span", "hh-prog", "FINAL LOCK \u00b7 3 / 3"));
      s.appendChild(el("h2", "hh-title", "The vault"));
      s.appendChild(el("p", "hh-clue", CLUE3));
      var form = el("form");
      form.setAttribute("novalidate", "");
      var inputs = ["Layer 1 Answer", "Layer 2 Answer", "Layer 3 Answer"].map(function (label) {
        var wrap = el("label", "hh-field");
        wrap.appendChild(el("span", "", label));
        var inp = el("input", "hh-in");
        inp.type = "text";
        inp.setAttribute("autocomplete", "off");
        inp.setAttribute("autocapitalize", "off");
        inp.setAttribute("autocorrect", "off");
        inp.setAttribute("spellcheck", "false");
        inp.setAttribute("enterkeyhint", "next");
        wrap.appendChild(inp);
        form.appendChild(wrap);
        return inp;
      });
      var msg = el("p", "hh-msg");
      msg.setAttribute("role", "status");
      msg.setAttribute("aria-live", "polite");
      var go = el("button", "hh-btn", "Unlock Vault");
      go.type = "submit";
      form.appendChild(msg);
      form.appendChild(go);
      form.appendChild(el("div")).style.height = "10px";
      form.addEventListener("submit", function (e) {
        e.preventDefault();
        var vals = inputs.map(function (i) { return i.value; });
        if (vals.some(function (v) { return !norm(v); })) { fail("The vault needs all three answers."); return; }
        go.disabled = true;
        msg.textContent = "Listening to the lock...";
        unlock(vals).then(function (url) {
          go.disabled = false;
          if (url) win(url); else fail(WRONG[wrongIdx++ % WRONG.length]);
        }, function () {
          go.disabled = false;
          msg.textContent = "This lock needs a secure browser (HTTPS). Try another browser.";
        });
      });
      function fail(text) {
        msg.textContent = text;
        modal.classList.remove("hh-shake");
        void modal.offsetWidth;
        modal.classList.add("hh-shake");
      }
      s.appendChild(form);
      setScreen(s, ".hh-in");
    }

    function win(url) {
      confetti(220);
      var s = el("div", "hh-center");
      s.appendChild(el("span", "hh-prog", "VAULT UNLOCKED"));
      s.appendChild(svg("hh-vault", VAULT, "0 0 100 100"));
      s.appendChild(el("h2", "hh-title", "You cracked it. The vault is open."));
      var cta = el("a", "hh-btn", "Claim your spot: open the form");
      cta.href = url;
      cta.target = "_blank";
      cta.rel = "noopener noreferrer";
      s.appendChild(cta);
      s.appendChild(el("p", "hh-note", REMINDER));
      setScreen(s, ".hh-btn");
      setTimeout(function () { confetti(120); }, 500);
    }

    function openHunt() {
      if (open) return;
      open = true;
      lastFocus = document.activeElement;
      back = el("div", "hh-back");
      modal = el("div", "hh-modal");
      modal.setAttribute("role", "dialog");
      modal.setAttribute("aria-modal", "true");
      modal.setAttribute("aria-label", "Sennin's Hidden Hunt");
      xBtn = el("button", "hh-x", "\u00d7");
      xBtn.type = "button";
      xBtn.setAttribute("aria-label", "Close");
      modal.appendChild(xBtn);
      back.appendChild(modal);
      document.body.appendChild(back);
      layer2();

      function onKey(e) {
        if (e.key === "Escape") { e.preventDefault(); closeFn(); return; }
        if (e.key !== "Tab") return;
        var f = Array.prototype.slice.call(modal.querySelectorAll("button,a[href],input")).filter(function (n) { return !n.disabled; });
        if (!f.length) return;
        var i = f.indexOf(document.activeElement);
        var n = e.shiftKey ? (i <= 0 ? f.length - 1 : i - 1) : (i === f.length - 1 ? 0 : i + 1);
        e.preventDefault();
        f[n].focus();
      }
      closeFn = function () {
        document.removeEventListener("keydown", onKey, true);
        if (back.parentNode) back.parentNode.removeChild(back);
        open = false;
        /* Leave the search box as a normal search again. */
        if (isTrigger(search.value)) {
          search.value = "";
          search.dispatchEvent(new Event("input", { bubbles: true }));
          armed = true;
        }
        if (lastFocus && lastFocus.focus) { try { lastFocus.focus({ preventScroll: true }); } catch (e) {} }
      };
      document.addEventListener("keydown", onKey, true);
      xBtn.addEventListener("click", function () { closeFn(); });
      back.addEventListener("click", function (e) { if (e.target === back) closeFn(); });
    }

    /* Normal search is untouched: this only listens, it never changes the query. */
    search.addEventListener("input", function () {
      if (isTrigger(search.value)) {
        if (armed && !open) { armed = false; openHunt(); }
      } else {
        armed = true;
      }
    });
    if (isTrigger(new URLSearchParams(location.search).get("q") || "")) { armed = false; openHunt(); }
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
