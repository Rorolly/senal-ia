"use strict";

const appliedView = "IA aplicada";
const appliedTypes = {
  skills: "Skills",
  mcp: "MCP",
  tools: "Herramientas y apps",
  libraries: "Librerías",
  examples: "Ejemplos de código",
};
const categories = ["Todo", "Noticias", "Modelos", "Proyectos emergentes", appliedView, "Investigación", "Seguridad"];
const localFocus = "Modelos abiertos e IA local";
const agentFocus = "Agentes y automatización";
const evalFocus = "Evaluaciones reproducibles";
const focusViews = ["APIs y precios", localFocus, agentFocus, evalFocus];
const subtitles = {
  Todo: "Noticias, modelos y proyectos que puedes llevar a la práctica.",
  Noticias: "Anuncios y cambios publicados por las fuentes que seguimos.",
  Modelos: "Lanzamientos, capacidades y condiciones de uso.",
  "Proyectos emergentes": "Repositorios y herramientas de IA que puedes explorar y reutilizar.",
  [appliedView]: "Repositorios para tareas concretas, con requisitos y ejemplos que puedes probar.",
  Investigación: "Artículos y resultados que puedes revisar y poner a prueba.",
  Seguridad: "Avisos y actualizaciones para proteger herramientas de IA.",
  Guardados: "Las fichas que guardaste en este navegador.",
  "APIs y precios": "Retiros de modelos, cambios en límites, tarifas y referencias para migrar.",
  [localFocus]: "Qué puedes ejecutar en tu equipo, qué memoria requiere y qué permite su licencia.",
  [agentFocus]: "Qué tareas puedes automatizar, qué integraciones tienes y cómo probarlas.",
  [evalFocus]: "Qué resultados puedes comprobar y qué código, datos o pasos necesitas.",
};
const classes = {
  Modelos: "modelos", "Proyectos emergentes": "proyectos",
  Investigación: "investigacion", Seguridad: "seguridad", [appliedView]: "aplicada",
};
const $ = (id) => document.getElementById(id);
const date = new Intl.DateTimeFormat("es", {day: "numeric", month: "short", year: "numeric", timeZone: "UTC"});
const clock = new Intl.DateTimeFormat("es", {hour: "2-digit", minute: "2-digit", timeZone: "UTC"});
const number = new Intl.NumberFormat("es");
const savedKey = "senal-ia-saved";
let data = {items: [], sources: []};
let saved = [];
try {
  const stored = JSON.parse(localStorage.getItem(savedKey) || "[]");
  if (Array.isArray(stored)) saved = stored.filter((item) => item && typeof item.url === "string");
} catch (error) {
  console.warn("Los guardados locales no están disponibles.", error);
}
const initialParams = new URLSearchParams(location.search);
let view = initialParams.get("seccion") === "ia-aplicada" ? appliedView : "Todo";
let filter = "Todo";
let specialty = view === appliedView ? initialParams.get("especialidad") || "" : "";
let appliedType = view === appliedView && Object.hasOwn(appliedTypes, initialParams.get("tipo")) ? initialParams.get("tipo") : "";
let limit = 8;
let loading = true;
let failed = false;
let fetching = false;
let localOnly = false;
let commercialOnly = false;

function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, (char) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  })[char]);
}

function normalized(value) {
  return String(value).normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
}

function tag(category) {
  return '<span class="tag ' + (classes[category] || "") + '">' + esc(category) + "</span>";
}

function formatDate(value) {
  return value ? date.format(new Date(value)) : "Fecha sin informar";
}

function githubStats(item) {
  const stats = item.github;
  if (!stats) return [];
  return [
    ["Publicado en GitHub", formatDate(stats.created)],
    ["Última actualización", formatDate(stats.pushed), "Fecha del último push en GitHub"],
    ["Estrellas", Number.isInteger(stats.stars) ? number.format(stats.stars) : "Sin datos"],
  ];
}

