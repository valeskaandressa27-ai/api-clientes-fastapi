<script setup lang="ts">
import { computed, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { api } from "@/services/api";
const route = useRoute(); const router = useRouter();
const token = computed(() => typeof route.query.token === "string" ? route.query.token : "");
const empresa = ref(""); const nome = ref(""); const email = ref("");
const senha = ref(""); const confirmar = ref(""); const erro = ref(""); const sucesso = ref(""); const carregando = ref(false);
async function cadastrar() {
 erro.value = ""; sucesso.value = "";
 if (senha.value !== confirmar.value) { erro.value = "As senhas não coincidem."; return; }
 carregando.value = true;
 try {
   if (token.value) {
     await api.auth.cadastrarConvite(token.value, nome.value, senha.value);
     sucesso.value = "Cadastro concluído. Redirecionando para o login.";
   } else {
     await api.auth.cadastrarEmpresa(empresa.value, nome.value, email.value, senha.value);
     sucesso.value = "Empresa cadastrada. Redirecionando para o login.";
   }
   setTimeout(() => router.replace("/login"), 1200);
 } catch (e) { erro.value = e instanceof Error ? e.message : "Não foi possível concluir o cadastro."; }
 finally { carregando.value = false; }
}
</script>
<template>
 <main class="login-page"><section class="login-card">
  <div class="login-brand"><span class="login-brand__icon">CM</span><div><h1>Customer Management</h1><p>{{ token ? "Cadastro por convite" : "Cadastro de empresa" }}</p></div></div>
  <div class="login-heading"><h2>{{ token ? "Concluir cadastro" : "Crie a conta da sua empresa" }}</h2><p>{{ token ? "Conclua seu acesso à empresa que enviou o convite." : "Cadastre sua empresa gratuitamente e comece a organizar seus clientes." }}</p></div>
  <form @submit.prevent="cadastrar">
   <label v-if="!token" class="campo"><span class="campo__rotulo">Nome da empresa</span><input v-model="empresa" class="campo__input" required minlength="2" maxlength="160" autocomplete="organization" /></label>
   <label class="campo"><span class="campo__rotulo">Nome do responsável</span><input v-model="nome" class="campo__input" required minlength="2" maxlength="120" autocomplete="name" /></label>
   <label v-if="!token" class="campo"><span class="campo__rotulo">E-mail</span><input v-model="email" class="campo__input" type="email" required maxlength="255" autocomplete="email" /></label>
   <label class="campo"><span class="campo__rotulo">Senha (mínimo 12 caracteres)</span><input v-model="senha" class="campo__input" type="password" required minlength="12" maxlength="128" autocomplete="new-password" /></label>
   <label class="campo"><span class="campo__rotulo">Confirme a senha</span><input v-model="confirmar" class="campo__input" type="password" required minlength="12" maxlength="128" autocomplete="new-password" /></label>
   <div v-if="erro" class="alerta alerta--erro" role="alert">{{ erro }}</div><div v-if="sucesso" class="alerta alerta--sucesso" role="status">{{ sucesso }}</div>
   <button class="btn btn--primario login-submit" type="submit" :disabled="carregando || (!token && (!empresa.trim() || !nome.trim() || !email.trim()))">{{ carregando ? "Cadastrando..." : "Criar conta" }}</button>
  </form>
  <div class="login-links"><router-link to="/login">Já tenho uma conta · Entrar</router-link></div>
 </section></main>
</template>
