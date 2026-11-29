<script setup lang="ts">
import { ref } from "vue";
import { useRouter } from "vue-router";
import { api } from "@/services/api";
const router = useRouter(); const email = ref(""); const erro = ref(""); const sucesso = ref(""); const carregando = ref(false);
async function enviar() {
  erro.value = ""; sucesso.value = ""; carregando.value = true;
  try { await api.auth.solicitarRecuperacao(email.value); sucesso.value = "Se o e-mail estiver cadastrado, enviaremos um link de recuperação."; }
  catch (e) { erro.value = e instanceof Error ? e.message : "Não foi possível solicitar a recuperação."; }
  finally { carregando.value = false; }
}
</script>
<template>
  <main class="login-page"><section class="login-card">
    <div class="login-brand"><span class="login-brand__icon">CM</span><div><h1>Customer Management</h1><p>Recuperação de acesso</p></div></div>
    <div class="login-heading"><h2>Esqueceu sua senha?</h2><p>Informe o e-mail da sua conta. Enviaremos um link temporário.</p></div>
    <form @submit.prevent="enviar">
      <label class="campo"><span class="campo__rotulo">E-mail</span><input v-model="email" class="campo__input" type="email" autocomplete="email" required /></label>
      <div v-if="erro" class="alerta alerta--erro" role="alert">{{ erro }}</div><div v-if="sucesso" class="alerta alerta--sucesso" role="status">{{ sucesso }}</div>
      <button class="btn btn--primario login-submit" :disabled="carregando">{{ carregando ? "Enviando..." : "Enviar link" }}</button>
    </form><button class="btn btn--texto" type="button" @click="router.push('/login')">Voltar ao login</button>
  </section></main>
</template>
