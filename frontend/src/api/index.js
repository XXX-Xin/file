import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  headers: { 'Content-Type': 'application/json' }
})

api.interceptors.request.use(config => {
  const token = localStorage.getItem('access_token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

export const auth = {
  login: (data) => api.post('/auth/login', data),
  register: (data) => api.post('/auth/register', data)
}

export const folders = {
  getRoot: () => api.get('/folders/root'),
  getContent: (id) => api.get(`/folders/${id}`),
  create: (data) => api.post('/folders', data),
  rename: (id, name) => api.put(`/folders/${id}/rename`, { name }),
  delete: (id) => api.delete(`/folders/${id}`),
  getPermissions: (id) => api.get(`/folders/${id}/permissions`),
  updatePermission: (id, data) => api.post(`/folders/${id}/permissions`, data)
}

export const files = {
  upload: (folderId, file) => {
    const formData = new FormData()
    formData.append('file', file)
    return api.post(`/folders/${folderId}/files`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
  },
  rename: (id, name) => api.put(`/files/${id}/rename`, { name }),
  delete: (id) => api.delete(`/files/${id}`),
  download: (id) => api.get(`/files/${id}/download`, { responseType: 'blob' })
}