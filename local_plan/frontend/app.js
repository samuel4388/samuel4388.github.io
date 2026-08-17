const state = { plan: null, view: "overview" };

const $ = (selector) => document.querySelector(selector);
const $$ = (selector) => [...document.querySelectorAll(selector)];
const escapeHtml = (value = "") => String(value)
  .replaceAll("&", "&amp;").replaceAll("<", "&lt;")
  .replaceAll(">", "&gt;").replaceAll('"', "&quot;").replaceAll("'", "&#039;");

async function api(path, options = {}) {
  const response = await fetch(path, {
    ...options,
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
  });
  const body = await response.json();
  if (!response.ok) throw new Error(body.error || "요청을 처리하지 못했습니다.");
  return body;
}

async function loadPlan() {
  const { plan } = await api("/api/plan");
  state.plan = plan;
  renderAll();
}

function labelFor(group, id) {
  return state.plan.settings[group].find((item) => item.id === id)?.label || id;
}

function areaFor(id) {
  return state.plan.areas.find((area) => area.id === id);
}

function formatDate(date) {
  if (!date) return "";
  return new Intl.DateTimeFormat("ko-KR", { year: "numeric", month: "short", day: "numeric" })
    .format(new Date(`${date}T00:00:00`));
}

function targetLabel(target) {
  if (!target) return "목표 시점 미정";
  if (target.kind === "date") return target.label || formatDate(target.date);
  if (target.kind === "range") return target.label || `${formatDate(target.start)} – ${formatDate(target.end)}`;
  return target.label;
}

function renderAll() {
  const { meta, areas, settings } = state.plan;
  $("#plan-title").textContent = meta.title;
  $("#plan-description").textContent = meta.description || "";
  $("#updated-at").textContent = `마지막 저장 ${new Intl.DateTimeFormat("ko-KR", { dateStyle: "medium", timeStyle: "short" }).format(new Date(meta.updated_at))}`;
  fillSelect($("#area-filter"), areas, true);
  fillSelect($("#status-filter"), settings.statuses, true);
  fillSelect($("#area-id"), areas);
  fillSelect($("#status"), settings.statuses);
  fillSelect($("#priority"), settings.priorities);
  renderSummary();
  renderOverview();
  renderTimeline();
  renderPlanDocument();
  renderEditView();
  setView(viewFromHash(), false);
}

function fillSelect(select, items, preserveAll = false) {
  const old = select.value;
  const prefix = preserveAll ? '<option value="all">전체</option>' : "";
  select.innerHTML = prefix + items.map((item) => `<option value="${escapeHtml(item.id)}">${escapeHtml(item.name || item.label)}</option>`).join("");
  if ([...select.options].some((option) => option.value === old)) select.value = old;
}

function renderSummary() {
  const projects = state.plan.projects;
  const active = projects.filter((item) => item.status === "active").length;
  const high = projects.filter((item) => item.priority === "high" && item.status !== "completed").length;
  const dated = projects.filter((item) => item.target).length;
  $("#summary-grid").innerHTML = [
    summaryCard("전체 계획", projects.length, `${state.plan.areas.length}개 영역`, true),
    summaryCard("진행 중", active, "지금 움직이는 계획"),
    summaryCard("중요도 높음", high, "완료되지 않은 항목"),
    summaryCard("목표 시점 있음", dated, "Timeline에 표시"),
  ].join("");
}

function summaryCard(label, value, note, featured = false) {
  return `<div class="summary-card ${featured ? "featured" : ""}"><span class="summary-label">${label}</span><strong class="summary-value">${value}</strong><p class="summary-note">${note}</p></div>`;
}

function filteredProjects() {
  const area = $("#area-filter").value;
  const status = $("#status-filter").value;
  const query = $("#search-input").value.trim().toLowerCase();
  return state.plan.projects.filter((project) => {
    const searchable = `${project.name} ${project.summary || ""} ${project.next_action || ""}`.toLowerCase();
    return (area === "all" || project.area_id === area)
      && (status === "all" || project.status === status)
      && (!query || searchable.includes(query));
  });
}

