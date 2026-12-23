const FIELDS = {
  resize: [["width","Width (px)","number"],["height","Height (px)","number"],
           ["format","Output format","format"],["quality","Quality 1-100","number"]],
  compress: [["quality","Quality 1-100","number"],["max_width","Max width (optional)","number"],
             ["format","Output format","format"]],
  convert: [["format","Output format","format"],["quality","Quality 1-100","number"]],
  crop: [["x","X","number"],["y","Y","number"],["width","Width","number"],
         ["height","Height","number"],["format","Output format","format"]],
  rotate: [["angle","Angle (degrees)","number"],
           ["flip","Flip: none/horizontal/vertical/both","text"],
           ["format","Output format","format"]],
  watermark: [["text","Watermark text","text"],
              ["position","Position","position"],
              ["opacity","Opacity 0-100","number"],["format","Output format","format"]],
  filter: [["name","Filter","filter"],["amount","Amount (optional)","number"],
           ["format","Output format","format"]],
  batch: [["operation","Operation","operation"],["width","Width (resize)","number"],
          ["height","Height (resize)","number"],["format","Output format","format"],
          ["quality","Quality 1-100","number"]],
  info: [],
  favicon: []
};
const DEFAULTS = {quality: 85, format: "png", angle: 90, flip: "none",
                  position: "bottom-right", opacity: 60, operation: "convert"};
const toolEl = document.getElementById("tool");
const fieldsEl = document.getElementById("fields");
const filesEl = document.getElementById("files");
const statusEl = document.getElementById("status");

function selectHtml(name, options) {
  return `<select name="${name}">` + options.map(o =>
    `<option value="${o}">${o}</option>`).join("") + "</select>";
}
function renderFields() {
  const tool = toolEl.value;
  filesEl.multiple = tool === "batch";
  fieldsEl.innerHTML = FIELDS[tool].map(([name, label, kind]) => {
    let control;
    if (kind === "format") control = selectHtml(name, ["png","jpg","webp","bmp"]);
    else if (kind === "position") control = selectHtml(name,
      ["bottom-right","bottom-left","top-right","top-left","center"]);
    else if (kind === "filter") control = selectHtml(name,
      ["grayscale","sepia","blur","sharpen","brightness","contrast"]);
    else if (kind === "operation") control = selectHtml(name,
      ["convert","resize","compress","grayscale","sepia","blur","sharpen","rotate"]);
    else control = `<input name="${name}" type="${kind}" ` +
      `value="${DEFAULTS[name] ?? ""}">`;
    return `<label>${label}${control}</label>`;
  }).join("");
}
toolEl.addEventListener("change", renderFields);
renderFields();

document.getElementById("run").addEventListener("click", async (event) => {
  const tool = toolEl.value;
  statusEl.className = "";
  if (!filesEl.files.length) {
    statusEl.textContent = "Choose an image first.";
    statusEl.className = "error";
    return;
  }
  const form = new FormData();
  if (tool === "batch") {
    for (const f of filesEl.files) form.append("files", f);
  } else {
    form.append("file", filesEl.files[0]);
  }
  for (const el of fieldsEl.querySelectorAll("[name]")) {
    if (el.value !== "") form.append(el.name, el.value);
  }
  event.target.disabled = true;
  statusEl.textContent = "Processing...";
  try {
    const response = await fetch(`/api/${tool}`, {method: "POST", body: form});
    if (!response.ok) {
      const data = await response.json().catch(() => null);
      throw new Error(data?.error?.message || `Request failed (${response.status})`);
    }
    const card = document.getElementById("result-card");
    const preview = document.getElementById("preview");
    const jsonBox = document.getElementById("json-result");
    const download = document.getElementById("download");
    card.hidden = false;
    if (tool === "info") {
      const data = await response.json();
      jsonBox.textContent = JSON.stringify(data, null, 2);
      jsonBox.hidden = false; preview.hidden = true; download.hidden = true;
    } else {
      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const disposition = response.headers.get("Content-Disposition") || "";
      const match = disposition.match(/filename="([^"]+)"/);
      download.href = url;
      download.download = match ? match[1] : "imageforge-result";
      download.hidden = false; jsonBox.hidden = true;
      if (blob.type.startsWith("image/")) {
        preview.src = url; preview.hidden = false;
      } else { preview.hidden = true; }
    }
    statusEl.textContent = "Done.";
  } catch (err) {
    statusEl.textContent = err.message;
    statusEl.className = "error";
  } finally {
    event.target.disabled = false;
  }
});
