/* Anime Party avatars: an original chibi set drawn in SVG, plus helpers to show any player's picture
   (Google photo, preset, emoji on a color, or an uploaded image). Shared by the account page and the games. */
(function () {
  "use strict";
  const INK = "#231a33", S = `stroke="${INK}" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"`;
  const SKIN = { l: "#ffe2cf", m: "#f6c9a4", d: "#c98d64" };

  /* ---------- parts (viewBox 0 0 100 100, head centered at 50,58 r 28) ---------- */
  const head = sk => `<ellipse cx="50" cy="60" rx="27" ry="26" fill="${sk}" ${S}/>`;
  const ears = sk => `<ellipse cx="23" cy="62" rx="5" ry="7" fill="${sk}" ${S}/><ellipse cx="77" cy="62" rx="5" ry="7" fill="${sk}" ${S}/>`;
  const blush = `<ellipse cx="33" cy="70" rx="5" ry="2.6" fill="#ff7aa2" opacity=".55"/><ellipse cx="67" cy="70" rx="5" ry="2.6" fill="#ff7aa2" opacity=".55"/>`;
  function eyes(kind, iris) {
    if (kind === "happy") return `<path d="M33 63 q5 -6 10 0 M57 63 q5 -6 10 0" fill="none" ${S}/>`;
    if (kind === "sleepy") return `<path d="M33 63 q5 4 10 0 M57 63 q5 4 10 0" fill="none" ${S}/>`;
    if (kind === "shades") return `<path d="M28 57 h44 l-3 10 q-6 5 -13 0 l-2 -5 h-4 l-2 5 q-7 5 -13 0z" fill="${INK}"/><path d="M33 59 l5 0" stroke="#fff" stroke-width="2" stroke-linecap="round"/>`;
    const sharp = kind === "sharp";
    const one = (x, flip) => {
      if (sharp) { const d = flip ? -1 : 1;
        return `<path d="M${x - 8 * d} 61 q${8 * d} -9 ${16 * d} -3 q${-7 * d} 9 ${-16 * d} 3z" fill="#fff" ${S}/><circle cx="${x}" cy="61" r="3.6" fill="${iris}" stroke="${INK}" stroke-width="1.5"/><circle cx="${x + 1}" cy="59.8" r="1.1" fill="#fff"/>`; }
      return `<ellipse cx="${x}" cy="63" rx="5.2" ry="7" fill="${INK}"/><ellipse cx="${x}" cy="65" rx="3.6" ry="4.4" fill="${iris}"/><circle cx="${x + 1.8}" cy="60.2" r="2" fill="#fff"/><circle cx="${x - 1.8}" cy="66.6" r="1" fill="#fff"/>`;
    };
    return one(38, false) + one(62, true);
  }
  function mouth(kind) {
    return ({
      smile: `<path d="M45 74 q5 4 10 0" fill="none" ${S}/>`,
      open: `<path d="M44 73 q6 8 12 0z" fill="#b8324f" ${S}/>`,
      cat: `<path d="M44 73 q3 3 6 0 q3 3 6 0" fill="none" ${S}/>`,
      grin: `<path d="M42 72 q8 7 16 0z" fill="#fff" ${S}/>`,
      fang: `<path d="M44 73 q6 5 12 0" fill="none" ${S}/><path d="M47 75 l1.5 4 l1.5 -4" fill="#fff" stroke="${INK}" stroke-width="1.5"/>`,
      flat: `<path d="M46 75 h8" ${S}/>`,
      o: `<ellipse cx="50" cy="75" rx="2.6" ry="3.2" fill="#b8324f" ${S}/>`
    })[kind] || "";
  }
  /* hair: [behind head, in front of head] */
  function hair(style, c) {
    const f = `fill="${c}" ${S}`;
    switch (style) {
      case "spiky": return ["", `<path d="M22 62 l-4 -16 l10 4 l-2 -16 l11 8 l3 -15 l9 11 l6 -13 l5 13 l10 -9 l-1 15 l11 -4 l-6 14 l7 2 l-6 9 q-8 -14 -27 -15 q-17 0 -26 12z" ${f}/>`];
      case "bob": return [`<path d="M20 62 q-2 -36 30 -37 q32 1 30 37 l-2 18 l-10 -2 l0 -20 l-36 0 l0 20 l-10 2z" ${f}/>`,
        `<path d="M23 58 q2 -30 27 -30 q25 0 27 30 q-9 -3 -14 -12 q-4 8 -14 9 q-9 -1 -12 -9 q-6 10 -14 12z" ${f}/>`];
      case "long": return [`<path d="M18 60 q0 -36 32 -36 q32 0 32 36 l2 36 l-18 0 l0 -30 l-32 0 l0 30 l-18 0z" ${f}/>`,
        `<path d="M23 58 q2 -30 27 -30 q25 0 27 30 q-12 -2 -17 -12 l-2 8 q-6 -6 -8 -13 q-3 9 -10 13 l-1 -8 q-6 10 -16 12z" ${f}/>`];
      case "messy": return ["", `<path d="M22 60 q-3 -32 28 -33 q31 1 28 33 l-8 -9 l-2 7 l-7 -11 l-3 8 l-8 -12 l-5 10 l-4 -9 l-5 11 l-4 -7z" ${f}/><path d="M52 27 q2 -12 12 -10 q-8 2 -8 10" ${f}/>`];
      case "slick": return ["", `<path d="M23 58 q-1 -31 28 -31 q28 0 26 31 q-6 -10 -18 -14 q-12 -4 -21 0 q-9 4 -15 14z" ${f}/><path d="M50 44 q-4 6 -2 12" fill="none" ${S}/>`];
      case "topknot": return [`<circle cx="50" cy="20" r="8" ${f}/>`, `<path d="M23 58 q1 -30 27 -30 q26 0 27 30 q-10 -8 -27 -9 q-17 1 -27 9z" ${f}/><rect x="45" y="25" width="10" height="5" rx="2" fill="#e84a5f" ${S}/>`];
      case "twintails": return [`<path d="M22 50 q-18 8 -14 40 q6 -10 14 -12z M78 50 q18 8 14 40 q-6 -10 -14 -12z" ${f}/>`,
        `<path d="M23 58 q2 -30 27 -30 q25 0 27 30 q-9 -3 -14 -12 q-4 8 -14 9 q-9 -1 -12 -9 q-6 10 -14 12z" ${f}/><circle cx="23" cy="44" r="4" fill="#ffd166" ${S}/><circle cx="77" cy="44" r="4" fill="#ffd166" ${S}/>`];
      case "pompadour": return ["", `<path d="M24 56 q-4 -22 12 -30 q10 -8 30 -6 q16 4 8 12 q10 4 3 24 q-6 -12 -27 -13 q-18 1 -26 13z" ${f}/>`];
      case "none": return ["", ""];
    }
    return ["", ""];
  }
  function acc(kind) {
    switch (kind) {
      case "headband": return `<path d="M23 47 q27 -9 54 0 l0 8 q-27 -8 -54 0z" fill="#3d5a99" ${S}/><rect x="40" y="42" width="20" height="10" rx="2" fill="#cfd6e3" ${S}/><path d="M77 49 l12 4 l-4 7 M77 52 l10 10" fill="none" stroke="#3d5a99" stroke-width="4" stroke-linecap="round"/>`;
      case "mask": return `<path d="M24 66 q26 -4 52 0 l-2 10 q-24 16 -48 0z" fill="#2f3a52" ${S}/>`;
      case "bandana": return `<path d="M22 54 q4 -28 28 -28 q24 0 28 28 q-28 -10 -56 0z" fill="#e84a5f" ${S}/><circle cx="36" cy="40" r="2" fill="#fff"/><circle cx="58" cy="36" r="2" fill="#fff"/><circle cx="66" cy="45" r="2" fill="#fff"/><path d="M76 50 l12 -2 l-4 8z" fill="#e84a5f" ${S}/>`;
      case "patch": return `<path d="M24 52 l52 18" stroke="${INK}" stroke-width="2.5"/><ellipse cx="62" cy="63" rx="8" ry="8" fill="${INK}"/>`;
      case "wizard": return `<path d="M14 42 q36 -12 72 0 q-6 6 -36 6 q-30 0 -36 -6z" fill="#6b4fc8" ${S}/><path d="M30 42 l18 -36 q6 -4 10 2 l12 34 q-20 -6 -40 0z" fill="#6b4fc8" ${S}/><path d="M50 20 l1.6 3.4 l3.6 .4 l-2.7 2.4 l.8 3.6 l-3.3 -1.9 l-3.3 1.9 l.8 -3.6 l-2.7 -2.4 l3.6 -.4z" fill="#ffd166"/>`;
      case "catears": return `<path d="M24 44 l2 -22 l16 12z M76 44 l-2 -22 l-16 12z" fill="var(--hc)" ${S}/><path d="M28 38 l1 -10 l7 6z M72 38 l-1 -10 l-7 6z" fill="#ff9dbb"/>`;
      case "foxears": return `<path d="M22 46 l-2 -28 l20 14z M78 46 l2 -28 l-20 14z" fill="#f08a3c" ${S}/><path d="M24 38 l-1 -14 l9 7z M76 38 l1 -14 l-9 7z" fill="#fff4e6"/><g transform="rotate(-18 76 40)"><ellipse cx="78" cy="38" rx="9" ry="11" fill="#fff" ${S}/><path d="M73 36 q3 -2 5 1 M79 36 q3 -2 5 1" stroke="#e84a5f" stroke-width="2" fill="none"/></g>`;
      case "horns": return `<path d="M30 38 q-6 -14 -2 -24 q8 10 10 20z M70 38 q6 -14 2 -24 q-8 10 -10 20z" fill="#fff4e6" ${S}/>`;
      case "star": return `<path d="M70 38 l2.6 5.4 l5.8 .8 l-4.2 4 l1 5.8 l-5.2 -2.8 l-5.2 2.8 l1 -5.8 l-4.2 -4 l5.8 -.8z" fill="#ffd166" ${S}/>`;
      case "glasses": return `<circle cx="38" cy="63" r="9" fill="rgba(255,255,255,.25)" ${S}/><circle cx="62" cy="63" r="9" fill="rgba(255,255,255,.25)" ${S}/><path d="M47 62 h6" ${S}/>`;
      case "headphones": return `<path d="M20 62 q0 -40 30 -40 q30 0 30 40" fill="none" stroke="${INK}" stroke-width="6"/><path d="M20 62 q0 -40 30 -40 q30 0 30 40" fill="none" stroke="#3ddc97" stroke-width="3"/><rect x="13" y="55" width="12" height="18" rx="5" fill="#3ddc97" ${S}/><rect x="75" y="55" width="12" height="18" rx="5" fill="#3ddc97" ${S}/>`;
      case "halo": return `<ellipse cx="50" cy="16" rx="18" ry="5" fill="none" stroke="${INK}" stroke-width="7"/><ellipse cx="50" cy="16" rx="18" ry="5" fill="none" stroke="#ffd166" stroke-width="4"/>`;
      case "bow": return `<path d="M64 34 l14 -8 l0 16z M64 34 l-2 -14 l14 4z" fill="#e84a5f" ${S}/><circle cx="66" cy="33" r="4" fill="#e84a5f" ${S}/>`;
      case "chef": return `<path d="M28 44 q-12 -6 -6 -18 q6 -10 16 -6 q4 -12 16 -10 q12 0 14 10 q12 -4 16 6 q4 12 -8 18z" fill="#fff" ${S}/><rect x="28" y="40" width="44" height="10" rx="3" fill="#fff" ${S}/>`;
      case "bandage": return `<g transform="rotate(-20 68 72)"><rect x="60" y="68" width="16" height="7" rx="3" fill="#ffe8c2" ${S}/><path d="M66 70 v3 M70 70 v3" stroke="${INK}" stroke-width="1.5"/></g>`;
      case "nightcap": return `<path d="M22 50 q4 -26 30 -26 q20 0 28 18 q4 12 12 16 q-8 6 -14 -4 q-26 -10 -56 -4z" fill="#5ab8ff" ${S}/><circle cx="90" cy="58" r="5" fill="#fff" ${S}/><path d="M22 50 q28 -8 56 -4" fill="none" stroke="#fff" stroke-width="5"/><text x="74" y="26" font-family="Arial Black,Arial" font-weight="900" font-size="12" fill="${INK}">z</text>`;
      case "crown": return `<path d="M30 36 l4 -18 l9 10 l7 -14 l7 14 l9 -10 l4 18z" fill="#ffd166" ${S}/><circle cx="50" cy="28" r="2.5" fill="#e84a5f"/>`;
      case "flower": return `<g transform="translate(70 38)"><circle r="4" cy="-6" fill="#ff9dbb" ${S}/><circle r="4" cx="6" cy="-1" fill="#ff9dbb" ${S}/><circle r="4" cx="4" cy="6" fill="#ff9dbb" ${S}/><circle r="4" cx="-4" cy="6" fill="#ff9dbb" ${S}/><circle r="4" cx="-6" cy="-1" fill="#ff9dbb" ${S}/><circle r="3" fill="#ffd166"/></g>`;
      case "scar": return `<path d="M30 54 l10 16 M33 58 l4 -2 M36 63 l4 -2" stroke="#b8324f" stroke-width="2" fill="none" stroke-linecap="round"/>`;
      case "keffiyehback": return `<path d="M20 50 q-10 24 -8 44 l20 -4 l4 -34z M80 50 q10 24 8 44 l-20 -4 l-4 -34z" fill="#fff" ${S}/><path d="M17 64 l14 14 M15 76 l13 13 M26 62 l-12 16 M83 64 l-14 14 M85 76 l-13 13 M74 62 l12 16" stroke="#c8323c" stroke-width="1.4"/>`;
      case "keffiyeh": return `<path d="M21 52 q0 -32 29 -32 q29 0 29 32 q-29 -12 -58 0z" fill="#fff" ${S}/><path d="M30 40 l10 -16 M40 40 l14 -18 M52 40 l14 -16 M64 42 l9 -11 M34 26 l12 14 M48 22 l14 18 M62 26 l10 14" stroke="#c8323c" stroke-width="1.4"/><path d="M24 39 q26 -11 52 0" fill="none" stroke="${INK}" stroke-width="5" stroke-linecap="round"/><path d="M26 34 q24 -10 48 0" fill="none" stroke="${INK}" stroke-width="3" stroke-linecap="round"/>`;
      case "mustache": return `<path d="M50 70 q-6 -5 -12 -1 q-4 3 -8 0 q2 8 11 7 q6 -1 9 -4 q3 3 9 4 q9 1 11 -7 q-4 3 -8 0 q-6 -4 -12 1z" fill="#e6e6ee" ${S}/>`;
      case "scarfback": return `<path d="M17 62 q-2 -44 33 -44 q35 0 33 44 q0 22 8 32 h-82 q8 -10 8 -32z" fill="#2f7a72" ${S}/>`;
      case "scarf": return `<path d="M22 56 q3 -31 28 -31 q25 0 28 31 q-10 -17 -28 -17 q-18 0 -28 17z" fill="#2f7a72" ${S}/><circle cx="50" cy="31" r="2.2" fill="#ffd166"/><circle cx="39" cy="34" r="1.6" fill="#ffd166"/><circle cx="61" cy="34" r="1.6" fill="#ffd166"/>`;
      case "goggles": return `<path d="M22 44 q28 -10 56 0" fill="none" stroke="${INK}" stroke-width="5"/><circle cx="38" cy="41" r="8" fill="#bff3ff" ${S}/><circle cx="62" cy="41" r="8" fill="#bff3ff" ${S}/><path d="M34 39 l4 -3 M58 39 l4 -3" stroke="#fff" stroke-width="2" stroke-linecap="round"/>`;
      case "bigbow": return `<path d="M50 30 l-22 -14 q-6 12 0 24z M50 30 l22 -14 q6 12 0 24z" fill="#ff5c8a" ${S}/><circle cx="50" cy="30" r="6" fill="#ff5c8a" ${S}/>`;
      case "yarnback": return `<g fill="#d9534f" ${S}><circle cx="20" cy="56" r="10"/><circle cx="18" cy="72" r="9"/><circle cx="21" cy="87" r="8"/><circle cx="80" cy="56" r="10"/><circle cx="82" cy="72" r="9"/><circle cx="79" cy="87" r="8"/></g>`;
      case "yarn": return `<g fill="#d9534f" ${S}><circle cx="30" cy="42" r="10"/><circle cx="70" cy="42" r="10"/><circle cx="42" cy="36" r="10"/><circle cx="58" cy="36" r="10"/></g>`;
      case "stitch": return `<path d="M62 73 l10 -5 M65 69 l2 5 M69 67 l2 5" stroke="${INK}" stroke-width="1.6" fill="none" stroke-linecap="round"/>`;
      case "wingsback": return `<path d="M30 66 q-28 -30 -26 2 q-4 26 28 14z M70 66 q28 -30 26 2 q4 26 -28 14z" fill="#d9c8ff" ${S}/>`;
    }
    return "";
  }
  function chibi(o) {
    const sk = SKIN[o.skin || "l"], [hb, hf] = hair(o.hair, o.hc);
    const isBehind = a => a === "halo" || /back$/.test(a);
    const behind = (o.acc || []).filter(isBehind).map(acc).join("");
    const front = (o.acc || []).filter(a => !isBehind(a)).map(acc).join("");
    return `<g style="--hc:${o.hc}">${behind}${hb}${ears(sk)}${head(sk)}${o.noblush ? "" : blush}${eyes(o.eyes || "big", o.iris || "#5ab8ff")}${mouth(o.mouth || "smile")}${hf}${front}</g>`;
  }

  /* creatures */
  const face = (y, iris, m) => `<g transform="translate(0 ${y})">${eyes("big", iris)}${mouth(m)}</g>`;
  const CREATURES = {
    slime: () => `<path d="M14 84 q-4 -18 12 -34 q14 -20 24 -24 q10 4 24 24 q16 16 12 34z" fill="#7fd3ff" ${S}/><ellipse cx="36" cy="44" rx="6" ry="4" fill="#fff" opacity=".8"/>${face(4, INK, "open")}`,
    onigiri: () => `<path d="M50 16 q8 0 30 46 q8 22 -10 24 h-40 q-18 -2 -10 -24 q22 -46 30 -46z" fill="#fff" ${S}/><rect x="30" y="66" width="40" height="22" rx="3" fill="#1f3b2c" ${S}/>${face(-6, INK, "smile")}`,
    ghost: () => `<path d="M20 88 v-40 q0 -30 30 -30 q30 0 30 30 v40 l-8 -6 l-7 6 l-7 -6 l-8 6 l-8 -6 l-7 6 l-7 -6z" fill="#f4f0ff" ${S}/>${face(-6, "#6b4fc8", "o")}`,
    panda: () => `<circle cx="26" cy="32" r="10" fill="${INK}"/><circle cx="74" cy="32" r="10" fill="${INK}"/><ellipse cx="50" cy="58" rx="32" ry="29" fill="#fff" ${S}/><ellipse cx="37" cy="61" rx="9" ry="11" fill="${INK}" transform="rotate(20 37 61)"/><ellipse cx="63" cy="61" rx="9" ry="11" fill="${INK}" transform="rotate(-20 63 61)"/><circle cx="38" cy="60" r="3" fill="#fff"/><circle cx="62" cy="60" r="3" fill="#fff"/><ellipse cx="50" cy="71" rx="4" ry="3" fill="${INK}"/><g transform="translate(0 4)">${mouth("cat")}</g>`,
    cat: () => `<path d="M22 46 l2 -26 l18 14z M78 46 l-2 -26 l-18 14z" fill="#ffb26b" ${S}/><ellipse cx="50" cy="60" rx="30" ry="26" fill="#ffb26b" ${S}/><path d="M38 38 l4 8 M50 36 v8 M62 38 l-4 8" stroke="#e0883a" stroke-width="3" stroke-linecap="round"/>${eyes("big", "#3ddc97")}${mouth("cat")}<path d="M22 66 h-10 M22 71 l-9 3 M78 66 h10 M78 71 l9 3" stroke="${INK}" stroke-width="2" stroke-linecap="round"/>`,
    dragon: () => `<path d="M30 38 q-10 -14 -4 -26 q8 10 12 20z M70 38 q10 -14 4 -26 q-8 10 -12 20z" fill="#ffd166" ${S}/><ellipse cx="50" cy="60" rx="30" ry="26" fill="#5fcf87" ${S}/><path d="M50 34 l5 6 l-5 4 l-5 -4z" fill="#ffd166" ${S}/>${eyes("sharp", "#ffd166")}<ellipse cx="50" cy="76" rx="13" ry="7" fill="#c6f2d4" ${S}/><circle cx="45" cy="75" r="1.5" fill="${INK}"/><circle cx="55" cy="75" r="1.5" fill="${INK}"/>`,
    robot: () => `<path d="M50 18 v10" ${S}/><circle cx="50" cy="15" r="4" fill="#e84a5f" ${S}/><rect x="20" y="28" width="60" height="56" rx="14" fill="#cfd6e3" ${S}/><rect x="28" y="44" width="44" height="22" rx="8" fill="${INK}"/><circle cx="40" cy="55" r="5" fill="#3ddc97"/><circle cx="60" cy="55" r="5" fill="#3ddc97"/><path d="M40 75 h20" ${S}/><rect x="12" y="48" width="8" height="16" rx="3" fill="#cfd6e3" ${S}/><rect x="80" y="48" width="8" height="16" rx="3" fill="#cfd6e3" ${S}/>`,
    bunny: () => `<ellipse cx="38" cy="22" rx="7" ry="20" fill="#fff" ${S}/><ellipse cx="62" cy="22" rx="7" ry="20" fill="#fff" ${S}/><ellipse cx="38" cy="24" rx="3" ry="13" fill="#ff9dbb"/><ellipse cx="62" cy="24" rx="3" ry="13" fill="#ff9dbb"/><ellipse cx="50" cy="62" rx="30" ry="26" fill="#fff" ${S}/>${blush}${eyes("big", "#e84a5f")}${mouth("cat")}`,
    sakura: () => `<g transform="translate(50 56)">${[0, 72, 144, 216, 288].map(a => `<ellipse rx="15" ry="22" cy="-20" fill="#ffc2d6" ${S} transform="rotate(${a})"/>`).join("")}<circle r="20" fill="#ffe0ea" ${S}/></g>${face(-6, "#e84a5f", "smile")}`,
    penguin: () => `<ellipse cx="50" cy="56" rx="32" ry="32" fill="#2f3a52" ${S}/><path d="M26 62 q0 -22 24 -22 q24 0 24 22 q0 22 -24 22 q-24 0 -24 -22z" fill="#fff"/><path d="M44 66 l6 6 l6 -6z" fill="#ffb03a" ${S}/><g transform="translate(0 -10)">${eyes("big", "#5ab8ff")}</g>`
  };

  /* Hungry Jido, Petri Party and Dolled & Done */
  Object.assign(CREATURES, {
    dallah: () => `<path d="M30 40 q-22 -6 -24 -22 q14 4 28 14z" fill="#e0a93b" ${S}/><path d="M68 40 q24 0 20 24 q-3 12 -18 12" fill="none" stroke="${INK}" stroke-width="8" stroke-linecap="round"/><path d="M68 40 q24 0 20 24 q-3 12 -18 12" fill="none" stroke="#e0a93b" stroke-width="3" stroke-linecap="round"/><path d="M34 30 q16 -8 32 0 l-5 12 q17 20 9 40 l-4 8 h-32 l-4 -8 q-8 -20 9 -40z" fill="#f2c14e" ${S}/><path d="M36 30 q2 -14 14 -16 q12 2 14 16z" fill="#e0a93b" ${S}/><circle cx="50" cy="11" r="4" fill="#f2c14e" ${S}/>${face(-2, INK, "smile")}`,
    falafel: () => `<circle cx="50" cy="56" r="32" fill="#b5762f" ${S}/><g fill="#6e8b2f"><circle cx="34" cy="38" r="3"/><circle cx="62" cy="34" r="2.5"/><circle cx="72" cy="56" r="3"/><circle cx="30" cy="70" r="2.5"/><circle cx="60" cy="82" r="3"/><circle cx="48" cy="44" r="2"/></g>${face(0, "#8a5a22", "open")}`,
    olive: () => `<path d="M52 24 q2 -12 12 -14" fill="none" ${S}/><path d="M56 18 q14 -14 30 -4 q-14 14 -30 4z" fill="#5fae5f" ${S}/><ellipse cx="50" cy="58" rx="27" ry="34" fill="#8a9a3b" ${S}/><ellipse cx="37" cy="40" rx="5" ry="9" fill="#fff" opacity=".45" transform="rotate(25 37 40)"/>${face(0, INK, "cat")}`,
    pomegranate: () => `<path d="M40 30 l-4 -18 l9 8 l5 -10 l5 10 l9 -8 l-4 18z" fill="#c8323c" ${S}/><circle cx="50" cy="60" r="32" fill="#c8323c" ${S}/><ellipse cx="34" cy="46" rx="6" ry="9" fill="#fff" opacity=".35" transform="rotate(30 34 46)"/>${face(0, INK, "grin")}`,
    microbe: () => `<g stroke="${INK}" stroke-width="3" stroke-linecap="round"><path d="M50 22 v-12 M74 32 l9 -9 M82 56 h12 M74 80 l9 8 M50 88 v9 M26 80 l-9 8 M18 56 h-12 M26 32 l-9 -9"/></g><circle cx="50" cy="56" r="32" fill="#7be08a" ${S}/><g fill="#4fbd66"><circle cx="34" cy="40" r="4"/><circle cx="68" cy="44" r="3"/><circle cx="62" cy="78" r="5"/></g>${face(-2, INK, "grin")}`,
    petri: () => `<circle cx="50" cy="54" r="38" fill="#e8fbff" ${S}/><circle cx="50" cy="54" r="30" fill="#ffe9a8" ${S}/><g ${S}><circle cx="34" cy="38" r="6" fill="#ff8fb4"/><circle cx="66" cy="36" r="4" fill="#7be08a"/><circle cx="70" cy="70" r="6" fill="#b69cff"/><circle cx="32" cy="72" r="4" fill="#7fd3ff"/></g>${face(-4, INK, "smile")}`,
    flask: () => `<path d="M40 14 h20 v26 l24 40 q4 10 -8 10 h-52 q-12 0 -8 -10 l24 -40z" fill="#eefcff" ${S}/><path d="M29 62 q11 -6 21 0 q10 6 21 0 l11 19 q2 6 -5 6 h-54 q-7 0 -5 -6z" fill="#3ddc97"/><path d="M36 14 h28" stroke="${INK}" stroke-width="5" stroke-linecap="round"/><circle cx="46" cy="30" r="3" fill="#3ddc97"/><circle cx="54" cy="22" r="2" fill="#3ddc97"/>${face(4, INK, "open")}`,
    brain: () => `<path d="M50 24 q14 -10 24 4 q18 2 14 22 q10 16 -6 26 q-4 18 -22 10 q-10 8 -20 0 q-18 8 -22 -10 q-16 -10 -6 -26 q-4 -20 14 -22 q10 -14 24 -4z" fill="#ff9dbb" ${S}/><path d="M50 26 v16 M30 34 q10 0 8 10 M70 34 q-10 0 -8 10 M18 56 q10 -6 14 2 M82 56 q-10 -6 -14 2" fill="none" stroke="#d9628a" stroke-width="3" stroke-linecap="round"/>${face(2, INK, "smile")}`,
    teddy: () => `<g fill="#c48a5a" ${S}><circle cx="25" cy="32" r="12"/><circle cx="75" cy="32" r="12"/><ellipse cx="50" cy="58" rx="32" ry="29"/></g><circle cx="25" cy="32" r="5" fill="#f1c9a5"/><circle cx="75" cy="32" r="5" fill="#f1c9a5"/><ellipse cx="50" cy="71" rx="14" ry="11" fill="#f1c9a5" ${S}/><g transform="translate(0 -6)">${eyes("big", "#6b3f22")}</g><ellipse cx="50" cy="67" rx="4" ry="3" fill="${INK}"/><g transform="translate(0 0)">${mouth("cat")}</g><path d="M50 90 l-14 -7 v14z M50 90 l14 -7 v14z" fill="#ff5c8a" ${S}/><circle cx="50" cy="90" r="4" fill="#ff5c8a" ${S}/>`
  });

  /* ---------- the set ---------- */
  const SET = [
    ["ninja", "Ninja", "#ffe3ec", { hair: "spiky", hc: "#2b2b3a", eyes: "sharp", iris: "#5ab8ff", acc: ["headband", "mask"], mouth: "" }],
    ["pirate", "Pirate", "#d9f1ff", { hair: "messy", hc: "#6b3f22", acc: ["bandana", "patch"], mouth: "grin", skin: "m" }],
    ["mage", "Mage", "#efe7ff", { hair: "long", hc: "#d7dcea", iris: "#6b4fc8", acc: ["wizard"], mouth: "smile" }],
    ["samurai", "Samurai", "#fff1d6", { hair: "topknot", hc: "#1d1d29", eyes: "sharp", iris: "#e84a5f", acc: ["scar"], mouth: "flat", skin: "m" }],
    ["neko", "Neko", "#ffe3ec", { hair: "bob", hc: "#ff8fb4", iris: "#3ddc97", acc: ["catears"], mouth: "cat" }],
    ["kitsune", "Kitsune", "#fff1d6", { hair: "long", hc: "#f08a3c", iris: "#ffb03a", acc: ["foxears"], mouth: "cat" }],
    ["oni", "Oni", "#ffe0e0", { hair: "spiky", hc: "#e84a5f", eyes: "sharp", iris: "#ffd166", acc: ["horns"], mouth: "fang", skin: "m" }],
    ["idol", "Idol", "#dcfbf0", { hair: "twintails", hc: "#3cc6c0", iris: "#ff5c8a", acc: ["star"], mouth: "open" }],
    ["scholar", "Scholar", "#e3f4ff", { hair: "bob", hc: "#7a4a2b", iris: "#6b4fc8", acc: ["glasses"], mouth: "smile", skin: "d" }],
    ["gamer", "Gamer", "#dcfbf0", { hair: "messy", hc: "#6b4fc8", iris: "#3ddc97", acc: ["headphones"], mouth: "grin" }],
    ["angel", "Angel", "#fffbe0", { hair: "long", hc: "#ffd98a", iris: "#5ab8ff", acc: ["halo"], mouth: "smile" }],
    ["vampire", "Vampire", "#efe7ff", { hair: "slick", hc: "#2b2b3a", eyes: "sharp", iris: "#e84a5f", mouth: "fang", skin: "l", noblush: true }],
    ["miko", "Shrine maiden", "#ffe3ec", { hair: "long", hc: "#1d1d29", iris: "#e84a5f", acc: ["bow"], mouth: "smile", skin: "m" }],
    ["chef", "Chef", "#fff1d6", { hair: "none", hc: "#000", eyes: "happy", acc: ["chef"], mouth: "open", skin: "d" }],
    ["rebel", "Rebel", "#ffe0e0", { hair: "pompadour", hc: "#ffb03a", eyes: "sharp", iris: "#5ab8ff", acc: ["bandage"], mouth: "grin", skin: "m" }],
    ["sleepy", "Sleepyhead", "#e3f4ff", { hair: "messy", hc: "#9aa7c7", eyes: "sleepy", acc: ["nightcap"], mouth: "o" }],
    ["royal", "Royal", "#fffbe0", { hair: "long", hc: "#ff8fb4", iris: "#6b4fc8", acc: ["crown"], mouth: "smile", skin: "d" }],
    ["cool", "Cool kid", "#d9f1ff", { hair: "spiky", hc: "#3d5a99", eyes: "shades", mouth: "grin", skin: "d" }],
    ["blossom", "Blossom", "#ffe3ec", { hair: "bob", hc: "#c4475f", eyes: "happy", acc: ["flower"], mouth: "smile", skin: "l" }],
    ["slime", "Slime", "#e3f4ff"], ["onigiri", "Onigiri", "#dcfbf0"], ["ghost", "Ghost", "#efe7ff"], ["panda", "Panda", "#dcfbf0"],
    ["cat", "Cat", "#fff1d6"], ["dragon", "Dragon", "#fffbe0"], ["robot", "Robot", "#e3f4ff"], ["bunny", "Bunny", "#ffe3ec"],
    ["sakura", "Sakura sprite", "#fff5f8"], ["penguin", "Penguin", "#d9f1ff"],
    ["jido", "Jido", "#f6e3c1", { hair: "none", hc: "#000", eyes: "happy", acc: ["keffiyehback", "keffiyeh", "mustache"], mouth: "", skin: "m" }],
    ["teta", "Teta", "#ffe3d1", { hair: "none", hc: "#000", eyes: "happy", acc: ["scarfback", "scarf", "glasses"], mouth: "smile", skin: "m" }],
    ["dallah", "Coffee pot", "#1f5c5a"], ["falafel", "Falafel", "#efe3c8"], ["olive", "Olive", "#f6eedd"], ["pomegranate", "Pomegranate", "#fff1d6"],
    ["scientist", "Scientist", "#dcfbf0", { hair: "messy", hc: "#7a4a2b", iris: "#3ddc97", acc: ["goggles"], mouth: "grin", skin: "d" }],
    ["microbe", "Microbe", "#efe7ff"], ["petri", "Petri dish", "#d9f1ff"], ["flask", "Flask", "#fff1d6"], ["brain", "Big brain", "#e3f4ff"],
    ["dolly", "Dolly", "#ffe3ec", { hair: "twintails", hc: "#ffcf6b", iris: "#ff5c8a", acc: ["bigbow"], mouth: "smile" }],
    ["ragdoll", "Rag doll", "#e3f4ff", { hair: "none", hc: "#000", iris: "#6b3f22", acc: ["yarnback", "yarn", "stitch"], mouth: "smile" }],
    ["fairy", "Fairy", "#dcfbf0", { hair: "long", hc: "#b69cff", iris: "#3ddc97", acc: ["wingsback", "flower"], mouth: "open", skin: "d" }],
    ["teddy", "Teddy", "#ffe3ec"]
  ];
  /* which game each character belongs to, for pickers that group them */
  const THEME = {};
  [["Hungry Jido", "jido teta dallah falafel olive pomegranate"], ["Petri Party", "scientist microbe petri flask brain"], ["Dolled & Done", "dolly ragdoll fairy teddy"]]
    .forEach(([name, ids]) => ids.split(" ").forEach(id => THEME[id] = name));
  const BY = {}; SET.forEach(s => BY[s[0]] = s);
  function svg(id) {
    const s = BY[id] || BY.ninja;
    const body = s[3] ? chibi(s[3]) : CREATURES[s[0]]();
    return `<svg viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="${s[1]}"><rect width="100" height="100" fill="${s[2]}"/>${body}</svg>`;
  }

  /* ---------- show any player's picture ---------- */
  const esc = s => String(s == null ? "" : s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const COLORS = ["#ffd166", "#ff8fb4", "#7fd3ff", "#3ddc97", "#b69cff", "#ffb26b", "#ff6b6b", "#cfd6e3", "#231a33", "#fff5f8"];
  function uploadUrl(v) { const c = window.AP_SUPABASE; return c ? `${c.url}/storage/v1/object/public/avatars/${v}` : ""; }
  // p: {avatar_kind, avatar_value, avatar_bg, display_name, username}
  function html(p) {
    p = p || {};
    const k = p.avatar_kind, v = p.avatar_value, bg = p.avatar_bg;
    if (k === "preset" && BY[v]) return svg(v);
    if (k === "emoji" && v) return `<span class="emo" style="background:${esc(bg || "#ffd166")}">${esc(v)}</span>`;
    if (k === "upload" && v) return `<img src="${esc(uploadUrl(v))}" alt="" loading="lazy">`;
    if (k === "google" && v) return `<img src="${esc(v)}" alt="" referrerpolicy="no-referrer" loading="lazy">`;
    const n = (p.display_name || p.username || "?").trim();
    return `<span class="emo letter" style="background:${esc(bg || "#ffd166")}">${esc(Array.from(n)[0].toUpperCase())}</span>`;
  }
  window.AP_AVATARS = { list: SET.map(s => ({ id: s[0], name: s[1], theme: THEME[s[0]] || "Anime Party" })), svg, html, colors: COLORS, uploadUrl };
})();
