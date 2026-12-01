document.addEventListener("DOMContentLoaded", () => {
  const slides = [...document.querySelectorAll(".hero-slide")];
  const dots = [...document.querySelectorAll(".hero-dots button")];
  if (slides.length > 1) {
    let current = 0;
    const show = (n) => {
      current = (n + slides.length) % slides.length;
      slides.forEach((s,i) => s.classList.toggle("active", i === current));
      dots.forEach((d,i) => d.classList.toggle("active", i === current));
    };
    document.querySelector(".hero-arrow.next")?.addEventListener("click", () => show(current + 1));
    document.querySelector(".hero-arrow.prev")?.addEventListener("click", () => show(current - 1));
    dots.forEach((d,i) => d.addEventListener("click", () => show(i)));
    setInterval(() => show(current + 1), 6500);
  }
});
