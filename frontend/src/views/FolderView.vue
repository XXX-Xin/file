<template>
  <div>
    <el-breadcrumb separator="/">
      <el-breadcrumb-item :to="{ path: '/' }">Home</el-breadcrumb-item>
      <el-breadcrumb-item v-for="f in breadcrumb" :key="f.id">
        <a @click="goToFolder(f.id)">{{ f.name }}</a>
      </el-breadcrumb-item>
    </el-breadcrumb>

    <div class="toolbar">
      <el-button type="primary" @click="uploadFile">Upload</el-button>
      <el-button @click="createSubFolder">New Folder</el-button>
      <el-button @click="managePermissions" v-if="canManage">Permissions</el-button>
    </div>

    <!-- 子文件夹 -->
    <div class="folder-grid">
      <div v-for="sf in subfolders" :key="sf.id" class="folder-item" @click="goToFolder(sf.id)">
        <el-icon><Folder /></el-icon>
        <span>{{ sf.name }}</span>
        <el-dropdown @command="handleFolderCommand($event, sf)">
          <el-button size="small">...</el-button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="rename">Rename</el-dropdown-item>
              <el-dropdown-item command="delete">Delete</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </div>
    </div>

    <!-- 文件缩略图网格 -->
    <div class="file-grid">
      <div v-for="file in files" :key="file.id" class="file-item">
        <div class="thumbnail" @click="downloadFile(file.id)">
          <img v-if="file.is_image" :src="file.thumbnail_url" alt="thumbnail" />
          <el-icon v-else><Document /></el-icon>
        </div>
        <div class="file-name">
          <span>{{ file.name }}</span>
          <el-dropdown @command="handleFileCommand($event, file)">
            <el-button size="small">...</el-button>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="rename">Rename</el-dropdown-item>
                <el-dropdown-item command="delete">Delete</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </div>
    </div>

    <!-- 上传对话框 -->
    <el-dialog v-model="uploadDialog" title="Upload File">
      <input type="file" ref="fileInput" @change="handleFileChange" />
      <template #footer>
        <el-button @click="uploadDialog=false">Cancel</el-button>
        <el-button type="primary" @click="submitUpload">Upload</el-button>
      </template>
    </el-dialog>

    <!-- 权限管理对话框（简化） -->
    <el-dialog v-model="permDialog" title="Permissions">
      <!-- 显示权限列表，使用开关更新 -->
      <el-table :data="permissions">
        <el-table-column prop="username" label="User" />
        <el-table-column label="Read">
          <template #default="{row}">
            <el-switch v-model="row.can_read" @change="updatePerm(row)" />
          </template>
        </el-table-column>
        <!-- 类似地写、删、管理 -->
      </el-table>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getFolderContent, renameFolder, deleteFolder, getPermissions, updatePermission } from '../api/folders'
import { uploadFile as apiUpload, renameFile, deleteFile, downloadFile as apiDownload } from '../api/files'
import { ElMessage, ElMessageBox } from 'element-plus'

const route = useRoute()
const router = useRouter()
const folderId = ref(route.params.id)
const folder = ref({})
const subfolders = ref([])
const files = ref([])
const breadcrumb = ref([])
const uploadDialog = ref(false)
const permDialog = ref(false)
const permissions = ref([])
const selectedFile = ref(null)

const canManage = computed(() => {
  // 实际应检查权限，这里简化
  return true
})

const loadContent = async () => {
  try {
    const res = await getFolderContent(folderId.value)
    folder.value = res.data.folder
    subfolders.value = res.data.subfolders
    files.value = res.data.files
    // 构建面包屑（需要递归获取父级，后端未提供，可另行请求）
    // 简化：只显示当前文件夹名
    breadcrumb.value = [{ id: folder.value.id, name: folder.value.name }]
  } catch (e) {
    ElMessage.error('Load failed')
  }
}

const goToFolder = (id) => {
  router.push(`/folder/${id}`)
}

const uploadFile = () => {
  uploadDialog.value = true
}

const handleFileChange = (e) => {
  selectedFile.value = e.target.files[0]
}

const submitUpload = async () => {
  if (!selectedFile.value) return
  try {
    await apiUpload(folderId.value, selectedFile.value)
    ElMessage.success('Uploaded')
    uploadDialog.value = false
    await loadContent()
  } catch (e) {
    ElMessage.error(e.response?.data?.msg || 'Upload failed')
  }
}

const createSubFolder = async () => {
  const { value } = await ElMessageBox.prompt('Enter folder name', 'New Folder')
  if (value) {
    try {
      await createFolder({ name: value, parent_id: folderId.value })
      await loadContent()
    } catch (e) {
      ElMessage.error('Failed')
    }
  }
}

const handleFolderCommand = (cmd, folder) => {
  if (cmd === 'rename') {
    ElMessageBox.prompt('New name', 'Rename', { inputValue: folder.name })
      .then(async ({ value }) => {
        await renameFolder(folder.id, value)
        await loadContent()
      })
  } else if (cmd === 'delete') {
    ElMessageBox.confirm('Delete folder?').then(async () => {
      await deleteFolder(folder.id)
      await loadContent()
    })
  }
}

const handleFileCommand = (cmd, file) => {
  if (cmd === 'rename') {
    ElMessageBox.prompt('New name', 'Rename', { inputValue: file.name })
      .then(async ({ value }) => {
        await renameFile(file.id, value)
        await loadContent()
      })
  } else if (cmd === 'delete') {
    ElMessageBox.confirm('Delete file?').then(async () => {
      await deleteFile(file.id)
      await loadContent()
    })
  }
}

const downloadFile = (id) => {
  window.open(`/api/files/${id}/download`, '_blank')
}

const managePermissions = async () => {
  const res = await getPermissions(folderId.value)
  permissions.value = res.data
  permDialog.value = true
}

const updatePerm = async (row) => {
  await updatePermission(folderId.value, {
    user_id: row.user_id,
    can_read: row.can_read,
    can_write: row.can_write,
    can_delete: row.can_delete,
    can_manage: row.can_manage
  })
  ElMessage.success('Updated')
}

onMounted(loadContent)
</script>

<style scoped>
.file-grid { display: flex; flex-wrap: wrap; gap: 20px; }
.file-item { width: 150px; text-align: center; }
.thumbnail { width: 150px; height: 150px; border: 1px solid #ddd; border-radius: 8px; display: flex; align-items: center; justify-content: center; cursor: pointer; }
.thumbnail img { max-width: 100%; max-height: 100%; }
.folder-grid { display: flex; flex-wrap: wrap; gap: 20px; }
.folder-item { display: flex; align-items: center; gap: 5px; cursor: pointer; }
</style>