const rail = document.getElementById("rail");
const dots = document.getElementById("dots");
const figures = rail ? [...rail.querySelectorAll("figure")] : [];

if (rail && dots) {
  figures.forEach((_, i) => {
    const b = document.createElement("button");
    b.type = "button";
    b.addEventListener("click", () => figures[i].scrollIntoView({ behavior: "smooth", inline: "center", block: "nearest" }));
    dots.appendChild(b);
  });

  const setDot = () => {
    const mid = rail.scrollLeft + rail.clientWidth / 2;
    let best = 0, dist = Infinity;
    figures.forEach((f, i) => {
      const c = f.offsetLeft + f.offsetWidth / 2;
      const d = Math.abs(c - mid);
      if (d < dist) { dist = d; best = i; }
    });
    [...dots.children].forEach((el, i) => el.classList.toggle("on", i === best));
  };
  rail.addEventListener("scroll", () => requestAnimationFrame(setDot), { passive: true });
  setDot();

  document.querySelector(".rail-btn.prev")?.addEventListener("click", () => {
    rail.scrollBy({ left: -rail.clientWidth * 0.7, behavior: "smooth" });
  });
  document.querySelector(".rail-btn.next")?.addEventListener("click", () => {
    rail.scrollBy({ left: rail.clientWidth * 0.7, behavior: "smooth" });
  });
}

document.querySelectorAll(".cmd").forEach((box) => {
  const btn = box.querySelector("button");
  if (!btn) return;
  btn.addEventListener("click", async () => {
    const text = box.dataset.copy || box.querySelector("pre")?.innerText || "";
    try {
      await navigator.clipboard.writeText(text);
    } catch {
      const ta = document.createElement("textarea");
      ta.value = text;
      document.body.appendChild(ta);
      ta.select();
      document.execCommand("copy");
      ta.remove();
    }
    btn.textContent = "скопировано";
    btn.classList.add("ok");
    setTimeout(() => { btn.textContent = "копировать"; btn.classList.remove("ok"); }, 1400);
  });
});
