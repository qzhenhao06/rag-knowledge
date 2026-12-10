<template>
  <div id="chat-page">
    <aside id="history-panel">
      <div class="sidebar-brand">
        <span class="brand-mark">HR</span>
        <div>
          <strong>启程科技</strong>
          <small>企业知识助手</small>
        </div>
      </div>

      <div class="history-header">
        <el-button type="primary" :disabled="loading" @click="newConversation">＋ 新建会话</el-button>
      </div>
      <div class="history-label">历史会话</div>
      <nav class="history-list" aria-label="历史会话">
        <button
          v-for="item in historyList"
          :key="item.historyId"
          type="button"
          class="history-item"
          :class="{ active: item.historyId === currentHistoryId }"
          :disabled="loading"
          :aria-current="item.historyId === currentHistoryId ? 'page' : undefined"
          @click="loadConversation(item.historyId)"
        >
          <span class="history-title">{{ item.title }}</span>
          <span class="history-time">{{ item.time }}</span>
        </button>
        <div v-if="historyList.length === 0" class="history-empty">暂无历史会话。开始提问后会显示在这里。</div>
      </nav>
    </aside>

    <main id="chat-container">
      <header id="chat-header">
        <div class="header-title">
          <h1>HR 知识助手</h1>
          <span>启程科技 · 制度与业务流程查询</span>
        </div>
        <div class="user-info">
          <span class="user-avatar">{{ username.slice(0, 1).toUpperCase() }}</span>
          <span class="username">{{ username }}</span>
          <el-button link type="primary" @click="logout">退出登录</el-button>
        </div>
      </header>

      <section id="messages" ref="messagesBox" aria-label="聊天内容">
        <div v-if="messages.length === 0" class="welcome">
          <span class="welcome-mark">HR</span>
          <h2>你好，我是启程科技 HR 知识助手</h2>
          <p>可以查询员工手册、招聘入职、考勤休假和劳动法规参考资料。</p>
          <div class="welcome-topics">
            <span>员工手册</span><span>招聘入职</span><span>考勤休假</span><span>劳动合规</span>
          </div>
        </div>

        <div v-for="(message, index) in messages" :key="index" class="message-row" :class="message.role">
          <span class="message-avatar">{{ message.role === "assistant" ? "AI" : "我" }}</span>
          <div class="message-body">
            <div class="message-name">{{ message.role === "assistant" ? "HR 知识助手" : "我" }}</div>
            <div class="message-bubble">
              <div v-if="message.role === 'user'" class="plain-content">{{ message.content }}</div>
              <div v-else-if="message.content === 'AI 正在思考...'" class="loading-content">
                <span class="loading-dot"></span>正在检索并整理资料...
              </div>
              <div v-else class="markdown-content" v-html="renderMarkdown(message.content)"></div>
            </div>
          </div>
        </div>
      </section>

      <div id="input-area">
        <div class="composer">
          <el-input
            v-model="input"
            type="textarea"
            :autosize="{ minRows: 2, maxRows: 5 }"
            placeholder="输入 HR 问题，例如：员工忘记打卡怎么办？"
            :disabled="loading"
            @keydown.enter.exact.prevent="sendMessage"
          />
          <div class="composer-footer">
            <span>Enter 发送 · Shift + Enter 换行</span>
            <el-button type="primary" :loading="loading" @click="sendMessage">发送</el-button>
          </div>
        </div>
      </div>
    </main>
  </div>
</template>

