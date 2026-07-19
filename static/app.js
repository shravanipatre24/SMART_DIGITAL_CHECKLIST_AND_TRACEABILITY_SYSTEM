async function fetchJson(url, options = {}) {
  const response = await fetch(url, options);
  let data = {};
  try {
    data = await response.json();
  } catch (_) {}
  if (!response.ok) {
    throw new Error(data.error || data.message || `Request failed: ${url}`);
  }
  return data;
}

function $(selector, root = document) {
  return root.querySelector(selector);
}

function $all(selector, root = document) {
  return [...root.querySelectorAll(selector)];
}

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (char) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    "\"": "&quot;",
    "'": "&#39;"
  }[char]));
}

function showMessage(target, message, type = "success") {
  if (!target) return;
  target.className = `notice notice-${type}`;
  target.textContent = message;
  target.classList.remove("hidden");
}

function normalizeStatusText(value) {
  return String(value || "").trim().toUpperCase().replace(/\s+/g, " ");
}

function parseNumericRange(specifiedValue) {
  const text = normalizeStatusText(specifiedValue);
  if (!text) return null;

  const rangeMatch = text.match(/(-?\d+(?:\.\d+)?)\s*(?:TO|-)\s*(-?\d+(?:\.\d+)?)/);
  if (!rangeMatch) return null;

  const low = Number(rangeMatch[1]);
  const high = Number(rangeMatch[2]);
  if (!Number.isFinite(low) || !Number.isFinite(high)) return null;

  return {
    min: Math.min(low, high),
    max: Math.max(low, high)
  };
}

function getItemStatus(item, value) {
  const normalizedValue = normalizeStatusText(value);
  if (!normalizedValue) return "";

  if (normalizedValue === "NOT OK" || normalizedValue === "NO" || normalizedValue === "NOT DONE") {
    return "not_ok";
  }

<<<<<<< HEAD
  const range = parseNumericRange(item.specified_value || item.reference || "");
  if (!range) return "";

  const numericValue = Number.parseFloat(String(value).replace(/,/g, ""));
=======
  const rule = item.validation_rule || {};
  const numericValue = Number.parseFloat(String(value).replace(/,/g, ""));
  if (rule.type === "range" && Number.isFinite(numericValue)) {
    return numericValue < Number(rule.min) || numericValue > Number(rule.max) ? "out_of_bound" : "";
  }
  if (rule.type === "min" && Number.isFinite(numericValue)) {
    return numericValue < Number(rule.min) ? "out_of_bound" : "";
  }
  if (rule.type === "max" && Number.isFinite(numericValue)) {
    return numericValue > Number(rule.max) ? "out_of_bound" : "";
  }
  if (rule.type === "exact_number" && Number.isFinite(numericValue)) {
    return numericValue !== Number(rule.value) ? "invalid_value" : "";
  }
  if (rule.type === "exact_text" && normalizedValue !== normalizeStatusText(rule.value)) {
    return "invalid_value";
  }

  const range = parseNumericRange(item.specified_value || item.reference || "");
  if (!range) return "";

>>>>>>> 630d398a76bf63b4cad802fe76af1d6428f1fa40
  if (!Number.isFinite(numericValue)) return "";
  return numericValue < range.min || numericValue > range.max ? "out_of_bound" : "";
}

function getStatusMessage(status) {
  if (status === "not_ok") return "Not OK";
  if (status === "out_of_bound") return "Out of bounds";
<<<<<<< HEAD
=======
  if (status === "invalid_value") return "Invalid value";
>>>>>>> 630d398a76bf63b4cad802fe76af1d6428f1fa40
  return "";
}

function isConditionNote(note) {
  const text = normalizeStatusText(Array.isArray(note) ? note.join(" ") : note);
  return text.includes("CONDITION") && text.includes("REACTIVITY RULE");
}

document.addEventListener("DOMContentLoaded", () => {
  setupLoginPage();
  setupRegisterPage();
  setupOperatorPage();
  setupSupervisorPage();
  setupChecklistFormPage();
});

