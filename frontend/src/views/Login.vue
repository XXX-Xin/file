<template>
  <el-form @submit.prevent="handleLogin" style="max-width: 400px; margin: 100px auto;">
    <h2>Login</h2>
    <el-form-item label="Username">
      <el-input v-model="username" />
    </el-form-item>
    <el-form-item label="Password">
      <el-input v-model="password" type="password" />
    </el-form-item>
    <el-button type="primary" native-type="submit">Login</el-button>
    <router-link to="/register">Register</router-link>
  </el-form>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '../store'
import { login } from '../api/auth'
import { ElMessage } from 'element-plus'

const username = ref('')
const password = ref('')
const router = useRouter()
const store = useUserStore()

const handleLogin = async () => {
  try {
    const res = await login(username.value, password.value)
    store.setToken(res.data.access_token)
    store.setUser({ username: username.value, is_admin: res.data.is_admin })
    router.push('/')
  } catch (e) {
    ElMessage.error(e.response?.data?.msg || 'Login failed')
  }
}
</script>