function factsMarkup(fields, classname) {
  if (!fields.length) return "";
  return '<dl class="' + classname + '">' + fields.map(([label, value, hint]) =>
    "<div><dt" + (hint ? ' title="' + esc(hint) + '"' : "") + ">" + esc(label) +
    "</dt><dd>" + esc(value) + "</dd></div>").join("") + "</dl>";
}

function shortBrief(item) {
  const summary = item.summary_es;
  if (!summary && item.latest_release?.summary_es) return item.latest_release.summary_es;
  if (item.release && !summary) {
    return "Todavía no hay un resumen en español de esta versión. Puedes consultar las notas de la etiqueta.";
  }
  if (item.category === "Proyectos emergentes" && !item.summary_source &&
      (!summary || normalized(summary).replace(/[.!]$/, "") === normalized(item.title).replace(/[.!]$/, ""))) {
    return "La fuente todavía no describe con suficiente detalle qué hace este proyecto.";
  }
  return summary || item.practical;
}

function savedItem(url) {
  return saved.some((item) => item.url === url);
}

function button(text, url, classname = "text-button") {
  return '<button type="button" class="' + classname + '" data-detail="' + esc(url) + '">' + text + "</button>";
}

function link(text, url, classname = "text-button") {
  return '<a class="' + classname + '" href="' + esc(url) + '" target="_blank" rel="noopener noreferrer">' + text + "</a>";
}

function originalLink(item, text, classname) {
  if (/^https?:\/\/news\.ycombinator\.com\/item(?:\?|$)/i.test(item.url)) return "";
  const label = item.release ? "Ver versión " + esc(item.release) + " ↑" :
    item.github ? "Ver repositorio ↑" : text;
  return link(label, item.url, classname);
}

function showHero(query) {
  const hero = $("hero");
  const options = data.items.filter((item) => item.category === "Modelos" && item.summary);
  const featured = options[0] || data.items.find((item) => item.category === "Noticias");
  hero.hidden = !(view === "Todo" && filter === "Todo" && !query && featured);
  if (hero.hidden) return;
  hero.innerHTML = '<div class="hero-content"><span class="hero-label">✦ Destacado</span><h2>' +
    esc(featured.title) + "</h2><p>" + esc(shortBrief(featured)) +
    '</p><div class="hero-action">' + button("Ver ficha <span aria-hidden='true'>→</span>", featured.url, "primary") +
    '<span class="hero-meta">' + esc(featured.source) + " · " + formatDate(featured.published) + "</span></div></div>";
}

function itemMarkup(item) {
  const meta = [item.specialty || item.source];
  if (item.published && (!item.github || item.release)) {
    meta.push(item.release ? "Versión publicada " + formatDate(item.published) : formatDate(item.published));
  }
  if (item.kind) meta.push(item.kind);
  if (item.latest_release) meta.push("Última versión " + item.latest_release.tag);
  if (item.theme) meta.push(item.theme);
  if (item.license) meta.push(item.license);
  const bookmark = savedItem(item.url);
  return '<article class="entry"><div class="entry-top"><div><div class="entry-meta">' +
    tag(item.category) + "<span>" + esc(meta.join(" · ")) + "</span></div><h3>" +
    button(esc(item.title), item.url, "item-title") + '</h3></div><button type="button" class="icon-button" data-save="' +
    esc(item.url) + '" aria-pressed="' + bookmark + '" aria-label="' + (bookmark ? "Quitar de guardados" : "Guardar ficha") +
    '"><span class="bookmark-shape" aria-hidden="true"></span></button></div>' +
    factsMarkup(githubStats(item), "github-stats") + "<p" +
    (item.summary_source_label || item.category === appliedView ? ' class="entry-documented"' : "") + ">" + esc(shortBrief(item)) +
    "</p>" + ((item.summary_es || item.summary_source_label) && item.practical ? '<p class="entry-practical"><strong>Para probar</strong> ' +
      esc(item.practical) + "</p>" : "") +
    '<div class="entry-actions">' + button(item.category === appliedView ? "Ver caso de uso →" : "Qué puedo hacer →", item.url) +
    originalLink(item, "Fuente original ↑") + "</div></article>";
}

