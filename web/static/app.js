"use strict";

const DAY_ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];
const DAY_SHORT = { Monday: "Mon", Tuesday: "Tue", Wednesday: "Wed", Thursday: "Thu", Friday: "Fri", Saturday: "Sat", Sunday: "Sun" };

const GRID_START = 8 * 60;
const GRID_END = 20 * 60;
const PX_PER_MIN = 1.15;

const PALETTE = [
  { bg: "#dbeafe", border: "#93c5fd", accent: "#1d4ed8" },
  { bg: "#cffafe", border: "#67e8f9", accent: "#0e7490" },
  { bg: "#fef3c7", border: "#fcd34d", accent: "#a16207" },
  { bg: "#fce7f3", border: "#f9a8d4", accent: "#be185d" },
  { bg: "#dcfce7", border: "#86efac", accent: "#15803d" },
  { bg: "#ffedd5", border: "#fdba74", accent: "#c2410c" },
  { bg: "#ede9fe", border: "#c4b5fd", accent: "#6d28d9" },
];

const FIELDS = ["code", "name", "teacher", "room", "time"];

const state = {
  courses: [],
  algorithms: [],
  result: null,
  busy: false,
};

const $ = (id) => document.getElementById(id);

function colorFor(code) {
  let hash = 0;
  const text = String(code || "");
  for (let i = 0; i < text.length; i += 1) {
    hash = (hash * 31 + text.charCodeAt(i)) % 9973;
  }
  return PALETTE[hash % PALETTE.length];
}

function formatTime(minutes) {
  const hours = Math.floor(minutes / 60);
  const mins = minutes % 60;
  return `${String(hours).padStart(2, "0")}:${String(mins).padStart(2, "0")}`;
}

function timeToMinutes(value) {
  const [hours, mins] = String(value).split(":").map(Number);
  return hours * 60 + mins;
}

let toastTimer = null;
function toast(message, kind = "info") {
  const el = $("toast");
  el.textContent = message;
  el.className = kind === "error" ? "toast error" : "toast";
  el.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { el.hidden = true; }, 4200);
}

async function api(path, options = {}) {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });

  let body = null;
  try { body = await response.json(); } catch (error) { /* empty response is fine */ }

  if (!response.ok) {
    let message = body && body.detail;
    if (Array.isArray(message)) {
      const error = new Error("Please check the values you entered.");
      error.fields = {};
      for (const item of message) {
        const field = Array.isArray(item.loc) ? item.loc[item.loc.length - 1] : "";
        if (field && FIELDS.includes(field)) {
          error.fields[field] = item.msg;
        } else {
          error.fields.form = item.msg;
        }
      }
      throw error;
    }
    throw new Error(message || `Request failed (${response.status})`);
  }
  return body;
}

/* ---------------- Form validation ---------------- */

function fieldErrorEl(name) {
  return document.querySelector(`[data-error-for="${name}"]`);
}

function setFieldError(name, message) {
  const el = fieldErrorEl(name);
  const input = $("course-form").elements[name];
  if (!el || !input) return;
  if (message) {
    el.textContent = message;
    el.hidden = false;
    input.setAttribute("aria-invalid", "true");
  } else {
    el.textContent = "";
    el.hidden = true;
    input.removeAttribute("aria-invalid");
  }
}

function clearFieldErrors() {
  for (const name of FIELDS) setFieldError(name, "");
  showFormError("");
}

const LABELS = {
  code: "Course code",
  name: "Course name",
  teacher: "Teacher",
  room: "Room",
  time: "Start time",
};

function validateCourse(data) {
  const errors = {};
  for (const name of ["code", "name", "teacher", "room"]) {
    if (!String(data[name] || "").trim()) {
      errors[name] = `${LABELS[name]} is required.`;
    }
  }
  if (!data.time) {
    errors.time = "Start time is required.";
  } else {
    const minutes = timeToMinutes(data.time);
    if (Number.isNaN(minutes) || minutes < 8 * 60 || minutes >= 20 * 60) {
      errors.time = "Use a start time between 08:00 and 20:00.";
    } else if (minutes + Number(data.duration) > 20 * 60) {
      errors.time = "This class would end after 20:00. Choose an earlier start or a shorter duration.";
    }
  }
  return errors;
}

function showFormError(message) {
  const el = $("form-error");
  if (!message) {
    el.hidden = true;
    el.textContent = "";
    return;
  }
  el.textContent = message;
  el.hidden = false;
}

