import { computed, ref, watch } from 'vue'

// 两套独立的偏好：
//   theme —— 明暗（light / dark / system），影响颜色令牌
//   skin  —— 界面风格（modern 现代 / paper 仿古纸感），影响整套视觉
// 两者正交，可以「纸感 + 深色」组合。
// index.html 的内联脚本会在首屏前先应用一次，避免闪白/闪现代版。
const THEME_KEY = 'spl_theme'
const SKIN_KEY = 'spl_skin'

const media = typeof window !== 'undefined' && window.matchMedia
  ? window.matchMedia('(prefers-color-scheme: dark)')
  : null

const savedTheme = typeof localStorage !== 'undefined' ? localStorage.getItem(THEME_KEY) : null
const savedSkin = typeof localStorage !== 'undefined' ? localStorage.getItem(SKIN_KEY) : null

// 默认浅色 + 现代版：进入应用先看到原本的主界面，另两套由用户主动选
export const mode = ref(['light', 'dark', 'system'].includes(savedTheme) ? savedTheme : 'light')
export const theme = ref(
  mode.value === 'system' ? (media && media.matches ? 'dark' : 'light') : mode.value
)

export const SKINS = [
  { key: 'modern', label: '现代简约' },
  { key: 'paper', label: '仿古纸感' },
]

export const skin = ref(savedSkin === 'paper' ? 'paper' : 'modern')
export const isPaper = computed(() => skin.value === 'paper')

// 不同皮肤的浏览器地址栏配色（移动端状态栏会跟着变）
const THEME_COLOR = {
  modern: { light: '#F4F6FD', dark: '#0A0F1E' },
  paper: { light: '#F7F6EF', dark: '#101510' },
}

function apply(value, skinValue) {
  const root = document.documentElement
  root.dataset.theme = value
  root.dataset.skin = skinValue
  root.style.colorScheme = value
  const meta = document.querySelector('meta[name="theme-color"]')
  if (meta) meta.setAttribute('content', THEME_COLOR[skinValue]?.[value] || '#FFFFFF')
}

function sync() {
  theme.value = mode.value === 'system'
    ? (media && media.matches ? 'dark' : 'light')
    : mode.value
}

apply(theme.value, skin.value)

watch([theme, skin], ([t, s]) => apply(t, s))

watch(mode, (value) => {
  try {
    localStorage.setItem(THEME_KEY, value)
  } catch {
    /* 隐私模式下忽略 */
  }
  sync()
})

watch(skin, (value) => {
  try {
    localStorage.setItem(SKIN_KEY, value)
  } catch {
    /* 同上 */
  }
})

if (media && media.addEventListener) {
  media.addEventListener('change', () => {
    if (mode.value === 'system') sync()
  })
}

export function setMode(value) {
  mode.value = value === 'dark' || value === 'light' ? value : 'system'
}

// 兼容旧调用
export function setTheme(value) {
  setMode(value)
}

export function toggleTheme() {
  setMode(theme.value === 'dark' ? 'light' : 'dark')
}

// 恢复「跟随系统」
export function followSystem() {
  setMode('system')
}

export function setSkin(value) {
  skin.value = value === 'paper' ? 'paper' : 'modern'
}
