<template>
  <q-page class="q-pa-md q-pb-xl page-content">
    <div class="row justify-end q-mb-md">
      <q-btn
        color="primary"
        icon="add"
        label="Nueva billetera"
        no-caps
        @click="openCreate"
      />
    </div>

    <q-card flat bordered>
      <q-list separator>
        <div v-if="catalog.wallets.length === 0" class="q-pa-md text-grey-7">
          No tienes billeteras.
        </div>
        <q-item v-for="wallet in catalog.wallets" :key="wallet.id">
          <q-item-section avatar>
            <q-avatar
              color="primary"
              text-color="white"
              :icon="walletIcon(wallet.type)"
            />
          </q-item-section>
          <q-item-section>
            <q-item-label>{{ wallet.name }}</q-item-label>
            <q-item-label caption>
              {{ walletTypeLabel(wallet.type) }} · Inicial:
              {{ fmtCents(wallet.initial_balance, currency) }}
            </q-item-label>
          </q-item-section>
          <q-item-section side>
            <div class="row items-center">
              <q-btn
                flat
                round
                dense
                icon="edit"
                aria-label="Editar billetera"
                @click="openEdit(wallet)"
              />
              <q-btn
                flat
                round
                dense
                color="grey-7"
                icon="delete"
                aria-label="Eliminar billetera"
                @click="onDelete(wallet)"
              />
            </div>
          </q-item-section>
        </q-item>
      </q-list>
    </q-card>

    <q-dialog v-model="dialog" persistent>
      <q-card style="min-width: 320px">
        <q-card-section class="text-h6">
          {{ editingId ? "Editar billetera" : "Nueva billetera" }}
        </q-card-section>
        <q-card-section class="q-gutter-md">
          <q-input v-model="form.name" filled label="Nombre" autofocus />
          <q-select
            v-model="form.type"
            filled
            label="Tipo"
            :options="walletTypes"
            option-value="value"
            option-label="label"
            emit-value
            map-options
          />
          <q-input
            v-model="form.initialBalance"
            filled
            label="Saldo inicial (opcional)"
            inputmode="decimal"
            :rules="[
              val => !val || /^\d+(\.\d{1,2})?$/.test(val) || 'Usa máximo 2 decimales'
            ]"
          />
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
import { computed, ref } from "vue";
import { useCatalogStore } from "@/stores/catalog";
import { useAuthStore } from "@/stores/auth";
import { fmtCents, parseAmountToCents } from "@/utils/money";
import type { Wallet } from "@/types/api";

const $q = useQuasar();
const catalog = useCatalogStore();
const auth = useAuthStore();

const currency = computed(() => auth.user?.currency || "MXN");

const walletTypes = [
  { value: "CASH", label: "Efectivo" },
  { value: "BANK", label: "Banco" },
  { value: "CREDIT_CARD", label: "Tarjeta de crédito" },
  { value: "DIGITAL", label: "Digital" }
];

const dialog = ref(false);
const saving = ref(false);
const editingId = ref<string | null>(null);
const form = ref({ name: "", type: "CASH", initialBalance: "" });

void catalog.load();

function openEdit(wallet: Wallet): void {
  editingId.value = wallet.id;
  form.value = {
    name: wallet.name,
    type: wallet.type,
    initialBalance: wallet.initial_balance
      ? (wallet.initial_balance / 100).toFixed(2)
      : ""
  };
  dialog.value = true;
}

function openCreate(): void {
  editingId.value = null;
  form.value = { name: "", type: "CASH", initialBalance: "" };
  dialog.value = true;
}

function walletIcon(type: string): string {
  const icons: Record<string, string> = {
    CASH: "money",
    BANK: "account_balance",
    CREDIT_CARD: "credit_card",
    DIGITAL: "smartphone"
  };
  return icons[type] || "account_balance_wallet";
}

function walletTypeLabel(type: string): string {
  return walletTypes.find(t => t.value === type)?.label || type;
}

async function onSave(): Promise<void> {
  if (!form.value.name.trim()) {
    $q.notify({ type: "negative", message: "Ingresa un nombre" });
    return;
  }
  saving.value = true;
  try {
    const initialBalance =
      form.value.initialBalance && Number(form.value.initialBalance) > 0
        ? parseAmountToCents(form.value.initialBalance)
        : 0;
    if (editingId.value) {
      await catalog.updateWallet(editingId.value, {
        name: form.value.name.trim(),
        type: form.value.type,
        initial_balance: initialBalance
      });
    } else {
      await catalog.addWallet({
        name: form.value.name.trim(),
        type: form.value.type,
        initial_balance: initialBalance
      });
    }
    closeDialog();
  } catch (err) {
    $q.notify({
      type: "negative",
      message:
        err instanceof Error && err.message ? err.message : "No se pudo guardar"
    });
  } finally {
    saving.value = false;
  }
}

function closeDialog(): void {
  dialog.value = false;
  editingId.value = null;
  form.value = { name: "", type: "CASH", initialBalance: "" };
}

function onDelete(wallet: Wallet): void {
  $q.dialog({
    title: "Eliminar billetera",
    message: `¿Eliminar la billetera "${wallet.name}"? Si tiene movimientos asociados no podrá eliminarse.`,
    ok: { label: "Eliminar", color: "negative", "no-caps": true },
    cancel: {
      label: "Cancelar",
      color: "grey-7",
      flat: true,
      "no-caps": true
    }
  }).onOk(() => {
    void doDelete(wallet.id);
  });
}

async function doDelete(id: string): Promise<void> {
  try {
    await catalog.deleteWallet(id);
    $q.notify({ type: "info", message: "Billetera eliminada" });
  } catch {
    $q.notify({
      type: "negative",
      message: "No se pudo eliminar. ¿Tiene movimientos?"
    });
  }
}
</script>
