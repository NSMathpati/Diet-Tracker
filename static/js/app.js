/* Small progressive-enhancement helpers. No frameworks, no build step. */

(function () {
  "use strict";

  // --- Dark / light toggle -------------------------------------------
  var toggle = document.getElementById("themeToggle");
  if (toggle) {
    toggle.addEventListener("click", function () {
      var next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
      document.documentElement.dataset.theme = next;
      localStorage.setItem("theme", next);
    });
  }

  // --- Animate the calorie ring from empty to its real value ----------
  document.querySelectorAll(".ring .fill").forEach(function (fill) {
    var target = fill.getAttribute("data-offset");
    requestAnimationFrame(function () {
      requestAnimationFrame(function () {
        fill.style.strokeDashoffset = target;
      });
    });
  });

  // --- Animate history bars up from zero ------------------------------
  document.querySelectorAll(".chart .bar i").forEach(function (bar) {
    var height = bar.getAttribute("data-height");
    requestAnimationFrame(function () {
      requestAnimationFrame(function () {
        bar.style.height = height + "%";
      });
    });
  });

  // --- Instant preview of the chosen meal photo ------------------------
  var photo = document.querySelector('input[type="file"]');
  var preview = document.getElementById("photoPreview");
  if (photo && preview) {
    photo.addEventListener("change", function () {
      var file = photo.files && photo.files[0];
      if (!file) {
        preview.classList.remove("show");
        return;
      }
      preview.src = URL.createObjectURL(file);
      preview.classList.add("show");
    });
  }

  // --- Show a spinner while Gemini analyses the meal --------------------
  var mealForm = document.getElementById("mealForm");
  if (mealForm) {
    mealForm.addEventListener("submit", function () {
      var button = mealForm.querySelector('button[type="submit"]');
      if (!button) return;
      button.disabled = true;
      button.innerHTML = '<span class="spinner"></span> Analysing with Gemini...';
    });
  }

  // --- Fade toasts out after a few seconds -----------------------------
  document.querySelectorAll(".toast").forEach(function (toast, i) {
    setTimeout(function () {
      toast.style.transition = "opacity .4s ease, transform .4s ease";
      toast.style.opacity = "0";
      toast.style.transform = "translateY(-6px)";
      setTimeout(function () { toast.remove(); }, 450);
    }, 6000 + i * 300);
  });
})();