function renderOverview() {
  const projects = filteredProjects();
  const sections = state.plan.areas.map((area) => {
    const items = projects.filter((project) => project.area_id === area.id);
    if (!items.length) return "";
    return `<section class="area-section">
      <div class="area-heading"><div><h2>${escapeHtml(area.name)}</h2><p>${escapeHtml(area.description || "")}</p></div><span class="area-count">${items.length}개 계획</span></div>
      <div class="project-grid">${items.map(projectCard).join("")}</div>
    </section>`;
  }).join("");
  $("#overview-content").innerHTML = sections || '<div class="empty-state">조건에 맞는 계획이 없습니다.</div>';
}

function projectCard(project) {
  const milestones = project.milestones || [];
  const milestoneHtml = milestones.length ? `<ul class="milestones">${milestones.slice(0, 3).map((item) => `<li class="${item.status === "completed" ? "completed" : ""}">${escapeHtml(item.name)}${item.date ? ` · ${escapeHtml(formatDate(item.date))}` : ""}</li>`).join("")}</ul>` : "";
  return `<article class="project-card">
    <div class="card-top">
      <div class="badges"><span class="badge status-${escapeHtml(project.status)}">${escapeHtml(labelFor("statuses", project.status))}</span><span class="badge priority-${escapeHtml(project.priority)}">중요도 ${escapeHtml(labelFor("priorities", project.priority))}</span></div>
    </div>
    <h3 class="card-title">${escapeHtml(project.name)}</h3>
    <p class="card-summary">${escapeHtml(project.summary || "설명이 없습니다.")}</p>
    <div class="target-line">${escapeHtml(targetLabel(project.target))}</div>
    ${milestoneHtml}
    <div class="next-action"><span>NEXT ACTION</span><p>${escapeHtml(project.next_action || "다음 행동 미정")}</p></div>
  </article>`;
}

function timelineSortKey(project) {
  const target = project.target;
  if (!target) return "9999-99-99";
  if (target.kind === "date") return target.date;
  if (target.kind === "range") return target.start;
  return "9998-99-99";
}

function renderTimeline() {
  const dated = state.plan.projects.filter((item) => item.target && item.target.kind !== "text").sort((a, b) => timelineSortKey(a).localeCompare(timelineSortKey(b)));
  const approximate = state.plan.projects.filter((item) => item.target?.kind === "text");
  const timeline = dated.length ? `<div class="timeline">${dated.map((project) => `<div class="timeline-group"><div class="timeline-date">${escapeHtml(project.target.kind === "date" ? formatDate(project.target.date) : formatDate(project.target.start))}</div><div class="timeline-card"><div class="badges"><span class="badge">${escapeHtml(areaFor(project.area_id)?.name || "")}</span><span class="badge status-${escapeHtml(project.status)}">${escapeHtml(labelFor("statuses", project.status))}</span></div><h3>${escapeHtml(project.name)}</h3><p>${escapeHtml(targetLabel(project.target))}${project.next_action ? ` · 다음: ${escapeHtml(project.next_action)}` : ""}</p></div></div>`).join("")}</div>` : '<div class="empty-state">날짜가 정해진 계획이 없습니다.</div>';
  const rough = approximate.length ? `<section class="approximate"><p class="eyebrow">APPROXIMATE</p><h2>대략적인 시점</h2><div class="approximate-grid">${approximate.map((project) => `<article class="approximate-card"><small>${escapeHtml(project.target.label)}</small><h3>${escapeHtml(project.name)}</h3></article>`).join("")}</div></section>` : "";
  $("#timeline-content").innerHTML = timeline + rough;
}

