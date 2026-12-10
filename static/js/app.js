import { api } from './api.js';

const LABELS = {
  priority: { low: 'Низкий', medium: 'Средний', high: 'Высокий' },
  status: { pending: 'Ожидает', in_progress: 'В работе', done: 'Выполнено' },
};
const LIMITS = { title: 200, description: 2000 };


const $ = (selector) => document.querySelector(selector);
const list = $('#task-list');
const listState = $('#list-state');
const modal = $('#task-modal');
const form = $('#task-form');
const formError = $('#form-error');
const saveBtn = $('#save-btn');
const filters = {
  status: $('#filter-status'),
  priority: $('#filter-priority'),
  order: $('#sort-order'),
};

let tasks = [];          
let editingId = null;    


let toastTimer;
function showToast(message, isError = false) {
  const toast = $('#toast');
  toast.textContent = message;
  toast.classList.toggle('toast--error', isError);
  toast.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { toast.hidden = true; }, 3500);
}


function currentFilters() {
  return Object.fromEntries(Object.entries(filters).map(([key, el]) => [key, el.value]));
}

async function refresh() {
  try {
    const [items, stats] = await Promise.all([api.list(currentFilters()), api.stats()]);
    tasks = items;
    renderTasks();
    renderProgress(stats);
  } catch (error) {
    listState.textContent = error.message;
    showToast(error.message, true);
  }
}


function renderProgress({ total, done, percent_done: percent }) {
  $('#progress-text').textContent = `Выполнено ${done} из ${total}`;
  $('#progress-fill').style.width = `${percent}%`;
  const bar = $('#progress-bar');
  bar.setAttribute('aria-valuenow', String(percent));
  bar.setAttribute('aria-valuetext', `${percent}% - выполнено ${done} из ${total}`);
}

function formatDate(sqlDate) {
  const date = new Date(`${sqlDate.replace(' ', 'T')}Z`);
  return Number.isNaN(date.getTime()) ? sqlDate : date.toLocaleString('ru-RU', {
    day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit',
  });
}

function createTaskElement(task) {
  const li = document.createElement('li');
  li.className = `task task--${task.priority}${task.status === 'done' ? ' task--done' : ''}`;
  li.dataset.id = task.id;

  
  li.innerHTML = `
    <input type="checkbox" class="task_check" data-action="toggle">
    <div class="task_body">
      <h3 class="task_title"></h3>
      <p class="task_desc"></p>
      <div class="task_meta">
        <span class="badge badge--${task.priority}"></span>
        <span class="badge" data-role="status"></span>
        <time class="badge"></time>
      </div>
    </div>
    <div class="task_actions">
      <button type="button" class="btn btn--icon" data-action="edit">Изменить</button>
      <button type="button" class="btn btn--icon btn--danger" data-action="delete">Удалить</button>
    </div>`;

  const checkbox = li.querySelector('[data-action="toggle"]');
  checkbox.checked = task.status === 'done';
  checkbox.setAttribute('aria-label', `Отметить «${task.title}» как ${task.status === 'done' ? 'невыполненную' : 'выполненную'}`);

  li.querySelector('.task_title').textContent = task.title;
  const desc = li.querySelector('.task_desc');
  if (task.description) desc.textContent = task.description; else desc.remove();

  li.querySelector(`.badge--${task.priority}`).textContent = `Приоритет: ${LABELS.priority[task.priority]}`;
  li.querySelector('[data-role="status"]').textContent = LABELS.status[task.status];
  const time = li.querySelector('time');
  time.dateTime = task.created_at;
  time.textContent = formatDate(task.created_at);

  li.querySelector('[data-action="edit"]').setAttribute('aria-label', `Редактировать задачу «${task.title}»`);
  li.querySelector('[data-action="delete"]').setAttribute('aria-label', `Удалить задачу «${task.title}»`);
  return li;
}

function renderTasks() {
  list.replaceChildren(...tasks.map(createTaskElement));
  const hasFilters = filters.status.value || filters.priority.value;
  listState.textContent = tasks.length ? '' : (hasFilters ? 'Нет задач по выбранным фильтрам' : 'Задач пока нет — добавьте первую');
}


