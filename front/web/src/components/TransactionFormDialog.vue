<template>
  <q-dialog v-model="show" persistent>
    <q-card style="min-width: 340px">
      <q-card-section class="text-h6">
        {{ isEdit ? "Editar transacción" : "Nueva transacción" }}
      </q-card-section>
      <q-card-section>
        <q-form @submit="onSubmit" greedy>
          <div class="row q-col-gutter-md">
            <div class="col-12">
              <q-btn-toggle
                v-model="type"
                no-caps
                spread
                class="app-type-toggle"
                :options="[
                  { label: 'Egreso', value: 'EXPENSE', icon: 'north_east' },
                  { label: 'Ingreso', value: 'INCOME', icon: 'south_east' }
                ]"
              />
            </div>
            <div class="col-12 col-sm-6">
              <q-input
                v-model="amount"
                filled
                label="Monto (ej. 25.50)"
                inputmode="decimal"
                lazy-rules
                :rules="[
                  val => (val && val.length > 0) || 'Ingresa el monto',
                  val => /^\d+(\.\d{1,2})?$/.test(val) || 'Usa máximo 2 decimales',
                  val => !Number.isNaN(Number(val)) || 'Monto inválido',
                  val => Number(val) > 0 || 'El monto debe ser mayor a 0'
                ]"
              />
            </div>
            <div class="col-12 col-sm-6">
              <q-input v-model="note" filled label="Nota (opcional)" />
            </div>
            <div class="col-12 col-sm-6">
              <q-select
                v-model="occurredAt"
                filled
                stack-label
                label="Fecha (opcional)"
                :display-value="displayDate"
                clearable
              >
                <template v-slot:prepend>
                  <q-icon name="event" />
                </template>
                <q-popup-proxy
                  ref="dateRef"
                  transition-show="scale"
                  transition-hide="scale"
                >
                  <div class="col-12">
                    <q-date
                      v-model="occurredAt"
                      mask="YYYY-MM-DD"
                      today-btn
                      @update:model-value="() => dateRef?.hide()"
                    />
                  </div>
                </q-popup-proxy>
              </q-select>
            </div>
            <div v-if="type === 'EXPENSE'" class="col-12 col-sm-6">
              <q-select
                v-model="categoryId"
                filled
                label="Categoría"
                :options="categoryOptions"
                option-value="id"
                option-label="name"
                emit-value
                map-options
                clearable
              />
            </div>
            <div class="col-12 col-sm-6">
              <q-select
                v-model="walletId"
                filled
                label="Billetera"
                :options="walletOptions"
                option-value="id"
                option-label="name"
                emit-value
                map-options
                clearable
              />
            </div>
            <div class="col-12">
              <q-select
                v-model="tagIds"
                filled
                label="Etiquetas"
                :options="tagOptions"
                option-value="id"
                option-label="name"
                emit-value
                map-options
                multiple
                clearable
              >
                <template v-slot:prepend>
                  <q-icon name="sell" />
                </template>
              </q-select>
            </div>
            <div class="col-12" align="right">
              <q-card-actions align="right">
                <q-btn flat label="Cancelar" no-caps v-close-popup />
                <q-btn
                  flat
                  color="primary"
                  :label="isEdit ? 'Actualizar' : 'Guardar'"
                  type="submit"
                  no-caps
                  :loading="loading"
                />
              </q-card-actions>
            </div>
          </div>
        </q-form>
      </q-card-section>
    </q-card>
  </q-dialog>
</template>

<script setup lang="ts">
import dayjs from "dayjs";
import { useQuasar } from "quasar";
import { computed, ref, watch } from "vue";
import { useCatalogStore } from "@/stores/catalog";
import { useTransactionsStore } from "@/stores/transactions";
import { parseAmountToCents } from "@/utils/money";
import type { Category, Transaction, Wallet } from "@/types/api";

interface IdNameOption {
  id: string;
  name: string;
}

