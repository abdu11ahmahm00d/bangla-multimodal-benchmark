(function () {
  "use strict";

  var MAX_BYTES = 15 * 1024 * 1024;
  var ALLOWED_EXT = /\.(png|jpe?g|webp)$/i;
  var ALLOWED_MIME = {
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "image/webp": ".webp",
  };
  var MODEL = document.body.dataset.model;
  var PORT = document.body.dataset.port;
  var THEME_KEY = "ocr-theme";
  var IS_MAC = /Mac|iPhone|iPad|iPod/.test(navigator.platform || navigator.userAgent || "");
  var MOD_KEY = IS_MAC ? "\u2318" : "Ctrl";
  var REDUCED_MOTION = window.matchMedia("(prefers-reduced-motion: reduce)");

  var DEFAULT_EMPTY =
    "Add a photo of a book page and run it. You will see which page it is and the text from it.";

  var $ = function (id) { return document.getElementById(id); };

  var fileInput = $("fileInput");
  var dropZone = $("dropZone");
  var fileCard = $("fileCard");
  var thumb = $("thumb");
  var fileName = $("fileName");
  var fileMeta = $("fileMeta");
  var clearFile = $("clearFile");
  var runBtn = $("runBtn");
  var runLabel = $("runLabel");
  var runHint = $("runHint");
  var cancelBtn = $("cancelBtn");
  var elapsed = $("elapsed");
  var enginePill = $("enginePill");
  var engineDot = $("engineDot");
  var engineText = $("engineText");
  var simBadge = $("simBadge");
  var pasteKey = $("pasteKey");
  var themeToggle = $("themeToggle");
  var statusLine = $("statusLine");
  var emptyState = $("emptyState");
  var emptyCopy = $("emptyCopy");
  var skeleton = $("skeleton");
  var errorPanel = $("errorPanel");
  var errorTitle = $("errorTitle");
  var errorMessage = $("errorMessage");
  var errorHint = $("errorHint");
  var result = $("result");
  var pageCard = $("pageCard");
  var pageTitle = $("pageTitle");
  var pageMeta = $("pageMeta");
  var statusCard = $("statusCard");
  var statusTitle = $("statusTitle");
  var statusNote = $("statusNote");
  var transcription = $("transcription");
  var copyBtn = $("copyBtn");
  var copyLabel = $("copyLabel");
  var downloadBtn = $("downloadBtn");
  var dragVeil = $("dragVeil");
  var announcer = $("announcer");

  var state = {
    file: null,
    objectUrl: null,
    running: false,
    controller: null,
    timer: null,
    startedAt: 0,
    health: null,
    lastData: null,
    copyTimer: null,
  };

  /* ---------- theme ---------- */

  function applyTheme(theme) {
    var dark = theme === "dark";
    document.documentElement.dataset.theme = dark ? "dark" : "light";
    themeToggle.setAttribute(
      "aria-label",
      dark ? "Switch to light theme" : "Switch to dark theme"
    );
    themeToggle.setAttribute("aria-pressed", dark ? "true" : "false");
  }

  applyTheme(document.documentElement.dataset.theme);
  pasteKey.textContent = MOD_KEY;

  themeToggle.addEventListener("click", function () {
    var next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    applyTheme(next);
    try {
      localStorage.setItem(THEME_KEY, next);
    } catch (error) {
      /* Private mode: the choice simply does not persist. */
    }
  });

  /* ---------- helpers ---------- */

  function announce(message) {
    announcer.textContent = "";
    window.setTimeout(function () { announcer.textContent = message; }, 20);
  }

  function formatBytes(bytes) {
    if (bytes < 1024) return bytes + " B";
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + " KB";
    return (bytes / (1024 * 1024)).toFixed(1) + " MB";
  }

  function blockedReason() {
    if (state.running) return "Reading this page now.";
    if (!state.health) return "Checking the reader\u2026";
    if (!state.file) return "Add a page photo to start.";
    if (!state.health || state.health.engine !== "up") {
      return "The reader is offline. Start it to read this page.";
    }
    return MOD_KEY + " + Enter reads it.";
  }

  function updateControls() {
    var ready = state.health && state.health.engine === "up";
    var disabled = state.running || !state.file || !ready;

    runBtn.disabled = disabled;
    runBtn.classList.toggle("is-busy", state.running);
    runBtn.title = disabled ? blockedReason() : "";
    runLabel.textContent = state.running ? "Reading" : "Read this page";
    runHint.textContent = blockedReason();
    cancelBtn.hidden = !state.running;
    fileCard.classList.toggle("is-running", state.running);
    if (!state.running) elapsed.hidden = true;
  }

  function setEngine(health) {
    state.health = health;
    var up = !!health && health.engine === "up";
    enginePill.classList.toggle("is-up", up);
    enginePill.classList.toggle("is-down", !up);
    engineDot.className = "dot " + (up ? "dot-ready" : "dot-offline");
    engineText.textContent = up ? "Reader ready" : "Reader offline";
    simBadge.hidden = !(health && health.mock);
    updateControls();
  }

  async function checkHealth() {
    try {
      var response = await fetch("/api/health", { cache: "no-store" });
      if (!response.ok) throw new Error("health " + response.status);
      var health = await response.json();
      setEngine(health);
      return health;
    } catch (error) {
      var down = {
        engine: "down",
        url: "",
        model: MODEL,
        latency_ms: null,
        mock: false,
      };
      setEngine(down);
      return down;
    }
  }

  function resetReport(message) {
    state.lastData = null;
    result.hidden = true;
    errorPanel.hidden = true;
    skeleton.hidden = true;
    emptyState.hidden = false;
    emptyCopy.textContent = message || DEFAULT_EMPTY;
    statusLine.textContent = "";
  }

  function showError(error) {
    var code = error && error.code ? error.code : "error";
    var titles = {
      engine_offline: "Reader offline",
      upload_rejected: "Photo not accepted",
      timeout: "Reading took too long",
      engine_lost: "Reader stopped responding",
      bad_response: "Unreadable answer from the reader",
      upstream_error: "Reader error",
      busy: "Already reading a page",
      network: "Cannot reach the reader",
    };
    errorTitle.textContent = titles[code] || "Could not read the page";
    errorMessage.textContent =
      (error && error.message) || "The page was not read.";
    errorHint.textContent =
      (error && error.hint) || "Try again. If it repeats, restart the reader.";
    skeleton.hidden = true;
    result.hidden = true;
    emptyState.hidden = true;
    errorPanel.hidden = false;
    statusLine.textContent = errorTitle.textContent + ".";
  }

  function clearError() {
    errorPanel.hidden = true;
  }

  function rejectUpload(message, hint) {
    resetReport();
    showError({ code: "upload_rejected", message: message, hint: hint });
    announce(message);
  }

  function fileExtension(name) {
    var match = /\.[^.]+$/.exec(name || "");
    return match ? match[0].toLowerCase() : "";
  }

  function normalizeFile(file) {
    var name = file.name || "clipboard";
    var extension = fileExtension(name);
    if (ALLOWED_EXT.test(extension)) return file;

    var fromMime = ALLOWED_MIME[file.type];
    if (!fromMime) return null;

    var base = name.replace(/\.[^.]+$/, "") || "clipboard";
    return new File([file], base + fromMime, { type: file.type });
  }

  function acceptFile(candidate) {
    if (!candidate) return;
    var file = normalizeFile(candidate);
    if (!file) {
      rejectUpload(
        "That file type is not accepted.",
        "Use a PNG, JPEG or WebP page photo. GIF and PDF are not accepted."
      );
      return;
    }
    if (file.size > MAX_BYTES) {
      rejectUpload(
        "The photo is " + formatBytes(file.size) + ", over the 15 MB limit.",
        "Resize or re-encode the page photo to 15 MB or less, then try again."
      );
      return;
    }
    if (file.size === 0) {
      rejectUpload("That file is empty.", "Choose a valid page photo and try again.");
      return;
    }

    if (state.objectUrl) URL.revokeObjectURL(state.objectUrl);
    state.file = file;
    state.objectUrl = URL.createObjectURL(file);

    thumb.src = state.objectUrl;
    thumb.alt = "Preview of " + file.name;
    fileName.textContent = file.name;
    fileMeta.textContent = formatBytes(file.size);
    fileCard.hidden = false;

    var probe = new Image();
    probe.onload = function () {
      if (state.file === file) {
        fileMeta.textContent =
          probe.naturalWidth + " \u00d7 " + probe.naturalHeight + " px \u00b7 " +
          formatBytes(file.size);
      }
    };
    probe.src = state.objectUrl;

    resetReport();
    statusLine.textContent = "Photo ready.";
    updateControls();
  }

  function clearSelectedFile() {
    if (state.objectUrl) URL.revokeObjectURL(state.objectUrl);
    state.file = null;
    state.objectUrl = null;
    fileInput.value = "";
    thumb.removeAttribute("src");
    fileCard.hidden = true;
    resetReport();
    updateControls();
    fileInput.focus();
  }

  /* ---------- file input, drag, paste ---------- */

  fileInput.addEventListener("change", function () {
    if (fileInput.files && fileInput.files[0]) {
      acceptFile(fileInput.files[0]);
      fileInput.value = "";
    }
  });

  clearFile.addEventListener("click", clearSelectedFile);

  function carriesFiles(event) {
    var transfer = event.dataTransfer;
    if (!transfer || !transfer.types) return false;
    return Array.prototype.indexOf.call(transfer.types, "Files") !== -1;
  }

  var dragDepth = 0;

  function endDrag() {
    dragDepth = 0;
    dragVeil.hidden = true;
    dropZone.classList.remove("drop-active");
  }

  window.addEventListener("dragenter", function (event) {
    if (!carriesFiles(event)) return;
    event.preventDefault();
    dragDepth += 1;
    dragVeil.hidden = false;
    dropZone.classList.add("drop-active");
  });

  window.addEventListener("dragover", function (event) {
    if (carriesFiles(event)) event.preventDefault();
  });

  window.addEventListener("dragleave", function (event) {
    if (!carriesFiles(event)) return;
    dragDepth = Math.max(0, dragDepth - 1);
    if (dragDepth === 0) endDrag();
  });

  window.addEventListener("dragend", endDrag);

  window.addEventListener("drop", function (event) {
    event.preventDefault();
    if (!carriesFiles(event)) return;
    endDrag();
    var dropped = event.dataTransfer.files && event.dataTransfer.files[0];
    if (dropped) acceptFile(dropped);
  });

  dropZone.addEventListener("dragenter", function (event) {
    if (!carriesFiles(event)) return;
    event.preventDefault();
    dropZone.classList.add("drop-active");
  });

  document.addEventListener("paste", function (event) {
    if (!event.clipboardData || !event.clipboardData.items) return;
    var items = event.clipboardData.items;
    for (var i = 0; i < items.length; i += 1) {
      if (items[i].kind === "file" && items[i].type.indexOf("image/") === 0) {
        var file = items[i].getAsFile();
        if (file) {
          event.preventDefault();
          acceptFile(file);
          return;
        }
      }
    }
  });

  /* ---------- run ---------- */

  function startTimer() {
    state.startedAt = window.performance.now();
    elapsed.hidden = false;
    elapsed.textContent = "0.0 s";
    state.timer = window.setInterval(function () {
      var seconds = (window.performance.now() - state.startedAt) / 1000;
      elapsed.textContent = seconds.toFixed(1) + " s";
    }, 200);
  }

  function stopTimer() {
    if (state.timer) window.clearInterval(state.timer);
    state.timer = null;
    elapsed.hidden = true;
  }

  async function run() {
    if (state.running || !state.file) return;

    state.running = true;
    updateControls();
    clearError();
    result.hidden = true;
    emptyState.hidden = true;
    skeleton.hidden = false;
    startTimer();
    statusLine.textContent = "Checking the reader\u2026";

    var health = await checkHealth();
    if (!health || health.engine !== "up") {
      stopTimer();
      state.running = false;
      updateControls();
      skeleton.hidden = true;
      showError({
        code: "engine_offline",
        message: "The reader is offline, so the photo was not sent.",
        hint:
          "Start the local reader on 127.0.0.1:" + PORT + ", then refresh this page.",
      });
      return;
    }

    var form = new FormData();
    form.append("image", state.file, state.file.name);

    state.controller = new AbortController();
    statusLine.textContent = "Reading the page\u2026";

    try {
      var response = await fetch("/api/ocr", {
        method: "POST",
        body: form,
        signal: state.controller.signal,
      });

      var data;
      try {
        data = await response.json();
      } catch (parseError) {
        throw new Error("The reader returned an unreadable answer.");
      }

      if (data.engine) setEngine(data.engine);

      if (!response.ok || !data.ok) {
        showError(
          data.error || {
            code: "upstream_error",
            message: "The page was not read.",
            hint: "Reload the page and try again.",
          }
        );
      } else {
        renderResult(data);
      }
    } catch (error) {
      if (error && error.name === "AbortError") {
        emptyState.hidden = false;
        emptyCopy.textContent =
          "Reading was cancelled. The reader may still finish this page in the background.";
        statusLine.textContent = "Cancelled.";
        announce("Reading cancelled.");
      } else {
        showError({
          code: "network",
          message: "The page could not reach the local reader.",
          hint: "Check that the reader is still running, then reload the page.",
        });
      }
    } finally {
      stopTimer();
      state.running = false;
      state.controller = null;
      skeleton.hidden = true;
      updateControls();
    }
  }

  cancelBtn.addEventListener("click", function () {
    if (state.controller) {
      statusLine.textContent = "Cancelling\u2026";
      state.controller.abort();
    }
  });

  runBtn.addEventListener("click", run);

  document.addEventListener("keydown", function (event) {
    if (!(event.metaKey || event.ctrlKey) || event.key !== "Enter") return;
    event.preventDefault();
    if (!runBtn.disabled) run();
  });

  document.addEventListener("keydown", function (event) {
    if (event.key !== "Escape") return;
    if (state.running && state.controller) {
      cancelBtn.click();
    }
  });

  /* ---------- render ---------- */

  function renderPage(page) {
    if (page && page.indexed) {
      pageTitle.textContent = "Page " + page.page;
      var parts = [];
      if (page.subject) parts.push(page.subject);
      if (page.chapter) parts.push(page.chapter);
      if (page.source) parts.push(page.source);
      pageMeta.textContent = parts.join(" \u00b7 ");
      pageCard.classList.remove("is-unknown");
    } else {
      pageTitle.textContent = "Page not indexed";
      pageMeta.textContent =
        "This photo's file name does not match a page in the book, so its page number is not shown.";
      pageCard.classList.add("is-unknown");
    }
  }

  function renderStatus(status) {
    var label = (status && status.label) || "Text recognised";
    statusTitle.textContent = label;
    statusNote.textContent =
      (status && status.note) || "The page was read and the text is ready below.";
    statusCard.dataset.tone = (status && status.tone) || "ok";
  }

  function renderResult(data) {
    state.lastData = data;
    clearError();
    emptyState.hidden = true;
    skeleton.hidden = true;
    result.hidden = false;

    if (data.mock) simBadge.hidden = false;

    renderPage(data.page);
    renderStatus(data.status);

    transcription.textContent = data.text || "No text was found on this page.";
    transcription.classList.toggle("empty-text", !data.text);

    statusLine.textContent = (data.status && data.status.label) || "Reading complete.";

    if (window.matchMedia("(max-width: 990px)").matches) {
      var target = $("report");
      if (target) {
        target.scrollIntoView({
          behavior: REDUCED_MOTION.matches ? "auto" : "smooth",
          block: "start",
        });
      }
    }
  }

  /* ---------- copy & download ---------- */

  function fallbackCopy(text) {
    var box = document.createElement("textarea");
    box.value = text;
    box.setAttribute("readonly", "");
    box.style.position = "fixed";
    box.style.top = "-1000px";
    document.body.appendChild(box);
    box.select();
    var ok = false;
    try {
      ok = document.execCommand("copy");
    } catch (error) {
      ok = false;
    }
    document.body.removeChild(box);
    return ok;
  }

  function flashCopied() {
    copyBtn.classList.add("is-done");
    copyLabel.textContent = "Copied";
    if (state.copyTimer) window.clearTimeout(state.copyTimer);
    state.copyTimer = window.setTimeout(function () {
      copyBtn.classList.remove("is-done");
      copyLabel.textContent = "Copy";
    }, 1800);
  }

  copyBtn.addEventListener("click", async function () {
    if (!state.lastData) return;
    var text = state.lastData.text || "";
    if (!text) {
      announce("There is no text to copy.");
      statusLine.textContent = "Nothing to copy.";
      return;
    }
    try {
      await navigator.clipboard.writeText(text);
      flashCopied();
      announce("Text copied.");
      statusLine.textContent = "Text copied.";
    } catch (error) {
      if (fallbackCopy(text)) {
        flashCopied();
        announce("Text copied.");
        statusLine.textContent = "Text copied.";
      } else {
        announce("Copy failed.");
        statusLine.textContent = "Copy failed. Select the text and copy it manually.";
      }
    }
  });

  downloadBtn.addEventListener("click", function () {
    if (!state.lastData) return;
    var text = state.lastData.text || "";
    var name = (state.file && state.file.name) || "page";
    name = name.replace(/\.[^.]+$/, "") || "page";
    var blob = new Blob([text], { type: "text/plain;charset=utf-8" });
    var url = URL.createObjectURL(blob);
    var link = document.createElement("a");
    link.href = url;
    link.download = name + ".txt";
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
    statusLine.textContent = "Downloaded " + name + ".txt.";
  });

  resetReport();
  updateControls();
  checkHealth().then(function (health) {
    if (health.engine !== "up" && !state.running) {
      statusLine.textContent =
        "Reader offline \u2014 start it on 127.0.0.1:" + PORT + ", then refresh.";
    }
  });
})();
