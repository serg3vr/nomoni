<template>
  <router-view />
</template>

<script setup lang="ts">
import { useQuasar } from "quasar";

const $q = useQuasar();

// restore the dark mode preference saved in the browser
// (the toggle lives in the main layout header)
$q.dark.set(localStorage.getItem("nomoni_dark") === "1");
</script>
