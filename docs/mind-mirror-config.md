# 心镜视觉系统 · 配置说明

## 呼吸参数

在 `MindMirror.vue` 中修改 `BREATH_CONFIG` 可调整呼吸节奏与涟漪：

```javascript
const BREATH_CONFIG = {
  basePulse: {
    period: 4000,           // 基础脉动周期（毫秒），4 秒
    opacityRange: [0.88, 1.0],  // 镜面透明度范围
    scaleRange: [0.99, 1.01]    // 镜面缩放范围
  },
  ripplePulse: {
    period: 10000,         // 涟漪周期
    waveCount: 3,
    waveSpeed: 0.05
  },
  layers: {
    layer1: 3000,   // 基础心跳（快速浅层）3 秒
    layer2: 8000,   // 情感共鸣（中层主节奏）8 秒
    layer3: 21000   // 存在韵律（深层慢节奏）21 秒，可对应 4-7-8 呼吸法
  }
};
```

- **4-7-8 呼吸法**：吸气 4 秒 → 保持 7 秒 → 呼气 8 秒，可将 `layer1/layer2/layer3` 设为 `4000/7000/8000` 与引导式呼吸同步。

## 情绪 → 颜色与视觉

在组件内 `getEmotionColor(emotion)` 中配置情绪类型对应的 HSL 颜色：

| 情绪类型 | 默认色调 | 说明 |
|---------|----------|------|
| calm    | 蓝 220°  | 平静/中性，水平涟漪，节奏稳定 |
| joy     | 金 45°   | 喜悦，星点更亮、周期更短 |
| sad     | 深蓝 240° | 悲伤，涟漪向下感、星点稀疏 |
| anxious | 红 0°    | 焦虑，涟漪快、小，闪烁更急促 |
| mixed   | 紫 280°  | 混合情绪，多色层叠 |

修改 `getEmotionColor()` 的返回值即可更换主题色。

## 粒子数量与性能

- `MAX_PARTICLES`：最大星点数量（默认 50）
- `PARTICLE_POOL_SIZE`：对象池大小（默认 60）
- 实际粒子数由 `mindState.arousal` 推导：`30 + 20 * arousal`，情绪越强星点越多
- 若掉帧，可在 `initParticles()` 中降低 `particlesActive` 上限

## 交互

- **鼠标悬停**：镜面轻微放大，星点向光标聚集
- **点击镜面**：生成一次自定义涟漪（当前情绪颜色）
- **长按 2 秒**：进入「深度呼吸模式」，所有动画减速 50%，约 15 秒后自动退出

## 深度呼吸模式

`deepBreathMode === true` 时，`animTime` 累积速度减半，镜面与涟漪、星点节奏整体变慢，便于配合冥想或呼吸练习。
