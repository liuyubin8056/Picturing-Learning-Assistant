<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import {
  setNickname,
  logout as apiLogout,
  demoLogin as apiDemoLogin,
  fetchExportData,
  importMyData,
  fallbackFilename,
} from '../api'
import { saveJsonFile, readJsonFile } from '../utils/saveFile'
import { userId, currentUser, clearLogin, applyLogin } from '../store/user'
import { mode, setMode, skin, setSkin } from '../store/theme'
import Icon from '../components/Icon.vue'

defineOptions({ name: 'SettingsView' })

const router = useRouter()

const displayName = computed(
  () => currentUser.value?.nickname || currentUser.value?.email_masked || `用户 ${userId.value}`
)

const MODES = [
  { key: 'light', label: '浅色', icon: 'sun', desc: '默认' },
  { key: 'dark', label: '深色', icon: 'moon', desc: '夜间护眼' },
  { key: 'system', label: '跟随系统', icon: 'monitor', desc: '随手机切换' },
]

const SKINS = [
  { key: 'modern', label: '现代简约', desc: '靛蓝紫渐变，明快轻透', tags: ['默认', '卡片圆角'] },
  { key: 'paper', label: '仿古纸感', desc: '暖白纸纹、墨绿与朱印', tags: ['衬线标题', '四角纹样'] },
]

const currentSkinLabel = computed(
  () => SKINS.find((s) => s.key === skin.value)?.label || '现代简约'
)

// ---------- 昵称 ----------
const editing = ref(false)
const nameInput = ref('')

function startEdit() {
  nameInput.value = currentUser.value?.nickname || ''
  editing.value = true
}

async function saveName() {
  const name = nameInput.value.trim()
  if (!name) {
    window.__toast?.('昵称不能为空')
    return
  }
  try {
    currentUser.value = await setNickname(name)
    editing.value = false
    window.__toast?.('昵称已更新')
  } catch (e) {
    window.__toast?.(e.message || '更新失败')
  }
}

// ---------- 导出 ----------
const showExport = ref(false)
const exportBusy = ref(false)
const lastSaved = ref('')

function openExport() {
  lastSaved.value = ''
  showExport.value = true
}

async function doExport() {
  exportBusy.value = true
  try {
    const { blob, filename } = await fetchExportData()
    const r = await saveJsonFile({ blob, filename })
    lastSaved.value = `${r.path || '已保存'}（${filename}）`
    window.__toast?.('数据已导出')
  } catch (e) {
    window.__toast?.(e.message || '导出失败')
  } finally {
    exportBusy.value = false
  }
}

// ---------- 导入 ----------
const importInput = ref(null)
const importing = ref(false)
const pendingImport = ref(null)
const importMode = ref('merge')

function pickImport() {
  importInput.value?.click()
}

async function onImportFile(e) {
  const f = e.target.files?.[0]
  e.target.value = ''
  if (!f) return
  importing.value = true
  try {
    const data = await readJsonFile(f)
    if (!data || typeof data !== 'object' || !('summary' in data)) {
      throw new Error('这不是本系统导出的数据文件')
    }
    pendingImport.value = { data, filename: f.name, summary: data.summary || {} }
    importMode.value = 'merge'
  } catch (err) {
    window.__toast?.(err.message || '文件解析失败')
  } finally {
    importing.value = false
  }
}

async function confirmImport() {
  if (!pendingImport.value) return
  importing.value = true
  try {
    const r = await importMyData(importMode.value, pendingImport.value.data)
    const n = r.imported || {}
    window.__toast?.(
      `导入完成：掌握度 ${n.mastery || 0}、错题 ${n.wrong_books || 0}、答疑 ${n.questions || 0}、练习 ${n.test_sessions || 0}`
    )
    pendingImport.value = null
  } catch (e) {
    window.__toast?.(e.message || '导入失败')
  } finally {
    importing.value = false
  }
}

// ---------- 演示账号 / 退出 ----------
async function enterDemo() {
  try {
    const r = await apiDemoLogin()
    applyLogin(r)
    window.__toast?.('已切换到演示账号')
    router.replace('/camera')
  } catch (e) {
    window.__toast?.(e.message || '进入演示账号失败')
  }
}

