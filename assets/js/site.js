// CosmicMail website: the header, the hero window, the tour and the copy buttons.
(() => {
  "use strict";
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const onScroll = (fn) => {
    addEventListener("scroll", () => requestAnimationFrame(fn), { passive: true });
    fn();
  };

  // The header turns frosted once the page scrolls.
  const top = document.getElementById("top");
  onScroll(() => top.classList.toggle("scrolled", scrollY > 20));

  // The hero window starts tipped back and settles flat as you scroll.
  const win = document.getElementById("window");
  if (win && !reduce) {
    onScroll(() => {
      const p = Math.min(Math.max(scrollY / (innerHeight * 0.55), 0), 1);
      const ease = 1 - Math.pow(1 - p, 3);
      win.style.transform = `rotateX(${(1 - ease) * 16}deg) scale(${0.9 + ease * 0.1}) translateY(${(1 - ease) * 30}px)`;
    });
  }

  // The tour swaps real screenshots and moves the highlight as each step comes into view.
  const steps = [...document.querySelectorAll(".step")];
  const mark = document.getElementById("mark");
  if (steps.length && mark) {
    const shots = [...document.querySelectorAll(".frame img")];
    const show = (step) => {
      steps.forEach((s) => s.classList.toggle("on", s === step));
      shots.forEach((img, i) => img.classList.toggle("on", i === +step.dataset.shot));
      const [l, t, w, h] = step.dataset.mark.split(",");
      Object.assign(mark.style, { left: l + "%", top: t + "%", width: w + "%", height: h + "%" });
    };
    const watcher = new IntersectionObserver((entries) => {
      entries.forEach((e) => e.isIntersecting && show(e.target));
    }, { rootMargin: "-45% 0px -45% 0px" });
    steps.forEach((s) => watcher.observe(s));
    show(steps[0]);
  }

  // The rail fills from the first badge to the last as the tour passes the middle of the screen.
  const rail = document.getElementById("rail");
  if (rail) {
    onScroll(() => {
      const box = rail.parentElement.getBoundingClientRect();
      const p = Math.min(Math.max((innerHeight / 2 - box.top) / box.height, 0), 1);
      rail.style.setProperty("--progress", (p * 100).toFixed(2) + "%");
    });
  }

  // Copy buttons put the install command on the clipboard.
  document.querySelectorAll(".copy").forEach((button) => {
    button.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(button.previousElementSibling.textContent);
        button.textContent = "Copied";
      } catch {
        button.textContent = "Select and copy";
      }
      setTimeout(() => (button.textContent = "Copy"), 1600);
    });
  });
})();
