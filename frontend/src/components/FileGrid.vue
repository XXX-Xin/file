<template>
  <div class="file-grid">
    <div v-for="file in files" :key="file.id" class="file-card">
      <div class="thumbnail" @click="handleClick(file)">
        <img v-if="file.is_image" :src="file.thumbnail_url" alt="缩略图" />
        <i v-else class="el-icon-document" style="font-size:48px;"></i>
      </div>
      <div class="file-name" @dblclick="enableRename(file)">
        <span v-if="editingId !== file.id">{{ file.name }}</span>
        <input v-else v-model="file.newName" @blur="submitRename(file)" @keyup.enter="submitRename(file)" />
      </div>
    </div>
  </div>
</template>

<script>
import { files } from '@/api'
export default {
  props: ['files'],
  data() {
    return { editingId: null }
  },
  methods: {
    handleClick(file) {
      // 如果是文件夹则路由跳转，否则下载
    },
    enableRename(file) {
      this.editingId = file.id
      file.newName = file.name
    },
    async submitRename(file) {
      try {
        await files.rename(file.id, file.newName)
        file.name = file.newName
      } catch (e) {
        alert('重命名失败')
      } finally {
        this.editingId = null
      }
    }
  }
}
</script>

<style scoped>
.file-grid { display: flex; flex-wrap: wrap; gap: 20px; }
.file-card { width: 150px; text-align: center; }
.thumbnail { width: 150px; height: 150px; border: 1px solid #ddd; border-radius: 8px; display: flex; align-items: center; justify-content: center; background: #fafafa; cursor: pointer; }
.thumbnail img { max-width: 100%; max-height: 100%; border-radius: 8px; }
.file-name { margin-top: 5px; font-size: 14px; }
</style>