async function doLogout() {
  try {
    await apiLogout()
  } catch {
    /* 令牌可能已失效，忽略 */
  }
  clearLogin()
  router.replace('/login')
}

// ---------- 本地缓存 ----------
// 只清「可再生的临时数据」：上传断点记录等。
// 登录态、主题偏好、用户 id 必须保留，否则清个缓存就把人踢下线了。
const KEEP = ['spl_token', 'spl_user_id', 'spl_theme', 'spl_skin']
const cache = ref({ count: 0, kb: 0 })

function scanCache() {
  let count = 0
  let bytes = 0
  try {
    for (let i = 0; i < localStorage.length; i += 1) {
      const k = localStorage.key(i)
      if (!k || KEEP.includes(k)) continue
      count += 1
      bytes += (k.length + (localStorage.getItem(k) || '').length) * 2 // UTF-16
    }
  } catch {
    /* 隐私模式读不到 localStorage */
  }
  cache.value = { count, kb: Math.max(0, Math.round(bytes / 1024)) }
}

function clearCache() {
  let n = 0
  try {
    const drop = []
    for (let i = 0; i < localStorage.length; i += 1) {
      const k = localStorage.key(i)
      if (k && !KEEP.includes(k)) drop.push(k)
    }
    drop.forEach((k) => {
      localStorage.removeItem(k)
      n += 1
    })
    sessionStorage.clear()
  } catch {
    /* 同上 */
  }
  scanCache()
  window.__toast?.(n ? `已清理 ${n} 项本地缓存` : '没有可清理的缓存')
}

onMounted(scanCache)
</script>

