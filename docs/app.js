(function () {
  var PRESETS = {
    a: {
      img: "./assets/renders/option_a_cc0_real.png",
      alt: "Option A golden backlight tea render with CC0 assets",
      note: "85mm telephoto, f/2.2, warm 3600K 3/4 backlight with CC0 cafe HDRI, photo wood, real props, and sculpted spoon.",
      lens: "85mm, f/2.2",
      light: "3600K, 56W, 146 deg",
      wood: "brown_planks_09 (CC0 2K)",
      time: "195.97s (1280x720, 48 spp)",
      qa: "PASS, clipped 2.01%",
      file: "examples/tea_shot/option_a_golden_backlight.yaml",
      yaml: [
        "camera:",
        "  lens_mm: 85.0",
        "  f_stop: 2.2",
        "lighting:",
        "  preset: golden_backlight",
        "  key_temp_k: 3600.0",
        "  key_energy: 56.0",
        "scene:",
        "  wood_tone: walnut",
        "  tea_absorption_density: 92.0"
      ].join("\n")
    },
    b: {
      img: "./assets/renders/option_b_side_window.png",
      alt: "Option B soft side window tea render",
      note: "50mm classic prime, f/2.4, soft 4400K side window light. Passed QA with zero warnings.",
      lens: "50mm, f/2.4",
      light: "4400K, 54W, 98 deg",
      wood: "warm_oak (roughness 0.34)",
      time: "345.07s (1280x720, 96 spp)",
      qa: "PASS, clipped 0.02%",
      file: "examples/tea_shot/option_b_side_window.yaml",
      yaml: [
        "camera:",
        "  lens_mm: 50.0",
        "  f_stop: 2.4",
        "lighting:",
        "  preset: side_window",
        "  key_temp_k: 4400.0",
        "  key_energy: 54.0",
        "scene:",
        "  wood_tone: warm_oak",
        "  tea_absorption_density: 84.0"
      ].join("\n")
    },
    c: {
      img: "./assets/renders/option_c_moody_afternoon.png",
      alt: "Option C moody afternoon tea render",
      note: "65mm diagonal close angle, 3100K sunbeam. QA warning: 24.07% highlight clipping on right plank.",
      lens: "65mm, f/2.0",
      light: "3100K, 44W, 132 deg",
      wood: "dark_walnut (roughness 0.22)",
      time: "233.58s (1280x720, 96 spp)",
      qa: "WARN, clipped 24.07%",
      file: "examples/tea_shot/option_c_moody_afternoon.yaml",
      yaml: [
        "camera:",
        "  lens_mm: 65.0",
        "  f_stop: 2.0",
        "lighting:",
        "  preset: moody_afternoon",
        "  key_temp_k: 3100.0",
        "  key_energy: 44.0",
        "scene:",
        "  wood_tone: dark_walnut",
        "  tea_absorption_density: 102.0"
      ].join("\n")
    }
  };

  var PAIRS = {
    proc_vs_cc0: {
      before: "./assets/renders/option_a_golden_backlight.png",
      beforeAlt: "Earlier procedural Option A tea still",
      beforeLabel: "OLD PROCEDURAL (272.7s)",
      after: "./assets/renders/option_a_cc0_real.png",
      afterAlt: "Upgraded Option A with CC0 textures, HDRI, props, and sculpted spoon",
      afterLabel: "NEW CC0 REAL (196.0s)",
      caption: "Same Option A shot (1280x720). Upgraded from procedural wood and empty wall to CC0 Poly Haven photo wood, cafe HDRI, plaster wall, real props, sculpted concave spoon, and curling steam."
    },
    draft_vs_final: {
      before: "./assets/renders/opt_a_draft_v1.png",
      beforeAlt: "Early Draft v1 tea still",
      beforeLabel: "DRAFT V1 (25.3s)",
      after: "./assets/renders/option_a_golden_backlight.png",
      afterAlt: "Refined Cycles Option A tea still",
      afterLabel: "CYCLES 96 SPP (272.7s)",
      caption: "Same Option A shot (1280x720). Automated QA caught 22.9% highlight clipping, milky scatter in the tea, and solid steam in Draft v1."
    },
    eevee_vs_cycles: {
      before: "./assets/renders/compare_eevee.png",
      beforeAlt: "EEVEE raytraced tea still",
      beforeLabel: "EEVEE (92.9s)",
      after: "./assets/renders/compare_cycles_fast.png",
      afterAlt: "Optimized Cycles 36 sample tea still",
      afterLabel: "CYCLES FAST (110.8s)",
      caption: "Exact same Option A frame (1280x720) on Intel i7-1355U CPU. Optimized Cycles is only 18 seconds slower than EEVEE and preserves clear glass and amber tea."
    }
  };

  var root = document.documentElement;
  var themeBtn = document.getElementById("theme-toggle");
  var themeLabel = document.getElementById("theme-label");
  var brandLogo = document.getElementById("brand-logo");

  function applyTheme(next) {
    root.setAttribute("data-theme", next);
    themeLabel.textContent = next === "dark" ? "LIGHT" : "DARK";
    brandLogo.src = next === "dark" ? brandLogo.dataset.dark : brandLogo.dataset.light;
  }

  themeBtn.addEventListener("click", function () {
    var current = root.getAttribute("data-theme");
    applyTheme(current === "dark" ? "light" : "dark");
  });

  var range = document.getElementById("compare-range");
  var beforeWrap = document.getElementById("slider-before");
  var line = document.getElementById("slider-line");

  function setSlider(pct) {
    var clamped = Math.max(0, Math.min(100, Number(pct)));
    beforeWrap.style.clipPath = "inset(0 " + (100 - clamped) + "% 0 0)";
    line.style.left = clamped + "%";
  }

  range.addEventListener("input", function () {
    setSlider(range.value);
  });
  setSlider(50);

  var pairBtns = document.querySelectorAll("[data-pair]");
  pairBtns.forEach(function (btn) {
    btn.addEventListener("click", function () {
      var data = PAIRS[btn.dataset.pair];
      if (!data) return;
      pairBtns.forEach(function (b) { b.classList.remove("active"); });
      btn.classList.add("active");
      document.getElementById("compare-before").src = data.before;
      document.getElementById("compare-before").alt = data.beforeAlt;
      document.getElementById("compare-after").src = data.after;
      document.getElementById("compare-after").alt = data.afterAlt;
      document.getElementById("label-before").textContent = data.beforeLabel;
      document.getElementById("label-after").textContent = data.afterLabel;
      document.getElementById("compare-caption").textContent = data.caption;
      range.value = 50;
      setSlider(50);
    });
  });

  var presetBtns = document.querySelectorAll("[data-preset]");
  presetBtns.forEach(function (btn) {
    btn.addEventListener("click", function () {
      var p = PRESETS[btn.dataset.preset];
      if (!p) return;
      presetBtns.forEach(function (b) { b.classList.remove("active"); });
      btn.classList.add("active");
      document.getElementById("preset-img").src = p.img;
      document.getElementById("preset-img").alt = p.alt;
      document.getElementById("preset-note").textContent = p.note;
      document.getElementById("preset-lens").textContent = p.lens;
      document.getElementById("preset-light").textContent = p.light;
      document.getElementById("preset-wood").textContent = p.wood;
      document.getElementById("preset-time").textContent = p.time;
      document.getElementById("preset-qa").textContent = p.qa;
      document.getElementById("preset-file").textContent = p.file;
      document.getElementById("preset-yaml").textContent = p.yaml;
    });
  });

  document.querySelectorAll(".copy-btn").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var target = document.getElementById(btn.dataset.copyTarget);
      if (!target) return;
      var text = target.textContent;
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(function () {
          var prev = btn.textContent;
          btn.textContent = "COPIED";
          setTimeout(function () { btn.textContent = prev; }, 1200);
        });
      }
    });
  });

  var fill = document.getElementById("timeline-fill");
  var clock = document.getElementById("timecode");
  var links = document.querySelectorAll(".tm");
  var sections = Array.from(links).map(function (el) {
    return document.getElementById(el.dataset.section);
  });

  function pad(n) {
    return String(n).padStart(2, "0");
  }

  function updateTimeline() {
    var docHeight = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
    var ratio = Math.max(0, Math.min(1, window.scrollY / docHeight));
    fill.style.width = (ratio * 100).toFixed(1) + "%";

    var totalFrames = Math.round(ratio * 120);
    var secs = Math.floor(totalFrames / 24);
    var frames = totalFrames % 24;
    clock.textContent = "00:00:" + pad(secs) + ":" + pad(frames);

    var current = 0;
    sections.forEach(function (sec, idx) {
      if (sec && sec.getBoundingClientRect().top <= 140) {
        current = idx;
      }
    });
    links.forEach(function (el, idx) {
      el.classList.toggle("active", idx === current);
    });
  }

  window.addEventListener("scroll", updateTimeline, { passive: true });
  updateTimeline();
})();