function renderPlanDocument() {
  const projects = state.plan.projects;
  const active = projects.filter((item) => item.status === "active").length;
  const completed = projects.filter((item) => item.status === "completed").length;
  const high = projects.filter((item) => item.priority === "high" && item.status !== "completed").length;
  const toc = state.plan.areas.map((area) => {
    const count = projects.filter((project) => project.area_id === area.id).length;
    return `<a href="#area-${escapeHtml(area.id)}"><span>${escapeHtml(area.name)}</span><small>${count}개 계획</small></a>`;
  }).join("");
  const areas = state.plan.areas.map((area) => {
    const areaProjects = projects.filter((project) => project.area_id === area.id);
    const body = areaProjects.length
      ? areaProjects.map(documentProject).join("")
      : '<p class="document-empty">현재 등록된 계획이 없습니다.</p>';
    return `<section id="area-${escapeHtml(area.id)}" class="document-area">
      <header><p class="eyebrow">AREA</p><h2>${escapeHtml(area.name)}</h2><p>${escapeHtml(area.description || "")}</p></header>
      ${body}
    </section>`;
  }).join("");
  $("#document-content").innerHTML = `<article class="plan-document">
    <header class="document-cover">
      <p class="eyebrow">MASTER PLAN DOCUMENT</p>
      <h2>${escapeHtml(state.plan.meta.title)}</h2>
      <p>${escapeHtml(state.plan.meta.description || "")}</p>
    </header>
    <section class="document-overview" aria-labelledby="document-overview-title">
      <h3 id="document-overview-title">전체 현황</h3>
      <p>현재 ${state.plan.areas.length}개 영역에서 ${projects.length}개의 중장기 계획을 관리하고 있습니다. 진행 중인 계획은 ${active}개, 완료된 계획은 ${completed}개이며, 완료되지 않은 중요도 높은 계획은 ${high}개입니다.</p>
    </section>
    <nav class="document-toc" aria-label="계획 문서 목차"><p>영역별 바로가기</p>${toc}</nav>
    ${areas}
  </article>`;
}

function documentProject(project) {
  const dependencies = (project.dependencies || [])
    .map((id) => state.plan.projects.find((item) => item.id === id))
    .filter(Boolean);
  const dependencyHtml = dependencies.length
    ? dependencies.map((item) => `<a href="#project-${escapeHtml(item.id)}">${escapeHtml(item.name)}</a>`).join(", ")
    : "없음";
  const milestones = project.milestones || [];
  const milestoneHtml = milestones.length
    ? `<ol class="document-milestones">${milestones.map((item) => `<li class="${item.status === "completed" ? "completed" : ""}"><span>${escapeHtml(item.name)}</span>${item.date ? `<time datetime="${escapeHtml(item.date)}">${escapeHtml(formatDate(item.date))}</time>` : ""}</li>`).join("")}</ol>`
    : '<p class="document-empty">등록된 milestone이 없습니다.</p>';
  return `<section id="project-${escapeHtml(project.id)}" class="document-project">
    <header>
      <div class="badges"><span class="badge status-${escapeHtml(project.status)}">${escapeHtml(labelFor("statuses", project.status))}</span><span class="badge priority-${escapeHtml(project.priority)}">중요도 ${escapeHtml(labelFor("priorities", project.priority))}</span></div>
      <h3>${escapeHtml(project.name)}</h3>
    </header>
    <p class="document-summary">${escapeHtml(project.summary || "아직 설명이 정해지지 않았습니다.")}</p>
    <div class="document-focus">
      <div><span>목표 시점</span><strong>${escapeHtml(targetLabel(project.target))}</strong></div>
      <div><span>다음 행동</span><strong>${escapeHtml(project.next_action || "다음 행동 미정")}</strong></div>
    </div>
    <div class="document-details">
      <div><h4>Milestone</h4>${milestoneHtml}</div>
      <div><h4>의존관계</h4><p>${dependencyHtml}</p></div>
    </div>
    <a class="back-to-toc" href="#document-content">문서 처음으로</a>
  </section>`;
}

