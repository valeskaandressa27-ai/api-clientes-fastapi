<script setup lang="ts">
import { ref } from "vue";
import { api } from "@/services/api";
const nome = ref(""); const email = ref(""); const erro = ref(""); const sucesso = ref(""); const carregando = ref(false);
async function convidar() {
 erro.value = ""; sucesso.value = ""; carregando.value = true;
 try { await api.auth.convidar(email.value, nome.value); sucesso.value = "Convite enviado. O link ficará válido por 24 horas."; nome.value = ""; email.value = ""; }
 catch (e) { erro.value = e instanceof Error ? e.message : "Não foi possível enviar o convite."; }
 finally { carregando.value = false; }
}
</script>
<template>
 <main class="pagina">
  <div class="pagina-cabecalho"><div><h1>Usuários</h1><p>Convide pessoas para acessar o sistema. Novas contas recebem perfil de usuário comum.</p></div></div>
  <section class="card"><div class="card__cabecalho"><h2>Enviar convite</h2></div><div class="card__corpo">
   <form @submit.prevent="convidar" class="formulario">
    <label class="campo"><span class="campo__rotulo">Nome</span><input v-model="nome" class="campo__input" required minlength="2" maxlength="120" /></label>
    <label class="campo"><span class="campo__rotulo">E-mail</span><input v-model="email" class="campo__input" type="email" required /></label>
    <div v-if="erro" class="alerta alerta--erro" role="alert">{{ erro }}</div><div v-if="sucesso" class="alerta alerta--sucesso" role="status">{{ sucesso }}</div>
    <button class="btn btn--primario" :disabled="carregando">{{ carregando ? "Enviando..." : "Enviar convite" }}</button>
   </form>
  </div></section>
 </main>
</template>