function openModal(task = null) {
  editingId = task?.id ?? null;
  $('#modal-title').textContent = task ? 'Редактировать задачу' : 'Новая задача';
  form.reset();
  clearErrors();
  if (task) {
    form.elements.title.value = task.title;
    form.elements.description.value = task.description ?? '';
    form.elements.priority.value = task.priority;
    form.elements.status.value = task.status;
  }
  modal.showModal();
  form.elements.title.focus();
}

function closeModal() {
  modal.close();
  editingId = null;
}

function clearErrors() {
  formError.textContent = '';
  form.querySelectorAll('[aria-invalid]').forEach((el) => el.removeAttribute('aria-invalid'));
  form.querySelectorAll('.field_error').forEach((el) => { el.textContent = ''; });
}

function setFieldError(name, message) {
  form.elements[name].setAttribute('aria-invalid', 'true');
  $(`#${name}-error`).textContent = message;
}


function validate(data) {
  const errors = {};
  if (!data.title) errors.title = 'Введите название';
  else if (data.title.length > LIMITS.title) errors.title = `Не длиннее ${LIMITS.title} символов`;
  if (data.description.length > LIMITS.description) errors.description = `Не длиннее ${LIMITS.description} символов`;
  if (!(data.priority in LABELS.priority)) errors.priority = 'Некорректный приоритет';
  if (!(data.status in LABELS.status)) errors.status = 'Некорректный статус';
  return errors;
}

async function handleSubmit(event) {
  event.preventDefault();
  clearErrors();

  const data = {
    title: form.elements.title.value.trim(),
    description: form.elements.description.value.trim(),
    priority: form.elements.priority.value,
    status: form.elements.status.value,
  };

  const errors = validate(data);
  if (Object.keys(errors).length) {
    Object.entries(errors).forEach(([name, message]) => setFieldError(name, message));
    form.elements[Object.keys(errors)[0]].focus();
    return;
  }

  saveBtn.disabled = true;
  try {
    if (editingId) {
      await api.update(editingId, data);
      showToast('Задача обновлена');
    } else {
      await api.create(data);
      showToast('Задача добавлена');
    }
    closeModal();
    await refresh();
  } catch (error) {
    formError.textContent = [error.message, ...error.details].join('. ');
    if (error.status === 404) { closeModal(); showToast(error.message, true); await refresh(); }
  } finally {
    saveBtn.disabled = false;
  }
}


async function handleListClick(event) {
  const control = event.target.closest('[data-action]');
  if (!control) return;
  const id = Number(control.closest('.task').dataset.id);
  const task = tasks.find((t) => t.id === id);

  try {
    switch (control.dataset.action) {
      case 'toggle':
        await api.patch(id, { status: control.checked ? 'done' : 'pending' });
        break;
      case 'edit':
        openModal(task);
        return;
      case 'delete':
        if (!confirm(`Удалить задачу «${task.title}»?`)) return;
        await api.remove(id);
        showToast('Задача удалена');
        break;
      default:
        return;
    }
    await refresh();
  } catch (error) {
    showToast(error.message, true);
    await refresh(); 
  }
}


function updateOnlineStatus() {
  const offline = !navigator.onLine;
  $('#offline-banner').hidden = !offline;
  $('#add-btn').disabled = offline;
}

function registerServiceWorker() {
  if (!('serviceWorker' in navigator)) return; 
  navigator.serviceWorker.register('/sw.js').catch((error) => {
    console.warn('Service Worker не зарегистрирован:', error);
  });
}


window.addEventListener('online', () => { updateOnlineStatus(); refresh(); }); // сеть вернулась — свежие данные
window.addEventListener('offline', updateOnlineStatus);
updateOnlineStatus(); 
registerServiceWorker();

$('#add-btn').addEventListener('click', () => openModal());
$('#cancel-btn').addEventListener('click', closeModal);
form.addEventListener('submit', handleSubmit);
list.addEventListener('click', handleListClick);
Object.values(filters).forEach((el) => el.addEventListener('change', refresh));
modal.addEventListener('click', (event) => { if (event.target === modal) closeModal(); }); // клик по фону

refresh();