function setupLoginPage() {
  const form = document.getElementById("loginForm");
  if (!form) return;

  form.addEventListener("submit", function (e) {
    e.preventDefault();

    const employeeId = document.getElementById("employee_id")?.value.trim();
    const password = document.getElementById("password")?.value.trim();
    const messageBox = document.getElementById("loginMessage");

    if (!employeeId || !password) {
      if (messageBox) {
        messageBox.className = "notice notice-error";
        messageBox.textContent = "Please enter Employee ID and Password.";
        messageBox.classList.remove("hidden");
      }
      return;
    }

    const id = employeeId.toLowerCase();

    if (id.startsWith("adm")) {
      window.location.href = "/admin";
    } else if (id.startsWith("sup")) {
      window.location.href = "/supervisor";
    } else {
      window.location.href = "/operator";
    }
  });
}

function setupRegisterPage() {
  const form = $("#registerForm");
  if (!form) return;

  const roleSelect = $("#role");
  const checklistSection = $("#checklistAssignmentSection");
  const messageBox = $("#registerMessage");

  function toggleChecklistSection() {
    if (!roleSelect || !checklistSection) return;
    checklistSection.classList.toggle("hidden", roleSelect.value !== "Operator");
  }

  roleSelect?.addEventListener("change", toggleChecklistSection);
  toggleChecklistSection();

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    showMessage(messageBox, "Registered successfully. You can now sign in.", "success");
    setTimeout(() => {
      window.location.href = "/login";
    }, 900);
  });
}

function setupOperatorPage() {
  const mount = $("#operatorChecklistMount");
  if (!mount) return;

  fetchJson("/api/checklists")
    .then((items) => {
      if (!Array.isArray(items) || !items.length) {
        mount.innerHTML = `<div class="card"><p class="muted">No assigned checklists found.</p></div>`;
        return;
      }

      const grouped = {};
      items.forEach((item) => {
        const category = item.category || "General Checklist";
        if (!grouped[category]) grouped[category] = [];
        grouped[category].push(item);
      });

      mount.innerHTML = Object.entries(grouped).map(([category, entries]) => `
        <section class="category-block">
          <p class="eyebrow">Category</p>
          <h2 class="category-title">${category}</h2>
          <div class="card-grid">
            ${entries.map(item => `
              <article class="checklist-card">
                <span class="status-pill status-pending">Assigned</span>
                <h3>${item.title || item.name || item.slug}</h3>
                <div class="checklist-meta">
                  <div><strong>Slug:</strong> ${item.slug}</div>
                  <div><strong>Category:</strong> ${item.category || "-"}</div>
                  <div><strong>Description:</strong> ${item.description || "Checklist ready to fill"}</div>
                </div>
                <div class="card-actions">
                  <a class="btn btn-primary" href="/checklist/${item.id || item.slug}">Open Form</a>
                </div>
              </article>
            `).join("")}
          </div>
        </section>
      `).join("");
    })
    .catch((err) => {
      mount.innerHTML = `<div class="card"><p class="notice notice-error">${err.message}</p></div>`;
    });
}

function setupSupervisorPage() {
  const tableBody = $("#pendingTableBody");
  if (!tableBody) return;

  fetchJson("/api/supervisor/pending")
    .then((rows) => {
      if (!rows.length) {
        tableBody.innerHTML = `<tr><td colspan="7">No pending submissions found.</td></tr>`;
        return;
      }

      tableBody.innerHTML = rows.map(row => `
        <tr>
          <td>${row.batch}</td>
          <td>${row.sequence}</td>
          <td>${row.slug}</td>
          <td>${row.shift}</td>
          <td>${row.operator}</td>
          <td>${row.time}</td>
          <td class="card-actions">
            <button class="btn btn-secondary btn-preview" data-batch="${row.batch}" data-slug="${row.slug}">Preview</button>
            <button class="btn btn-success btn-approve" data-batch="${row.batch}" data-seq="${row.sequence}" data-slug="${row.slug}">Approve</button>
          </td>
        </tr>
      `).join("");

      bindSupervisorActions();
    })
    .catch((err) => {
      tableBody.innerHTML = `<tr><td colspan="7">${err.message}</td></tr>`;
    });
}

