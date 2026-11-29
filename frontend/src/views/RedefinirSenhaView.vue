<script setup lang="ts">
import { computed, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { api } from "@/services/api";
const route = useRoute(); const router = useRouter();
const token = computed(() => typeof route.query.token === "string" ? route.query.token : "");
const senha = ref(""); const confirmar = ref(""); const erro = ref(""); const sucesso = ref(""); const carregando = ref(false);
async function redefinir() {
 erro.value = ""; sucesso.value = "";
 if (senha.value !== confirmar.value) { erro.value = "As senhas não coincidem."; return; }
 carregando.value = true;
 try { await api.auth.redefinirSenha(token.value, senha.value); sucesso.value = "Senha alterada. Você já pode entrar."; setTimeout(() => router.replace("/login"), 1200); }
 catch (e) { erro.value = e instanceof Error ? e.message : "Não foi possível redefinir a senha."; }
 finally { carregando.value = false; }
}
</script>
<template>
 <main class="login-page"><section class="login-card">
  <div class="login-brand"><span class="login-brand__icon">CM</span><div><h1>Customer Management</h1><p>Nova senha</p></div></div>
  <div class="login-heading"><h2>Redefinir senha</h2><p>Escolha uma senha com pelo menos 12 caracteres.</p></div>
  <form @submit.prevent="redefinir">
   <label class="campo"><span class="campo__rotulo">Nova senha</span><input v-model="senha" class="campo__input" type="password" minlength="12" maxlength="128" required autocomplete="new-password" /></label>
   <label class="campo"><span class="campo__rotulo">Confirme a senha</span><input v-model="confirmar" class="campo__input" type="password" minlength="12" maxlength="128" required autocomplete="new-password" /></label>
   <div v-if="erro" class="alerta alerta--erro" role="alert">{{ erro }}</div><div v-if="sucesso" class="alerta alerta--sucesso" role="status">{{ sucesso }}</div>
   <button class="btn btn--primario login-submit" :disabled="carregando || !token">{{ carregando ? "Salvando..." : "Salvar nova senha" }}</button>
  </form>
 </section></main>
</template>