/* ---------------- Course list ---------------- */

function renderCourses() {
  const list = $("course-list");
  const empty = $("list-empty");
  list.replaceChildren();
  $("course-count").textContent = String(state.courses.length);

  empty.hidden = state.courses.length > 0;
  list.hidden = state.courses.length === 0;

  for (const course of state.courses) {
    const color = colorFor(course.code);
    const item = document.createElement("li");
    item.className = "course-item";
    item.style.setProperty("--course-color", color.accent);

    const top = document.createElement("div");
    top.className = "ci-top";

    const code = document.createElement("span");
    code.className = "course-code";
    code.textContent = course.code;

    const name = document.createElement("span");
    name.className = "course-name";
    name.textContent = course.name;
    name.title = course.name;

    top.append(code, name);

    const meta = document.createElement("span");
    meta.className = "course-meta";
    const chip = document.createElement("span");
    chip.className = "day-chip";
    chip.textContent = DAY_SHORT[course.day] || course.day;
    meta.append(
      chip,
      document.createTextNode(
        ` ${course.time}–${formatTime(timeToMinutes(course.time) + course.duration)} · ${course.teacher} · ${course.room}`
      )
    );

    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "remove-course";
    remove.innerHTML = "&times;";
    remove.title = `Remove ${course.code}`;
    remove.setAttribute("aria-label", `Remove ${course.code} ${course.name}`);
    remove.addEventListener("click", () => removeCourse(course));

    item.append(top, meta, remove);
    list.append(item);
  }
}

async function removeCourse(course) {
  try {
    const data = await api(`/api/courses/${encodeURIComponent(course.id)}`, { method: "DELETE" });
    state.courses = data.courses;
    renderCourses();
    resetResult("Courses changed. Generate again to refresh the timetable.");
    toast(`${course.code} removed`);
  } catch (error) {
    toast(error.message, "error");
  }
}

/* ---------------- Add course ---------------- */

async function addCourse(event) {
  event.preventDefault();
  clearFieldErrors();

  const form = $("course-form");
  const data = Object.fromEntries(new FormData(form).entries());
  data.duration = Number(data.duration);

  const errors = validateCourse(data);
  const names = Object.keys(errors);
  if (names.length) {
    for (const name of names) setFieldError(name, errors[name]);
    const first = form.elements[names[0]];
    if (first) first.focus();
    return;
  }

  const button = $("add-course");
  button.disabled = true;
  button.textContent = "Adding…";

  try {
    const payload = await api("/api/courses", { method: "POST", body: JSON.stringify(data) });
    state.courses = payload.courses;
    renderCourses();
    resetResult("Course added. Generate again to include it.");
    toast(`${data.code} added to ${data.day}`);

    form.elements.code.value = "";
    form.elements.name.value = "";
    form.elements.teacher.value = "";
    form.elements.room.value = "";
    form.elements.code.focus();
  } catch (error) {
    if (error.fields) {
      for (const [name, message] of Object.entries(error.fields)) {
        if (name === "form") showFormError(message);
        else setFieldError(name, message);
      }
      const first = FIELDS.find((name) => error.fields[name]);
      if (first) form.elements[first].focus();
    } else {
      showFormError(error.message);
    }
  } finally {
    button.disabled = false;
    button.textContent = "Add course";
  }
}

/* ---------------- Timetable ---------------- */

function resetResult(message) {
  state.result = null;
  $("download").disabled = true;
  $("generated-at").textContent = "Not generated yet";
  updateStats(null);
  $("scroll-hint").hidden = true;
  $("issues").hidden = true;
  const container = $("timetable-grid");
  container.replaceChildren();
  const note = document.createElement("p");
  note.className = "empty-state";
  note.textContent = message || "Press Generate timetable to build the week.";
  container.append(note);
}

function updateStats(result) {
  const stats = result ? result.stats : null;
  $("stat-placed").textContent = stats ? `${stats.courses_placed}/${stats.courses_total}` : "0";
  $("stat-clashes").textContent = stats ? stats.clash_count : "0";
  $("stat-left").textContent = stats ? stats.courses_left_out : "0";
  $("stat-days").textContent = stats ? stats.days_used : "0";

  const clashStat = $("stat-clashes").closest(".stat");
  clashStat.classList.toggle("has-clashes", Boolean(stats && stats.clash_count));
}

function updateScrollHint() {
  const scroller = document.querySelector(".timetable-scroll");
  $("scroll-hint").hidden = scroller.scrollWidth <= scroller.clientWidth + 4;
}

