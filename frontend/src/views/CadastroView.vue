<script setup lang="ts">
import { computed, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { api } from "@/services/api";
const route = useRoute(); const router = useRouter();
const token = computed(() => typeof route.query.token === "string" ? route.query.token : "");
const nome = ref(""); const senha = ref(""); const confirmar = ref(""); const erro = ref(""); const sucesso = ref(""); const carregando = ref(false);
async function cadastrar() {
 erro.value = ""; sucesso.value = "";
 if (senha.value !== confirmar.value) { erro.value = "As senhas não coincidem."; return; }
 carregando.value = true;
 try { await api.auth.cadastrarConvite(token.value, nome.value, senha.value); sucesso.value = "Cadastro concluído. Redirecionando para o login."; setTimeout(() => router.replace("/login"), 1200); }
 catch (e) { erro.value = e instanceof Error ? e.message : "Convite inválido ou expirado."; }
 finally { carregando.value = false; }
}
</script>
<template>
 <main class="login-page"><section class="login-card">
  <div class="login-brand"><span class="login-brand__icon">CM</span><div><h1>Customer Management</h1><p>Cadastro por convite</p></div></div>
  <div class="login-heading"><h2>Concluir cadastro</h2><p>Esta página só funciona com um convite enviado pela administradora.</p></div>
  <form @submit.prevent="cadastrar">
   <label class="campo"><span class="campo__rotulo">Nome</span><input v-model="nome" class="campo__input" required minlength="2" maxlength="120" autocomplete="name" /></label>
   <label class="campo"><span class="campo__rotulo">Senha</span><input v-model="senha" class="campo__input" type="password" required minlength="12" maxlength="128" autocomplete="new-password" /></label>
   <label class="campo"><span class="campo__rotulo">Confirme a senha</span><input v-model="confirmar" class="campo__input" type="password" required minlength="12" maxlength="128" autocomplete="new-password" /></label>
   <div v-if="erro" class="alerta alerta--erro" role="alert">{{ erro }}</div><div v-if="sucesso" class="alerta alerta--sucesso" role="status">{{ sucesso }}</div>
   <button class="btn btn--primario login-submit" :disabled="carregando || !token">{{ carregando ? "Cadastrando..." : "Criar conta" }}</button>
  </form>
 </section></main>
</template>