function bindSupervisorActions() {
  $all(".btn-preview").forEach((button) => {
    button.addEventListener("click", async () => {
      const batch = button.dataset.batch;
      const slug = button.dataset.slug;
      const previewMount = $("#previewMount");
      if (!previewMount) return;

      previewMount.innerHTML = `<div class="card"><p class="muted">Loading preview...</p></div>`;
      try {
        const data = await fetchJson(`/api/supervisor/preview/${batch}/${slug}`);
        previewMount.innerHTML = `
          <div class="table-wrap">
            <table>
              <tbody>
                ${data.rows.slice(0, 20).map(row => `
                  <tr class="${row.highlighted ? "preview-alert" : ""}">
                    <td><strong>${row.index}</strong></td>
                    <td>${row.cells.join(" | ")}</td>
                  </tr>
                `).join("")}
              </tbody>
            </table>
          </div>
        `;
      } catch (err) {
        previewMount.innerHTML = `<div class="notice notice-error">${err.message}</div>`;
      }
    });
  });

  $all(".btn-approve").forEach((button) => {
    button.addEventListener("click", async () => {
      try {
        const payload = {
          batch_id: button.dataset.batch,
          sequence: button.dataset.seq,
          slug: button.dataset.slug,
          approver: "Supervisor"
        };
        const result = await fetchJson("/api/checklists/approve", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload)
        });
        alert(result.message || "Approved");
        window.location.reload();
      } catch (err) {
        alert(err.message);
      }
    });
  });
}

// ── Auto-fill identity fields (operator name = digital signature) ──
const OPERATOR_NAME_IDS = new Set([
  "set_up_done_by",
  "set_up_done_by_oe",
  "summary_shift_start_up_check_list_name_sign_of_person_attending",
  "summary_end_of_shift_check_points_name_sign_of_person_attending",
<<<<<<< HEAD
=======
  "summary_checked_by_oe",   // FPA — checked by operator
>>>>>>> 630d398a76bf63b4cad802fe76af1d6428f1fa40
]);
const SUPERVISOR_NAME_IDS = new Set([
  "summary_shift_start_up_check_list_name_sign_of_approving_cell_coordinator",
  "summary_end_of_shift_check_points_name_sign_of_approving_cell_coordinator",
  "set_up_approved_by_cc",
<<<<<<< HEAD
=======
  "summary_approved_by_cc",  // FPA — approved by supervisor/CC
>>>>>>> 630d398a76bf63b4cad802fe76af1d6428f1fa40
]);

