"""
计算人的运动速度和方向（A或B方向）
基于已提取的pelvis_data.csv文件
"""
import sys
import os
import numpy as np
import pandas as pd

# 设置UTF-8编码
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

class SpeedDetector:
    """速度检测器，计算速度和方向"""
    
    def __init__(self, target_direction_vector, window_size=5, speed_threshold=0.2):
        """
        初始化速度检测器
        
        参数:
            target_direction_vector: 目标方向向量（A方向），例如 [0, 0, 1] 表示Z轴正方向
            window_size: 滑动窗口大小，用于平滑位置数据（默认5帧）
            speed_threshold: 速度阈值（m/s），低于此值认为是静止（默认0.2 m/s）
        """
        # 归一化目标方向向量
        target_vec = np.array(target_direction_vector)
        self.target_vec = target_vec / np.linalg.norm(target_vec)
        
        self.window_size = window_size
        self.speed_threshold = speed_threshold
        
        # 存储历史位置用于滑动窗口平滑
        self.position_history = []
        self.time_history = []
    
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
            pos1, pos2: 位置向量 [x, y, z] (单位: 毫米，需要转换为米)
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
        判断运动方向
        
        参数:
            velocity_vec: 速度向量
            speed: 速率
        
        返回:
            direction: "Towards A", "Towards B", 或 "Stationary"
            dot_product: 点积值（用于分析）
        """
        if speed < self.speed_threshold:
            return "Stationary", 0.0
        
        # 计算点积
        dot_product = np.dot(velocity_vec, self.target_vec)
        
        if dot_product > 0:
            return "Towards A", dot_product
        else:
            return "Towards B", dot_product
    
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
        """
        # 平滑位置
        smoothed_pos, smoothed_time = self.smooth_position(current_pos, current_time)
        
        # 需要至少2个数据点才能计算速度
        if len(self.position_history) < 2:
            return 0.0, "Insufficient Data", 0.0
        
        # 使用当前帧和窗口开始时的帧计算速度（增大时间差以减少噪声）
        start_pos = np.array(self.position_history[0])
        start_time = self.time_history[0]
        
        # 计算速度
        velocity_vec, speed = self.calculate_velocity(
            start_pos, start_time,
            smoothed_pos, smoothed_time
        )
        
        if velocity_vec is None:
            return 0.0, "Invalid", 0.0
        
        # 判断方向
        direction, dot_product = self.determine_direction(velocity_vec, speed)
        
        return speed, direction, dot_product


def main():
    print("="*60)
    print("计算运动速度和方向")
    print("="*60)
    
    # 配置文件路径
    CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
    input_csv = os.path.join(CURRENT_DIR, "pelvis_data.csv")
    output_csv = os.path.join(CURRENT_DIR, "pelvis_data_with_direction.csv")
    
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
    
    # ==================== 配置参数 ====================
    # 定义A方向向量（根据你的实际场景调整）
    # 例如：[0, 0, 1] 表示Z轴正方向（深度方向）
    # 或者根据你的走廊方向定义，比如 [1, 0, 0] 表示X轴正方向
    
    print("\n⚙️  配置方向向量...")
    print("   提示: A方向向量定义了'正方向'")
    print("   例如: [0, 0, 1] 表示Z轴正方向（深度方向）")
    print("   例如: [1, 0, 0] 表示X轴正方向（左右方向）")
    
    # 默认使用Z轴正方向（深度方向，人往前走）
    # 你可以根据实际情况修改这个向量
    TARGET_DIRECTION = [0, 0, 1]  # Z轴正方向
    
    # 滑动窗口大小（用于平滑）
    WINDOW_SIZE = 5  # 使用最近5帧的平均值
    
    # 速度阈值（m/s），低于此值认为是静止
    SPEED_THRESHOLD = 0.2  # 0.2 m/s = 0.72 km/h
    
    print(f"   目标方向向量: {TARGET_DIRECTION}")
    print(f"   滑动窗口大小: {WINDOW_SIZE} 帧")
    print(f"   速度阈值: {SPEED_THRESHOLD} m/s")
    
    # 创建速度检测器
    detector = SpeedDetector(
        target_direction_vector=TARGET_DIRECTION,
        window_size=WINDOW_SIZE,
        speed_threshold=SPEED_THRESHOLD
    )
    
    # 处理每一帧
    print(f"\n🔄 处理数据...")
    speeds = []
    directions = []
    dot_products = []
    velocity_x = []
    velocity_y = []
    velocity_z = []
    
    for idx, row in df.iterrows():
        current_pos = [row['Pelvis_X'], row['Pelvis_Y'], row['Pelvis_Z']]
        current_time = row['Time_sec']
        
        # 计算速度和方向
        speed, direction, dot_product = detector.process_frame(current_pos, current_time)
        
        speeds.append(speed)
        directions.append(direction)
        dot_products.append(dot_product)
        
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
    
    # 显示前几行示例
    print(f"\n📋 前5行数据示例:")
    print(df[['Frame', 'Time_sec', 'Speed_m_s', 'Direction', 'Dot_Product']].head())
    
    print(f"\n✅ 完成！结果已保存到: {output_csv}")
    print(f"\n💡 提示:")
    print(f"   - 如果方向判断不准确，请调整 TARGET_DIRECTION 向量")
    print(f"   - 如果速度抖动太大，可以增大 WINDOW_SIZE")
    print(f"   - 如果静止时被误判为移动，可以增大 SPEED_THRESHOLD")


if __name__ == "__main__":
    main()

