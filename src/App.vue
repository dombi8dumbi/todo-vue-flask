<template>
  <main class="wrap">
    <!-- HEADER: titre + compteur + filtres + bouton notif -->
    <header class="top">
      <div>
        <h1>To-Do</h1>
        <p class="muted">
          <strong>{{ remainingCount }}</strong>
          restante<span v-if="remainingCount !== 1">s</span> • {{ tasks.length }} total
        </p>
      </div>

      <div class="filters">
        <button class="chip" :class="{ active: filter === 'all' }" @click="setFilter('all')">
          Toutes
        </button>
        <button class="chip" :class="{ active: filter === 'active' }" @click="setFilter('active')">
          En cours
        </button>
        <button class="chip" :class="{ active: filter === 'done' }" @click="setFilter('done')">
          Terminées
        </button>

        <button class="chip" type="button" @click="enableNotifications">
          🔔 Activer notif
        </button>
      </div>
    </header>

    <!-- AJOUT D'UNE TACHE -->
    <form class="row" @submit.prevent="createTask">
      <input v-model.trim="newTitle" placeholder="Nouvelle tâche..." />
      <button :disabled="loading || !newTitle">Ajouter</button>
    </form>

    <p v-if="error" class="error">{{ error }}</p>

    <!-- LISTE DES TACHES -->
    <ul class="list">
      <li
        v-for="t in filteredTasks"
        :key="t.id"
        class="item"
        :class="{ done: t.done, editing: editingId === t.id }"
      >
        <!-- CÔTÉ GAUCHE: checkbox + texte (ou input si édition) -->
        <div class="left">
          <input
            class="check"
            type="checkbox"
            :checked="t.done"
            :disabled="loading || isEditing(t)"
            @change="toggleDone(t)"
          />

          <!-- MODE EDITION -->
          <template v-if="isEditing(t)">
            <div class="editBlock">
              <input
                class="editInput"
                v-model.trim="editTitle"
                @keyup.enter="saveEdit(t.id)"
                @keyup.esc="cancelEdit"
              />

              <label class="reminderRow">
                <span class="remLabel">📅 Rappel</span>
                <input class="remInput" type="datetime-local" v-model="editRemindLocal" />
                <button class="ghost small" type="button" @click="editRemindLocal = ''">
                  Effacer
                </button>
              </label>
            </div>
          </template>

          <!-- MODE NORMAL -->
          <template v-else>
            <div class="titleRow">
              <span class="title">{{ t.title }}</span>
              <span v-if="t.remind_at" class="badge">⏰ {{ formatRemind(t.remind_at) }}</span>
            </div>
          </template>
        </div>

        <!-- BOUTONS: visibles au survol -->
        <div class="actions">
          <template v-if="isEditing(t)">
            <button @click="saveEdit(t.id)" :disabled="loading || !editTitle">Enregistrer</button>
            <button class="ghost" @click="cancelEdit" :disabled="loading">Annuler</button>
          </template>
          <template v-else>
            <button class="ghost" @click="startEdit(t)">Modifier</button>
            <button class="danger" @click="removeTask(t.id)" :disabled="loading">Supprimer</button>
          </template>
        </div>
      </li>
    </ul>

    <p v-if="!loading && filteredTasks.length === 0" class="muted">
      Aucune tâche dans ce filtre.
    </p>
  </main>
</template>

<script setup>
import { computed, onMounted, ref } from "vue";

/* ---------------------------
   1) CONFIG / STATE (données)
---------------------------- */
const API = "http://localhost:5000";

const tasks = ref([]);
const loading = ref(false);
const error = ref("");

const newTitle = ref("");

// édition
const editingId = ref(null);
const editTitle = ref("");
const editRemindLocal = ref(""); // "YYYY-MM-DDTHH:mm"

// filtre
const filter = ref("all");

// notifications
const notifiedIds = new Set();

/* ---------------------------
   2) COMPUTED (valeurs calculées)
---------------------------- */
const remainingCount = computed(() => tasks.value.filter((t) => !t.done).length);

const filteredTasks = computed(() => {
  if (filter.value === "active") return tasks.value.filter((t) => !t.done);
  if (filter.value === "done") return tasks.value.filter((t) => t.done);
  return tasks.value;
});

/* ---------------------------
   3) HELPERS (petites fonctions)
---------------------------- */
function setFilter(val) {
  filter.value = val;
}

function isEditing(task) {
  return editingId.value === task.id;
}

