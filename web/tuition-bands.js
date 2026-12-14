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

  const budget = document.querySelector(".fee-budget");
  function updateBudget() {
    if (!budget) return;
    const cell = chart.querySelector(".current-place .chosen");
    const yearsOfStudy = budget.querySelector("input").valueAsNumber;
    const rate = Number(cell?.dataset.rate);
    const total = rate * yearsOfStudy;
    const period = years[Number(timeline.value)] + cell.dataset.status;
    const output = budget.querySelector("output");
    if (!Number.isSafeInteger(rate)) {
      output.textContent = "No estimate for " + period + ". Choose a year with a usable published fee.";
    } else if (!Number.isSafeInteger(yearsOfStudy) || yearsOfStudy < 1 || !Number.isSafeInteger(total)) {
      output.textContent = "Enter a positive whole number of years in range.";
    } else {
      const cad = value => "$" + value.toLocaleString("en-CA");
      output.textContent = period + " annual rate of " + cad(rate) + " × " + yearsOfStudy +
        (yearsOfStudy === 1 ? " year" : " years") + " = " + cad(total) + " CAD in tuition alone.";
    }
  }
  if (budget) {
    budget.hidden = false;
    budget.querySelector("input").addEventListener("input", updateBudget);
  }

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
    for (const link of document.querySelectorAll('a[href*="records/international/?"]')) {
      const target = new URL(link.href);
      target.searchParams.set("year", year);
      link.href = target.href;
    }
    // Keep links to the main calculator aligned with the selected chart year.
    for (const link of document.querySelectorAll('a[href$="#tuition-comparison"], a[href$="#tuition-plan"]')) {
      const target = new URL(link.href);
      if (!target.searchParams.has("field")) continue;
      target.searchParams.set("year", year);
      link.href = target.href;
    }
    updateBudget();
    if (share) {
      url.hash = location.hash;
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
