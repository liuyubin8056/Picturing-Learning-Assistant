<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { sendEmailCode, loginByCode, setNickname, getDemoEntry, demoEntryLogin } from '../api'
import { applyLogin } from '../store/user'
import { isPaper } from '../store/theme'
import Icon from '../components/Icon.vue'

// 组件名：App.vue 的 keep-alive 用它把登录页排除在缓存外
defineOptions({ name: 'LoginView' })

const router = useRouter()
const route = useRoute()

const email = ref('')
const code = ref('')
const nickname = ref('')
const step = ref('code0')      // code0=填邮箱 → code=填验证码 → nickname=填昵称
const busy = ref(false)
const error = ref('')
const hint = ref('')
const cooldown = ref(0)
// 隐私政策同意：不勾选不允许发送验证码
const agreed = ref(false)
let timer = null

const canSend = computed(
  () => /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email.value.trim()) && cooldown.value === 0 && agreed.value
)
const canLogin = computed(() => /^\d{6}$/.test(code.value.trim()))

const STEPS = [
  { key: 'code0', no: 1, label: '邮箱' },
  { key: 'code', no: 2, label: '验证码' },
  { key: 'nickname', no: 3, label: '昵称' },
]
const stepIndex = computed(() => STEPS.findIndex((s) => s.key === step.value))

function startCooldown(sec) {
  cooldown.value = sec
  clearInterval(timer)
  timer = setInterval(() => {
    cooldown.value -= 1
    if (cooldown.value <= 0) clearInterval(timer)
  }, 1000)
}

onUnmounted(() => clearInterval(timer))

async function send() {
  if (!canSend.value || busy.value) return
  busy.value = true
  error.value = ''
  hint.value = ''
  try {
    const r = await sendEmailCode(email.value.trim())
    step.value = 'code'
    startCooldown(r.cooldown || 60)
    hint.value = r.hint || '验证码已发出'
    // 本地开发（MAIL_PROVIDER=console）时后端会回显验证码，省得去翻日志
    if (r.debug_code) {
      code.value = r.debug_code
      hint.value = '本地开发模式：验证码已自动填入'
    }
  } catch (e) {
    error.value = e.message || '发送失败'
  } finally {
    busy.value = false
  }
}

async function doLogin() {
  if (!canLogin.value || busy.value) return
  busy.value = true
  error.value = ''
  try {
    const r = await loginByCode(email.value.trim(), code.value.trim(), agreed.value)
    applyLogin(r)
    if (r.is_new || !r.user?.nickname) {
      step.value = 'nickname'
    } else {
      finish()
    }
  } catch (e) {
    error.value = e.message || '登录失败'
  } finally {
    busy.value = false
  }
}

async function saveName() {
  const name = nickname.value.trim()
  if (!name) {
    finish()   // 允许跳过，昵称以后在「我的」里改
    return
  }
  busy.value = true
  try {
    await setNickname(name)
    window.__toast?.('昵称已保存')
  } catch (e) {
    error.value = e.message || '保存失败'
  } finally {
    busy.value = false
    finish()
  }
}

function finish() {
  const target = typeof route.query.redirect === 'string' ? route.query.redirect : '/camera'
  router.replace(target)
}

// ---------- 演示账号入口（需后端 ALLOW_DEMO_PUBLIC_ENTRY=1 才显示）----------
const demoAvailable = ref(false)
const demoBusy = ref(false)

onMounted(async () => {
  try {
    const r = await getDemoEntry()
    demoAvailable.value = !!r?.available
  } catch {
    /* 拿不到状态就不显示入口，不影响正常登录 */
  }
})

async function enterDemo() {
  if (demoBusy.value) return
  demoBusy.value = true
  error.value = ''
  try {
    const r = await demoEntryLogin()
    applyLogin(r)
    window.__toast?.('已进入演示账号')
    finish()
  } catch (e) {
    error.value = e.message || '演示入口不可用'
  } finally {
    demoBusy.value = false
  }
}

</script>