<script setup>
import { nextTick, onBeforeUnmount, onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import { marked } from "marked";
import DOMPurify from "dompurify";
import request, { API_BASE_URL } from "../api";

const router = useRouter();
const username = ref(localStorage.getItem("username") || "");
const input = ref("");
const messages = ref([]);
const historyList = ref([]);
const currentHistoryId = ref(0); // 0 表示新会话；之后始终保存根 historyId
const loading = ref(false);
const messagesBox = ref(null);
let eventSource = null;

// 先解析 Markdown，再清理 HTML；原始回答仍保存在 message.content 中。
function renderMarkdown(text) {
  const html = marked.parse(text || "", { gfm: true, breaks: true });
  return DOMPurify.sanitize(html, {
    ALLOWED_TAGS: [
      "p", "br", "h1", "h2", "h3", "h4", "h5", "h6", "strong", "em", "del",
      "ul", "ol", "li", "blockquote", "pre", "code", "a", "hr",
      "table", "thead", "tbody", "tr", "th", "td",
    ],
    ALLOWED_ATTR: ["href", "title"],
  });
}

function scrollToBottom() {
  nextTick(() => {
    if (messagesBox.value) messagesBox.value.scrollTop = messagesBox.value.scrollHeight;
  });
}

function showRequestError(error) {
  if (error.response?.status === 401) {
    localStorage.removeItem("token");
    localStorage.removeItem("username");
    router.push("/");
    ElMessage.error("登录已过期，请重新登录");
  } else {
    ElMessage.error("请求失败，请检查后端服务");
  }
}

function newConversation() {
  if (loading.value) return;
  currentHistoryId.value = 0;
  messages.value = [];
  input.value = "";
}

async function loadHistoryMenu() {
  try {
    const res = await request.get("history/queryHistoryMenu");
    if (res.data.code === 200) historyList.value = res.data.data;
    else ElMessage.error(res.data.msg || "历史列表加载失败");
  } catch (error) {
    showRequestError(error);
  }
}

async function loadConversation(historyId) {
  if (loading.value) return;
  try {
    const res = await request.get("history/conversationLog", { params: { historyId } });
    if (res.data.code !== 200) {
      ElMessage.error(res.data.msg || "历史记录加载失败");
      return;
    }
    currentHistoryId.value = historyId;
    messages.value = res.data.data;
    scrollToBottom();
  } catch (error) {
    showRequestError(error);
  }
}

function sendMessage() {
  const question = input.value.trim();
  //检查并显示消息
  if (!question || loading.value) return;

  // 检查登录状态，是否存在登录Token
  const token = localStorage.getItem("token");
  if (!token) {
    router.push("/");
    return;
  }

  //创建前端消息
  messages.value.push({ role: "user", content: question });
  messages.value.push({ role: "assistant", content: "AI 正在思考..." });

  //更新前端状态
  //记住AI占位消息的位置，后面接收回答是更新
  const answerIndex = messages.value.length - 1;
  //清空输入框
  input.value = "";
  // 标记正在生成的回答，防止重复发送
  loading.value = true;
  //将页面聊天滚到到底底部
  scrollToBottom();

  //发送请求到后端
  //连接FastAPI（）前端与后端
  const params = new URLSearchParams({
    question,
    historyId: String(currentHistoryId.value),
    token,
  });
  const es = new EventSource(`${API_BASE_URL}/chat/chat?${params}`);
  eventSource = es;
  let answer = "";

  // 接收后端消息
  es.onmessage = (event) => {
    let data;
    try {
      data = JSON.parse(event.data);
    } catch {
      es.close();
      eventSource = null;
      loading.value = false;
      messages.value[answerIndex].content = "回答格式错误，请重试";
      ElMessage.error("回答格式错误，请重试");
      return;
    }

    if (data.error) {
      es.close();
      eventSource = null;
      loading.value = false;
      messages.value[answerIndex].content = answer
        ? `${answer}\n\n（回答未完成，未保存）`
        : `回答失败：${data.error}`;
      ElMessage.error(data.error);
      return;
    }

    if (data.content === "[DONE]") {
      es.close();
      eventSource = null;
      loading.value = false;
      // 只有首轮才接收新根 ID；追问保持原根 ID 不变。
      if (currentHistoryId.value === 0 && data.historyId) {
        currentHistoryId.value = data.historyId;
      }
      loadHistoryMenu();
      return;
    }

    // 拼接回答（实现逐字显示效果）
    if (typeof data.content === "string") {
      answer += data.content;
      messages.value[answerIndex].content = answer;
      scrollToBottom();
    }
  };

  es.onerror = () => {
    es.close();
    eventSource = null;
    loading.value = false;
    messages.value[answerIndex].content = answer
      ? `${answer}\n\n（连接中断，回答未完成）`
      : "连接中断，请检查登录状态和后端服务";
    ElMessage.error("连接中断，请重试");
  };
}

function logout() {
  if (eventSource) eventSource.close();
  localStorage.removeItem("token");
  localStorage.removeItem("username");
  router.push("/");
}

onMounted(() => {
  loadHistoryMenu();
});

onBeforeUnmount(() => {
  if (eventSource) eventSource.close();
});
</script>

<style scoped>
#chat-page {
  display: flex;
  height: 100vh;
  height: 100dvh;
  color: #243044;
}

#history-panel {
  display: flex;
  flex-direction: column;
  width: 268px;
  flex-shrink: 0;
  min-height: 0;
  border-right: 1px solid #e5ebf3;
  background: #f8fafd;
}

.sidebar-brand {
  display: flex;
  align-items: center;
  gap: 11px;
  padding: 23px 20px 20px;
}