function isoToDatetimeLocal(iso) {
  if (!iso) return "";
  const d = new Date(iso);
  const pad = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(
    d.getHours()
  )}:${pad(d.getMinutes())}`;
}

function datetimeLocalToIso(val) {
  if (!val) return null;
  return new Date(val).toISOString();
}

function formatRemind(iso) {
  return new Date(iso).toLocaleString();
}

/* ---------------------------
   4) API CALLS (GET/POST/PUT/DELETE)
---------------------------- */
async function fetchTasks() {
  loading.value = true;
  error.value = "";
  try {
    const res = await fetch(`${API}/tasks`);
    if (!res.ok) throw new Error("Impossible de récupérer les tâches");
    tasks.value = await res.json();
  } catch (e) {
    error.value = e?.message ?? "Erreur réseau";
  } finally {
    loading.value = false;
  }
}

async function createTask() {
  loading.value = true;
  error.value = "";
  try {
    const res = await fetch(`${API}/tasks`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title: newTitle.value }),
    });

    const data = await res.json();
    if (!res.ok) throw new Error(data?.error || "Erreur lors de l’ajout");

    tasks.value = [data, ...tasks.value];
    newTitle.value = "";
  } catch (e) {
    error.value = e?.message ?? "Erreur réseau";
  } finally {
    loading.value = false;
  }
}

async function removeTask(id) {
  loading.value = true;
  error.value = "";
  try {
    const res = await fetch(`${API}/tasks/${id}`, { method: "DELETE" });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data?.error || "Erreur lors de la suppression");

    if (editingId.value === id) cancelEdit();
    tasks.value = tasks.value.filter((t) => t.id !== id);
    notifiedIds.delete(id);
  } catch (e) {
    error.value = e?.message ?? "Erreur réseau";
  } finally {
    loading.value = false;
  }
}

// PUT pour "done"
async function toggleDone(task) {
  const previous = task.done;
  task.done = !task.done;

  error.value = "";
  try {
    const res = await fetch(`${API}/tasks/${task.id}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ done: task.done }),
    });

    const data = await res.json();
    if (!res.ok) throw new Error(data?.error || "Erreur lors de la mise à jour");

    tasks.value = tasks.value.map((t) => (t.id === task.id ? data : t));
  } catch (e) {
    task.done = previous;
    error.value = e?.message ?? "Erreur réseau";
  }
}

/* ---------------------------
   5) EDIT FLOW (modifier une tâche)
---------------------------- */
function startEdit(task) {
  editingId.value = task.id;
  editTitle.value = task.title;
  editRemindLocal.value = isoToDatetimeLocal(task.remind_at);
}

function cancelEdit() {
  editingId.value = null;
  editTitle.value = "";
  editRemindLocal.value = "";
}

// PUT pour title + remind_at
async function saveEdit(id) {
  loading.value = true;
  error.value = "";
  try {
    const res = await fetch(`${API}/tasks/${id}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        title: editTitle.value,
        remind_at: datetimeLocalToIso(editRemindLocal.value),
      }),
    });

    const data = await res.json();
    if (!res.ok) throw new Error(data?.error || "Erreur lors de la modification");

    tasks.value = tasks.value.map((t) => (t.id === id ? data : t));
    notifiedIds.delete(id); // permet de re-notifier si l’heure change
    cancelEdit();
  } catch (e) {
    error.value = e?.message ?? "Erreur réseau";
  } finally {
    loading.value = false;
  }
}

/* ---------------------------
   6) NOTIFICATIONS (bonus)
---------------------------- */
async function enableNotifications() {
  if (!("Notification" in window)) {
    error.value = "Notifications non supportées.";
    return;
  }
  const perm = await Notification.requestPermission();
  error.value = perm === "granted" ? "" : "Permission refusée.";
}

// check toutes les 15 secondes
function checkReminders() {
  if (!("Notification" in window)) return;
  if (Notification.permission !== "granted") return;

  const now = Date.now();

  for (const t of tasks.value) {
    if (!t.remind_at) continue;
    if (t.done) continue;

    const due = new Date(t.remind_at).getTime();
    if (Number.isNaN(due)) continue;

    if (due <= now && !notifiedIds.has(t.id)) {
      new Notification("⏰ Rappel To-Do", { body: t.title });
      notifiedIds.add(t.id);
    }
  }
}

/* ---------------------------
   7) START (au chargement)
---------------------------- */
onMounted(() => {
  fetchTasks();
  setInterval(checkReminders, 15000);
});
</script>

<style>
.wrap { max-width: 760px; margin: 40px auto; padding: 0 16px; font-family: system-ui, Arial; }
.top { display: flex; align-items: flex-end; justify-content: space-between; gap: 16px; }
.muted { color: #666; margin: 6px 0 0; }

.filters { display: flex; gap: 8px; flex-wrap: wrap; }
.chip { padding: 8px 10px; border-radius: 999px; border: 1px solid #ddd; background: #fff; cursor: pointer; }
.chip.active { border-color: #999; font-weight: 600; }

.row { display: flex; gap: 10px; margin: 16px 0; }
.row input { flex: 1; padding: 10px 12px; border: 1px solid #ccc; border-radius: 10px; }
button { padding: 10px 12px; border: 0; border-radius: 10px; cursor: pointer; }

.error { color: #b00020; margin: 8px 0; }
.list { list-style: none; padding: 0; display: grid; gap: 10px; }

.item { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 12px; border: 1px solid #eee; border-radius: 12px; }
.left { display: flex; align-items: center; gap: 10px; flex: 1; min-width: 0; }
.check { width: 18px; height: 18px; cursor: pointer; }

.titleRow { display: flex; align-items: center; gap: 10px; min-width: 0; }
.title { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.badge { font-size: 12px; color: #444; background: #f4f4f4; padding: 4px 8px; border-radius: 999px; white-space: nowrap; }

.editBlock { display: grid; gap: 8px; width: 100%; }
.editInput { width: 100%; padding: 10px 12px; border: 1px solid #ccc; border-radius: 10px; }

.reminderRow { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.remLabel { color: #666; font-size: 12px; }
.remInput { padding: 8px 10px; border: 1px solid #ccc; border-radius: 10px; }

.actions { display: flex; gap: 8px; opacity: 0; pointer-events: none; transition: opacity 0.12s ease; }
.item:hover .actions,
.item.editing .actions { opacity: 1; pointer-events: auto; }

.danger { background: #ffebee; }
.ghost { background: #f4f4f4; }
.small { padding: 8px 10px; }

.item.done .title { text-decoration: line-through; opacity: 0.6; }
.item.done { background: rgba(0,0,0,0.02); }
</style>