function renderEditView() {
  $("#edit-content").innerHTML = state.plan.projects.length
    ? state.plan.projects.map((project) => `<article class="edit-row">
      <div>
        <div class="badges"><span class="badge">${escapeHtml(areaFor(project.area_id)?.name || "")}</span><span class="badge status-${escapeHtml(project.status)}">${escapeHtml(labelFor("statuses", project.status))}</span><span class="badge priority-${escapeHtml(project.priority)}">중요도 ${escapeHtml(labelFor("priorities", project.priority))}</span></div>
        <h3>${escapeHtml(project.name)}</h3>
        <p>${escapeHtml(targetLabel(project.target))} · ${escapeHtml(project.next_action || "다음 행동 미정")}</p>
      </div>
      <div class="card-menu"><button class="card-button edit-project" data-id="${escapeHtml(project.id)}" type="button">수정</button><button class="card-button danger delete-project" data-id="${escapeHtml(project.id)}" type="button">삭제</button></div>
    </article>`).join("")
    : '<div class="empty-state">등록된 계획이 없습니다.</div>';
}

function viewFromHash() {
  const hash = window.location.hash.replace("#", "");
  if (hash.startsWith("area-") || hash.startsWith("project-") || hash === "document-content") return "document";
  const view = hash.replace("view-", "");
  return ["overview", "timeline", "document", "edit"].includes(view) ? view : "overview";
}

function setView(view, updateHash = true, scrollToTop = true) {
  state.view = view;
  $$(".view-tab").forEach((item) => {
    const active = item.dataset.view === view;
    item.classList.toggle("active", active);
    item.setAttribute("aria-selected", String(active));
  });
  $$(".view-panel").forEach((panel) => panel.classList.toggle("hidden", panel.id !== `${view}-view`));
  if (updateHash) history.replaceState(null, "", view === "overview" ? window.location.pathname : `#view-${view}`);
  if (scrollToTop) window.scrollTo({ top: 0, behavior: "auto" });
}

function openDialog(project = null) {
  $("#project-form").reset();
  $("#project-id").value = project?.id || "";
  $("#dialog-title").textContent = project ? "계획 수정" : "계획 추가";
  $("#name").value = project?.name || "";
  $("#area-id").value = project?.area_id || state.plan.areas[0]?.id || "";
  $("#status").value = project?.status || "planned";
  $("#priority").value = project?.priority || "medium";
  $("#summary").value = project?.summary || "";
  $("#next-action").value = project?.next_action || "";
  $("#target-kind").value = project?.target?.kind || "";
  renderTargetFields(project?.target || null);
  $("#milestones").value = (project?.milestones || []).map((item) => `${item.status === "completed" ? "[완료] " : ""}${item.name}${item.date ? ` | ${item.date}` : ""}`).join("\n");
  renderDependencies(project);
  $("#form-error").textContent = "";
  $("#project-dialog").showModal();
  $("#name").focus();
}

function renderTargetFields(target = null) {
  const kind = $("#target-kind").value;
  let html = "";
  if (kind === "date") html = `<label>목표 날짜<input id="target-date" type="date" required value="${escapeHtml(target?.date || "")}"></label><label>표시 이름 (선택)<input id="target-label" maxlength="80" value="${escapeHtml(target?.label || "")}" placeholder="예: 최종 제출"></label>`;
  if (kind === "range") html = `<label>시작일<input id="target-start" type="date" required value="${escapeHtml(target?.start || "")}"></label><label>종료일<input id="target-end" type="date" required value="${escapeHtml(target?.end || "")}"></label><label>표시 이름 (선택)<input id="target-label" maxlength="80" value="${escapeHtml(target?.label || "")}" placeholder="예: 2026년 가을"></label>`;
  if (kind === "text") html = `<label>대략적인 시점<input id="target-label" required maxlength="80" value="${escapeHtml(target?.label || "")}" placeholder="예: 2027년 상반기"></label>`;
  $("#target-fields").innerHTML = html;
}