function renderFacet(id, attribute, options, selected) {
  const controls = $(id);
  const signature = JSON.stringify(options);
  if (controls.dataset.options !== signature) {
    controls.dataset.options = signature;
    controls.innerHTML = options.map(([value, text, count]) => '<button type="button" class="filter" data-' +
      attribute + '="' + esc(value) + '">' + esc(text) +
      ' <span class="facet-count">' + count + "</span></button>").join("");
  }
  controls.querySelectorAll("button").forEach((button) => {
    button.setAttribute("aria-pressed", String(button.getAttribute("data-" + attribute) === selected));
  });
}

function matchesSpecialty(item, selected) {
  return !selected || item.specialty === selected || item.related_specialties?.includes(selected);
}

function updateAppliedFilters(active) {
  $("applied-toolbar").hidden = !active;
  if (!active) return;
  const catalogue = data.items.filter((item) => item.category === appliedView);
  const bySpecialty = catalogue.filter((item) => matchesSpecialty(item, specialty));
  const byType = catalogue.filter((item) => !appliedType || item.tool_types?.includes(appliedType));
  const types = Object.entries(appliedTypes).map(([value, label]) =>
    [value, label, bySpecialty.filter((item) => item.tool_types?.includes(value)).length]);
  const specialties = [...new Set(catalogue.flatMap((item) =>
    [item.specialty, ...(item.related_specialties || [])]).filter(Boolean))].map((value) =>
    [value, value, byType.filter((item) => matchesSpecialty(item, value)).length]);
  renderFacet("applied-types", "applied-type", [["", "Todos", bySpecialty.length], ...types], appliedType);
  renderFacet("applied-filters", "specialty", [["", "Todas", byType.length], ...specialties], specialty);
}

function updateAppliedUrl() {
  const url = new URL(location.href);
  if (view === appliedView) url.searchParams.set("seccion", "ia-aplicada");
  else url.searchParams.delete("seccion");
  if (view === appliedView && appliedType) url.searchParams.set("tipo", appliedType);
  else url.searchParams.delete("tipo");
  if (view === appliedView && specialty) url.searchParams.set("especialidad", specialty);
  else url.searchParams.delete("especialidad");
  if (url.href !== location.href) history.replaceState(null, "", url);
}

