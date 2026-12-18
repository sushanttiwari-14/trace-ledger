const $ = (q) => document.querySelector(q);
const all = (q) => document.querySelectorAll(q);
for (const b of all("[data-open]"))
  b.onclick = () => $("#" + b.dataset.open).showModal();
for (const b of all("[data-close]"))
  b.onclick = () => b.closest("dialog").close();
if ($("#return")) {
  const previous = document.referrer && new URL(document.referrer);
  if (previous.origin === location.origin && previous.pathname === "/")
    sessionStorage.setItem("list", previous.search);
  $("#return").href =
    "/" +
    (sessionStorage.getItem("list") || "") +
    "#" +
    $("code").textContent.split(" ")[0];
}
if ($("#clear")) {
  const search = $("[type=search]"),
    state = $("select"),
    params = new URLSearchParams(location.search);
  search.value = params.get("q") || "";
  state.value = params.get("status") || "";
  function filter() {
    let count = 0;
    for (const row of all(".issue")) {
      row.hidden =
        !!(state.value && row.dataset.state !== state.value) ||
        !row.firstElementChild.textContent
          .toLowerCase()
          .includes(search.value.trim().toLowerCase());
      if (!row.hidden) count++;
    }
    $("#count").textContent = count;
    $("#none").hidden = count > 0;
    history.replaceState(
      null,
      "",
      "?" +
        new URLSearchParams({ q: search.value, status: state.value }) +
        location.hash,
    );
  }
  search.oninput = state.onchange = filter;
  $("#clear").onclick = () => {
    search.value = state.value = "";
    filter();
    search.focus();
  };
  filter();
}
let busy = false;
async function write(action, data) {
  if (busy) return;
  busy = true;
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
      show("Week unchanged.");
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
    location.assign("/");
  } catch (e) {
    $("#reset")?.close();
    show(e.message + " Check the latest receipt.");
  } finally {
    busy = false;
    all("button,input").forEach((b) => (b.disabled = false));
  }
}
if ($("#erase")) $("#erase").onclick = () => write("reset");
if ($("#import")) {
  const file = $("[type=file]"),
    drop = $(".drop");
  file.onchange = () => {
    const f = file.files[0];
    $("#filename").textContent = f
      ? f.name + " · " + Math.ceil(f.size / 1024) + " KB · Change"
      : "Choose one file";
    $("form .primary").disabled = !f;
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