<template>
  <div class="screen login-screen">
    <!-- 首屏引导 -->
    <section class="hero">
      <span v-if="isPaper" class="hero-mark" aria-hidden="true">学习档案</span>
      <template v-else>
        <span class="hero-eq one">∫</span>
        <span class="hero-eq two">∑</span>
        <span class="hero-eq three">lim</span>
      </template>
      <p class="hero-eyebrow">
        <Icon name="sparkles" :size="13" :stroke="2" />
        学习档案
      </p>
      <h2 class="hero-title">先登录，<br />再看今天的题</h2>
      <p class="hero-sub">邮箱验证码登录，不用记密码；进度跟着账号走，换设备也能接着练。</p>
      <div class="hero-chips">
        <span>免密码</span>
        <span>跨设备同步</span>
        <span>仅用于识别</span>
      </div>
    </section>

    <!-- 步骤条 -->
    <div class="steps">
      <template v-for="(s, i) in STEPS" :key="s.key">
        <span class="step" :class="{ on: i === stepIndex, done: i < stepIndex }">
          <b>{{ i < stepIndex ? '✓' : s.no }}</b>{{ s.label }}
        </span>
        <i v-if="i < STEPS.length - 1" class="step-line" :class="{ done: i < stepIndex }"></i>
      </template>
    </div>

    <section class="card">
      <!-- 步骤一：邮箱 -->
      <template v-if="step === 'code0'">
        <div class="card-head">
          <span class="card-ico"><Icon name="user" :size="20" /></span>
          <div class="card-head-text">
            <div class="card-title">邮箱登录</div>
            <div class="card-sub">输入邮箱，我们会发送 6 位验证码；首次登录自动创建账号</div>
          </div>
        </div>
        <input
          v-model="email"
          type="email"
          inputmode="email"
          autocomplete="username"
          placeholder="you@qq.com"
          aria-label="邮箱"
          @keyup.enter="send"
        />
        <button class="btn primary block" style="margin-top: 12px" :disabled="!canSend || busy" @click="send">
          <Icon name="send" :size="16" :stroke="1.9" />
          {{ busy ? '发送中…' : '发送验证码' }}
        </button>

        <p class="mail-note">
          <Icon name="info" :size="13" :stroke="1.9" />
          <span>
            验证邮件有时会被邮箱服务商误判为垃圾邮件。发送后若收件箱里没有，
            请到「<b>垃圾邮件 / 广告邮件</b>」里一并查找，并把它标记为「不是垃圾邮件」。
          </span>
        </p>
      </template>

      <!-- 步骤二：验证码 -->
      <template v-else-if="step === 'code'">
        <div class="card-head">
          <span class="card-ico"><Icon name="lock" :size="20" /></span>
          <div class="card-head-text">
            <div class="card-title">输入验证码</div>
            <div class="card-sub">
              已发送至 <b>{{ email }}</b> ·
              <a class="link" href="javascript:void(0)" @click="step = 'code0'">改邮箱</a>
            </div>
          </div>
        </div>
        <input
          v-model="code"
          class="code-input"
          inputmode="numeric"
          maxlength="6"
          placeholder="6 位数字"
          autocomplete="one-time-code"
          aria-label="验证码"
          @keyup.enter="doLogin"
        />
        <div v-if="hint" class="banner warn" style="margin: 10px 0 0">
          <Icon name="alert" :size="15" :stroke="2" />
          <span>{{ hint }}</span>
        </div>
        <p class="resend-tip">
          <Icon name="info" :size="12" :stroke="1.9" />
          <span>{{ cooldown > 0 ? `${cooldown} 秒后可重新发送` : '还没收到？可以点「重新发送」再试一次' }}</span>
        </p>

        <div class="btn-row" style="margin-top: 14px">
          <button class="btn ghost" :disabled="cooldown > 0 || busy" @click="send">
            {{ cooldown > 0 ? `${cooldown}s 后重发` : '重新发送' }}
          </button>
          <button class="btn primary" :disabled="!canLogin || busy" @click="doLogin">
            {{ busy ? '登录中…' : '登录' }}
          </button>
        </div>
      </template>

      <!-- 步骤三：昵称 -->
      <template v-else>
        <div class="card-head">
          <span class="card-ico"><Icon name="award" :size="20" /></span>
          <div class="card-head-text">
            <div class="card-title">给自己起个名字</div>
            <div class="card-sub">昵称会显示在页面上，之后可以在「我的」里修改</div>
          </div>
        </div>
        <input
          v-model="nickname"
          maxlength="20"
          placeholder="例如：小刘"
          aria-label="昵称"
          @keyup.enter="saveName"
        />
        <div class="btn-row" style="margin-top: 14px">
          <button class="btn ghost" :disabled="busy" @click="finish">以后再说</button>
          <button class="btn primary" :disabled="busy" @click="saveName">保存并进入</button>
        </div>
      </template>

      <label class="consent-row">
        <input v-model="agreed" type="checkbox" />
        <span>
          我已阅读并同意
          <a href="#/privacy" target="_blank" rel="noopener">《隐私政策与用户协议》</a>
        </span>
      </label>

      <div v-if="error" class="banner err" style="margin-top: 12px">
        <Icon name="alert" :size="15" :stroke="2" />
        <span>{{ error }}</span>
      </div>
    </section>

    <!-- 演示账号入口：后端显式开关关闭时不渲染 -->
    <section v-if="demoAvailable" class="card demo-card">
      <div class="card-head">
        <span class="card-ico neutral"><Icon name="play" :size="20" /></span>
        <div class="card-head-text">
          <div class="card-title">先看看效果</div>
          <div class="card-sub">演示账号自带一周学习数据，可以随便点</div>
        </div>
      </div>
      <button class="btn block" :disabled="demoBusy" @click="enterDemo">
        <Icon name="play" :size="15" :stroke="2" />
        {{ demoBusy ? '进入中…' : '进入演示账号' }}
      </button>
    </section>

    <p class="foot">
      <Icon name="lock" :size="11" :stroke="2" />
      邮箱仅用于账号识别与登录，不用于其他用途
    </p>
  </div>
