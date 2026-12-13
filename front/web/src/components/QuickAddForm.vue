<template>
  <div v-if="$q.screen.gt.sm" class="row justify-end q-mb-md">
    <q-btn
      color="primary"
      icon="add"
      label="Agregar transacción"
      no-caps
      @click="dialog = true"
    />
  </div>

  <q-page-sticky v-else position="bottom-right" :offset="[20, 20]">
    <q-btn
      round
      size="lg"
      color="primary"
      icon="add"
      aria-label="Agregar transacción"
      @click="dialog = true"
    />
  </q-page-sticky>

  <transaction-form-dialog v-model="dialog" @saved="emit('saved')" />
</template>

<script setup lang="ts">
import { ref } from "vue";
import TransactionFormDialog from "@/components/TransactionFormDialog.vue";

const emit = defineEmits<{ saved: [] }>();

const dialog = ref(false);
</script>
