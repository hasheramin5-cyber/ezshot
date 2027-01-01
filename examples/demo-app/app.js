// SPDX-License-Identifier: Apache-2.0

// Each task is saved under its own key, for example "demo-todo:3".
const KEY_PREFIX = "demo-todo:";

const form = document.querySelector("#add-form");
const input = document.querySelector("#new-task");
const list = document.querySelector("#tasks");

function loadTasks() {
  return Object.keys(localStorage)
    .filter((key) => key.startsWith(KEY_PREFIX))
    .map((key) => JSON.parse(localStorage.getItem(key)))
    .sort((a, b) => a.id - b.id);
}

function saveTask(task) {
  localStorage.setItem(KEY_PREFIX + task.id, JSON.stringify(task));
}

function showTask(task) {
  const row = document.createElement("li");

  const checkbox = document.createElement("input");
  checkbox.type = "checkbox";
  checkbox.checked = task.done;
  checkbox.addEventListener("change", () => {
    task.done = checkbox.checked;
    saveTask(task);
  });

  const label = document.createElement("label");
  const text = document.createElement("span");
  text.textContent = task.text;
  label.append(checkbox, text);

  const deleteButton = document.createElement("button");
  deleteButton.type = "button";
  deleteButton.textContent = "Delete";
  deleteButton.setAttribute("aria-label", `Delete ${task.text}`);
  deleteButton.addEventListener("click", () => {
    // Broken on purpose, please do not fix. The row goes away but the saved
    // task is never removed from localStorage, so a refresh brings it back.
    row.remove();
    input.focus();
  });

  row.append(label, deleteButton);
  list.append(row);
}

const savedTasks = loadTasks();
savedTasks.forEach(showTask);

let nextId = savedTasks.length ? savedTasks.at(-1).id + 1 : 1;

form.addEventListener("submit", (event) => {
  event.preventDefault();
  const text = input.value.trim();
  if (!text) return;

  const task = { id: nextId++, text, done: false };
  saveTask(task);
  showTask(task);
  input.value = "";
});
