# CSS 设计要点

`build_ppt.py` 内置一套已经调过几十轮的 CSS。如果你需要二次定制（改字号、改间距、加新页等），先理解这些设计意图，再改 —— 不然容易把已经平衡的版式破坏掉。

## 色彩系统

四个 bucket 各占一种颜色，索引 0 → 3 依次为：

| idx | bucket 默认 | hex | rgba_card | 字符渐变 |
|---|---|---|---|---|
| 0 | 人 / 第一类 | `#7FE4FF` 青 | `127,228,255` | `#1A4A6E → #0E2244` |
| 1 | 产 / 第二类 | `#8CB4FF` 蓝 | `140,180,255` | `#1E3C7A → #0E2244` |
| 2 | 销 / 第三类 | `#B79CFF` 紫 | `183,156,255` | `#3B2A7A → #0E2244` |
| 3 | 客 / 第四类 | `#FF9CE6` 粉 | `255,156,230` | `#6E2A6E → #2A0E44` |

**渐变规律**：每个 bucket 同时提供 3 个值：
1. `hex` — 用作高亮边、文字渐变止点
2. `rgba_card` — 用作半透明卡片背景与边框，`.13` 透明度起手
3. `char_grad` — bucket 大字符的深色渐变

`gen_css()` 会把这三个值注入到 `.atlas-col-<key>`, `.atlas-chip-<key>`, `.p1line-<key>`, `.chain-card-<key>` 等 CSS 选择器，因此**新加 bucket = 直接在 PALETTE 加一条**。

## 1280×720 基准画布

所有页面都在 1280×720 的 `.stageWrap` 里绘制，外层用 `transform:scale(k)` 缩放到视口。
JS 的 `fit()` 自动取 `min(w/1280, h/720)`，无论横屏纵屏都不会黑边。

**改画布尺寸的话** 同步改：
1. `.stageWrap { width:1280px; height:720px; }`
2. `.slide   { width:1280px; height:720px; }`
3. JS `fit()` 里的两个除数

## 第 1 页（开场页）

- 整页是绝对定位，`.stage1 { left:72px; top:200px; max-width:760px; }`
  → 留出右边约 520px 给主视觉人物
- 标题字号 52、行高 1.35、`font-weight:800`
- `.h1 .accent` 用三段线性渐变实现彩虹字
- 四段金句 `.p1line` 每条 38×38 的字符块 + ——分隔符 + 14~16px 正文
- `.p1lines { gap:12px; max-width:720px; }` —— max-width 限制是为了不覆盖右侧人物
- `.p1line` 背景用 `linear-gradient(90deg, rgba(...,.22), rgba(8,14,42,.55) 70%)`，70% 让色彩在右侧自然淡出

## 全景图页（Atlas）

布局核心思想：**每列的视觉重量 ∝ 该 bucket 的场景数**。

### 列宽

```python
weights = [bucket_counts[b] for b in buckets]
s = sum(weights)
fracs = [0.85 + (w/s) * 1.8 for w in weights]   # 0.85 是最小宽度系数
grid-template-columns: <f1>fr <f2>fr ...
```

- 0.85 保底，避免极少数量的列被压成纸条
- 1.8 是放大系数，再大会让最大列吞掉小列

### 每行 chip 数

```python
chips_per_row = {
    f >= 1.3: 3,
    f >= 1.1: 3,
    f >= 0.95: 3,
    else: 2,
}
```

整体偏好 3 列 chip，只有最窄列退化为 2 列，保证字号统一。

### chip 大小统一

每个子类 `.atlas-cat` 都带 `data-rows="N"`（N=ceil(场景数/chips_per_row)，封顶 4）。
CSS 里 `.atlas-cat[data-rows="N"] { flex:N N 0 }` 让各子类按行数正比占据列高 → 所有 chip 在 grid 内 `grid-auto-rows:1fr` 一律等高等宽。

### 字号梯度

| 元素 | 字号 | 说明 |
|---|---|---|
| `.h2t` 大标题 | 24px | 顶部居中 |
| `.h2s` 副标 | 11px | 字距 .32em |
| `.atlas-char` bucket 大字符 | 20px | 32×32 色块 |
| `.atlas-lbl` bucket 英文标 | 10px | 字距 .05em |
| `.atlas-cnt2` 总数徽章 | 16px | 圆角 999 |
| `.atlas-cn` 子类标题 | 10px | 字距 .08em |
| `.atlas-cnt` 子类计数 | 9px | 圆角 999 |
| `.atlas-chip` | 10.5px | 行高 1.05 |

**chip 字号 10.5 是反复试出来的**，再小看不清，再大会让 4 字短名挤不下 3 列。如果用户场景普遍超过 4 字，要么收缩短名，要么把 chip 字号降到 9.5。

## 链路页（Chain，可选）

简洁的 auto-fit 网格 `repeat(auto-fit, minmax(220px, 1fr))`。每张卡片：
- 36×36 编号方块（bucket 渐变色）
- 一行 tag「bucket · 短分类」
- 大字号 team 名 + 小字号 work 名

这页是非必需，默认 `build_ppt.py` 跳过；只有传 `--include-chain` 才生成。

## 通用细节

- 所有半透明背景统一用 `rgba(8,14,42,.55)` 作底，营造"夜空玻璃"的一致感
- `backdrop-filter:blur(3~4px)` 模糊背景图
- `box-shadow:0 6px 18px rgba(0,0,0,.4)` 给卡片留浮起感
- 页码 `.pageno` 固定 right:36px / bottom:24px，色 `#6E80B8` 字号 12px 字距 .2em
- 字体优先 `PingFang SC, Microsoft YaHei, Helvetica Neue, Arial`

## 改图避坑

1. **新增第 5 个 bucket** → palette 会循环复用第 1 色，最好先合并子类
2. **想加动画/流光** → 之前用户明确反对过，默认请保持静态；若用户主动要再加
3. **背景 logo 在左上以外位置** → 调 `.stage1 top/left` 和 `.atlas-stage top/left`
4. **想让 chip 显示完整长名** → `.atlas-chip` 改 `white-space:normal` + `min-height` 适当放开；但要同时把 `grid-auto-rows:1fr` 改成 `auto`，否则会变形
5. **大屏(2K/4K)显示糊** → 已经用 scale 缩放，应当锐利；若仍糊，检查 base64 背景图原图分辨率
