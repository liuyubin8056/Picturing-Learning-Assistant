<script setup>
import { computed } from 'vue'
import { mode, setMode, skin, setSkin } from '../store/theme'
import Icon from '../components/Icon.vue'

defineOptions({ name: 'SettingsView' })

const MODES = [
  { key: 'light', label: '浅色', icon: 'sun', desc: '默认' },
  { key: 'dark', label: '深色', icon: 'moon', desc: '夜间护眼' },
  { key: 'system', label: '跟随系统', icon: 'monitor', desc: '随手机切换' },
]

const SKINS = [
  {
    key: 'modern',
    label: '现代简约',
    desc: '靛蓝紫渐变，明快轻透',
    tags: ['默认', '卡片圆角'],
  },
  {
    key: 'paper',
    label: '仿古纸感',
    desc: '暖白纸纹、墨绿与朱印',
    tags: ['衬线标题', '四角纹样'],
  },
]

const currentSkinLabel = computed(
  () => SKINS.find((s) => s.key === skin.value)?.label || '现代简约'
)
</script>

<template>
  <div class="settings">
    <section class="card">
      <div class="card-head">
        <span class="card-ico violet"><Icon name="sun" :size="20" /></span>
        <div class="card-head-text">
          <div class="card-title">外观</div>
          <div class="card-sub">只影响界面观感，不影响数据与功能</div>
        </div>
      </div>

      <div class="group">
        <div class="group-label">
          明暗模式
          <span class="group-hint">深浅两套是独立的，可以任意组合</span>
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

    <section class="card">
      <div class="card-head">
        <span class="card-ico"><Icon name="info" :size="20" /></span>
        <div class="card-head-text">
          <div class="card-title">说明</div>
          <div class="card-sub">切换即时生效，不用刷新页面</div>
        </div>
      </div>
      <p class="note">
        界面风格与明暗模式是两件独立的事：可以在「仿古纸感」下用深色，
        也可以在「现代简约」下用浅色。选择会记在本机，下次打开自动恢复；
        换设备或清了浏览器数据会回到默认的「现代简约 + 浅色」。
      </p>
      <p class="note muted-sm">
        仿古纸感版的视觉由组员设计，两套主题共用同一套页面结构与业务逻辑。
      </p>
    </section>
  </div>
</template>

<style scoped>
.settings {
  padding: 14px 16px 24px;
  display: grid;
  gap: 12px;
}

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

/* ---------- 明暗模式 ---------- */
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

/* ---------- 界面风格 ---------- */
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

/* 现代版缩略：蓝紫渐变条 + 白卡 */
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

/* 纸感缩略：米纸底 + 墨绿条 + 金线 */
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

@media (min-width: 640px) {
  .skin-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}
</style>
