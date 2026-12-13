/**
 * Build wrapper cross-platform (Windows friendly).
 *
 *   node scripts/build.mjs          -> build local    (lee .env)
 *   node scripts/build.mjs --prod   -> build producción (lee .env.production)
 *
 * También respeta PROD=true en el entorno (misma selección de archivo).
 * Los env files los carga el propio Quasar (QCLI_ prefix); este script solo
 * decide CUÁL archivo usar y lanza quasar build.
 */
import { spawnSync } from "node:child_process";
import process from "node:process";

const isProd = process.argv.includes("--prod") || process.env.PROD === "true";

const env = { ...process.env, PROD: isProd ? "true" : "false" };

console.log(
  isProd
    ? "[build] producción: API target desde .env.production"
    : "[build] local: API target desde .env.development"
);

// shell: true porque en Windows quasar es un shim de .bin
const result = spawnSync("quasar", ["build"], {
  env,
  stdio: "inherit",
  shell: true
});

process.exit(result.status ?? 1);