const props = defineProps<{
  modelValue: boolean;
  /** When set, the dialog edits that transaction; otherwise it creates a new one. */
  transaction?: Transaction | null;
}>();

const emit = defineEmits<{
  "update:modelValue": [boolean];
  saved: [];
}>();

const $q = useQuasar();
const catalog = useCatalogStore();
const transactions = useTransactionsStore();

const show = computed({
  get: () => props.modelValue,
  set: value => emit("update:modelValue", value)
});

const isEdit = computed(() => props.transaction != null);

const amount = ref("");
const type = ref<"INCOME" | "EXPENSE">("EXPENSE");
const note = ref("");
const categoryId = ref<string | null>(null);
const walletId = ref<string | null>(null);
const tagIds = ref<string[]>([]);
/** ISO date (YYYY-MM-DD) internally, or null for "today". */
const occurredAt = ref<string | null>(null);
const loading = ref(false);
const dateRef = ref<{ hide: () => void } | null>(null);

watch(
  () => props.modelValue,
  open => {
    if (open) {
      fillFrom(props.transaction ?? null);
    }
  }
);

function fillFrom(txn: Transaction | null): void {
  if (txn) {
    amount.value = (txn.amount / 100).toFixed(2);
    type.value = txn.type;
    note.value = txn.note ?? "";
    categoryId.value = txn.category_id;
    walletId.value = txn.wallet_id;
    tagIds.value = txn.tags.map(t => t.id);
    occurredAt.value = txn.occurred_at.slice(0, 10);
  } else {
    amount.value = "";
    type.value = "EXPENSE";
    note.value = "";
    categoryId.value = null;
    walletId.value = null;
    tagIds.value = [];
    occurredAt.value = null;
  }
}

/** Keeps the edited value selectable even if its row is hidden in the catalog. */
function ensureOption(
  options: IdNameOption[],
  selectedId: string | null,
  pool: (Category | Wallet)[]
): IdNameOption[] {
  if (!selectedId || options.some(o => o.id === selectedId)) {
    return options;
  }
  const found = pool.find(o => o.id === selectedId);
  return found ? [...options, { id: found.id, name: found.name }] : options;
}

const categoryOptions = computed(() =>
  ensureOption(
    catalog.activeCategories.map(c => ({ id: c.id, name: c.name })),
    categoryId.value,
    catalog.categories
  )
);

const walletOptions = computed(() =>
  ensureOption(
    catalog.wallets.filter(w => !w.hidden).map(w => ({ id: w.id, name: w.name })),
    walletId.value,
    catalog.wallets
  )
);

const tagOptions = computed(() => catalog.tags.map(t => ({ id: t.id, name: t.name })));

const displayDate = computed((): string | undefined =>
  occurredAt.value ? dayjs(occurredAt.value).format("DD/MM/YYYY") : undefined
);

async function onSubmit(): Promise<void> {
  try {
    const cents = parseAmountToCents(amount.value);
    const payload = {
      amount: cents,
      type: type.value,
      note: note.value || null,
      category_id: type.value === "INCOME" ? null : categoryId.value ?? null,
      wallet_id: walletId.value ?? null,
      occurred_at: occurredAt.value ?? new Date().toISOString().slice(0, 10),
      tag_ids: tagIds.value
    };
    loading.value = true;
    if (props.transaction) {
      await transactions.update(props.transaction.id, payload);
      $q.notify({ type: "positive", message: "Transacción actualizada" });
    } else {
      await transactions.create(payload);
      $q.notify({ type: "positive", message: "Transacción registrada" });
    }
    show.value = false;
    emit("saved");
  } catch (err) {
    $q.notify({
      type: "negative",
      message:
        err instanceof Error && err.message
          ? err.message
          : props.transaction
            ? "No se pudo actualizar la transacción"
            : "No se pudo registrar la transacción"
    });
  } finally {
    loading.value = false;
  }
}
</script>