<template>
  <div class="settings">
    <!-- ---------- 个人信息 ---------- -->
    <section class="card user-card">
      <div class="user-top">
        <div class="user-avatar"><Icon name="user" :size="24" :stroke="1.7" /></div>
        <div class="user-info">
          <div class="eyebrow">当前档案</div>
          <template v-if="editing">
            <div class="uid-field" style="margin-top: 6px">
              <input
                v-model="nameInput"
                maxlength="20"
                placeholder="输入昵称（最多 20 字）"
                aria-label="昵称"
                @keyup.enter="saveName"
              />
              <button class="btn primary" @click="saveName">保存</button>
            </div>
          </template>
          <template v-else>
            <h2>
              {{ displayName }}
              <span v-if="currentUser?.is_demo" class="chip on" style="margin-left: 6px; vertical-align: 2px">演示</span>
            </h2>
            <p>{{ currentUser?.email_masked || '演示账号（无需邮箱）' }}</p>
          </template>
        </div>
      </div>

      <div class="quick-users">
        <button v-if="!editing" class="chip" @click="startEdit">
          <Icon name="pencil" :size="13" :stroke="1.9" /> 修改昵称
        </button>
        <button v-else class="chip" @click="editing = false">取消</button>
        <button v-if="currentUser?.is_admin" class="chip brand" @click="enterDemo">
          <Icon name="sparkles" :size="13" :stroke="2" /> 进入演示账号
        </button>
        <button class="chip" @click="openExport">
          <Icon name="upload" :size="13" :stroke="1.9" /> 导出数据
        </button>
        <button class="chip" :disabled="importing" @click="pickImport">
          <Icon name="download" :size="13" :stroke="1.9" /> 导入数据
        </button>
        <button class="chip danger" @click="doLogout">退出登录</button>
        <input
          ref="importInput"
          type="file"
          accept=".json,application/json"
          hidden
          @change="onImportFile"
        />
      </div>

      <p class="hint user-hint">
        <template v-if="currentUser?.is_demo">
          演示账号可切换到其它用户查看数据；正式账号只能访问自己的数据。
        </template>
        <template v-else>
          数据保存在后端数据库，换设备后用邮箱验证码登录即可继续。
          换手机或重装 App 前，建议先「导出数据」留一份备份。
        </template>
      </p>
    </section>

    <!-- ---------- 应用设置 ---------- -->
    <section class="card">
      <div class="card-head">
        <span class="card-ico violet"><Icon name="grid" :size="20" /></span>
        <div class="card-head-text">
          <div class="card-title">应用设置</div>
          <div class="card-sub">只影响界面观感，不影响数据与功能</div>
        </div>
      </div>

      <div class="group">
        <div class="group-label">
          明暗模式
          <span class="group-hint">与界面风格互相独立，可任意组合</span>
        </div>
        <div class="mode-grid">
          <button
            v-for="m in MODES"
            :key="m.key"
            class="mode-opt"
            :class="{ on: mode === m.key }"
            @click="setMode(m.key)"
          >
            <Icon :name="m.icon" :size="18" :stroke="1.9" />
            <b>{{ m.label }}</b>
            <small>{{ m.desc }}</small>
          </button>
        </div>
      </div>

      <div class="group">
        <div class="group-label">
          界面风格
          <span class="group-hint">当前：{{ currentSkinLabel }}</span>
        </div>
        <div class="skin-grid">
          <button
            v-for="s in SKINS"
            :key="s.key"
            class="skin-opt"
            :class="[s.key, { on: skin === s.key }]"
            @click="setSkin(s.key)"
          >
            <!-- 缩略示意：用固定色块渲染两套风格本身，不跟随当前令牌 -->
            <span class="skin-prev" aria-hidden="true">
              <span class="pv-bar"></span>
              <span class="pv-hero"></span>
              <span class="pv-line"></span>
              <span class="pv-line short"></span>
              <span class="pv-card"></span>
            </span>
            <span class="skin-meta">
              <b>{{ s.label }}</b>
              <small>{{ s.desc }}</small>
              <span class="tag-row">
                <span v-for="t in s.tags" :key="t" class="tag">{{ t }}</span>
              </span>
            </span>
            <span v-if="skin === s.key" class="picked">
              <Icon name="check" :size="13" :stroke="3" />
            </span>
          </button>
        </div>
      </div>
    </section>

    <!-- ---------- 存储 ---------- -->
    <section class="card">
      <div class="card-head">
        <span class="card-ico"><Icon name="refresh" :size="20" /></span>
        <div class="card-head-text">
          <div class="card-title">存储</div>
          <div class="card-sub">清掉临时数据，不影响账号与学习记录</div>
        </div>
      </div>

      <div class="store-row">
        <div class="store-text">
          <b>本地缓存</b>
          <small v-if="cache.count">{{ cache.count }} 项 · 约 {{ cache.kb }} KB（上传断点等临时记录）</small>
          <small v-else>暂无缓存需要清理</small>
        </div>
        <button class="btn sm ghost" :disabled="!cache.count" @click="clearCache">清理</button>
      </div>
      <p class="note muted-sm">
        清理不会删除你的答疑、练习、错题与画像，也不会退出登录；只是把上传断点这类可再生的记录丢掉。
      </p>
    </section>

    <!-- ---------- 关于 ---------- -->
    <section class="card">
      <div class="card-head">
        <span class="card-ico"><Icon name="info" :size="20" /></span>
        <div class="card-head-text">
          <div class="card-title">关于</div>
          <div class="card-sub">智能拍照学习助手</div>
        </div>
      </div>
      <p class="note">
        界面风格与明暗模式相互独立：可以在「仿古纸感」下用深色，也可以在「现代简约」下用浅色。
        选择记在本机，下次打开自动恢复；换设备或清了浏览器数据会回到默认的「现代简约 + 浅色」。
      </p>
      <p class="note muted-sm">
        仿古纸感版的视觉由组员设计，两套主题共用同一套页面结构与业务逻辑。
      </p>
    </section>

    <!-- 导出说明：先把"存哪儿、什么格式、别丢"讲清楚，再让用户点 -->
    <teleport to="body">
      <div v-if="showExport" class="dlg-mask" @click.self="showExport = false">
        <div class="dlg">
          <h3>导出学习数据</h3>
          <ul class="dlg-list">
            <li><b>格式</b>：JSON（纯文本，可用记事本或任意编辑器打开查看）</li>
            <li>
              <b>文件名</b>：<code>{{ fallbackFilename(currentUser?.nickname) }}</code><br />
              <span class="dlg-sub">含昵称与精确到秒的时间，便于区分新旧备份</span>
            </li>
            <li>
              <b>保存位置</b>：
              <span class="dlg-sub">
                网页端保存到浏览器「下载」目录（可在浏览器下载记录里打开）；
                手机 App 优先存到手机「文档」目录，若系统限制则存到
                Android/data/com.learnmate.app/files/导出 并弹出保存面板。
              </span>
            </li>
            <li><b>内容</b>：账户、答疑记录、练习与作答、错题本、掌握度、诊断报告、用量统计</li>
            <li class="dlg-warn">
              文件内含你的学习记录，请妥善保存，不要随意发给他人或上传到公开网盘。
            </li>
          </ul>

          <div v-if="lastSaved" class="dlg-done">
            <Icon name="check" :size="15" :stroke="2.6" />
            <div>
              <b>已保存</b>
              <div class="dlg-sub">{{ lastSaved }}</div>
            </div>
          </div>

          <div class="dlg-actions">
            <button class="btn ghost" @click="showExport = false">关闭</button>
            <button class="btn primary" :disabled="exportBusy" @click="doExport">
              {{ exportBusy ? '导出中…' : lastSaved ? '再导一份' : '开始导出' }}
            </button>
          </div>
        </div>
      </div>
    </teleport>

    <!-- 导入确认：先亮出"这份文件里有什么"，再让用户选合并还是覆盖 -->
    <teleport to="body">
      <div v-if="pendingImport" class="dlg-mask" @click.self="pendingImport = null">
        <div class="dlg">
          <h3>导入学习数据</h3>
          <p class="dlg-file">{{ pendingImport.filename }}</p>
          <ul class="dlg-list">
            <li>答疑 {{ pendingImport.summary.questions || 0 }} 条</li>
            <li>练习 {{ pendingImport.summary.test_sessions || 0 }} 份（题目 {{ pendingImport.summary.test_questions || 0 }} 道）</li>
            <li>错题 {{ pendingImport.summary.wrong_books || 0 }} 条</li>
            <li>知识点掌握 {{ pendingImport.summary.mastery_points || 0 }} 个</li>
          </ul>

          <div class="dlg-choice">
            <label :class="{ on: importMode === 'merge' }">
              <input v-model="importMode" type="radio" value="merge" />
              <div>
                <b>合并到当前数据</b>
                <span class="dlg-sub">掌握度取较高分、错题累加、答疑按题目去重，不删现有记录（推荐）</span>
              </div>
            </label>
            <label :class="{ on: importMode === 'replace' }">
              <input v-model="importMode" type="radio" value="replace" />
              <div>
                <b>覆盖当前数据</b>
                <span class="dlg-sub">先清空现有学习记录再导入，账户本身不受影响。此操作不可恢复</span>
              </div>
            </label>
          </div>

          <div class="dlg-actions">
            <button class="btn ghost" @click="pendingImport = null">取消</button>
            <button class="btn primary" :disabled="importing" @click="confirmImport">
              {{ importing ? '导入中…' : '确认导入' }}
            </button>
          </div>
        </div>
      </div>
    </teleport>
  </div>
