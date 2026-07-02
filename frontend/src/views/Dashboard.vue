<template>
  <div>
    <h1>My Files</h1>
    <el-button type="primary" @click="showCreateFolder">New Folder</el-button>
    <el-row :gutter="20">
      <el-col :span="6" v-for="folder in folders" :key="folder.id">
        <el-card @click="goToFolder(folder.id)" style="cursor:pointer;">
          <el-icon><Folder /></el-icon>
          <span>{{ folder.name }}</span>
        </el-card>
      </el-col>
    </el-row>
    <!-- 创建文件夹对话框 -->
    <el-dialog v-model="dialogVisible" title="Create Folder">
      <el-input v-model="newFolderName" placeholder="Folder name" />
      <template #footer>
        <el-button @click="dialogVisible=false">Cancel</el-button>
        <el-button type="primary" @click="createFolder">Create</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { getRootFolders, createFolder as apiCreateFolder } from '../api/folders'
import { ElMessage } from 'element-plus'

const folders = ref([])
const router = useRouter()
const dialogVisible = ref(false)
const newFolderName = ref('')

const loadFolders = async () => {
  try {
    const res = await getRootFolders()
    folders.value = res.data
  } catch (e) {
    ElMessage.error('Load failed')
  }
}

const goToFolder = (id) => {
  router.push(`/folder/${id}`)
}

const showCreateFolder = () => {
  dialogVisible.value = true
}

const createFolder = async () => {
  if (!newFolderName.value) return
  try {
    await apiCreateFolder({ name: newFolderName.value, parent_id: null })
    ElMessage.success('Created')
    dialogVisible.value = false
    newFolderName.value = ''
    await loadFolders()
  } catch (e) {
    ElMessage.error(e.response?.data?.msg || 'Failed')
  }
}

onMounted(loadFolders)
</script>