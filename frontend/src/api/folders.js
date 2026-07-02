import api from '.'

export const getRootFolders = () => api.get('/folders/root')
export const getFolderContent = (id) => api.get(`/folders/${id}`)
export const createFolder = (data) => api.post('/folders', data)
export const renameFolder = (id, name) => api.put(`/folders/${id}`, { name })
export const deleteFolder = (id) => api.delete(`/folders/${id}`)
export const getPermissions = (folderId) => api.get(`/folders/${folderId}/permissions`)
export const updatePermission = (folderId, data) => api.post(`/folders/${folderId}/permissions`, data)