function renderDependencies(project) {
  const selected = new Set(project?.dependencies || []);
  const choices = state.plan.projects.filter((item) => item.id !== project?.id);
  $("#dependency-list").innerHTML = choices.length ? choices.map((item) => `<label><input type="checkbox" value="${escapeHtml(item.id)}" ${selected.has(item.id) ? "checked" : ""}>${escapeHtml(item.name)}</label>`).join("") : '<span class="summary-note">선택할 다른 계획이 없습니다.</span>';
}

function parseMilestones(text) {
  return text.split("\n").map((line) => line.trim()).filter(Boolean).map((line) => {
    const completed = line.startsWith("[완료]");
    const cleaned = completed ? line.slice(4).trim() : line;
    const [name, date] = cleaned.split("|").map((part) => part.trim());
    return { name, ...(date ? { date } : {}), status: completed ? "completed" : "planned" };
  });
}

function formPayload() {
  const kind = $("#target-kind").value;
  let target = null;
  if (kind === "date") target = { kind, date: $("#target-date").value, ...($("#target-label").value.trim() ? { label: $("#target-label").value.trim() } : {}) };
  if (kind === "range") target = { kind, start: $("#target-start").value, end: $("#target-end").value, ...($("#target-label").value.trim() ? { label: $("#target-label").value.trim() } : {}) };
  if (kind === "text") target = { kind, label: $("#target-label").value.trim() };
  return {
    name: $("#name").value.trim(), area_id: $("#area-id").value,
    status: $("#status").value, priority: $("#priority").value,
    summary: $("#summary").value.trim(), next_action: $("#next-action").value.trim(),
    ...(target ? { target } : {}), milestones: parseMilestones($("#milestones").value),
    dependencies: $$("#dependency-list input:checked").map((input) => input.value),
  };
}

async function saveProject(event) {
  event.preventDefault();
  const id = $("#project-id").value;
  try {
    await api(id ? `/api/projects/${encodeURIComponent(id)}` : "/api/projects", { method: id ? "PUT" : "POST", body: JSON.stringify(formPayload()) });
    $("#project-dialog").close();
    await loadPlan();
    toast(id ? "계획을 수정했습니다." : "계획을 추가했습니다.");
  } catch (error) {
    $("#form-error").textContent = error.message;
  }
}

async function deleteProject(id) {
  const project = state.plan.projects.find((item) => item.id === id);
  if (!project || !confirm(`“${project.name}”을(를) 삭제할까요? 이 작업은 되돌릴 수 없습니다.`)) return;
  try {
    await api(`/api/projects/${encodeURIComponent(id)}`, { method: "DELETE" });
    await loadPlan();
    toast("계획을 삭제했습니다.");
  } catch (error) { toast(error.message); }
}

let toastTimer;
function toast(message) {
  const element = $("#toast");
  element.textContent = message;
  element.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => element.classList.remove("show"), 2600);
}

document.addEventListener("click", (event) => {
  const tab = event.target.closest(".view-tab");
  if (tab) setView(tab.dataset.view);
  const edit = event.target.closest(".edit-project");
  if (edit) openDialog(state.plan.projects.find((item) => item.id === edit.dataset.id));
  const remove = event.target.closest(".delete-project");
  if (remove) deleteProject(remove.dataset.id);
});

$("#add-project").addEventListener("click", () => openDialog());
$("#close-dialog").addEventListener("click", () => $("#project-dialog").close());
$("#cancel-dialog").addEventListener("click", () => $("#project-dialog").close());
$("#target-kind").addEventListener("change", () => renderTargetFields());
$("#project-form").addEventListener("submit", saveProject);
[$("#area-filter"), $("#status-filter"), $("#search-input")].forEach((element) => element.addEventListener("input", renderOverview));
$("#project-dialog").addEventListener("click", (event) => { if (event.target === $("#project-dialog")) $("#project-dialog").close(); });
window.addEventListener("hashchange", () => { if (state.plan) setView(viewFromHash(), false, false); });

loadPlan().catch((error) => {
  $("#overview-content").innerHTML = `<div class="empty-state">데이터를 불러오지 못했습니다: ${escapeHtml(error.message)}</div>`;
});