</template>

<style scoped>
.settings {
  padding: 14px 16px 24px;
  display: grid;
  gap: 12px;
}

/* ---------- 个人信息 ---------- */
.user-card {
  padding-top: 16px;
}

.user-top {
  display: flex;
  align-items: center;
  gap: 12px;
}

.user-avatar {
  display: grid;
  place-items: center;
  flex: 0 0 auto;
  width: 52px;
  height: 52px;
  border-radius: 18px;
  color: #fff;
  background: var(--grad);
  box-shadow: 0 8px 18px -8px rgba(76, 111, 255, 0.7);
}

.user-info {
  min-width: 0;
}

.user-info h2 {
  margin: 1px 0 2px;
  font-size: 18px;
  font-weight: 760;
  letter-spacing: -0.02em;
}

.user-info p {
  font-size: 11.5px;
  line-height: 1.5;
  color: var(--ink-3);
}

.uid-field {
  display: flex;
  gap: 8px;
  margin-top: 14px;
}

.uid-field input {
  flex: 1;
  min-width: 0;
}

.uid-field .btn {
  flex: 0 0 auto;
  padding: 0 20px;
}

.quick-users {
  display: flex;
  flex-wrap: wrap;
  gap: 7px;
  margin-top: 12px;
}

.user-hint {
  margin-top: 10px;
  margin-bottom: 0;
  font-size: 11px;
  line-height: 1.55;
}

