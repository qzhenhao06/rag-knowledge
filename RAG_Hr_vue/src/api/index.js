import axios from "axios";

//配置后端接口地址
export const API_BASE_URL = "http://127.0.0.1:8000";

const request = axios.create({
  baseURL: `${API_BASE_URL}/`,
  headers: { "Content-Type": "application/json" },
});

// 普通接口使用请求头传 JWT；EventSource 在 Chat.vue 中通过 URL 参数传递。
request.interceptors.request.use((config) => {
  const token = localStorage.getItem("token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export default request;
