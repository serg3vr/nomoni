<template>
  <q-page class="q-pa-md q-pb-xl page-content">
    <div class="row justify-end q-mb-md">
      <q-btn
        color="primary"
        icon="add"
        label="Nueva etiqueta"
        no-caps
        @click="openCreate"
      />
    </div>

    <q-card flat bordered>
      <q-list separator>
        <div v-if="catalog.tags.length === 0" class="q-pa-md text-grey-7">
          No tienes etiquetas.
        </div>
        <q-item v-for="tag in catalog.tags" :key="tag.id">
          <q-item-section avatar>
            <q-avatar color="grey-8" text-color="white" icon="sell" />
          </q-item-section>
          <q-item-section>
            <q-item-label>{{ tag.name }}</q-item-label>
          </q-item-section>
          <q-item-section side>
            <div class="row items-center">
              <q-btn
                flat
                round
                dense
                icon="edit"
                aria-label="Editar etiqueta"
                @click="openEdit(tag)"
              />
              <q-btn
                flat
                round
                dense
                color="grey-7"
                icon="delete"
                aria-label="Eliminar etiqueta"
                @click="onDelete(tag)"
              />
            </div>
          </q-item-section>
        </q-item>
      </q-list>
    </q-card>

    <q-dialog v-model="dialog" persistent>
      <q-card style="min-width: 320px">
        <q-card-section class="text-h6">
          {{ editingId ? "Editar etiqueta" : "Nueva etiqueta" }}
        </q-card-section>
        <q-card-section>
          <q-input v-model="form.name" filled label="Nombre" autofocus />
        </q-card-section>
        <q-card-actions align="right">
          <q-btn flat label="Cancelar" no-caps @click="closeDialog" />
          <q-btn
            flat
            color="primary"
            label="Guardar"
            no-caps
            :loading="saving"
            @click="onSave"
          />
        </q-card-actions>
      </q-card>
    </q-dialog>
  </q-page>
</template>

<script setup lang="ts">
import { useQuasar } from "quasar";
import { ref } from "vue";
import { useCatalogStore } from "@/stores/catalog";
import type { Tag } from "@/types/api";

const $q = useQuasar();
const catalog = useCatalogStore();

const dialog = ref(false);
const editingId = ref<string | null>(null);
const form = ref({ name: "" });
const saving = ref(false);

void catalog.load();

function openEdit(tag: Tag): void {
  editingId.value = tag.id;
  form.value = { name: tag.name };
  dialog.value = true;
}

function closeDialog(): void {
  dialog.value = false;
  editingId.value = null;
  form.value = { name: "" };
}

function openCreate(): void {
  editingId.value = null;
  form.value = { name: "" };
  dialog.value = true;
}

async function onSave(): Promise<void> {
  if (!form.value.name.trim()) {
    $q.notify({ type: "negative", message: "Ingresa un nombre" });
    return;
  }
  saving.value = true;
  try {
    if (editingId.value) {
      await catalog.updateTag(editingId.value, {
        name: form.value.name.trim()
      });
    } else {
      await catalog.addTag({ name: form.value.name.trim() });
    }
    closeDialog();
  } catch (err) {
    $q.notify({
      type: "negative",
      message:
        err instanceof Error && err.message
          ? err.message
          : "No se pudo guardar. ¿Ya existe una etiqueta con ese nombre?"
    });
  } finally {
    saving.value = false;
  }
}

function onDelete(tag: Tag): void {
  $q.dialog({
    title: "Eliminar etiqueta",
    message: `¿Eliminar la etiqueta "${tag.name}"? Se desvinculará de las transacciones que la usan, pero las transacciones no se borran.`,
    ok: { label: "Eliminar", color: "negative", "no-caps": true },
    cancel: {
      label: "Cancelar",
      color: "grey-7",
      flat: true,
      "no-caps": true
    }
  }).onOk(() => {
    void doDelete(tag.id);
  });
}

async function doDelete(id: string): Promise<void> {
  try {
    await catalog.deleteTag(id);
    $q.notify({ type: "info", message: "Etiqueta eliminada" });
  } catch {
    $q.notify({ type: "negative", message: "No se pudo eliminar" });
  }
}
</script>