// ── Date/time helpers ──
function todayDateString() {
  // Returns YYYY-MM-DD in local time
  const d = new Date();
  const pad = n => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${pad(d.getMonth()+1)}-${pad(d.getDate())}`;
}

function nowDatetimeLocal() {
  // Returns YYYY-MM-DDTHH:MM for datetime-local inputs
  const d = new Date();
  const pad = n => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${pad(d.getMonth()+1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

// IDs that should be auto-filled and locked
const AUTO_DATE_IDS      = new Set(["date"]);
const AUTO_START_IDS     = new Set(["set_up_start_time"]);
const AUTO_END_IDS       = new Set(["set_up_end_time"]);
const AUTO_TOTAL_IDS     = new Set(["total_set_up_time"]);
const AUTO_APPROVED_TIME_IDS = new Set(["set_up_approved_time"]);
const AUTO_READONLY_IDS  = new Set([
  ...AUTO_DATE_IDS, ...AUTO_START_IDS, ...AUTO_END_IDS,
  ...AUTO_TOTAL_IDS, ...AUTO_APPROVED_TIME_IDS
]);
function createInput(field, value = "") {
  // ── Operator identity fields — auto-fill from logged-in user ──
  if (OPERATOR_NAME_IDS.has(field.id)) {
    const u = JSON.parse(localStorage.getItem('mahle_user') || 'null');
    const input = document.createElement('input');
    input.type     = 'text';
    input.name     = field.id;
    input.value    = u?.name || '';
    input.readOnly = true;
    input.style.cssText = 'background:#f6f8fb;color:#1a2940;font-weight:600;cursor:default;border-color:#b8cce4;';
    input.title    = 'Auto-filled from your login credentials';
    return input;
  }

  // ── Supervisor identity fields — locked, filled on approval ──
  if (SUPERVISOR_NAME_IDS.has(field.id)) {
    const input = document.createElement('input');
    input.type     = 'text';
    input.name     = field.id;
    input.value    = value || '';
    input.readOnly = true;
    input.placeholder = 'Filled by supervisor on approval';
    input.style.cssText = 'background:#f0f5ff;color:#5a6e87;cursor:not-allowed;border-color:#b8cce4;font-style:italic;';
    input.title    = 'This field is filled by the supervisor upon approval';
    return input;
  }
<<<<<<< HEAD
  // Shift field: render as a free-text input (no A/B/C restriction)
  if (field.id === "shift") {
    const input = document.createElement("input");
    input.type = "text";
    input.name = field.id;
    input.value = value || "";
    input.required = false;
    input.placeholder = "e.g. A, B, C or leave blank";
    return input;
  }

=======
>>>>>>> 630d398a76bf63b4cad802fe76af1d6428f1fa40
  if (field.input_type === "select") {
    const select = document.createElement("select");
    select.name = field.id;
    select.required = !!field.required;
    const options = field.options || ["", "OK", "NOT OK"];
    options.forEach((optionValue) => {
      const option = document.createElement("option");
      option.value = optionValue;
      option.textContent = optionValue || "Select...";
      if (optionValue === value) option.selected = true;
      select.appendChild(option);
    });
    return select;
  }

  if (field.input_type === "textarea") {
    const textarea = document.createElement("textarea");
    textarea.name = field.id;
    textarea.value = value || "";
    textarea.required = !!field.required;
    return textarea;
  }

  const input = document.createElement("input");
  input.name = field.id;
  input.type = field.input_type || "text";
  input.required = !!field.required;
  input.value = value || "";
  if (field.answer_type === "Hours") {
    input.step = "0.01";
    input.min = "0";
  }

  // ── Auto date/time fill ──
  if (AUTO_DATE_IDS.has(field.id) && !value) {
    input.value = todayDateString();
  }
  if (AUTO_START_IDS.has(field.id) && !value) {
    input.value = nowDatetimeLocal();
  }
  // set_up_end_time is filled at submit time — leave blank for now

  // total_set_up_time — starts blank, calculated at submit
  if (AUTO_TOTAL_IDS.has(field.id)) {
    input.value = '';
    input.placeholder = 'Auto-calculated on submit';
  }

  // set_up_approved_time — locked, filled by supervisor on approval
  if (AUTO_APPROVED_TIME_IDS.has(field.id)) {
    input.value = value || '';
    input.placeholder = 'Filled on supervisor approval';
  }

  // Make auto-filled fields readonly
  if (AUTO_READONLY_IDS.has(field.id)) {
    input.readOnly = true;
    input.style.background = "#f6f8fb";
    input.style.color = "#5a6e87";
    input.style.cursor = "default";
  }

  return input;
}

function buildSheetFieldTable(title, fields, initialValues, groupName) {
  const panel = document.createElement("section");
  panel.className = "panel";

  const heading = document.createElement("h2");
  heading.className = "section-title";
  heading.textContent = title;
  panel.appendChild(heading);

  const wrap = document.createElement("div");
  wrap.className = "sheet-table-wrap";

  const table = document.createElement("table");
  table.className = "sheet-table sheet-table-fields";

  const tbody = document.createElement("tbody");

  for (let index = 0; index < fields.length; index += 2) {
    const row = document.createElement("tr");
    const pair = fields.slice(index, index + 2);

    pair.forEach((field) => {
      const labelCell = document.createElement("th");
      labelCell.textContent = field.label;

      const valueCell = document.createElement("td");
      const input = createInput(field, initialValues[field.id] || "");
      input.id = `${groupName}_${field.id}`;
      input.dataset.group = groupName;
      input.dataset.fieldId = field.id;
      input.classList.add("sheet-input");
      valueCell.appendChild(input);

      row.appendChild(labelCell);
      row.appendChild(valueCell);
    });

    if (pair.length === 1) {
      row.innerHTML += `<th></th><td></td>`;
    }

    tbody.appendChild(row);
  }

  table.appendChild(tbody);
  wrap.appendChild(table);
  panel.appendChild(wrap);
  return panel;
}

function buildSectionTable(section, initialValues) {
  if (section.table_columns && section.table_columns.length) {
    return buildWorkbookSectionTable(section, initialValues);
  }

  const wrapper = document.createElement("div");
  wrapper.className = "sheet-table-wrap";

  const table = document.createElement("table");
  table.className = "sheet-table";
  const hasVisuals = (section.items || []).some((item) => item.visual_path || item.visual_text);

  const thead = document.createElement("thead");
  thead.innerHTML = `
    <tr>
      <th>Sr. No.</th>
      <th>Item</th>
      <th>Check Point</th>
      <th>Reference</th>
      ${hasVisuals ? "<th>Visual</th>" : ""}
      ${hasVisuals ? "<th>Method</th>" : ""}
      <th>Answer</th>
    </tr>
  `;
  table.appendChild(thead);

  const tbody = document.createElement("tbody");

  section.items.forEach((item, index) => {
    const row = document.createElement("tr");
    row.dataset.fieldId = item.id;
<<<<<<< HEAD
    row.innerHTML = `
      <td>${item.serial_no || index + 1}</td>
      <td>${item.item || "-"}</td>
      <td>${item.label || item.question || "-"}</td>
      <td>${item.specified_value || item.reference || "-"}</td>
=======
    const visualHtml = item.visual_path
      ? `<img class="visual-cell-image" src="${escapeHtml(item.visual_path)}" alt="${escapeHtml(item.question || item.label || "Visual reference")}">`
      : escapeHtml(item.visual_text || "-");
    row.innerHTML = `
      <td>${escapeHtml(item.serial_no || index + 1)}</td>
      <td>${escapeHtml(item.item || "-")}</td>
      <td>${escapeHtml(item.label || item.question || "-")}</td>
      <td>${escapeHtml(item.specified_value || item.reference || "-")}</td>
      ${hasVisuals ? `<td class="visual-cell">${visualHtml}</td>` : ""}
      ${hasVisuals ? `<td>${escapeHtml(item.measurement_method || "-")}</td>` : ""}
>>>>>>> 630d398a76bf63b4cad802fe76af1d6428f1fa40
      <td></td>
    `;

    const status = document.createElement("div");
    status.className = "row-status";

    function updateRowStatus() {
      const values = $all(".sheet-input", row).map((input) => input.value);
      const currentStatus = values.some((value) => getItemStatus(item, value) === "not_ok") ? "not_ok" : "";
      row.classList.toggle("row-alert", !!currentStatus);
      row.dataset.status = currentStatus;
      status.textContent = getStatusMessage(currentStatus);
    }

    const answerCell = row.lastElementChild;
<<<<<<< HEAD
    if (item.input_type === "side_select" && Array.isArray(item.side_answers)) {
      const group = document.createElement("div");
      group.className = "side-answer-group";
      const initialSideValues = initialValues[item.id] || {};
      item.side_answers.forEach((side) => {
        const label = document.createElement("label");
        label.className = "side-answer";
        const span = document.createElement("span");
        span.textContent = side.label;
        const input = createInput(side, initialSideValues[side.id] || "");
        input.dataset.group = section.title;
        input.dataset.fieldId = item.id;
        input.dataset.sideId = side.id;
        input.dataset.sideLabel = side.label;
        input.dataset.specifiedValue = side.specified_value || "";
        input.dataset.answerType = side.answer_type || "";
        input.classList.add("sheet-input");
        input.addEventListener("input", updateRowStatus);
        input.addEventListener("change", updateRowStatus);
        label.appendChild(span);
        label.appendChild(input);
        group.appendChild(label);
      });
      answerCell.appendChild(group);
    } else {
      const input = createInput(item, initialValues[item.id] || "");
      input.dataset.group = section.title;
      input.dataset.fieldId = item.id;
      input.dataset.specifiedValue = item.specified_value || item.reference || "";
      input.dataset.answerType = item.answer_type || "";
      input.classList.add("sheet-input");
      input.addEventListener("input", updateRowStatus);
      input.addEventListener("change", updateRowStatus);
      answerCell.appendChild(input);
    }
    answerCell.appendChild(status);
    updateRowStatus();
=======
    const input = createInput(item, initialValues[item.id] || "");
    input.dataset.group = section.title;
    input.dataset.fieldId = item.id;
    input.dataset.specifiedValue = item.specified_value || item.reference || "";
    input.dataset.answerType = item.answer_type || "";
    input.classList.add("sheet-input");
    const status = document.createElement("div");
    status.className = "row-status";

    function updateRowStatus() {
      const currentStatus = getItemStatus(item, input.value);
      row.classList.toggle("row-alert", !!currentStatus);
      row.dataset.status = currentStatus;
      status.textContent = getStatusMessage(currentStatus);
    }

    input.addEventListener("input", updateRowStatus);
    input.addEventListener("change", updateRowStatus);
    answerCell.appendChild(input);
    answerCell.appendChild(status);
    updateRowStatus();

    tbody.appendChild(row);
  });

  table.appendChild(tbody);
  wrapper.appendChild(table);
  return wrapper;
}

