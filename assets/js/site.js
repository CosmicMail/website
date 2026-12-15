// CosmicMail website: starfield, scroll reveals and small interactions.
(() => {
  "use strict";

  document.documentElement.classList.remove("no-js");
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // ---------- Starfield ----------
  const canvas = document.getElementById("sky");
  if (canvas && canvas.getContext) {
    const ctx = canvas.getContext("2d");
    const ratio = Math.min(window.devicePixelRatio || 1, 2);
    let width = 0;
    let height = 0;
    let stars = [];
    let shooting = null;
    let nextShot = performance.now() + 4000;
    let running = true;

    const palette = ["255,255,255", "214,208,255", "255,226,170"];

    function resize() {
      width = window.innerWidth;
      height = window.innerHeight;
      canvas.width = Math.round(width * ratio);
      canvas.height = Math.round(height * ratio);
      ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
      const count = Math.round((width * height) / 5200);
      stars = Array.from({ length: count }, () => ({
        x: Math.random() * width,
        y: Math.random() * height,
        r: Math.random() < 0.08 ? 1.1 + Math.random() * 0.9 : 0.3 + Math.random() * 0.8,
        depth: 0.2 + Math.random() * 0.8,
        phase: Math.random() * Math.PI * 2,
        speed: 0.6 + Math.random() * 1.6,
        color: palette[Math.random() < 0.82 ? 0 : Math.random() < 0.6 ? 1 : 2],
      }));
    }

    function draw(time) {
      ctx.clearRect(0, 0, width, height);
      const scroll = window.scrollY;
      const t = time / 1000;
      for (const star of stars) {
        // Nearer stars drift and move with scroll more than distant ones.
        let y = (star.y - scroll * star.depth * 0.25 - t * star.depth * 3) % height;
        if (y < 0) y += height;
        const alpha = reduceMotion ? 0.8 : 0.45 + 0.55 * Math.abs(Math.sin(star.phase + t * star.speed));
        ctx.beginPath();
        ctx.arc(star.x, y, star.r, 0, Math.PI * 2);
        ctx.fillStyle = `rgba(${star.color},${alpha})`;
        ctx.fill();
        if (star.r > 1.4) {
          ctx.beginPath();
          ctx.arc(star.x, y, star.r * 3.5, 0, Math.PI * 2);
          ctx.fillStyle = `rgba(${star.color},${alpha * 0.08})`;
          ctx.fill();
        }
      }
      if (!reduceMotion) drawShootingStar(time);
    }

    function drawShootingStar(time) {
      if (!shooting && time > nextShot) {
        shooting = {
          x: width * (0.2 + Math.random() * 0.7),
          y: height * Math.random() * 0.4,
          start: time,
          length: 140 + Math.random() * 120,
          angle: Math.PI * (0.78 + Math.random() * 0.1),
        };
      }
      if (!shooting) return;
      const progress = (time - shooting.start) / 900;
      if (progress >= 1) {
        shooting = null;
        nextShot = time + 5000 + Math.random() * 9000;
        return;
      }
      const travel = progress * 520;
      const headX = shooting.x + Math.cos(shooting.angle) * travel;
      const headY = shooting.y + Math.sin(shooting.angle) * travel;
      const tailX = headX - Math.cos(shooting.angle) * shooting.length;
      const tailY = headY - Math.sin(shooting.angle) * shooting.length;
      const fade = Math.sin(progress * Math.PI);
      const gradient = ctx.createLinearGradient(tailX, tailY, headX, headY);
      gradient.addColorStop(0, "rgba(255,210,122,0)");
      gradient.addColorStop(1, `rgba(255,236,200,${0.9 * fade})`);
      ctx.strokeStyle = gradient;
      ctx.lineWidth = 1.6;
      ctx.lineCap = "round";
      ctx.beginPath();
      ctx.moveTo(tailX, tailY);
      ctx.lineTo(headX, headY);
      ctx.stroke();
    }

    function frame(time) {
      if (!running) return;
      draw(time);
      requestAnimationFrame(frame);
    }

    resize();
    window.addEventListener("resize", resize);
    if (reduceMotion) {
      draw(0);
      window.addEventListener("scroll", () => draw(0), { passive: true });
    } else {
      requestAnimationFrame(frame);
      document.addEventListener("visibilitychange", () => {
        running = !document.hidden;
        if (running) requestAnimationFrame(frame);
      });
    }
  }

  // ---------- Sticky navigation border ----------
  const nav = document.querySelector(".nav");
  if (nav) {
    const update = () => nav.classList.toggle("scrolled", window.scrollY > 8);
    update();
    window.addEventListener("scroll", update, { passive: true });
  }

  // ---------- Scroll reveals ----------
  const revealed = document.querySelectorAll(".reveal");
  if ("IntersectionObserver" in window && !reduceMotion) {
    const observer = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (entry.isIntersecting) {
            entry.target.classList.add("in");
            observer.unobserve(entry.target);
          }
        }
      },
      { rootMargin: "0px 0px -8% 0px", threshold: 0.12 },
    );
    revealed.forEach((element) => observer.observe(element));
  } else {
    revealed.forEach((element) => element.classList.add("in"));
  }

  // ---------- Card spotlight ----------
  document.querySelectorAll(".card").forEach((card) => {
    card.addEventListener("pointermove", (event) => {
      const box = card.getBoundingClientRect();
      card.style.setProperty("--mx", `${event.clientX - box.left}px`);
      card.style.setProperty("--my", `${event.clientY - box.top}px`);
    });
  });

  // ---------- App preview tilt ----------
  const stage = document.querySelector(".stage");
  const win = stage && stage.querySelector(".window");
  if (win && !reduceMotion && window.matchMedia("(pointer: fine)").matches) {
    stage.addEventListener("pointermove", (event) => {
      const box = stage.getBoundingClientRect();
      const x = (event.clientX - box.left) / box.width - 0.5;
      const y = (event.clientY - box.top) / box.height - 0.5;
      win.style.setProperty("--ry", `${x * 8}deg`);
      win.style.setProperty("--rx", `${4 - y * 8}deg`);
    });
    stage.addEventListener("pointerleave", () => {
      win.style.setProperty("--ry", "0deg");
      win.style.setProperty("--rx", "8deg");
    });
    // Settle from a steep tilt to a gentle one as the preview scrolls in.
    if ("IntersectionObserver" in window) {
      new IntersectionObserver(
        ([entry]) => win.style.setProperty("--rx", entry.isIntersecting ? "4deg" : "14deg"),
        { threshold: 0.35 },
      ).observe(stage);
    }
  }

  // ---------- Copy build commands ----------
  document.querySelectorAll("[data-copy]").forEach((button) => {
    button.addEventListener("click", async () => {
      const source = document.getElementById(button.dataset.copy);
      if (!source) return;
      const text = Array.from(source.querySelectorAll("[data-line]"))
        .map((line) => line.textContent)
        .join("\n");
      try {
        await navigator.clipboard.writeText(text);
        button.textContent = "Copied";
      } catch {
        button.textContent = "Select and copy";
      }
      setTimeout(() => (button.textContent = "Copy"), 2000);
    });
  });
})();
