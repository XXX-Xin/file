import api from '.'

export const uploadFile = (folderId, file) => {
  const formData = new FormData()
  formData.append('file', file)
  return api.post(`/folders/${folderId}/files`, formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  })
}
export const renameFile = (fileId, name) => api.put(`/files/${fileId}/rename`, { name })
export const deleteFile = (fileId) => api.delete(`/files/${fileId}`)
export const downloadFile = (fileId) => api.get(`/files/${fileId}/download`, { responseType: 'blob' })