"""
基于PCA自动找到主方向，然后计算速度和方向
包含3D可视化
"""
import sys
import os
import numpy as np
import pandas as pd

# 尝试导入matplotlib（可选）
try:
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d import Axes3D
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False
    print("Warning: matplotlib not installed, skipping plot function")

# 设置UTF-8编码
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

class PCADirectionDetector:
    """基于PCA的方向检测器"""
    
    def __init__(self, window_size=5, speed_threshold=0.2):
        """
        初始化
        
        参数:
            window_size: 滑动窗口大小（默认5帧）
            speed_threshold: 速度阈值（m/s），低于此值认为是静止
        """
        self.window_size = window_size
        self.speed_threshold = speed_threshold
        
        # 存储历史位置用于滑动窗口平滑
        self.position_history = []
        self.time_history = []
        
        # PCA相关
        self.pca = None
        self.principal_direction = None
        self.explained_variance_ratio = None
    
    def fit_pca(self, positions):
        """
        使用所有位置数据拟合PCA，找到主方向
        
        参数:
            positions: 所有位置数据，形状为 (n_samples, 3)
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
        self.principal_direction = eigenvectors[:, 0]
        
        # 计算解释方差比例
        total_variance = np.sum(eigenvalues)
        self.explained_variance_ratio = eigenvalues / total_variance
        
        # 确保主方向是单位向量
        self.principal_direction = self.principal_direction / np.linalg.norm(self.principal_direction)
        
        print(f"   PCA主方向（第一主成分）: {self.principal_direction}")
        print(f"   解释方差比例: {self.explained_variance_ratio[0]:.1%} (第一主成分)")
        print(f"   累计解释方差: {sum(self.explained_variance_ratio):.1%}")
        print(f"   特征值: {eigenvalues}")
        
        return mean_pos, centered_positions
    
    def smooth_position(self, current_pos, current_time):
        """
        使用滑动窗口平滑位置数据
        
        返回: 平滑后的位置和时间
        """
        self.position_history.append(current_pos)
        self.time_history.append(current_time)
        
        # 保持窗口大小
        if len(self.position_history) > self.window_size:
            self.position_history.pop(0)
            self.time_history.pop(0)
        
        # 计算平均值
        if len(self.position_history) >= 2:
            smoothed_pos = np.mean(self.position_history, axis=0)
            smoothed_time = np.mean(self.time_history)
            return smoothed_pos, smoothed_time
        else:
            return current_pos, current_time
    
    def calculate_velocity(self, pos1, time1, pos2, time2):
        """
        计算速度向量
        
        参数:
            pos1, pos2: 位置向量 [x, y, z] (单位: 毫米)
            time1, time2: 时间戳 (单位: 秒)
        
        返回:
            velocity_vec: 速度向量 [vx, vy, vz] (单位: m/s)
            speed: 速率 (单位: m/s)
        """
        # 转换为米
        pos1_m = np.array(pos1) / 1000.0
        pos2_m = np.array(pos2) / 1000.0
        
        # 计算时间差
        dt = time2 - time1
        
        if dt <= 0:
            return None, 0.0
        
        # 计算位移向量
        displacement = pos2_m - pos1_m
        
        # 计算速度向量
        velocity_vec = displacement / dt
        
        # 计算速率（速度向量的模长）
        speed = np.linalg.norm(velocity_vec)
        
        return velocity_vec, speed
    
    def determine_direction(self, velocity_vec, speed):
        """
        基于PCA主方向判断运动方向
        
        参数:
            velocity_vec: 速度向量
            speed: 速率
        
        返回:
            direction: "Towards A", "Towards B", 或 "Stationary"
            dot_product: 点积值
            projected_speed: 在主方向上的投影速度
        """
        if speed < self.speed_threshold:
            return "Stationary", 0.0, 0.0
        
        if self.principal_direction is None:
            return "No PCA", 0.0, 0.0
        
        # 计算点积（速度向量在主方向上的投影）
        dot_product = np.dot(velocity_vec, self.principal_direction)
        
        # 投影速度（在主方向上的速度分量）
        projected_speed = abs(dot_product)
        
        if dot_product > 0:
            return "Towards A", dot_product, projected_speed
        else:
            return "Towards B", dot_product, projected_speed
    
    def process_frame(self, current_pos, current_time):
        """
        处理一帧数据
        
        参数:
            current_pos: 当前位置 [x, y, z] (单位: 毫米)
            current_time: 当前时间 (单位: 秒)
        
        返回:
            speed: 速率 (m/s)
            direction: 方向字符串
            dot_product: 点积值
            projected_speed: 在主方向上的投影速度
        """
        # 平滑位置
        smoothed_pos, smoothed_time = self.smooth_position(current_pos, current_time)
        
        # 需要至少2个数据点才能计算速度
        if len(self.position_history) < 2:
            return 0.0, "Insufficient Data", 0.0, 0.0
        
        # 使用当前帧和窗口开始时的帧计算速度（增大时间差以减少噪声）
        start_pos = np.array(self.position_history[0])
        start_time = self.time_history[0]
        
        # 计算速度
        velocity_vec, speed = self.calculate_velocity(
            start_pos, start_time,
            smoothed_pos, smoothed_time
        )
        
        if velocity_vec is None:
            return 0.0, "Invalid", 0.0, 0.0
        
        # 判断方向
        direction, dot_product, projected_speed = self.determine_direction(velocity_vec, speed)
        
        return speed, direction, dot_product, projected_speed


def plot_3d_trajectory(positions, pca_detector, output_file="trajectory_3d.png"):
    """
    绘制3D轨迹图和PCA主方向
    
    参数:
        positions: 所有位置数据
        pca_detector: PCA检测器对象
        output_file: 输出文件名
    """
    if not HAS_MATPLOTLIB:
        print("Skipping plot (matplotlib not installed)")
        return
    
    positions_array = np.array(positions) / 1000.0  # 转换为米
    
    # 计算中心点
    mean_pos = np.mean(positions_array, axis=0)
    centered_positions = positions_array - mean_pos
    
    # 设置matplotlib支持中文
    try:
        plt.rcParams['font.sans-serif'] = ['SimHei', 'Arial Unicode MS', 'DejaVu Sans']
        plt.rcParams['axes.unicode_minus'] = False
    except:
        pass
    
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
    if pca_detector.principal_direction is not None:
        # 主方向向量（放大以便可视化）
        scale = np.std(centered_positions) * 2
        direction_vec = pca_detector.principal_direction * scale
        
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
    if pca_detector.principal_direction is not None:
        scale = np.std(centered_positions) * 2
        direction_vec = pca_detector.principal_direction * scale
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
    print("基于PCA的自动方向检测")
    print("="*60)
    
    # 配置文件路径
    CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
    input_csv = os.path.join(CURRENT_DIR, "pelvis_data.csv")
    output_csv = os.path.join(CURRENT_DIR, "pelvis_data_pca_direction.csv")
    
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
    
    # 提取所有位置数据
    print(f"\n🔍 提取位置数据用于PCA分析...")
    positions = []
    for idx, row in df.iterrows():
        pos = [row['Pelvis_X'], row['Pelvis_Y'], row['Pelvis_Z']]
        positions.append(pos)
    
    print(f"   共 {len(positions)} 个位置点")
    
    # ==================== 配置参数 ====================
    WINDOW_SIZE = 5  # 滑动窗口大小
    SPEED_THRESHOLD = 0.2  # 速度阈值（m/s）
    
    print(f"\n⚙️  配置参数:")
    print(f"   滑动窗口大小: {WINDOW_SIZE} 帧")
    print(f"   速度阈值: {SPEED_THRESHOLD} m/s")
    
    # 创建PCA方向检测器
    detector = PCADirectionDetector(
        window_size=WINDOW_SIZE,
        speed_threshold=SPEED_THRESHOLD
    )
    
    # 拟合PCA，找到主方向
    print(f"\n📊 进行PCA分析，找到主方向...")
    mean_pos, centered_positions = detector.fit_pca(positions)
    
    # 绘制3D轨迹图
    print(f"\n📈 生成3D轨迹图...")
    plot_3d_trajectory(positions, detector, 
                       output_file=os.path.join(CURRENT_DIR, "trajectory_3d.png"))
    
    # 处理每一帧
    print(f"\n🔄 处理数据...")
    speeds = []
    directions = []
    dot_products = []
    projected_speeds = []
    velocity_x = []
    velocity_y = []
    velocity_z = []
    
    # 重置历史数据（因为PCA已经拟合完成）
    detector.position_history = []
    detector.time_history = []
    
    for idx, row in df.iterrows():
        current_pos = [row['Pelvis_X'], row['Pelvis_Y'], row['Pelvis_Z']]
        current_time = row['Time_sec']
        
        # 计算速度和方向
        speed, direction, dot_product, projected_speed = detector.process_frame(
            current_pos, current_time
        )
        
        speeds.append(speed)
        directions.append(direction)
        dot_products.append(dot_product)
        projected_speeds.append(projected_speed)
        
        # 计算速度向量分量（用于分析）
        if len(detector.position_history) >= 2:
            start_pos = np.array(detector.position_history[0]) / 1000.0
            end_pos = np.array(detector.position_history[-1]) / 1000.0
            start_time = detector.time_history[0]
            end_time = detector.time_history[-1]
            dt = end_time - start_time
            if dt > 0:
                vel_vec = (end_pos - start_pos) / dt
                velocity_x.append(vel_vec[0])
                velocity_y.append(vel_vec[1])
                velocity_z.append(vel_vec[2])
            else:
                velocity_x.append(0.0)
                velocity_y.append(0.0)
                velocity_z.append(0.0)
        else:
            velocity_x.append(0.0)
            velocity_y.append(0.0)
            velocity_z.append(0.0)
        
        # 显示进度
        if (idx + 1) % 50 == 0:
            print(f"   处理进度: {idx + 1}/{len(df)} 帧")
    
    # 添加到DataFrame
    df['Speed_m_s'] = speeds
    df['Direction'] = directions
    df['Dot_Product'] = dot_products
    df['Projected_Speed'] = projected_speeds
    df['Velocity_X'] = velocity_x
    df['Velocity_Y'] = velocity_y
    df['Velocity_Z'] = velocity_z
    
    # 保存结果
    print(f"\n💾 保存结果到: {output_csv}")
    df.to_csv(output_csv, index=False)
    print(f"✅ 成功保存 {len(df)} 行数据")
    
    # 打印统计信息
    print(f"\n📊 统计信息:")
    print(f"   总帧数: {len(df)}")
    
    direction_counts = df['Direction'].value_counts()
    print(f"\n   方向分布:")
    for direction, count in direction_counts.items():
        percentage = count / len(df) * 100
        print(f"     {direction}: {count} 帧 ({percentage:.1f}%)")
    
    print(f"\n   速度统计:")
    print(f"     平均速度: {df['Speed_m_s'].mean():.3f} m/s")
    print(f"     最大速度: {df['Speed_m_s'].max():.3f} m/s")
    print(f"     最小速度: {df['Speed_m_s'].min():.3f} m/s")
    print(f"     平均投影速度: {df['Projected_Speed'].mean():.3f} m/s")
    
    # 显示前几行示例
    print(f"\n📋 前5行数据示例:")
    print(df[['Frame', 'Time_sec', 'Speed_m_s', 'Direction', 'Dot_Product', 'Projected_Speed']].head())
    
    print(f"\n✅ 完成！")
    print(f"   - 结果已保存到: {output_csv}")
    print(f"   - 3D轨迹图已保存到: trajectory_3d.png")
    print(f"\n💡 PCA主方向信息:")
    print(f"   主方向向量: {detector.principal_direction}")
    print(f"   解释方差: {detector.explained_variance_ratio[0]:.1%}")


if __name__ == "__main__":
    main()

