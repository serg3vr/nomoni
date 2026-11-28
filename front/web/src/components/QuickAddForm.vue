<template>
  <q-btn
    v-if="$q.screen.gt.sm"
    color="primary"
    icon="add"
    label="Registrar gasto"
    no-caps
    class="q-mt-lg"
    @click="dialog = true"
  />

  <q-page-sticky v-else position="bottom-right" :offset="[20, 20]">
    <q-btn
      round
      size="lg"
      color="primary"
      icon="add"
      aria-label="Registrar gasto"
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
