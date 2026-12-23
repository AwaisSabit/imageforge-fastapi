"""Server-rendered page shell; behaviour lives in static/app.js."""

INDEX_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ImageForge - image toolkit</title>
<link rel="stylesheet" href="/static/styles.css">
</head>
<body>
<header>
  <h1>ImageForge</h1>
  <p>Resize, compress, convert, crop, rotate, watermark, filter and
     batch-process images. Files are processed in memory and never stored.</p>
  <p><a href="/docs">API documentation</a> &middot; <a href="/health">Health</a></p>
</header>
<main>
  <section class="card">
    <label for="tool">Tool</label>
    <select id="tool">
      <option value="resize">Resize</option>
      <option value="compress">Compress</option>
      <option value="convert">Convert format</option>
      <option value="crop">Crop</option>
      <option value="rotate">Rotate / flip</option>
      <option value="watermark">Watermark</option>
      <option value="filter">Filter</option>
      <option value="batch">Batch (zip)</option>
      <option value="info">Image info / EXIF</option>
      <option value="favicon">Favicon pack (zip)</option>
    </select>
    <label for="files">Image file(s)</label>
    <input id="files" type="file" accept="image/png,image/jpeg,image/webp,image/bmp,image/gif">
    <div id="fields"></div>
    <button id="run" type="button">Process image</button>
    <p id="status" role="status"></p>
  </section>
  <section class="card" id="result-card" hidden>
    <h2>Result</h2>
    <img id="preview" alt="Processed image preview" hidden>
    <pre id="json-result" hidden></pre>
    <p><a id="download" href="#" download>Download result</a></p>
  </section>
</main>
<footer><p>Built with FastAPI and Pillow. Max upload 10 MB per file.</p></footer>
<script src="/static/app.js"></script>
</body>
</html>
"""
