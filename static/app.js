const $ = (q) => document.querySelector(q);
const all = (q) => document.querySelectorAll(q);
for (const b of all("[data-open]"))
  b.onclick = () => $("#" + b.dataset.open).showModal();
for (const b of all("[data-close]"))
  b.onclick = () => b.closest("dialog").close();
if (sessionStorage.getItem("reset-complete")) {
  sessionStorage.removeItem("reset-complete");
  $("#notice").textContent = "History cleared. Ready for your first week.";
  setTimeout(() => {
    if (!busy) $("#notice").textContent = "";
  }, 3500);
}
if ($("#panel")) {
  $("#panel").addEventListener("click", async (e) => {
    const button = e.target.closest("[data-copy]");
    if (!button) return;
    const article = button.closest("article");
    const isID = button.dataset.copy === "id";
    const value = isID
      ? article.dataset.code
      : Array.from(
          article.querySelectorAll(
            'pre[aria-label="Selected stack trace"] > span',
          ),
          (line) => line.textContent,
        ).join("\n");
    button.disabled = true;
    try {
      await navigator.clipboard.writeText(value);
      button.textContent = "Copied";
    } catch {
      button.textContent = "Copy blocked";
    }
    setTimeout(() => {
      button.textContent = isID ? "Copy ID" : "Copy trace";
      button.disabled = false;
    }, 1600);
  });
  const panel = $("#panel"),
    search = $("input[type=search]"),
    state = $("#status"),
    cause = $("#cause");
  // Keep the canonical ID for links, search and clipboard operations.
  function issueLabel(code) {
    return code.replace(/^ISS-0*(\d+)$/, "Issue $1");
  }
  function labelInspector() {
    const article = panel.querySelector("article");
    if (!article) return;
    const code = article.dataset.code;
    const heading = article.querySelector(".code");
    heading.firstChild.textContent = issueLabel(code) + " ";
    heading.title = code + " · This ID stays the same when the rank changes.";
    heading.querySelector("button").title = "Copy " + code;
  }
  for (const row of all(".issue")) {
    const label = row.querySelector("small");
    label.textContent = issueLabel(row.id);
    label.title = row.id;
  }
  labelInspector();
  function restoreFilters() {
    const params = new URLSearchParams(location.search);
    search.value = params.get("q") || "";
    state.value = params.get("status") || "";
    cause.value = params.get("cause") || "";
    if (cause.selectedIndex < 0) cause.value = "";
    if (state.selectedIndex < 0) state.value = "";
  }
  restoreFilters();
  const mobile = matchMedia("(max-width:920px)");
  let pending;
  function filters(url) {
    for (const [key, el] of Object.entries({
      q: search,
      status: state,
      cause,
    })) {
      if (el.value) url.searchParams.set(key, el.value);
      else url.searchParams.delete(key);
    }
    return url;
  }
  async function select(url, open = true, restore = null) {
    pending?.abort();
    const controller = new AbortController();
    pending = controller;
    panel.setAttribute("aria-busy", "true");
    try {
      const response = await fetch(url, {
        headers: { "X-Panel": "1" },
        signal: controller.signal,
      });
      if (!response.ok) throw Error();
      const html = await response.text();
      if (controller.signal.aborted) return;
      const top = $("aside").scrollTop;
      panel.innerHTML = html;
      labelInspector();
      const current = $("#panel article").dataset.code;
      for (const el of all(".issue"))
        el.setAttribute("aria-current", String(el.id === current));
      if (open && !restore) {
        history.replaceState(
          {
            ...history.state,
            top,
            list: $(".ledger").scrollTop,
          },
          "",
        );
        history.pushState({ inspect: true }, "", filters(url));
      } else if (!restore)
        history.replaceState(history.state, "", filters(url));
      if (open) document.body.classList.add("inspect");
      $("aside").scrollTop = 0;
      if (restore) {
        $("aside").scrollTop = restore.top || 0;
        $(".ledger").scrollTop = restore.list || 0;
      } else if (url.hash)
        document.getElementById(url.hash.slice(1))?.scrollIntoView();
      if (open && mobile.matches) $("#return").focus({ preventScroll: true });
    } catch (e) {
      if (e.name !== "AbortError")
        $("#notice").textContent =
          "Could not load issue. Reload to refresh history.";
    } finally {
      if (pending === controller) panel.removeAttribute("aria-busy");
    }
  }
  function filter(restoring = false) {
    const visible = [];
    for (const row of all(".issue")) {
      row.hidden = !!(
        (state.value && row.dataset.state !== state.value) ||
        (cause.value && row.dataset.cause !== cause.value) ||
        !(row.id + " " + row.textContent)
          .toLowerCase()
          .includes(search.value.trim().toLowerCase())
      );
      if (!row.hidden) visible.push(row);
    }
    pending?.abort();
    const noResults = !!$(".issue") && !visible.length;
    panel.hidden = noResults;
    $("#no-selection").hidden = !noResults;
    if (noResults) document.body.classList.remove("inspect");
    const total = all(".issue").length;
    $("#count").textContent =
      visible.length === total ? total : visible.length + " / " + total;
    $("#none").hidden = !!visible.length;
    $("#clear").hidden = !(state.value || cause.value || search.value);
    if (restoring === true) return;
    history.replaceState(
      {
        ...history.state,
        inspect: document.body.classList.contains("inspect"),
      },
      "",
      filters(new URL(location.href)),
    );
    if ($(".issue[aria-current=true]")?.hidden && visible.length)
      select(new URL(visible[0].href), false);
  }
  search.oninput = state.onchange = cause.onchange = filter;
  $("#clear").onclick = () => {
    search.value = state.value = cause.value = "";
    filter();
    search.focus();
  };
  $("#asof").onchange = (e) =>
    location.assign(
      filters(new URL("/?asof=" + e.target.value, location.origin)),
    );
  window.addEventListener("popstate", (e) => {
    if (!e.state) return;
    restoreFilters();
    filter(true);
    document.body.classList.toggle("inspect", !!e.state.inspect);
    select(new URL(location.href), e.state.inspect, e.state);
  });
  function inspectBar(bar) {
    const bars = bar.closest(".bars");
    bars.querySelector(".active")?.classList.remove("active");
    bar.classList.add("active");
    bars.parentNode.querySelector("output").textContent =
      bar.getAttribute("aria-label");
  }
  panel.addEventListener("click", (e) => {
    const bar = e.target.closest(".bars svg");
    if (bar) inspectBar(bar);
  });
  panel.addEventListener("keydown", (e) => {
    if (
      !e.target.matches(".bars") ||
      !["ArrowLeft", "ArrowRight", "Home", "End"].includes(e.key)
    )
      return;
    e.preventDefault();
    const bars = Array.from(e.target.querySelectorAll("svg"));
    const i = bars.findIndex((b) => b.classList.contains("active"));
    const next =
      e.key === "Home"
        ? 0
        : e.key === "End"
          ? bars.length - 1
          : i + (e.key === "ArrowLeft" ? -1 : 1);
    inspectBar(bars[Math.max(0, Math.min(next, bars.length - 1))]);
  });
  $("#return").onclick = () => {
    document.body.classList.remove("inspect");
    history.replaceState(
      { inspect: false },
      "",
      filters(new URL("/?asof=" + $("#asof").value, location.origin)),
    );
    $(".issue[aria-current=true]")?.focus();
  };
  document.addEventListener("click", (e) => {
    const link = e.target.closest(".issue,#panel a");
    if (
      !link ||
      e.metaKey ||
      e.ctrlKey ||
      link.getAttribute("href").startsWith("#")
    )
      return;
    e.preventDefault();
    const url = new URL(link.href);
    if (link.closest("#panel"))
      url.pathname =
        "/issues/" + Number($("#panel article").dataset.code.slice(4));
    select(url);
  });
  document.addEventListener("keydown", (e) => {
    if ($("dialog[open]")) return;
    if (
      e.key === "/" &&
      !e.metaKey &&
      !e.ctrlKey &&
      !e.altKey &&
      !e.target.matches("input,select,textarea,[contenteditable]")
    ) {
      e.preventDefault();
      document.body.classList.remove("inspect");
      search.focus();
      search.select();
      return;
    }
    if (e.key === "Escape" && mobile.matches) $("#return").click();
    if (
      !e.target.matches(".issue") ||
      !["ArrowUp", "ArrowDown"].includes(e.key)
    )
      return;
    e.preventDefault();
    const visible = [...all(".issue:not([hidden])")];
    const next =
      visible[visible.indexOf(e.target) + (e.key === "ArrowUp" ? -1 : 1)];
    if (next) {
      next.focus();
      select(new URL(next.href), false);
    }
  });
  if (location.pathname.startsWith("/issues/"))
    document.body.classList.add("inspect");
  filter();
}
let busy = false;
async function write(action, data) {
  if (busy) return;
  busy = true;
  $("#import").setAttribute("aria-busy", String(action === "import"));
  const feedback = action === "import" ? $("#feedback") : $("#notice");
  const show = (text) => {
    feedback.textContent = text;
    $("#notice").textContent = $("#upload")?.open ? "" : text;
  };
  all("button,input").forEach((b) => (b.disabled = true));
  show(action === "import" ? "Processing week…" : "Resetting…");
  try {
    const res = await fetch("/api/" + action, {
      method: "POST",
      body: data,
      headers: { "X-Revision": document.body.dataset.token },
    });
    if (!res.ok)
      throw Error(
        res.status === 413
          ? "File exceeds 256 MiB."
          : res.status === 400 || res.status === 409
            ? await res.text()
            : "Reload to check history before retrying.",
      );
    if (res.status === 202) {
      const r = await res.json();
      show("Week unchanged. No new valid reports.");
      if (
        confirm(
          r.duplicates +
            " duplicates, " +
            r.invalid +
            " invalid. Record an empty week and mark every issue quiet?",
        )
      ) {
        data.set("empty", "yes");
        busy = false;
        return await write(action, data);
      }
      return;
    }
    if (action === "reset") sessionStorage.setItem("reset-complete", "1");
    location.assign("/");
  } catch (e) {
    $("#reset")?.close();
    show(e.message + " Check the latest receipt.");
  } finally {
    busy = false;
    $("#import").removeAttribute("aria-busy");
    all("button,input").forEach((b) => (b.disabled = false));
  }
}
if ($("#erase")) $("#erase").onclick = () => write("reset");
if ($("#import")) {
  const file = $("[type=file]"),
    drop = $(".drop");
  file.onchange = () => {
    const f = file.files[0];
    const name = Array.from(f?.name || "");
    const displayName =
      name.length > 32
        ? name.slice(0, 14).join("") + "…" + name.slice(-15).join("")
        : name.join("");
    file.title = f?.name || "Choose weekly file";
    $("#filename").textContent = f
      ? displayName + " · " + Math.ceil(f.size / 1024) + " KB"
      : "Choose one file";
    $("form .primary").hidden = $("form .primary").disabled = !f;
    $(".choose").textContent = f ? "Change file" : "Choose file";
    $("#feedback").textContent =
      f?.size === 0 ? "Empty file. Choose a weekly report export." : "";
  };
  drop.ondragover = (e) => {
    e.preventDefault();
    drop.classList.add("over");
  };
  drop.ondragleave = () => drop.classList.remove("over");
  drop.ondrop = (e) => {
    e.preventDefault();
    drop.ondragleave();
    if (busy) return;
    if (e.dataTransfer.files.length !== 1) {
      $("#feedback").textContent = "Drop one file at a time.";
      return;
    }
    file.files = e.dataTransfer.files;
    file.onchange();
  };
  $("#import").onsubmit = (e) => {
    e.preventDefault();
    const data = new FormData();
    data.set("file", file.files[0]);
    write("import", data);
  };
}

