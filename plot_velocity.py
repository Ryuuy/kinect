"""
第二步：从CSV生成速度图
- 图1：所有点的原始速度（每帧的速度）
- 图2：滑动窗口平均后的速度
横轴：时间，纵轴：速度（有正负，基于PCA主方向投影）
"""
import sys
import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D

# 设置UTF-8编码
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# 设置matplotlib支持中文
plt.rcParams['font.sans-serif'] = ['SimHei', 'Arial Unicode MS', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False


def calculate_pca_direction(positions):
    """
    计算PCA主方向
    
    参数:
        positions: 所有位置数据，形状为 (n_samples, 3)
    
    返回:
        principal_direction: 主方向向量（单位向量）
        explained_variance_ratio: 解释方差比例
    """
    # 转换为米
    positions_m = np.array(positions) / 1000.0
    
    # 中心化数据（减去均值）
    mean_pos = np.mean(positions_m, axis=0)
    centered_positions = positions_m - mean_pos
    
    # 计算协方差矩阵
    cov_matrix = np.cov(centered_positions.T)
    
    # 特征值分解
    eigenvalues, eigenvectors = np.linalg.eig(cov_matrix)
    
    # 按特征值从大到小排序
    idx = eigenvalues.argsort()[::-1]
    eigenvalues = eigenvalues[idx]
    eigenvectors = eigenvectors[:, idx]
    
    # 第一主成分就是主方向（对应最大特征值的特征向量）
    principal_direction = eigenvectors[:, 0]
    
    # 计算解释方差比例
    total_variance = np.sum(eigenvalues)
    explained_variance_ratio = eigenvalues / total_variance
    
    # 确保主方向是单位向量
    principal_direction = principal_direction / np.linalg.norm(principal_direction)
    
    return principal_direction, explained_variance_ratio[0]


def calculate_velocity_vector(pos1, time1, pos2, time2):
    """
    计算速度向量
    
    参数:
        pos1, pos2: 位置向量 [x, y, z] (单位: 毫米)
        time1, time2: 时间戳 (单位: 秒)
    
    返回:
        velocity_vec: 速度向量 [vx, vy, vz] (单位: m/s)
    """
    # 转换为米
    pos1_m = np.array(pos1) / 1000.0
    pos2_m = np.array(pos2) / 1000.0
    
    # 计算时间差
    dt = time2 - time1
    
    if dt <= 0:
        return np.array([0.0, 0.0, 0.0])
    
    # 计算速度向量
    velocity_vec = (pos2_m - pos1_m) / dt
    
    return velocity_vec


def calculate_projected_velocity(velocity_vec, principal_direction):
    """
    计算速度在主方向上的投影（有正负）
    
    参数:
        velocity_vec: 速度向量 [vx, vy, vz] (单位: m/s)
        principal_direction: PCA主方向向量（单位向量）
    
    返回:
        projected_velocity: 投影速度（m/s），正负表示方向
    """
    return np.dot(velocity_vec, principal_direction)


def smooth_with_window(values, window_size):
    """
    使用滑动窗口平滑数据
    
    参数:
        values: 原始数据数组
        window_size: 窗口大小
    
    返回:
        smoothed: 平滑后的数据
    """
    smoothed = []
    for i in range(len(values)):
        start_idx = max(0, i - window_size + 1)
        end_idx = i + 1
        window_values = values[start_idx:end_idx]
        smoothed.append(np.mean(window_values))
    return np.array(smoothed)


def plot_3d_trajectory(positions, principal_direction, output_file="trajectory_3d.png"):
    """
    绘制3D轨迹图和PCA主方向
    
    参数:
        positions: 所有位置数据（单位：毫米）
        principal_direction: PCA主方向向量
        output_file: 输出文件名
    """
    positions_array = np.array(positions) / 1000.0  # 转换为米
    
    # 计算中心点
    mean_pos = np.mean(positions_array, axis=0)
    centered_positions = positions_array - mean_pos
    
    # 创建图形
    fig = plt.figure(figsize=(15, 5))
    
    # 子图1: 3D轨迹
    ax1 = fig.add_subplot(131, projection='3d')
    ax1.scatter(positions_array[:, 0], positions_array[:, 1], positions_array[:, 2], 
                c=range(len(positions_array)), cmap='viridis', s=10, alpha=0.6)
    ax1.set_xlabel('X (m)')
    ax1.set_ylabel('Y (m)')
    ax1.set_zlabel('Z (m)')
    ax1.set_title('3D Trajectory (All Points)')
    
    # 绘制PCA主方向
    if principal_direction is not None:
        # 主方向向量（放大以便可视化）
        scale = np.std(centered_positions) * 2
        direction_vec = principal_direction * scale
        
        ax1.quiver(mean_pos[0], mean_pos[1], mean_pos[2],
                   direction_vec[0], direction_vec[1], direction_vec[2],
                   color='red', arrow_length_ratio=0.3, linewidth=3, label='PCA Principal Direction')
        ax1.quiver(mean_pos[0], mean_pos[1], mean_pos[2],
                   -direction_vec[0], -direction_vec[1], -direction_vec[2],
                   color='blue', arrow_length_ratio=0.3, linewidth=3, label='Opposite Direction')
        ax1.legend()
    
    # 子图2: XY平面投影
    ax2 = fig.add_subplot(132)
    ax2.scatter(positions_array[:, 0], positions_array[:, 1], 
                c=range(len(positions_array)), cmap='viridis', s=10, alpha=0.6)
    ax2.set_xlabel('X (m)')
    ax2.set_ylabel('Y (m)')
    ax2.set_title('XY Projection')
    ax2.grid(True, alpha=0.3)
    ax2.set_aspect('equal', adjustable='box')
    
    # 子图3: XZ平面投影（通常是主要运动平面）
    ax3 = fig.add_subplot(133)
    ax3.scatter(positions_array[:, 0], positions_array[:, 2], 
                c=range(len(positions_array)), cmap='viridis', s=10, alpha=0.6)
    ax3.set_xlabel('X (m)')
    ax3.set_ylabel('Z (m)')
    ax3.set_title('XZ Projection (Depth)')
    ax3.grid(True, alpha=0.3)
    ax3.set_aspect('equal', adjustable='box')
    
    # 在XZ平面上绘制主方向
    if principal_direction is not None:
        scale = np.std(centered_positions) * 2
        direction_vec = principal_direction * scale
        ax3.arrow(mean_pos[0], mean_pos[2],
                  direction_vec[0], direction_vec[2],
                  head_width=0.1, head_length=0.1, fc='red', ec='red', linewidth=2, label='PCA Direction')
        ax3.arrow(mean_pos[0], mean_pos[2],
                  -direction_vec[0], -direction_vec[2],
                  head_width=0.1, head_length=0.1, fc='blue', ec='blue', linewidth=2, label='Opposite')
        ax3.legend()
    
    plt.tight_layout()
    plt.savefig(output_file, dpi=150, bbox_inches='tight')
    print(f"✅ 3D轨迹图已保存: {output_file}")
    plt.close()


def main():
    print("="*60)
    print("第二步：从CSV生成速度图")
    print("="*60)
    
    # 配置文件路径
    CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
    input_csv = os.path.join(CURRENT_DIR, "pelvis_data.csv")
    
    # 检查输入文件是否存在
    if not os.path.exists(input_csv):
        print(f"❌ 错误: 找不到输入文件 {input_csv}")
        print("   请先运行 ske.py 生成 pelvis_data.csv")
        return
    
    # 读取数据
    print(f"\n📂 读取数据: {input_csv}")
    try:
        df = pd.read_csv(input_csv)
        print(f"✅ 成功读取 {len(df)} 行数据")
    except Exception as e:
        print(f"❌ 读取文件失败: {e}")
        return
    
    # 检查必要的列
    required_columns = ['Frame', 'Time_sec', 'Pelvis_X', 'Pelvis_Y', 'Pelvis_Z']
    missing_columns = [col for col in required_columns if col not in df.columns]
    if missing_columns:
        print(f"❌ 错误: 缺少必要的列: {missing_columns}")
        return
    
    # 提取所有位置数据用于PCA
    print(f"\n🔍 进行PCA分析，找到主方向...")
    positions = []
    for idx, row in df.iterrows():
        pos = [row['Pelvis_X'], row['Pelvis_Y'], row['Pelvis_Z']]
        positions.append(pos)
    
    # 计算PCA主方向
    principal_direction, explained_variance = calculate_pca_direction(positions)
    print(f"   PCA主方向: {principal_direction}")
    print(f"   解释方差: {explained_variance:.1%}")
    
    # 生成3D轨迹图
    print(f"\n📈 生成3D轨迹图...")
    trajectory_file = os.path.join(CURRENT_DIR, "trajectory_3d.png")
    plot_3d_trajectory(positions, principal_direction, trajectory_file)
    
    # 计算每帧的速度（投影到主方向）
    print(f"\n🔄 计算速度...")
    projected_velocities = []
    times = []
    
    for i in range(len(df)):
        row = df.iloc[i]
        current_time = row['Time_sec']
        current_pos = [row['Pelvis_X'], row['Pelvis_Y'], row['Pelvis_Z']]
        
        if i == 0:
            # 第一帧，速度为0
            projected_velocities.append(0.0)
        else:
            # 计算与前一刻的速度
            prev_row = df.iloc[i-1]
            prev_time = prev_row['Time_sec']
            prev_pos = [prev_row['Pelvis_X'], prev_row['Pelvis_Y'], prev_row['Pelvis_Z']]
            
            # 计算速度向量
            velocity_vec = calculate_velocity_vector(prev_pos, prev_time, current_pos, current_time)
            
            # 投影到主方向（有正负）
            projected_vel = calculate_projected_velocity(velocity_vec, principal_direction)
            projected_velocities.append(projected_vel)
        
        times.append(current_time)
    
    projected_velocities = np.array(projected_velocities)
    times = np.array(times)
    
    # 使用5帧滑动窗口平滑
    print(f"   使用5帧滑动窗口平滑...")
    WINDOW_SIZE = 5
    smoothed_velocities = smooth_with_window(projected_velocities, WINDOW_SIZE)
    
    # 绘制图形
    print(f"\n📈 生成速度图...")
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 10))
    
    # 图1：所有点的原始速度
    ax1.plot(times, projected_velocities, 'b-', linewidth=1.5, alpha=0.7, label='原始速度')
    ax1.axhline(y=0, color='k', linestyle='--', linewidth=0.5, alpha=0.3)
    ax1.set_xlabel('时间 (秒)', fontsize=12)
    ax1.set_ylabel('速度 (m/s)', fontsize=12)
    ax1.set_title('原始速度（所有点）', fontsize=14, fontweight='bold')
    ax1.grid(True, alpha=0.3)
    ax1.legend()
    
    # 图2：滑动窗口平均后的速度
    ax2.plot(times, smoothed_velocities, 'r-', linewidth=2, label=f'滑动窗口平均速度 (窗口={WINDOW_SIZE}帧)')
    ax2.axhline(y=0, color='k', linestyle='--', linewidth=0.5, alpha=0.3)
    ax2.set_xlabel('时间 (秒)', fontsize=12)
    ax2.set_ylabel('速度 (m/s)', fontsize=12)
    ax2.set_title('滑动窗口平均速度', fontsize=14, fontweight='bold')
    ax2.grid(True, alpha=0.3)
    ax2.legend()
    
    plt.tight_layout()
    
    # 保存图片
    output_file = os.path.join(CURRENT_DIR, "velocity_plot.png")
    plt.savefig(output_file, dpi=150, bbox_inches='tight')
    print(f"✅ 速度图已保存: {output_file}")
    plt.close()
    
    # 打印统计信息
    print(f"\n📊 统计信息:")
    print(f"   总帧数: {len(df)}")
    print(f"   时间范围: {times[0]:.2f}s - {times[-1]:.2f}s")
    print(f"   原始速度范围: {projected_velocities.min():.3f} ~ {projected_velocities.max():.3f} m/s")
    print(f"   平均速度范围: {smoothed_velocities.min():.3f} ~ {smoothed_velocities.max():.3f} m/s")
    print(f"   原始速度均值: {projected_velocities.mean():.3f} m/s")
    print(f"   平均速度均值: {smoothed_velocities.mean():.3f} m/s")
    
    # 统计正负速度
    positive_count = np.sum(projected_velocities > 0)
    negative_count = np.sum(projected_velocities < 0)
    zero_count = np.sum(projected_velocities == 0)
    print(f"\n   方向统计（原始速度）:")
    print(f"     正向: {positive_count} 帧 ({positive_count/len(df)*100:.1f}%)")
    print(f"     负向: {negative_count} 帧 ({negative_count/len(df)*100:.1f}%)")
    print(f"     零速: {zero_count} 帧 ({zero_count/len(df)*100:.1f}%)")
    
    print(f"\n✅ 完成！")


if __name__ == "__main__":
    main()