function renderTimetable(result) {
  const container = $("timetable-grid");
  const schedule = result ? result.schedule : [];
  container.replaceChildren();

  if (!schedule.length) {
    const note = document.createElement("p");
    note.className = "empty-state";
    note.textContent = "No classes were scheduled. Check the courses you added.";
    container.append(note);
    return;
  }

  const days = DAY_ORDER.filter(
    (day) => schedule.some((item) => item.day === day) || ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"].includes(day)
  );
  const earliest = Math.min(GRID_START, ...schedule.map((item) => item.start));
  const latest = Math.max(GRID_END, ...schedule.map((item) => item.end));
  const gridStart = Math.floor(earliest / 60) * 60;
  const gridEnd = Math.ceil(latest / 60) * 60;
  const hourHeight = 60 * PX_PER_MIN;

  container.style.setProperty("--days", String(days.length));
  container.style.setProperty("--grid-height", `${(gridEnd - gridStart) * PX_PER_MIN}px`);
  container.style.setProperty("--hour-height", `${hourHeight}px`);

  const head = document.createElement("div");
  head.className = "tt-head";
  const corner = document.createElement("div");
  corner.className = "tt-corner";
  head.append(corner);

  for (const day of days) {
    const cell = document.createElement("div");
    cell.className = "tt-day-head";
    cell.append(document.createTextNode(DAY_SHORT[day]));
    const count = schedule.filter((item) => item.day === day).length;
    const sub = document.createElement("span");
    sub.textContent = count === 1 ? "1 class" : `${count} classes`;
    cell.append(sub);
    head.append(cell);
  }

  const body = document.createElement("div");
  body.className = "tt-body";

  const timeCol = document.createElement("div");
  timeCol.className = "tt-time-col";
  for (let minutes = gridStart; minutes < gridEnd; minutes += 60) {
    const label = document.createElement("span");
    label.className = "tt-hour";
    label.style.top = `${(minutes - gridStart) * PX_PER_MIN}px`;
    label.textContent = formatTime(minutes);
    timeCol.append(label);
  }
  body.append(timeCol);

  for (const day of days) {
    const column = document.createElement("div");
    column.className = "tt-col";

    for (const item of schedule.filter((entry) => entry.day === day)) {
      const color = colorFor(item.code);
      const block = document.createElement("div");
      block.className = "tt-block";
      const height = (item.end - item.start) * PX_PER_MIN;
      block.style.top = `${(item.start - gridStart) * PX_PER_MIN + 2}px`;
      block.style.height = `${Math.max(height - 5, 30)}px`;
      block.style.setProperty("--block-bg", color.bg);
      block.style.setProperty("--block-border", color.border);
      block.style.setProperty("--block-accent", color.accent);
      if (height < 56) block.classList.add("tight");
      block.title = `${item.code} ${item.name} — ${item.start_label}-${item.end_label}, ${item.room}, ${item.teacher}`;

      const code = document.createElement("span");
      code.className = "tb-code";
      code.textContent = item.code;

      const name = document.createElement("span");
      name.className = "tb-name";
      name.textContent = item.name;

      const detail = document.createElement("span");
      detail.className = "tb-detail";
      detail.textContent = `${item.start_label}–${item.end_label} · ${item.room}`;

      const teacher = document.createElement("span");
      teacher.className = "tb-detail";
      teacher.textContent = item.teacher;

      block.append(code, name, detail, teacher);
      column.append(block);
    }

    body.append(column);
  }

  container.append(head, body);
  requestAnimationFrame(updateScrollHint);
}

function renderIssues(result) {
  const card = $("issues");
  const list = $("issues-list");
  list.replaceChildren();

  const issues = [];
  for (const item of result.unscheduled || []) {
    issues.push({ name: `${item.code} ${item.name}`, reason: `${item.day}: ${item.reason}` });
  }
  for (const clash of (result.stats && result.stats.clashes) || []) {
    issues.push({ name: clash.courses.join(" / "), reason: `${clash.day}: overlapping class times.` });
  }

  card.hidden = issues.length === 0;
  $("issues-count").textContent = issues.length ? `${issues.length} item${issues.length === 1 ? "" : "s"}` : "";

  for (const issue of issues) {
    const li = document.createElement("li");
    const name = document.createElement("span");
    name.className = "issue-name";
    name.textContent = issue.name;
    const reason = document.createElement("span");
    reason.className = "issue-reason";
    reason.textContent = issue.reason;
    li.append(name, reason);
    list.append(li);
  }
}