if ($("#status")) {
  let tip, timer, target, topAtShow;
  function hideTip() {
    clearTimeout(timer);
    if (tip) tip.hidden = true;
    tip = null;
  }
  function showTip(anchor, state) {
    hideTip();
    if (!state) return;
    tip = $("#tip-" + state);
    tip.hidden = false;
    const box = anchor.getBoundingClientRect();
    target = anchor;
    topAtShow = box.top;
    const left = box.left + (box.width - tip.offsetWidth) / 2;
    tip.style.left =
      Math.max(12, Math.min(left, innerWidth - tip.offsetWidth - 12)) + "px";
    tip.style.top =
      (box.top > tip.offsetHeight + 16
        ? box.top - tip.offsetHeight - 6
        : box.bottom + 6) + "px";
  }
  function leave() {
    timer = setTimeout(hideTip, 140);
  }
  for (const el of all(".status-tip")) {
    el.onmouseenter = () => clearTimeout(timer);
    el.onmouseleave = leave;
  }
  for (const row of all(".issue")) {
    const label = row.querySelector(".status-label");
    label.onmouseenter = () => showTip(label, row.dataset.state);
    label.onmouseleave = leave;
    row.onfocus = () => {
      if (row.matches(":focus-visible")) showTip(label, row.dataset.state);
    };
    row.onblur = hideTip;
  }
  const menu = $("#status");
  menu.onmouseenter = () => showTip(menu, menu.value);
  menu.onmouseleave = leave;
  menu.onblur = hideTip;
  menu.addEventListener("change", () => showTip(menu, menu.value));
  document.addEventListener("pointerdown", hideTip);
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") hideTip();
  });
  document.addEventListener(
    "scroll",
    () => {
      if (tip && target.getBoundingClientRect().top !== topAtShow) hideTip();
    },
    true,
  );
  window.addEventListener("resize", hideTip);
}
