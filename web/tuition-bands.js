/* Enhance the chart already present in the HTML. No data request is needed. */
for (const chart of document.querySelectorAll(".tuition-bands")) {
  const timeline = chart.querySelector("input[type=range]");
  const years = chart.dataset.years.split(",");
  const preliminary = new Set(chart.dataset.preliminary.split(","));
  const controls = chart.querySelector(".band-controls");
  const previous = chart.querySelector("[data-previous]");
  const next = chart.querySelector("[data-next]");
  const label = chart.querySelector(".band-year");
  const rows = [...chart.querySelectorAll(".band-row")];
  const url = new URL(location.href);
  const initial = years.indexOf(url.searchParams.get("academic-year"));

  function selectYear(index, share) {
    const year = years[index];
    timeline.value = index;
    label.textContent = year + (preliminary.has(year) ? " · preliminary" : "");
    timeline.setAttribute("aria-valuetext", label.textContent);
    previous.disabled = index === 0;
    next.disabled = index === years.length - 1;
    for (const row of rows) {
      const strip = row.querySelector(".band-strip");
      strip.querySelector(".chosen")?.classList.remove("chosen");
      const cell = strip.children[index];
      cell.classList.add("chosen");
      row.querySelector(".band-amount").textContent = cell.dataset.amount;
      const link = row.querySelector("a");
      if (link) {
        const destination = new URL(link.href);
        destination.searchParams.set("academic-year", year);
        destination.hash = "tuition-bands";
        link.href = destination.href;
      }
    }
    if (share) {
      url.searchParams.set("academic-year", year);
      history.replaceState(null, "", url);
    }
  }
  selectYear(initial >= 0 ? initial : Number(timeline.value), false);
  controls.hidden = false;
  timeline.addEventListener("input", () => selectYear(Number(timeline.value), true));
  previous.addEventListener("click", () => selectYear(Number(timeline.value) - 1, true));
  next.addEventListener("click", () => selectYear(Number(timeline.value) + 1, true));
  chart.addEventListener("click", event => {
    const cell = event.target.closest(".band-cell");
    if (cell) selectYear(Number(cell.dataset.index), true);
  });
}
