document.addEventListener("DOMContentLoaded", () => {
  const search = document.getElementById("tableSearch");
  const table = document.getElementById("reportsTable");
  if (search && table) {
    search.addEventListener("input", () => {
      const q = search.value.toLowerCase();
      table.querySelectorAll("tbody tr").forEach(row => {
        row.style.display = row.innerText.toLowerCase().includes(q) ? "" : "none";
      });
    });
  }
  document.querySelectorAll(".flash").forEach(el => {
    window.setTimeout(() => { el.style.opacity = "0"; el.style.transform = "translateY(-5px)"; }, 5000);
  });
});
