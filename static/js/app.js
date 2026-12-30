const root = document.documentElement;
const savedTheme = localStorage.getItem("theme");
if (savedTheme) root.dataset.theme = savedTheme;

document.getElementById("themeToggle")?.addEventListener("click", () => {
  root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
  localStorage.setItem("theme", root.dataset.theme);
});

const textArea = document.getElementById("news_text");
textArea?.addEventListener("input", () => {
  document.getElementById("charCount").textContent = textArea.value.length;
});

document.getElementById("detectForm")?.addEventListener("submit", (event) => {
  const text = textArea.value.trim();
  const url = document.getElementById("source_url").value.trim();
  if (text.length < 80 && !url) {
    event.preventDefault();
    alert("Enter at least 80 characters or a valid article URL.");
  } else {
    const button = event.target.querySelector('button[type="submit"]');
    button.disabled = true;
    button.querySelector(".button-label").textContent = "Analysing...";
    button.querySelector(".spinner-border").classList.remove("d-none");
  }
});

document.getElementById("copyResult")?.addEventListener("click", async () => {
  const result = document.querySelector(".result-card").innerText;
  const text = document.querySelector(".submitted-text").innerText;
  await navigator.clipboard.writeText(`${result}\n\nSubmitted text:\n${text}`);
  alert("Prediction result copied.");
});

document.getElementById("downloadReport")?.addEventListener("click", () => {
  const content = document.getElementById("report").innerText;
  const blob = new Blob([content], {type:"text/plain"});
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = "fake-news-detection-report.txt";
  link.click();
  URL.revokeObjectURL(url);
});