.chip.danger {
  color: var(--err);
  border-color: color-mix(in srgb, var(--err) 34%, transparent);
}
.chip.danger:hover {
  background: var(--err-weak);
}

/* ---------- 应用设置 ---------- */
.group {
  margin-top: 14px;
}

.group-label {
  display: flex;
  align-items: baseline;
  gap: 8px;
  flex-wrap: wrap;
  font-size: 13px;
  font-weight: 600;
  color: var(--ink-2);
  margin-bottom: 9px;
}

.group-hint {
  font-size: 11.5px;
  font-weight: 400;
  color: var(--ink-3);
}

.mode-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 8px;
}

.mode-opt {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 3px;
  padding: 12px 6px 10px;
  border-radius: var(--radius-sm);
  border: 1.5px solid var(--line);
  background: var(--card);
  color: var(--ink-2);
  cursor: pointer;
  transition: border-color 0.18s var(--ease), background 0.18s var(--ease);
}

.mode-opt b {
  font-size: 12.5px;
  font-weight: 600;
  color: var(--ink);
}

.mode-opt small {
  font-size: 10.5px;
  color: var(--ink-3);
}

.mode-opt.on {
  border-color: var(--brand);
  background: var(--brand-weak);
}

.mode-opt.on b {
  color: var(--brand-ink);
}

.skin-grid {
  display: grid;
  gap: 10px;
}

.skin-opt {
  position: relative;
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 11px;
  border-radius: var(--radius-md);
  border: 1.5px solid var(--line);
  background: var(--card);
  text-align: left;
  cursor: pointer;
  transition: border-color 0.18s var(--ease), transform 0.18s var(--ease);
}

.skin-opt:active {
  transform: scale(0.985);
}

.skin-opt.on {
  border-color: var(--brand);
  background: var(--brand-weak);
}

.skin-prev {
  position: relative;
  flex: 0 0 auto;
  width: 74px;
  height: 58px;
  border-radius: 9px;
  overflow: hidden;
  border: 1px solid rgba(16, 24, 40, 0.08);
  display: block;
}