.brand-mark,
.welcome-mark {
  display: grid;
  place-items: center;
  flex-shrink: 0;
  width: 38px;
  height: 38px;
  border-radius: 11px;
  background: #2b65c9;
  color: white;
  font-size: 13px;
  font-weight: 700;
  letter-spacing: 0.04em;
}

.sidebar-brand strong,
.sidebar-brand small {
  display: block;
}

.sidebar-brand strong {
  font-size: 15px;
}

.sidebar-brand small {
  margin-top: 2px;
  color: #778499;
  font-size: 12px;
}

.history-header {
  padding: 0 16px 24px;
}

.history-header .el-button {
  width: 100%;
  height: 38px;
  font-weight: 600;
}

.history-label {
  padding: 0 20px 9px;
  color: #8290a3;
  font-size: 12px;
  font-weight: 600;
}

.history-list {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: 0 10px 18px;
}

.history-item {
  display: block;
  width: 100%;
  margin: 2px 0;
  padding: 11px 12px;
  border: 1px solid transparent;
  border-radius: 9px;
  background: transparent;
  color: #46546a;
  text-align: left;
  cursor: pointer;
}

.history-item:not(:disabled):hover {
  background: #edf3fc;
}

.history-item.active {
  border-color: #d6e5fb;
  background: #e7f0ff;
  color: #1d58af;
}

.history-item:disabled {
  cursor: not-allowed;
  opacity: 0.6;
}

.history-title,
.history-time {
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.history-title {
  font-size: 13px;
  font-weight: 600;
}

.history-time {
  margin-top: 5px;
  color: #8a97a9;
  font-size: 11px;
}

.history-empty {
  padding: 20px 10px;
  color: #8a97a9;
  font-size: 12px;
  line-height: 1.6;
}

#chat-container {
  display: flex;
  flex: 1;
  flex-direction: column;
  min-width: 0;
  min-height: 0;
  background: #fff;
}

#chat-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
  flex-shrink: 0;
  min-height: 72px;
  padding: 12px 30px;
  border-bottom: 1px solid #e8edf4;
}

.header-title h1 {
  margin: 0;
  font-size: 17px;
  font-weight: 700;
}

.header-title span {
  display: block;
  margin-top: 3px;
  color: #8a97a9;
  font-size: 12px;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 9px;
  color: #536178;
  font-size: 13px;
  white-space: nowrap;
}

.user-avatar {
  display: grid;
  place-items: center;
  width: 30px;
  height: 30px;
  border-radius: 50%;
  background: #e7f0ff;
  color: #2b65c9;
  font-weight: 700;
}

#messages {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: 28px max(28px, calc((100% - 920px) / 2));
  background: #fbfcfe;
}

.welcome {
  max-width: 620px;
  margin: min(16vh, 110px) auto 0;
  text-align: center;
}

.welcome-mark {
  width: 48px;
  height: 48px;
  margin: 0 auto 20px;
  border-radius: 14px;
  font-size: 15px;
}

.welcome h2 {
  margin: 0 0 10px;
  font-size: 22px;
}

.welcome p {
  margin: 0;
  color: #718096;
  font-size: 14px;
  line-height: 1.7;
}

.welcome-topics {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 8px;
  margin-top: 24px;
}

.welcome-topics span {
  padding: 7px 11px;
  border: 1px solid #e4eaf2;
  border-radius: 8px;
  background: white;
  color: #64748b;
  font-size: 12px;
}

.message-row {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  margin-bottom: 24px;
}

.message-row.user {
  flex-direction: row-reverse;
}

.message-avatar {
  display: grid;
  place-items: center;
  flex-shrink: 0;
  width: 30px;
  height: 30px;
  border-radius: 9px;
  background: #e8f0fc;
  color: #2b65c9;
  font-size: 11px;
  font-weight: 700;
}

.message-row.user .message-avatar {
  background: #dbeafe;
}

.message-body {
  max-width: calc(100% - 44px);
  min-width: 0;
}

.message-row.user .message-body {
  max-width: min(75%, 680px);
}

.message-name {
  margin: 0 0 6px;
  color: #778499;
  font-size: 12px;
}

.message-row.user .message-name {
  text-align: right;
}

.message-bubble {
  padding: 14px 17px;
  border: 1px solid #e6ebf2;
  border-radius: 11px;
  background: white;
  box-shadow: 0 1px 2px rgba(31, 52, 85, 0.04);
  font-size: 14px;
  line-height: 1.75;
}

