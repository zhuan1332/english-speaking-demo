<script setup lang="ts">
import {ref,onMounted,watch} from 'vue';import {api} from '../api';
const props=defineProps<{selectedId:number}>();
const emit=defineEmits<{select:[id:number]}>();const users=ref<{id:number;username:string;role:string}[]>([]),selected=ref(props.selectedId),username=ref(''),password=ref(''),role=ref('user'),busy=ref(false),error=ref(''),success=ref('');
async function load(){try{users.value=await api('/admin/users');}catch(e){error.value=(e as Error).message;}}
async function create(){busy.value=true;error.value='';success.value='';try{await api('/admin/users','POST',{username:username.value,password:password.value,role:role.value});success.value='账号已创建，可使用该用户名和密码登录。';password.value='';username.value='';await load();}catch(e){error.value=(e as Error).message;}finally{busy.value=false;}}
watch(()=>props.selectedId,v=>selected.value=v);
onMounted(load);
</script>
<template><section class="card admin-section"><h2>用户与权限</h2><label>查看用户的学习数据 <select v-model="selected" @change="emit('select',selected)"><option :value="0">全部用户 · 汇总明细</option><option v-for="u in users" :key="u.id" :value="u.id">{{u.username}} · {{u.role==='admin'?'管理员':'普通用户'}}</option></select></label><details class="mt"><summary>创建用户</summary><form class="user-form" @submit.prevent="create"><label>用户名<input v-model="username" required pattern="[a-zA-Z0-9_]{3,40}" placeholder="3–40 位字母、数字或下划线" autocomplete="off"/></label><label>初始密码<input v-model="password" required minlength="8" maxlength="128" type="password" autocomplete="new-password"/></label><label>权限<select v-model="role"><option value="user">普通用户 · 仅自己的学习数据</option><option value="admin">管理员 · 可查看所有用户及创建账号</option></select></label><button class="btn primary" :disabled="busy">{{busy?'创建中…':'创建账号'}}</button></form></details><p v-if="error" class="error" role="alert">{{error}}</p><p v-if="success" role="status">{{success}}</p><p class="footnote">普通用户不能进入后台，也不能读取或修改其他用户的学习数据。</p></section></template>