.skin-opt.modern .skin-prev {
  background: #eef2ff;
}
.skin-opt.modern .pv-bar {
  position: absolute;
  inset: 0 0 auto 0;
  height: 13px;
  background: linear-gradient(135deg, #4c6fff, #7b61ff);
}
.skin-opt.modern .pv-hero {
  position: absolute;
  left: 7px;
  right: 7px;
  top: 19px;
  height: 12px;
  border-radius: 4px;
  background: linear-gradient(135deg, #4c6fff, #8b5cf6);
  opacity: 0.85;
}
.skin-opt.modern .pv-card {
  position: absolute;
  left: 7px;
  right: 7px;
  bottom: 7px;
  height: 14px;
  border-radius: 4px;
  background: #fff;
  box-shadow: 0 1px 3px rgba(76, 111, 255, 0.18);
}

.skin-opt.paper .skin-prev {
  background: #f7f6ef;
  border-color: rgba(179, 154, 98, 0.45);
}
.skin-opt.paper .pv-bar {
  position: absolute;
  inset: 0 0 auto 0;
  height: 13px;
  background: #fdfcf7;
  border-bottom: 1px solid rgba(179, 154, 98, 0.45);
}
.skin-opt.paper .pv-hero {
  position: absolute;
  left: 7px;
  right: 7px;
  top: 19px;
  height: 12px;
  border-radius: 4px;
  background: linear-gradient(135deg, #e9f1e4, #d8e5d1);
  border: 1px solid rgba(143, 168, 148, 0.4);
}
.skin-opt.paper .pv-card {
  position: absolute;
  left: 7px;
  right: 7px;
  bottom: 7px;
  height: 14px;
  border-radius: 4px;
  background: #fdfcf7;
  border: 1px solid rgba(143, 168, 148, 0.35);
}

.pv-line {
  position: absolute;
  left: 7px;
  right: 7px;
  height: 2px;
  border-radius: 2px;
  opacity: 0;
}

.skin-meta {
  display: grid;
  gap: 2px;
  min-width: 0;
}

.skin-meta b {
  font-size: 13.5px;
  font-weight: 600;
  color: var(--ink);
}

.skin-meta small {
  font-size: 11.5px;
  color: var(--ink-3);
}

.tag-row {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  margin-top: 3px;
}

.tag-row .tag {
  font-size: 10px;
  padding: 1px 6px;
}

.picked {
  position: absolute;
  top: 8px;
  right: 8px;
  width: 18px;
  height: 18px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  background: var(--brand);
  color: #fff;
}

/* ---------- 存储 ---------- */
.store-row {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-top: 12px;
  padding: 11px 12px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--line);
  background: var(--card-2);
}

.store-text {
  min-width: 0;
}

.store-text b {
  display: block;
  font-size: 13px;
  font-weight: 600;
  color: var(--ink);
}

.store-text small {
  display: block;
  font-size: 11.5px;
  color: var(--ink-3);
}

.store-row .btn {
  margin-left: auto;
  flex: 0 0 auto;
}

/* ---------- 说明 ---------- */
.note {
  margin: 10px 0 0;
  font-size: 12.5px;
  line-height: 1.75;
  color: var(--ink-2);
}

.muted-sm {
  margin-top: 6px;
  font-size: 11.5px;
  color: var(--ink-3);
}

/* ---------- 导出 / 导入对话框 ---------- */
.dlg-mask {
  position: fixed;
  inset: 0;
  z-index: 95;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 18px;
  background: rgba(12, 16, 28, 0.55);
  backdrop-filter: blur(3px);
}

.dlg {
  width: 100%;
  max-width: 420px;
  max-height: 84vh;
  overflow: auto;
  padding: 18px 18px 14px;
  border-radius: 18px;
  background: var(--card);
  color: var(--ink);
  box-shadow: 0 24px 60px -20px rgba(10, 16, 32, 0.5);
}

.dlg h3 {
  margin: 0 0 10px;
  font-size: 16px;
  font-weight: 700;
}

.dlg-list {
  margin: 0 0 12px;
  padding-left: 18px;
  font-size: 13px;
  line-height: 1.75;
  color: var(--ink-2);
}

.dlg-list code {
  padding: 1px 5px;
  border-radius: 5px;
  background: var(--card-2);
  font-size: 12px;
  word-break: break-all;
}

.dlg-sub {
  display: inline-block;
  margin-top: 2px;
  font-size: 12px;
  line-height: 1.6;
  color: var(--ink-3);
}

.dlg-warn {
  color: var(--err);
}

.dlg-done {
  display: flex;
  gap: 8px;
  align-items: flex-start;
  margin-bottom: 10px;
  padding: 10px 12px;
  border-radius: 12px;
  background: var(--ok-weak);
  color: var(--ok);
  font-size: 13px;
}

.dlg-file {
  margin: 0 0 8px;
  font-size: 12px;
  color: var(--ink-3);
  word-break: break-all;
}

.dlg-choice {
  display: grid;
  gap: 8px;
  margin: 4px 0 12px;
}

.dlg-choice label {
  display: flex;
  gap: 9px;
  align-items: flex-start;
  padding: 10px 12px;
  border: 1px solid var(--line);
  border-radius: 12px;
  cursor: pointer;
  font-size: 13.5px;
}

.dlg-choice label.on {
  border-color: var(--brand);
  background: var(--brand-weak);
}

.dlg-choice input {
  margin-top: 3px;
  accent-color: var(--brand);
}

.dlg-choice b {
  display: block;
  font-weight: 650;
}

.dlg-actions {
  display: flex;
  gap: 8px;
  justify-content: flex-end;
}

@media (min-width: 640px) {
  .skin-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}
</style>