.message-row.user .message-bubble {
  border-color: #d6e5fb;
  background: #eaf2ff;
  color: #17457f;
}

.plain-content,
.markdown-content {
  overflow-wrap: anywhere;
}

.plain-content {
  white-space: pre-wrap;
}

.loading-content {
  display: flex;
  align-items: center;
  gap: 8px;
  color: #687b96;
}

.loading-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #2b65c9;
}

.markdown-content :deep(> :first-child) {
  margin-top: 0;
}

.markdown-content :deep(> :last-child) {
  margin-bottom: 0;
}

.markdown-content :deep(p) {
  margin: 0 0 11px;
}

.markdown-content :deep(h1),
.markdown-content :deep(h2),
.markdown-content :deep(h3),
.markdown-content :deep(h4) {
  margin: 18px 0 8px;
  color: #253956;
  line-height: 1.4;
}

.markdown-content :deep(h1) { font-size: 20px; }
.markdown-content :deep(h2) { font-size: 18px; }
.markdown-content :deep(h3) { font-size: 16px; }
.markdown-content :deep(h4) { font-size: 14px; }

.markdown-content :deep(ul),
.markdown-content :deep(ol) {
  margin: 6px 0 12px;
  padding-left: 23px;
}

.markdown-content :deep(li) {
  margin: 4px 0;
}

.markdown-content :deep(blockquote) {
  margin: 12px 0;
  padding: 3px 12px;
  border-left: 3px solid #a8c7f5;
  color: #63738b;
}

.markdown-content :deep(pre) {
  overflow-x: auto;
  margin: 12px 0;
  padding: 12px;
  border-radius: 8px;
  background: #1e293b;
  color: #e5edf7;
  line-height: 1.5;
}

.markdown-content :deep(code) {
  padding: 2px 4px;
  border-radius: 4px;
  background: #eef2f7;
  font-family: Consolas, Monaco, monospace;
  font-size: 0.92em;
}

.markdown-content :deep(pre code) {
  padding: 0;
  background: transparent;
  color: inherit;
}

.markdown-content :deep(a) {
  color: #2464c5;
  text-decoration: underline;
}

.markdown-content :deep(table) {
  display: block;
  overflow-x: auto;
  max-width: 100%;
  margin: 12px 0;
  border-collapse: collapse;
}

.markdown-content :deep(th),
.markdown-content :deep(td) {
  padding: 7px 10px;
  border: 1px solid #dde5ef;
  text-align: left;
}

#input-area {
  flex-shrink: 0;
  padding: 16px max(28px, calc((100% - 920px) / 2));
  border-top: 1px solid #e8edf4;
  background: white;
}

.composer {
  padding: 10px 11px 9px;
  border: 1px solid #dbe4f0;
  border-radius: 12px;
  background: white;
}

.composer:focus-within {
  border-color: #8fb5ee;
}

.composer :deep(.el-textarea__inner) {
  padding: 3px 5px;
  border: 0;
  box-shadow: none;
  resize: none;
}

.composer-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 5px 3px 0;
  color: #97a2b3;
  font-size: 11px;
}

.composer-footer .el-button {
  min-width: 80px;
}

@media (max-width: 760px) {
  #chat-page {
    flex-direction: column;
  }

  #history-panel {
    width: 100%;
    height: 145px;
    flex-direction: column;
    border-right: 0;
    border-bottom: 1px solid #e5ebf3;
  }

  .sidebar-brand,
  .history-label {
    display: none;
  }

  .history-header {
    padding: 10px 12px 6px;
  }

  .history-header .el-button {
    width: auto;
    height: 34px;
  }

  .history-list {
    display: flex;
    gap: 7px;
    overflow-x: auto;
    overflow-y: hidden;
    padding: 0 12px 10px;
  }

  .history-item {
    flex: 0 0 190px;
    align-self: flex-start;
    margin: 0;
  }

  .history-empty {
    padding: 12px 0;
  }

  #messages {
    padding: 20px 18px;
  }

  #input-area {
    padding: 12px 18px;
  }
}

@media (max-width: 520px) {
  #chat-header {
    min-height: 68px;
    padding: 10px 16px;
  }

  .header-title h1 {
    font-size: 15px;
  }

  .header-title span,
  .username {
    display: none;
  }

  .user-info {
    gap: 2px;
  }

  .welcome h2 {
    font-size: 18px;
  }

  .message-row.user .message-body {
    max-width: calc(100% - 44px);
  }

  .message-bubble {
    padding: 11px 13px;
  }
}
</style>