</template>

<style scoped>
.login-screen {
  padding-top: 14px;
}

/* ---------- Hero ---------- */
.hero {
  position: relative;
  overflow: hidden;
  margin-bottom: 14px;
  padding: 22px 20px 20px;
  border-radius: 24px;
  color: #fff;
  background: linear-gradient(135deg, #4c6fff 0%, #6357ff 52%, #8b5cf6 100%);
  box-shadow: 0 24px 44px -24px rgba(76, 111, 255, 0.8);
}
.hero-eq {
  position: absolute;
  font-family: Georgia, 'Times New Roman', serif;
  font-style: italic;
  color: #fff;
  opacity: 0.14;
  pointer-events: none;
  line-height: 1;
}
.hero-eq.one { right: 22px; top: 26px; font-size: 56px; }
.hero-eq.two { right: 58px; bottom: 30px; font-size: 34px; opacity: 0.11; }
.hero-eq.three { right: 92px; top: 86px; font-size: 18px; opacity: 0.1; }

.hero-eyebrow {
  position: relative;
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 4px 10px;
  border-radius: 999px;
  border: 1px solid rgba(255, 255, 255, 0.22);
  background: rgba(255, 255, 255, 0.16);
  font-size: 11.5px;
  font-weight: 600;
}
.hero-title {
  position: relative;
  margin: 14px 0 8px;
  font-size: 25px;
  font-weight: 800;
  line-height: 1.34;
  letter-spacing: -0.03em;
}
.hero-sub {
  position: relative;
  max-width: 300px;
  font-size: 12.5px;
  line-height: 1.65;
  color: rgba(255, 255, 255, 0.82);
}
.hero-chips {
  position: relative;
  display: flex;
  flex-wrap: wrap;
  gap: 7px;
  margin-top: 16px;
}
.hero-chips span {
  padding: 5px 11px;
  border-radius: 999px;
  border: 1px solid rgba(255, 255, 255, 0.2);
  background: rgba(255, 255, 255, 0.14);
  font-size: 11.5px;
  font-weight: 500;
}

/* ---------- 步骤条 ---------- */
.steps {
  display: flex;
  align-items: center;
  gap: 6px;
  margin: 0 2px 12px;
}
.step {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 11.5px;
  color: var(--ink-3);
  white-space: nowrap;
}
.step b {
  display: grid;
  place-items: center;
  width: 17px;
  height: 17px;
  border-radius: 50%;
  border: 1.5px solid var(--line);
  background: var(--card);
  font-size: 10px;
  font-weight: 700;
  color: var(--ink-3);
}
.step.on {
  color: var(--brand);
  font-weight: 600;
}
.step.on b {
  border-color: var(--brand);
  background: var(--brand);
  color: #fff;
}
.step.done {
  color: var(--ink-2);
}
.step.done b {
  border-color: var(--brand-ring);
  background: var(--brand-weak);
  color: var(--brand);
}
.step-line {
  flex: 1;
  height: 1.5px;
  border-radius: 2px;
  background: var(--line);
}
.step-line.done {
  background: var(--brand-ring);
}

/* ---------- 验证码输入 ---------- */
.code-input {
  letter-spacing: 8px;
  text-align: center;
  font-size: 20px;
  font-weight: 700;
}

/* 垃圾邮件提醒：常驻展示，发送前就告知，避免用户以为没发出去 */
.mail-note {
  display: flex;
  align-items: flex-start;
  gap: 7px;
  margin: 10px 0 0;
  padding: 10px 12px;
  border-radius: 12px;
  background: var(--warn-weak);
  color: var(--warn-ink);
  font-size: 11.5px;
  line-height: 1.62;
}
.mail-note :deep(svg) {
  flex: 0 0 auto;
  margin-top: 2px;
}
.mail-note b {
  font-weight: 650;
}

/* 重发倒计时：图标与文字必须同一行（p 默认不是 flex，图标会独占一行） */
.resend-tip {
  display: flex;
  align-items: center;
  gap: 5px;
  margin: 9px 0 0;
  font-size: 12px;
  color: var(--ink-3);
}
.resend-tip :deep(svg) {
  flex: 0 0 auto;
}

.demo-card {
  margin-top: 12px;
}

.consent-row {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  margin-top: 14px;
  font-size: 12.5px;
  line-height: 1.55;
  color: var(--ink-2);
  cursor: pointer;
}
.consent-row input {
  width: 16px;
  height: 16px;
  margin: 1px 0 0;
  flex: 0 0 auto;
  accent-color: var(--brand);
}
.consent-row a {
  color: var(--brand);
  text-decoration: none;
}
.consent-row a:hover { text-decoration: underline; }

.foot {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 5px;
  padding: 14px 12px 22px;
  font-size: 11.5px;
  color: var(--ink-3);
}
</style>