function buildWorkbookSectionTable(section, initialValues) {
  const wrapper = document.createElement("div");
  wrapper.className = "sheet-table-wrap";

  const table = document.createElement("table");
  table.className = "sheet-table workbook-table";

  const thead = document.createElement("thead");
  const headerRow = document.createElement("tr");
  section.table_columns.forEach((column) => {
    const th = document.createElement("th");
    th.textContent = column.label || column.key;
    if (column.type === "input") th.className = "answer-column";
    headerRow.appendChild(th);
  });
  thead.appendChild(headerRow);
  table.appendChild(thead);

  const tbody = document.createElement("tbody");
  (section.items || []).forEach((item, index) => {
    const row = document.createElement("tr");
    row.dataset.fieldId = item.id;

    section.table_columns.forEach((column) => {
      const td = document.createElement("td");
      const values = item.display_values || {};
      if (column.type === "input") {
        const input = createInput(item, initialValues[item.id] || "");
        input.dataset.group = section.title;
        input.dataset.fieldId = item.id;
        input.dataset.specifiedValue = item.specified_value || item.reference || "";
        input.dataset.answerType = item.answer_type || "";
        input.classList.add("sheet-input");
        const status = document.createElement("div");
        status.className = "row-status";

        function updateRowStatus() {
          const currentStatus = getItemStatus(item, input.value);
          row.classList.toggle("row-alert", !!currentStatus);
          row.dataset.status = currentStatus;
          status.textContent = getStatusMessage(currentStatus);
        }

        input.addEventListener("input", updateRowStatus);
        input.addEventListener("change", updateRowStatus);
        td.appendChild(input);
        td.appendChild(status);
        updateRowStatus();
      } else if (column.type === "visual" && item.visual_path) {
        td.className = "visual-cell";
        td.innerHTML = `<img class="visual-cell-image" src="${escapeHtml(item.visual_path)}" alt="${escapeHtml(item.question || "Visual reference")}">`;
      } else {
        const hasDisplayValue = Object.prototype.hasOwnProperty.call(values, column.key);
        const displayValue = hasDisplayValue ? values[column.key] : item[column.key];
        td.textContent = displayValue || (hasDisplayValue ? "" : "-");
      }
      row.appendChild(td);
    });
>>>>>>> 630d398a76bf63b4cad802fe76af1d6428f1fa40

    tbody.appendChild(row);
  });

  table.appendChild(tbody);
  wrapper.appendChild(table);
  return wrapper;
}