/* ---------------- Generate ---------------- */

function showResult(result) {
  state.result = result;
  renderTimetable(result);
  renderIssues(result);
  updateStats(result);

  const when = new Date(result.generated_at);
  const label = Number.isNaN(when.getTime()) ? "just now" : when.toLocaleString();
  const algorithm = state.algorithms.find((item) => item.id === result.algorithm);
  $("generated-at").textContent = `${algorithm ? algorithm.name : result.algorithm} · ${label}`;
  $("download").disabled = false;
}

async function generate() {
  if (state.busy) return;
  if (!state.courses.length) {
    toast("Add at least one course first.", "error");
    return;
  }

  state.busy = true;
  const button = $("generate");
  button.disabled = true;
  button.classList.add("is-loading");
  button.setAttribute("aria-busy", "true");
  button.querySelector(".btn-label").textContent = "Generating…";

  try {
    const result = await api("/api/generate", {
      method: "POST",
      body: JSON.stringify({ algorithm: $("algorithm-select").value }),
    });
    showResult(result);
    const stats = result.stats;
    toast(
      stats.courses_left_out
        ? `Placed ${stats.courses_placed} of ${stats.courses_total} classes.`
        : `All ${stats.courses_placed} classes placed with no clashes.`
    );
  } catch (error) {
    toast(error.message, "error");
  } finally {
    state.busy = false;
    button.disabled = false;
    button.classList.remove("is-loading");
    button.removeAttribute("aria-busy");
    button.querySelector(".btn-label").textContent = "Generate timetable";
  }
}

/* ---------------- Algorithms ---------------- */

function renderAlgorithms() {
  const select = $("algorithm-select");
  select.replaceChildren();
  for (const algorithm of state.algorithms) {
    const option = document.createElement("option");
    option.value = algorithm.id;
    option.textContent = algorithm.name;
    select.append(option);
  }
  updateHint();
}

function updateHint() {
  const selected = $("algorithm-select").value;
  const algorithm = state.algorithms.find((item) => item.id === selected);
  $("algorithm-hint").textContent = algorithm ? algorithm.description : "";
}

/* ---------------- Toolbar ---------------- */

async function loadSamples() {
  try {
    const data = await api("/api/courses/samples", { method: "POST" });
    state.courses = data.courses;
    renderCourses();
    resetResult("Sample week loaded. Press Generate timetable.");
    toast("Sample week loaded");
  } catch (error) {
    toast(error.message, "error");
  }
}

async function clearCourses() {
  if (!state.courses.length) return;
  if (!window.confirm("Remove all courses?")) return;
  try {
    const data = await api("/api/courses", { method: "DELETE" });
    state.courses = data.courses;
    renderCourses();
    resetResult("No courses yet. Add a course or load the sample week.");
    toast("All courses removed");
  } catch (error) {
    toast(error.message, "error");
  }
}

function downloadCsv() {
  if (!state.result) {
    toast("Generate a timetable first.", "error");
    return;
  }
  window.location.href = "/api/export.csv";
}

/* ---------------- Page chrome ---------------- */

function initChrome() {
  const header = document.querySelector(".site-header");
  const onScroll = () => {
    header.classList.toggle("is-scrolled", window.scrollY > 8);
  };
  onScroll();
  window.addEventListener("scroll", onScroll, { passive: true });
}

/* ---------------- Boot ---------------- */

async function init() {
  $("course-form").addEventListener("submit", addCourse);
  $("generate").addEventListener("click", generate);
  $("download").addEventListener("click", downloadCsv);
  $("load-samples").addEventListener("click", loadSamples);
  $("clear-courses").addEventListener("click", clearCourses);
  $("algorithm-select").addEventListener("change", updateHint);
  $("course-form").addEventListener("input", (event) => {
    if (event.target.name) setFieldError(event.target.name, "");
  });
  window.addEventListener("resize", updateScrollHint);
  initChrome();

  try {
    const [courses, algorithms] = await Promise.all([
      api("/api/courses"),
      api("/api/algorithms"),
    ]);
    state.courses = courses.courses;
    state.algorithms = algorithms.algorithms;
    renderCourses();
    renderAlgorithms();
    resetResult("Press Generate timetable to build the week.");
  } catch (error) {
    toast(`Could not reach the server: ${error.message}`, "error");
  }
}

document.addEventListener("DOMContentLoaded", init);
