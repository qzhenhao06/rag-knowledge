<template>
  <div class="login-page">
    <div class="login-shell">
      <div class="login-brand">
        <span class="brand-mark">HR</span>
        <span>启程科技 · 企业知识助手</span>
      </div>

      <el-card class="login-card" shadow="never">
        <h1>{{ isLogin ? "欢迎回来" : "创建账号" }}</h1>
        <p class="intro">登录后查询 HR 制度、业务流程与劳动法规参考资料。</p>

        <el-form label-position="top" @submit.prevent="submit">
          <el-form-item label="用户名">
            <el-input v-model="form.username" placeholder="请输入用户名" autocomplete="username" />
          </el-form-item>
          <el-form-item label="密码">
            <el-input
              v-model="form.password"
              type="password"
              show-password
              placeholder="请输入密码"
              :autocomplete="isLogin ? 'current-password' : 'new-password'"
            />
          </el-form-item>
          <el-form-item v-if="!isLogin" label="邮箱">
            <el-input v-model="form.email" type="email" placeholder="请输入邮箱" autocomplete="email" />
          </el-form-item>
          <el-form-item class="submit-item">
            <el-button type="primary" native-type="submit" :loading="loading" class="submit-button">
              {{ isLogin ? "登录" : "注册" }}
            </el-button>
          </el-form-item>
        </el-form>

        <div class="switch-line">
          {{ isLogin ? "还没有账号？" : "已有账号？" }}
          <el-link type="primary" @click="switchMode">{{ isLogin ? "去注册" : "去登录" }}</el-link>
        </div>
      </el-card>
      <p class="page-note">启程科技为虚构企业；本系统用于 HR 知识库演示。</p>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref } from "vue";
import { useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import request from "../api";

const router = useRouter();
const isLogin = ref(true);
const loading = ref(false);
const form = reactive({ username: "", password: "", email: "" });

function switchMode() {
  isLogin.value = !isLogin.value;
  form.password = "";
}

async function submit() {
  const username = form.username.trim();
  const email = form.email.trim();
  if (!username || !form.password || (!isLogin.value && !email)) {
    ElMessage.warning(isLogin.value ? "请输入用户名和密码" : "请输入用户名、密码和邮箱");
    return;
  }

  const url = isLogin.value ? "users/login" : "users/register";
  const data = isLogin.value
    ? { username, password: form.password }
    : { username, password: form.password, email };

  loading.value = true;
  try {
    const res = await request.post(url, data);
    if (res.data.code !== 200) {
      ElMessage.error(res.data.msg || "操作失败");
      return;
    }

    if (isLogin.value) {
      // 登录成功后保存后端签发的 JWT，再进入聊天页
      localStorage.setItem("token", res.data.data.token);
      localStorage.setItem("username", res.data.data.username);
      ElMessage.success("登录成功");
      router.push("/chat");
    } else {
      ElMessage.success("注册成功，请登录");
      isLogin.value = true;
      form.password = "";
    }
  } catch (error) {
    ElMessage.error(error.response?.data?.msg || "请求失败，请检查后端服务");
  } finally {
    loading.value = false;
  }
}
</script>

<style scoped>
.login-page {
  display: grid;
  place-items: center;
  min-height: 100vh;
  min-height: 100dvh;
  padding: 24px;
  background: linear-gradient(145deg, #edf4ff 0%, #f7f9fc 48%, #f4f7fb 100%);
}

.login-shell {
  width: min(440px, 100%);
}

.login-brand {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 22px;
  color: #2d405d;
  font-size: 14px;
  font-weight: 700;
}

.brand-mark {
  display: grid;
  place-items: center;
  width: 36px;
  height: 36px;
  border-radius: 10px;
  background: #2b65c9;
  color: white;
  font-size: 12px;
}

.login-card {
  border: 1px solid #e1e8f2;
  border-radius: 16px;
  box-shadow: 0 16px 42px rgba(50, 73, 110, 0.08);
}

.login-card :deep(.el-card__body) {
  padding: 32px 34px 28px;
}

h1 {
  margin: 0;
  color: #243044;
  font-size: 25px;
}

.intro {
  margin: 8px 0 28px;
  color: #748198;
  font-size: 13px;
  line-height: 1.7;
}

.login-card :deep(.el-form-item__label) {
  color: #42516a;
  font-weight: 600;
}

.login-card :deep(.el-input__wrapper) {
  min-height: 42px;
  border-radius: 8px;
}

.submit-item {
  margin-top: 28px;
}

.submit-button {
  width: 100%;
  height: 42px;
  font-weight: 600;
}

.switch-line {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 5px;
  color: #718096;
  font-size: 13px;
}

.page-note {
  margin: 18px 0 0;
  color: #8d9aac;
  font-size: 12px;
  text-align: center;
}

@media (max-width: 480px) {
  .login-page {
    padding: 16px;
  }

  .login-card :deep(.el-card__body) {
    padding: 26px 22px 22px;
  }
}
</style>
