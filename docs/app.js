(function () {
  var root = document.documentElement;
  var themeBtn = document.getElementById("theme-toggle");
  var themeLabel = document.getElementById("theme-label");

  function applyTheme(next) {
    root.setAttribute("data-theme", next);
    themeLabel.textContent = next === "dark" ? "LIGHT" : "DARK";
  }

  themeBtn.addEventListener("click", function () {
    var current = root.getAttribute("data-theme");
    applyTheme(current === "dark" ? "light" : "dark");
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
