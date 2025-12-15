# 基于PCA的自动方向检测 - 使用说明

## ✅ 已完成的功能

### 1. **3D轨迹可视化**
- ✅ 生成了 `trajectory_3d.png` 文件
- 包含3个子图：
  - 3D轨迹图（所有坐标点的3D分布）
  - XY平面投影
  - XZ平面投影（深度方向，通常是主要运动平面）
- 在图上标注了PCA主方向（红色箭头）和相反方向（蓝色箭头）

### 2. **PCA自动找主方向**
- ✅ 使用特征值分解（类似PCA）找到数据分布最长的轴
- ✅ 主方向向量：`[0.043, -0.160, 0.986]`
- ✅ 解释方差：**99.7%**（说明数据几乎完全沿着这个方向分布）
- ✅ 这意味着：人的运动主要是沿着Z轴（深度方向），符合"走直线"的特征

### 3. **5帧滑动窗口平滑**
- ✅ 使用5帧的滑动窗口对位置进行平均
- ✅ 减少骨架抖动的影响
- ✅ 速度计算使用窗口开始和结束的帧（增大时间差，减少噪声）

### 4. **基于PCA主方向的速度和方向计算**
- ✅ 速度向量投影到PCA主方向上
- ✅ 使用点积判断是朝向A还是B方向
- ✅ 输出 `Projected_Speed`（在主方向上的投影速度）

## 📊 结果分析

从你的数据看：
- **PCA主方向**: `[0.043, -0.160, 0.986]`
  - 主要是Z轴方向（0.986），说明运动主要在深度方向
  - X和Y分量很小，符合直线运动
- **解释方差**: 99.7%
  - 说明数据几乎完全沿着这个方向分布
  - 非常符合"走直线"的假设
- **方向分布**:
  - Towards A: 151帧 (52.2%)
  - Towards B: 123帧 (42.6%)
  - 说明人在A和B方向之间往返

## 📁 输出文件

### 1. `pelvis_data_pca_direction.csv`
包含以下列：
- 原有列：Frame, Time_sec, Pelvis_X/Y/Z, Velocity_mm_s
- 新增列：
  - `Speed_m_s`: 速率（m/s）
  - `Direction`: 方向（Towards A/B/Stationary）
  - `Dot_Product`: 点积值（速度向量在主方向上的投影）
  - `Projected_Speed`: 在主方向上的投影速度（m/s）
  - `Velocity_X/Y/Z`: 速度向量分量

### 2. `trajectory_3d.png`
3D轨迹可视化图，包含：
- 所有坐标点的3D分布
- PCA主方向标注
- XY和XZ平面投影

## 🔑 核心实现

### PCA主方向计算
```python
# 1. 中心化数据
centered_positions = positions - mean(positions)

# 2. 计算协方差矩阵
cov_matrix = cov(centered_positions)

# 3. 特征值分解
eigenvalues, eigenvectors = eig(cov_matrix)

# 4. 第一主成分（最大特征值对应的特征向量）就是主方向
principal_direction = eigenvectors[0]  # 解释方差99.7%
```

### 速度计算（5帧窗口）
```python
# 使用窗口开始和结束的帧计算速度
start_pos = window[0]  # 5帧前的平均位置
end_pos = window[-1]   # 当前平均位置
velocity = (end_pos - start_pos) / (end_time - start_time)
```

### 方向判断
```python
# 速度向量投影到PCA主方向
dot_product = velocity_vector · principal_direction

if dot_product > 0: "Towards A"
if dot_product < 0: "Towards B"
```

## 💡 优势

1. **自动找方向**：不需要手动指定方向向量，PCA自动找到数据分布最长的轴
2. **适应性强**：无论人是沿着X、Y还是Z轴走，都能自动找到主方向
3. **去噪效果好**：5帧滑动窗口 + 增大时间差，有效减少抖动
4. **可视化直观**：3D图清晰显示运动轨迹和主方向

## 🎯 使用方法

```bash
python calculate_direction_pca.py
```

会自动：
1. 读取 `pelvis_data.csv`
2. 进行PCA分析找到主方向
3. 生成3D轨迹图
4. 计算每帧的速度和方向
5. 保存到 `pelvis_data_pca_direction.csv`

## 📈 查看结果

1. **查看3D图**：打开 `trajectory_3d.png`
2. **查看数据**：打开 `pelvis_data_pca_direction.csv`
3. **分析方向**：查看 `Direction` 和 `Dot_Product` 列

## 🔍 PCA结果解读

你的PCA结果显示：
- **主方向**: `[0.043, -0.160, 0.986]`
  - Z分量（0.986）远大于X（0.043）和Y（-0.160）
  - 说明运动主要在Z轴（深度方向）
- **解释方差99.7%**：说明数据几乎完全沿着这个方向，非常符合直线运动

这意味着：
- 人主要是前后移动（深度方向）
- 左右和上下移动很小
- 完全符合"走直线"的假设

