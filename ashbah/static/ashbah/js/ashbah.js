(function () {
    "use strict";

    var root = document.documentElement;
    var toggle = document.getElementById("theme-toggle");
    var themeMeta = document.querySelector('meta[name="theme-color"]');

    function setTheme(theme) {
        root.dataset.theme = theme;
        try { localStorage.setItem("ashbah-theme", theme); } catch (error) { /* storage can be disabled */ }
        if (toggle) {
            toggle.setAttribute("aria-pressed", theme === "light" ? "true" : "false");
            toggle.setAttribute("aria-label", theme === "light" ? "فعال‌کردن تم تاریک" : "فعال‌کردن تم روشن");
            var label = toggle.querySelector(".theme-label");
            if (label) label.textContent = theme === "light" ? "تم تاریک" : "تم روشن";
        }
        if (themeMeta) themeMeta.setAttribute("content", theme === "light" ? "#f6f4fb" : "#10101b");
    }

    setTheme(root.dataset.theme || "dark");
    if (toggle) {
        toggle.addEventListener("click", function () {
            var next = root.dataset.theme === "light" ? "dark" : "light";
            setTheme(next);
            toggle.classList.remove("theme-pop");
            void toggle.offsetWidth;
            toggle.classList.add("theme-pop");
        });
    }

    root.classList.add("js-ready");
    var revealItems = document.querySelectorAll(".reveal");
    if ("IntersectionObserver" in window) {
        var observer = new IntersectionObserver(function (entries) {
            entries.forEach(function (entry) {
                if (entry.isIntersecting) {
                    entry.target.classList.add("is-visible");
                    observer.unobserve(entry.target);
                }
            });
        }, { threshold: 0.08, rootMargin: "0px 0px -24px 0px" });
        revealItems.forEach(function (item) { observer.observe(item); });
    } else {
        revealItems.forEach(function (item) { item.classList.add("is-visible"); });
    }

    var checklistForm = document.querySelector("[data-checklist-form]");
    if (checklistForm) {
        var boxes = Array.prototype.slice.call(checklistForm.querySelectorAll('input[type="checkbox"]'));
        var progressLabel = checklistForm.querySelector("[data-progress-label]");
        var progressBar = checklistForm.querySelector("[data-progress-bar]");
        var cheer = checklistForm.querySelector("[data-checklist-cheer]");
        var submitButton = checklistForm.querySelector("button[type='submit']");
        var total = boxes.length;
        var digits = "۰۱۲۳۴۵۶۷۸۹";
        function persianNumber(value) { return String(value).replace(/[0-9]/g, function (d) { return digits[Number(d)]; }); }
        function updateProgress() {
            var done = boxes.filter(function (box) { return box.checked; }).length;
            var percent = total ? (done / total) * 100 : 0;
            if (progressLabel) progressLabel.textContent = persianNumber(done) + " از " + persianNumber(total);
            if (progressBar) progressBar.style.width = percent + "%";
            boxes.forEach(function (box) {
                var row = box.closest(".check-row");
                if (row) row.classList.toggle("is-checked", box.checked);
            });
            if (cheer) {
                if (total && done === total) {
                    cheer.textContent = "🎉 همه‌شون انجام شدن! روح کوچولو داره شادی می‌کنه؛ حالا بفرستش برای مربی!";
                    cheer.classList.add("cheer-ready");
                } else if (done > 0) {
                    cheer.textContent = "👻 آفرین! " + persianNumber(total - done) + " مورد دیگه مونده؛ ادامه بده!";
                    cheer.classList.remove("cheer-ready");
                } else {
                    cheer.textContent = "👻 روح کوچولوی اشباح منتظر اولین تیک توئه!";
                    cheer.classList.remove("cheer-ready");
                }
            }
        }
        boxes.forEach(function (box) { box.addEventListener("change", updateProgress); });
        checklistForm.addEventListener("submit", function () {
            if (submitButton) {
                submitButton.classList.add("is-sending");
                submitButton.querySelector("span") && (submitButton.querySelector("span").textContent = "✨");
            }
        });
        updateProgress();
    }

    var toastGhost = document.getElementById("toast-ghost");
    document.querySelectorAll(".btn, .theme-toggle, .check-row").forEach(function (element) {
        element.addEventListener("click", function (event) {
            if (event.target.closest("input, textarea, select")) return;
            element.classList.remove("tap-wiggle");
            void element.offsetWidth;
            element.classList.add("tap-wiggle");
        });
    });

    document.querySelectorAll(".feature-card").forEach(function (card) {
        card.addEventListener("pointermove", function (event) {
            if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
            var rect = card.getBoundingClientRect();
            var x = (event.clientX - rect.left) / rect.width - 0.5;
            var y = (event.clientY - rect.top) / rect.height - 0.5;
            card.style.setProperty("--tilt-x", (y * -3).toFixed(2) + "deg");
            card.style.setProperty("--tilt-y", (x * 3).toFixed(2) + "deg");
        });
        card.addEventListener("pointerleave", function () {
            card.style.setProperty("--tilt-x", "0deg");
            card.style.setProperty("--tilt-y", "0deg");
        });
    });
})();
