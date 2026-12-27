// Chart tooltips. Without JavaScript the same numbers are in the tables.
const tip = document.createElement("div");
tip.className = "tip";
tip.hidden = true;
document.body.append(tip);

for (const slot of document.querySelectorAll("[data-tip]")) {
  slot.addEventListener("pointerenter", () => {
    const box = (slot.querySelector("i") ?? slot).getBoundingClientRect();
    tip.textContent = slot.dataset.tip;
    tip.hidden = false;
    const half = tip.offsetWidth / 2 + 8;
    const middle = box.left + box.width / 2;
    tip.style.left = `${Math.min(Math.max(middle, half), innerWidth - half)}px`;
    tip.style.top = `${box.top}px`;
  });
  slot.addEventListener("pointerleave", () => { tip.hidden = true; });
}

// Exchange rates load after the page, so a slow service never delays it.
const rates = document.querySelector("[data-rates]");
if (rates) {
  const rupees = Number(rates.dataset.rates) / 100;
  fetch("/api/rates")
    .then((reply) => (reply.ok ? reply.json() : Promise.reject()))
    .then((perUnit) => {
      const parts = Object.entries(perUnit).map(([currency, rate]) =>
        new Intl.NumberFormat("en-IN", { style: "currency", currency, maximumFractionDigits: 0 })
          .format(rupees / rate));
      rates.textContent = `This month in other currencies: ${parts.join(", ")}`;
      rates.hidden = false;
    })
    .catch(() => {}); // an extra, so stay quiet if it is unavailable
}