function updateStream() {
  const rawQuery = $("search").value.trim();
  const pastedGithub = rawQuery.match(/^https?:\/\/(?:www\.)?github\.com\/([^/?#]+\/[^/?#]+)/i);
  const query = normalized(pastedGithub ? pastedGithub[1] : rawQuery);
  const globalSearch = Boolean(query) && $("search-scope").value === "all";
  const category = view === "Todo" ? filter : view;
  const appliedActive = category === appliedView;
  const focusView = focusViews.includes(view);
  const modelView = view === localFocus || view === "Modelos" || view === "Proyectos emergentes" ||
    (view === "Todo" && ["Modelos", "Proyectos emergentes"].includes(filter));
  const current = new Map(data.items.map((item) => [item.url, item]));
  const records = view === "Guardados" && !globalSearch ? saved.map((item) => current.get(item.url) || item) : data.items;
  const items = records.filter((item) => {
    const corpus = [item.title, item.summary, item.summary_es, item.source, item.category, item.theme,
      item.license, item.kind, item.specialty, item.integrations, item.practical, item.starting_skill, item.sample,
      ...(item.extra_examples || []), ...(item.tool_types || []), ...(item.related_specialties || []), ...(item.focus || []),
      ...(item.affected || []), ...(item.topics || []), item.github?.repo, item.latest_release?.tag].join(" ");
    const inView = focusView ? (item.focus || []).includes(view) :
      category === "Todo" || view === "Guardados" || item.category === category ||
      (category === "Proyectos emergentes" && item.emerging);
    if (!globalSearch) {
      if (!inView || (view === "Todo" && category === "Todo" && !query && item.reference && !item.emerging)) return false;
      if (appliedActive && !matchesSpecialty(item, specialty)) return false;
      if (appliedActive && appliedType && !item.tool_types?.includes(appliedType)) return false;
      if (modelView && ((localOnly && !item.local) || (commercialOnly && !item.commercial))) return false;
    }
    return query.split(/\s+/).every((word) => normalized(corpus).includes(word));
  });
  const order = $("sort").value;
  if (globalSearch) {
    function rank(item) {
      const title = normalized(item.title);
      const slug = normalized(item.github?.repo || "");
      return title === query || slug === query || slug.split("/").at(-1) === query ? 2 :
        Number(title.includes(query) || slug.includes(query));
    }
    items.sort((a, b) => rank(b) - rank(a));
  } else if (appliedActive && specialty) {
    items.sort((a, b) => Number(b.specialty === specialty) - Number(a.specialty === specialty));
  } else if (!appliedActive) items.sort((a, b) => {
    if (order === "stars" && (a.stars ?? -1) !== (b.stars ?? -1)) return (b.stars ?? -1) - (a.stars ?? -1);
    if (focusView && Boolean(a.reference) !== Boolean(b.reference)) return a.reference ? -1 : 1;
    const key = order === "detected" ? "detected" : "published";
    return (b[key] || b.detected || "").localeCompare(a[key] || a.detected || "");
  });

  $("page-title").textContent = view === "Todo" ? "Panorama de IA" : view === "Seguridad" ? "Seguridad en IA" : view;
  $("page-subtitle").textContent = subtitles[view];
  $("breadcrumb").textContent = view === "Todo" ? "Panorama" : $("page-title").textContent;
  $("list-title").textContent = query ? (globalSearch ? "Resultados en todo el catálogo" : "Resultados en esta vista") : view === "Guardados" ? "Tus fichas" :
    appliedActive ? "Repositorios por especialidad" : "Últimas novedades";
  $("filters").hidden = view !== "Todo" || globalSearch;
  $("sort-control").hidden = appliedActive || globalSearch;
  $("applied-count").hidden = !appliedActive || globalSearch;
  $("applied-count").textContent = items.length + (items.length === 1 ? " repositorio" : " repositorios");
  updateAppliedFilters(appliedActive && !globalSearch);
  $("applied-criteria").hidden = !appliedActive || Boolean(query);
  $("search-tools").hidden = !query;
  $("github-search").href = "https://github.com/search?type=repositories&q=" + encodeURIComponent(query);
  $("model-filters").hidden = !modelView || globalSearch;
  $("filter-local").setAttribute("aria-pressed", String(localOnly));
  $("filter-commercial").setAttribute("aria-pressed", String(commercialOnly));
  $("filters").querySelectorAll("[data-filter]").forEach((control) => {
    control.setAttribute("aria-pressed", String(control.dataset.filter === filter));
  });
  document.querySelectorAll(".nav-button[data-view]").forEach((control) => {
    const selected = control.dataset.view === view;
    control.classList.toggle("selected", selected);
    if (selected) control.setAttribute("aria-current", "page");
    else control.removeAttribute("aria-current");
  });
  showHero(query);
  let empty = "No hay novedades para esta sección todavía.";
  if (loading) empty = "Consultando las fuentes…";
  else if (failed && !data.items.length && view !== "Guardados") empty = "No pudimos cargar las novedades. Volveremos a intentarlo en un momento.";
  else if (query) empty = "No encontramos fichas con esa búsqueda.";
  else if (appliedActive && (appliedType || specialty)) empty = "No hay repositorios para esta combinación. Prueba con otro tipo o especialidad.";
  else if (modelView && (localOnly || commercialOnly)) empty = "No hay fichas que cumplan los filtros seleccionados.";
  else if (view === "Guardados") empty = "Guarda una ficha para volver a ella desde aquí.";
  $("items").setAttribute("aria-busy", String(loading));
  $("items").innerHTML = items.length ? items.slice(0, limit).map(itemMarkup).join("") :
    '<p class="empty" role="status">' + esc(empty) + "</p>";
  $("more").hidden = items.length <= limit;
}

function updateRail() {
  const projects = data.items.filter((item) => item.category === "Proyectos emergentes" && !item.release && typeof item.stars === "number")
    .sort((a, b) => b.stars - a.stars).slice(0, 3);
  $("projects").innerHTML = projects.length ? projects.map((item) =>
    '<div class="project"><span class="project-icon" aria-hidden="true">⌘</span><div class="project-text">' +
    button(esc(item.title), item.url, "item-title project-title") + "<span>" +
    esc("★ " + number.format(item.stars) + (item.license ? " · " + item.license : "")) + "</span></div></div>"
  ).join("") : '<p class="empty">' + (loading ? "Consultando GitHub…" : "Esperando nuevos repositorios de GitHub.") + "</p>";
  const active = data.sources.filter((source) => source.success && !source.error).length;
  $("source-count").textContent = data.sources.length ? active + " / " + data.sources.length : "";
  $("sidebar-state").textContent = data.sources.length ? active + " fuentes activas" : "Conectando con las fuentes";
  document.querySelector(".sidebar-status .status-dot").classList.toggle("active", active > 0);
  const updates = data.sources.map((source) => source.success).filter(Boolean).sort();
  $("sync-time").textContent = updates.length ? "Actualizado " + clock.format(new Date(updates.at(-1))) + " UTC" : "";
  $("sources").innerHTML = data.sources.map((source) => {
    const state = source.error ? "Reintentando" : !source.success ? "Pendiente" : "Cada " + source.interval + " min";
    const color = source.error ? "error" : source.success ? "active" : "";
    return '<div class="source"><a class="source-title" href="' + esc(source.url) +
      '" target="_blank" rel="noopener noreferrer"><span class="status-dot ' + color + '"></span>' +
      esc(source.name) + '</a><span class="source-state">' + esc(state) + "</span></div>";
  }).join("");
}

function openDetail(item) {
  $("detail-category").innerHTML = tag(item.category) + (item.theme ? " " + tag(item.theme) : "");
  const focus = item.focus || [];
  const technical = githubStats(item);
  if (item.language) technical.push(["Lenguaje principal", item.language]);
  if (item.license_note) {
    technical.push(["Licencia", item.license_note]);
  } else if (item.source === "GitHub" || focus.includes(localFocus) || item.category === appliedView) {
    const scope = item.license_scope === "Repositorio" || item.source === "GitHub" ? "Licencia en GitHub" : "Licencia del modelo";
    technical.push([scope, item.license || "Por verificar"],
      ["Uso comercial", item.commercial ? "Permitido según la licencia declarada. Revisa sus condiciones." : "Por verificar"]);
  }
  if (focus.includes(localFocus)) {
    technical.push(["Ejecución local", item.local ? "Documentada" : "Por verificar"],
      ["Memoria", item.memory || "Sin requisito documentado en esta ficha"]);
  }
  const publication = item.published && (item.release ? "Versión publicada " + formatDate(item.published) :
    !item.github ? formatDate(item.published) : "");
  const note = [item.source, publication,
    item.detected && "Detectado " + formatDate(item.detected)].filter(Boolean).join(" · ");
  const evidence = [];
  if (item.affected?.length) evidence.push(["Modelos afectados", item.affected.join(", ")]);
  if (item.deadline) evidence.push(["Fecha de retiro indicada", formatDate(item.deadline)]);
  if (item.replacement) evidence.push(["Reemplazo recomendado", item.replacement]);
  if (item.requirements) evidence.push(["Qué necesitas", item.requirements]);
  if (item.starting_skill) evidence.push(["Skill para empezar", item.starting_skill]);
  if (focus.includes(agentFocus) || item.integrations || item.permissions) {
    evidence.push(["Integraciones", item.integrations || "Consulta la documentación del proyecto."],
      ["Permisos", item.permissions || "Por verificar según las integraciones que actives."]);
  }
  if (item.sample) evidence.push([item.category === appliedView ? "Ejemplo para probar" : "Prueba con datos de ejemplo", item.sample]);
  if (item.extra_examples?.length) evidence.push(["Más casos de uso", item.extra_examples]);
  if (item.output) evidence.push(["Qué puedes obtener", item.output]);
  if (item.result) evidence.push(["Resultado de la prueba", item.result]);
  if (item.latest_release) {
    const latest = item.latest_release;
    const label = "Última versión · " + latest.tag + (latest.published ? " · " + formatDate(latest.published) : "");
    if (latest.summary_es) evidence.push([label, latest.summary_es]);
    else technical.push(["Última versión", latest.tag]);
  }
  const fields = factsMarkup(technical, "project-data");
  const evidenceHtml = evidence.length ? '<div class="detail-evidence">' + evidence.map(([heading, value]) =>
    "<h3>" + esc(heading) + "</h3>" + (Array.isArray(value) ?
      "<ul>" + value.map((text) => "<li>" + esc(text) + "</li>").join("") + "</ul>" :
      "<p>" + esc(value) + "</p>")).join("") + "</div>" : "";
  const resources = (item.resources || []).map((resource) => link(esc(resource.label) + " ↑", resource.url)).join("");
  const latestLink = item.latest_release ? link("Ver última versión " + esc(item.latest_release.tag) + " ↑", item.latest_release.url) : "";
  const evidenceLink = item.summary_source && item.summary_source !== item.url ?
    link(esc(item.summary_source_label || "Texto consultado") + " ↑", item.summary_source) : "";
  const original = item.summary ? '<details class="detail-original"><summary>Ver descripción original</summary><p>' +
    esc(item.summary) + "</p></details>" : "";
  $("detail-content").innerHTML = '<h2 id="detail-title">' + esc(item.title) + '</h2><p class="dialog-meta">' +
    esc(note) + "</p>" + fields +
    (item.github?.fetched ? '<p class="dialog-meta">Datos de GitHub consultados el ' + esc(formatDate(item.github.fetched)) +
      ". La actualización corresponde al último push de código.</p>" : "") +
    "<h3>Resumen en español</h3><p>" + esc(shortBrief(item)) + "</p>" +
    (item.category === appliedView ? "" : "<h3>Qué puedes comprobar</h3><p>" + esc(item.practical) + "</p>") + evidenceHtml +
    '<div class="dialog-actions">' + originalLink(item, "Abrir fuente original ↑", "primary") + latestLink + evidenceLink + resources + "</div>" +
    (item.summary_source_label ? '<p class="dialog-meta translation-note">Fuente del resumen · ' + esc(item.summary_source_label) + "</p>" :
      item.translated ? '<p class="dialog-meta translation-note">Resumen traducido automáticamente de la fuente.</p>' : "") + original;
  if (!$("detail").open) $("detail").showModal();
}

function findItem(url) {
  return data.items.find((item) => item.url === url) || saved.find((item) => item.url === url);
}

async function refresh() {
  if (fetching) return;
  fetching = true;
  try {
    const response = await fetch("/api/feed");
    if (!response.ok) throw new Error("No se pudo obtener el feed");
    const next = await response.json();
    const changed = JSON.stringify(next) !== JSON.stringify(data) || failed;
    data = next;
    const byRepo = new Map(data.items
      .filter((item) => item.github && (item.category === appliedView || item.category === "Proyectos emergentes"))
      .map((item) => [item.github.repo.toLowerCase(), item]));
    const migrated = new Map();
    for (const entry of saved) {
      const oldTag = entry.url.match(/^https?:\/\/github\.com\/([^/]+\/[^/]+)\/releases\/tag\//i);
      const replacement = oldTag && byRepo.get(oldTag[1].toLowerCase());
      const item = replacement || entry;
      migrated.set(item.url, item);
    }
    if (JSON.stringify(saved.map((item) => item.url)) !== JSON.stringify([...migrated.keys()])) {
      saved = [...migrated.values()];
      try { localStorage.setItem(savedKey, JSON.stringify(saved)); } catch { /* This visit still remembers the selection. */ }
    }
    failed = false;
    loading = !data.items.length && data.sources.some((source) => !source.checked);
    if (changed) {
      updateStream();
      updateRail();
    }
  } catch (error) {
    failed = true;
    loading = false;
    updateStream();
  } finally {
    fetching = false;
  }
}

$("filters").innerHTML = categories.map((category) =>
  '<button type="button" class="filter" data-filter="' + esc(category) + '">' + esc(category === "Todo" ? "Todo" : category) + "</button>"
).join("");

document.addEventListener("click", (event) => {
  const control = event.target.closest("button");
  if (!control) return;
  const {view: targetView, filter: targetFilter, specialty: selectedSpecialty, appliedType: selectedType, detail, save} = control.dataset;
  if (targetView) {
    view = targetView;
    filter = "Todo";
    specialty = "";
    appliedType = "";
    limit = 8;
    localOnly = commercialOnly = false;
    updateAppliedUrl();
    $("search").value = "";
    updateStream();
    window.scrollTo(0, 0);
  } else if (targetFilter) {
    filter = targetFilter;
    specialty = "";
    appliedType = "";
    limit = 8;
    localOnly = commercialOnly = false;
    updateStream();
    $("filters").querySelector('[aria-pressed="true"]').focus({preventScroll: true});
  } else if (selectedSpecialty !== undefined) {
    specialty = selectedSpecialty;
    limit = 8;
    updateAppliedUrl();
    updateStream();
  } else if (selectedType !== undefined) {
    appliedType = selectedType;
    limit = 8;
    updateAppliedUrl();
    updateStream();
  } else if (detail) {
    const item = findItem(detail);
    if (item) openDetail(item);
  } else if (save) {
    const item = findItem(save);
    if (!item) return;
    saved = savedItem(save) ? saved.filter((entry) => entry.url !== save) : [item, ...saved];
    try {
      localStorage.setItem(savedKey, JSON.stringify(saved));
    } catch (error) {
      console.warn("No se pudieron guardar los cambios para la próxima visita.", error);
    }
    updateStream();
    const replacement = [...document.querySelectorAll("[data-save]")].find((entry) => entry.dataset.save === save);
    replacement?.focus({preventScroll: true});
  }
});

$("search").addEventListener("input", () => { limit = 8; updateStream(); });
$("search-form").addEventListener("submit", (event) => {
  event.preventDefault();
  $("search").focus();
  updateStream();
});
$("search-scope").addEventListener("change", () => { limit = 8; updateStream(); });
if (initialParams.has("q")) $("search").value = initialParams.get("q").slice(0, 200);
$("filter-local").addEventListener("click", () => { localOnly = !localOnly; limit = 8; updateStream(); });
$("filter-commercial").addEventListener("click", () => { commercialOnly = !commercialOnly; limit = 8; updateStream(); });
$("sort").addEventListener("change", () => { limit = 8; updateStream(); });
$("more").addEventListener("click", () => { limit += 8; updateStream(); });
$("close-detail").addEventListener("click", () => $("detail").close());
document.addEventListener("keydown", (event) => {
  if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k" && !$("detail").open) {
    event.preventDefault();
    $("search").focus();
  }
});

updateStream();
updateRail();
refresh();
window.setInterval(refresh, 30_000);
window.setTimeout(refresh, 3000);