function collectFormPayload(schema, mount) {
  const payload = {
    metadata: {},
    sections: [],
    summary: {}
  };

  mount.querySelectorAll("[data-group='metadata']").forEach((input) => {
    payload.metadata[input.dataset.fieldId] = input.value;
  });

  mount.querySelectorAll("[data-group='summary']").forEach((input) => {
    payload.summary[input.dataset.fieldId] = input.value;
  });

  schema.sections.forEach((section) => {
    const items = [];
<<<<<<< HEAD
    (section.items || []).forEach((schemaItem) => {
      const row = mount.querySelector(`tr[data-field-id="${CSS.escape(schemaItem.id)}"]`);
      if (!row) return;

      if (schemaItem.input_type === "side_select") {
        const sideValues = {};
        const formattedValues = [];
        const formatSideValue = (value) => normalizeStatusText(value) === "NOT OK" ? "NOK" : value;
        $all(".sheet-input", row).forEach((input) => {
          const sideId = input.dataset.sideId;
          const sideLabel = input.dataset.sideLabel;
          sideValues[sideId] = input.value;
          if (sideLabel && input.value) {
            formattedValues.push(`${sideLabel} ${formatSideValue(input.value)}`);
          }
        });
        items.push({
          id: schemaItem.id,
          value: formattedValues.join("\n"),
          side_values: sideValues,
          specified_value: schemaItem.specified_value || "",
          answer_type: schemaItem.answer_type || "",
          status: row.dataset.status || ""
        });
        return;
      }

      const input = $(".sheet-input", row);
      if (!input) return;
=======
    mount.querySelectorAll(`[data-group="${CSS.escape(section.title)}"]`).forEach((input) => {
      const row = input.closest("tr");
>>>>>>> 630d398a76bf63b4cad802fe76af1d6428f1fa40
      items.push({
        id: input.dataset.fieldId,
        value: input.value,
        specified_value: input.dataset.specifiedValue || "",
        answer_type: input.dataset.answerType || "",
<<<<<<< HEAD
        status: row.dataset.status || ""
=======
        status: row?.dataset.status || ""
>>>>>>> 630d398a76bf63b4cad802fe76af1d6428f1fa40
      });
    });
    payload.sections.push({
      title: section.title,
      items
    });
  });

  return payload;
}

function setupChecklistFormPage() {
  const mount = $("#checklistMount");
  if (!mount) return;

  const slug = mount.dataset.slug;
  if (!slug) return;

  Promise.all([
    fetchJson(`/api/checklists/${slug}`),
    fetchJson(`/api/templates/${slug}`)
  ])
    .then(([schema, template]) => {
      renderChecklistForm(mount, slug, schema, template);
    })
    .catch((err) => {
      mount.innerHTML = `<div class="notice notice-error">${err.message}</div>`;
    });
}

function renderChecklistForm(mount, slug, schema, template) {
  mount.innerHTML = "";

  const header = document.createElement("section");
  header.className = "panel form-page-header";
  header.innerHTML = `
    <p class="eyebrow">Checklist Workspace</p>
    <h1>${schema.title || slug}</h1>
    <p class="muted">Source: ${schema.source_workbook || "Workbook not specified"}</p>
  `;
  mount.appendChild(header);

  const conditionNotes = (schema.notes || []).filter(isConditionNote);
  if (conditionNotes.length) {
    mount.appendChild(buildNotesPanel("Conditions", conditionNotes, "conditions-panel"));
  }

  mount.appendChild(
    buildSheetFieldTable(
      "Machine & Shift Details",
      schema.metadata_fields || [],
      template.metadata || {},
      "metadata"
    )
  );

  (schema.sections || []).forEach((section) => {
    const panel = document.createElement("section");
    panel.className = "panel";

    const title = document.createElement("h2");
    title.className = "section-title";
    title.textContent = section.title;
    panel.appendChild(title);

    const templateSection = (template.sections || []).find((s) => s.title === section.title);
    const initialValues = Object.fromEntries((templateSection?.items || []).map((item) => [item.id, item.value]));

    if (section.items && section.items.length > 0) {
      panel.appendChild(buildSectionTable(section, initialValues));
    } else {
      const p = document.createElement("p");
      p.className = "muted";
      p.textContent = "No checklist items in this section.";
      panel.appendChild(p);
    }

    mount.appendChild(panel);
  });

  mount.appendChild(
    buildSheetFieldTable(
      "Verification & Sign-off",
      schema.closing_fields || [],
      template.summary || {},
      "summary"
    )
  );

  const footerNotes = (schema.notes || []).filter((note) => !isConditionNote(note));
  if (footerNotes.length) {
    mount.appendChild(buildNotesPanel("Workbook Notes", footerNotes, "notes-panel"));
  }

  const actionPanel = document.createElement("section");
  actionPanel.className = "panel";
  actionPanel.innerHTML = `
    <div class="actions">
      <button id="submitChecklistBtn" class="btn btn-primary">Submit Checklist</button>
      <a href="/operator" class="btn btn-secondary">Back to Operator Dashboard</a>
      <div id="formMessage" class="notice hidden"></div>
    </div>
  `;
  mount.appendChild(actionPanel);

  $("#submitChecklistBtn")?.addEventListener("click", async () => {
    const messageBox = $("#formMessage");

    // ── Stamp end time and calculate total setup time just before submit ──
    let startTime = null;
    mount.querySelectorAll(".sheet-input").forEach(input => {
      if (AUTO_END_IDS.has(input.dataset.fieldId)) {
        input.value = nowDatetimeLocal();
      }
      if (AUTO_START_IDS.has(input.dataset.fieldId)) {
        startTime = input.value;
      }
    });
    // Calculate total_set_up_time in hours (2 decimal places)
    mount.querySelectorAll(".sheet-input").forEach(input => {
      if (AUTO_TOTAL_IDS.has(input.dataset.fieldId) && startTime) {
        const endTime = nowDatetimeLocal();
        const diffMs  = new Date(endTime) - new Date(startTime);
        if (diffMs > 0) {
          input.value = (diffMs / 3600000).toFixed(2);
        } else {
          input.value = "0.00";
        }
      }
    });

    // ── Frontend validation: all checklist item inputs must be filled ──
    // Skip auto-managed date/time and identity fields
    const emptyInputs = $all(".sheet-input", mount).filter(input => {
      if (AUTO_READONLY_IDS.has(input.dataset.fieldId)) return false;
      if (OPERATOR_NAME_IDS.has(input.dataset.fieldId)) return false;
      if (SUPERVISOR_NAME_IDS.has(input.dataset.fieldId)) return false;
<<<<<<< HEAD
      if (input.dataset.fieldId === "shift") return false;  // shift is optional
=======
>>>>>>> 630d398a76bf63b4cad802fe76af1d6428f1fa40
      const val = input.value.trim();
      return val === "" || val === "Select...";
    });

    if (emptyInputs.length > 0) {
      // Highlight the first empty input and scroll to it
      emptyInputs.forEach(input => input.classList.add("input-error"));
      emptyInputs[0].scrollIntoView({ behavior: "smooth", block: "center" });
      emptyInputs[0].focus();
      showMessage(
        messageBox,
        `Please fill in all fields before submitting. ${emptyInputs.length} field(s) are empty.`,
        "error"
      );
      // Remove highlight when user starts filling
      emptyInputs.forEach(input => {
        input.addEventListener("input", () => input.classList.remove("input-error"), { once: true });
        input.addEventListener("change", () => input.classList.remove("input-error"), { once: true });
      });
      return;
    }

    try {
      const payload = collectFormPayload(schema, mount);
      const result = await fetchJson(`/api/checklists/${slug}/save`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify(payload)
      });
      showMessage(messageBox, result.message || "Checklist saved successfully.", "success");
    } catch (err) {
      showMessage(messageBox, err.message, "error");
    }
  });
}

function buildNotesPanel(title, notes, className = "") {
  const panel = document.createElement("section");
  panel.className = `panel ${className}`.trim();

  const heading = document.createElement("h2");
  heading.className = "section-title";
  heading.textContent = title;
  panel.appendChild(heading);

  const list = document.createElement("div");
  list.className = "notes-list";
  notes.forEach((note) => {
    const noteBlock = document.createElement("div");
    noteBlock.className = "note-block";
    const lines = Array.isArray(note) ? note : [note];
    noteBlock.textContent = lines.filter(Boolean).join("\n");
    list.appendChild(noteBlock);
  });

  panel.appendChild(list);
  return panel;
}
