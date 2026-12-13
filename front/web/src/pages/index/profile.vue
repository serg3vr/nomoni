<template>
  <q-page class="q-pa-md q-pb-xl page-content">
    <q-card flat bordered class="q-pa-md q-mb-md">
      <div class="row items-center q-gutter-md">
        <q-avatar size="64px" color="primary" text-color="white">
          <span class="text-h5 text-weight-bold">{{ initials }}</span>
        </q-avatar>
        <div>
          <div class="text-h6">{{ auth.user?.name || "Usuario" }}</div>
          <div class="text-caption text-grey-7">{{ auth.user?.email }}</div>
        </div>
      </div>
    </q-card>

    <q-card flat bordered class="q-pa-md q-mb-md">
      <div class="text-subtitle1 text-weight-medium q-mb-sm">Perfil</div>
      <q-form class="q-gutter-md" @submit="onSave">
        <q-input v-model="form.name" filled label="Nombre" />
        <q-select
          v-model="form.currency"
          filled
          label="Moneda"
          :options="currencies"
        />
        <q-btn
          color="primary"
          label="Guardar cambios"
          type="submit"
          no-caps
          :loading="saving"
        />
      </q-form>
    </q-card>

    <q-card flat bordered class="q-pa-md q-mb-md">
      <div class="text-subtitle1 text-weight-medium q-mb-sm">Seguridad</div>
      <q-form class="q-gutter-md" @submit="onChangePassword">
        <q-input
          v-model="pwd.current"
          filled
          type="password"
          label="Contraseña actual"
        />
        <q-input
          v-model="pwd.next"
          filled
          type="password"
          label="Nueva contraseña (mínimo 8 caracteres)"
        />
        <q-input
          v-model="pwd.confirm"
          filled
          type="password"
          label="Repetir nueva contraseña"
        />
        <q-btn
          color="primary"
          label="Actualizar contraseña"
          type="submit"
          no-caps
          :loading="changing"
        />
      </q-form>
    </q-card>

    <q-btn
      flat
      color="negative"
      icon="logout"
      label="Cerrar sesión"
      no-caps
      class="full-width"
      @click="onLogout"
    />
  </q-page>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from "vue";
import { useRouter } from "vue-router";
import { useQuasar } from "quasar";
import { useAuthStore } from "@/stores/auth";

const router = useRouter();
const auth = useAuthStore();
const $q = useQuasar();

const currencies = ["MXN", "USD", "EUR"];
const form = ref({ name: "", currency: "MXN" });
const saving = ref(false);
const pwd = ref({ current: "", next: "", confirm: "" });
const changing = ref(false);

const initials = computed(() => {
  const name = auth.user?.name || auth.user?.email || "?";
  return name.slice(0, 2).toUpperCase();
});

onMounted(() => {
  if (auth.user) {
    form.value.name = auth.user.name || "";
    form.value.currency = auth.user.currency;
  }
});

async function onSave(): Promise<void> {
  saving.value = true;
  try {
    const needsFetch = !auth.user;
    await auth.updateProfile({
      name: form.value.name || null,
      currency: form.value.currency
    });
    if (needsFetch) await auth.fetchMe();
  } finally {
    saving.value = false;
  }
}

function apiErrorMessage(err: unknown, fallback: string): string {
  const detail = (err as { response?: { data?: { detail?: string } } })
    ?.response?.data?.detail;
  return detail || fallback;
}

async function onChangePassword(): Promise<void> {
  if (pwd.value.next.length < 8) {
    $q.notify({
      type: "negative",
      message: "La nueva contraseña debe tener al menos 8 caracteres"
    });
    return;
  }
  if (pwd.value.next !== pwd.value.confirm) {
    $q.notify({ type: "negative", message: "Las contraseñas no coinciden" });
    return;
  }
  changing.value = true;
  try {
    await auth.changePassword({
      current_password: pwd.value.current,
      new_password: pwd.value.next
    });
    pwd.value = { current: "", next: "", confirm: "" };
  } catch (err) {
    $q.notify({
      type: "negative",
      message: apiErrorMessage(err, "No se pudo actualizar la contraseña")
    });
  } finally {
    changing.value = false;
  }
}

function onLogout(): void {
  auth.logout();
  void router.push("/auth/login");
}
</script>
