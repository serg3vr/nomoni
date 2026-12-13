<template>
  <q-card flat bordered>
    <q-list separator>
      <div v-if="transactions.length === 0" class="q-pa-md text-grey-7">
        Sin movimientos.
      </div>
      <q-item v-for="txn in transactions" :key="txn.id" class="q-py-sm">
        <q-item-section avatar>
          <q-avatar
            :color="txn.type === 'INCOME' ? 'positive' : categoryColor(txn.category_id)"
            text-color="white"
            icon="payments"
          />
        </q-item-section>
        <q-item-section>
          <q-item-label>
            {{ categoryLabel(txn) }}
          </q-item-label>
          <q-item-label caption>
            {{ dateLabel(txn) }}
            <span v-if="txn.type === 'EXPENSE' && !txn.category_id">
              · Pendiente de clasificar
            </span>
            <span v-if="walletLabel(txn)"> · {{ walletLabel(txn) }}</span>
          </q-item-label>
          <q-item-label v-if="txn.tags.length > 0" caption>
            <q-chip
              v-for="tag in txn.tags"
              :key="tag.id"
              dense
              size="9px"
              color="grey-3"
              text-color="grey-8"
              class="q-my-none"
            >
              {{ tag.name }}
            </q-chip>
          </q-item-label>
        </q-item-section>
        <q-item-section side>
          <q-item-label
            :class="
              txn.type === 'INCOME'
                ? 'text-positive text-weight-medium'
                : 'text-negative text-weight-medium'
            "
          >
            {{ txn.type === 'INCOME' ? '+' : '-' }}{{ fmtCents(txn.amount, currency) }}
          </q-item-label>
        </q-item-section>
        <q-item-section v-if="showActions" side>
          <div class="row items-center">
            <q-btn
              flat
              round
              dense
              color="grey-7"
              icon="edit"
              aria-label="Editar movimiento"
              @click="onEdit(txn)"
            />
            <q-btn
              flat
              round
              dense
              color="grey-7"
              icon="delete"
              aria-label="Eliminar movimiento"
              :loading="deletingId === txn.id"
              @click="onDelete(txn)"
            />
          </div>
        </q-item-section>
      </q-item>
    </q-list>
  </q-card>

  <transaction-form-dialog v-model="editDialog" :transaction="editing" />
</template>

<script setup lang="ts">
import { useQuasar } from "quasar";
import { computed, ref } from "vue";
import { storeToRefs } from "pinia";
import { useTransactionsStore } from "@/stores/transactions";
import { useCatalogStore } from "@/stores/catalog";
import { useAuthStore } from "@/stores/auth";
import type { Category, Transaction } from "@/types/api";
import { fmtCents } from "@/utils/money";
import TransactionFormDialog from "@/components/TransactionFormDialog.vue";

defineProps<{
  transactions: Transaction[];
  showActions?: boolean;
}>();

const $q = useQuasar();
const catalogStore = useCatalogStore();
const transactionsStore = useTransactionsStore();
const auth = useAuthStore();
const { categories, wallets } = storeToRefs(catalogStore);

const currency = computed(() => auth.user?.currency || "MXN");
const deletingId = ref<string | null>(null);
const editing = ref<Transaction | null>(null);
const editDialog = ref(false);

function categoryLabel(txn: Transaction): string {
  if (txn.type === "INCOME") return txn.note || "Ingreso";
  if (!txn.category_id) return txn.note || "Gasto";
  const category = categories.value.find(c => c.id === txn.category_id);
  return category?.name || txn.note || "Gasto";
}

function walletLabel(txn: Transaction): string {
  if (!txn.wallet_id) return "";
  return wallets.value.find(w => w.id === txn.wallet_id)?.name || "";
}

function categoryColor(categoryId: string | null): string {
  const category = categories.value.find(c => c.id === categoryId);
  if (category?.color) return category.color;
  if (!categoryId) return "orange-8";
  return "primary";
}

function dateLabel(txn: Transaction): string {
  return txn.occurred_at.split("-").reverse().join("/");
}

function onEdit(txn: Transaction): void {
  editing.value = txn;
  editDialog.value = true;
}

function onDelete(txn: Transaction): void {
  $q.dialog({
    title: "Eliminar movimiento",
    message: `¿Eliminar el movimiento de ${categoryLabel(txn)} (${fmtCents(
      txn.amount,
      currency.value
    )})? Esta acción no se puede deshacer.`,
    ok: { label: "Eliminar", color: "negative", "no-caps": true },
    cancel: {
      label: "Cancelar",
      color: "grey-7",
      flat: true,
      "no-caps": true
    }
  }).onOk(() => {
    void doDelete(txn.id);
  });
}

async function doDelete(id: string): Promise<void> {
  deletingId.value = id;
  try {
    await transactionsStore.remove(id);
    $q.notify({ message: "Movimiento eliminado", type: "info" });
  } catch {
    $q.notify({ message: "No se pudo eliminar", type: "negative" });
  } finally {
    deletingId.value = null;
  }
}
</script>
