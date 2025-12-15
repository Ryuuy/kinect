"""
可视化运动方向和速度
"""
import sys
import os
import pandas as pd
import numpy as np

# 设置UTF-8编码
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

def main():
    print("="*60)
    print("运动方向和速度分析")
    print("="*60)
    
    CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
    csv_file = os.path.join(CURRENT_DIR, "pelvis_data_with_direction.csv")
    
    if not os.path.exists(csv_file):
        print(f"❌ 错误: 找不到文件 {csv_file}")
        print("   请先运行 calculate_direction.py")
        return
    
    # 读取数据
    df = pd.read_csv(csv_file)
    print(f"\n✅ 读取 {len(df)} 行数据")
    
    # 分析方向变化
    print("\n📊 方向变化分析:")
    direction_changes = 0
    last_direction = None
    
    for idx, row in df.iterrows():
        current_direction = row['Direction']
        if last_direction is not None and current_direction != last_direction:
            if current_direction not in ['Insufficient Data', 'Stationary']:
                direction_changes += 1
        last_direction = current_direction
    
    print(f"   方向切换次数: {direction_changes}")
    
    # 找出连续的方向段
    print(f"\n📈 连续运动段分析:")
    segments = []
    current_segment = None
    
    for idx, row in df.iterrows():
        direction = row['Direction']
        if direction in ['Towards A', 'Towards B']:
            if current_segment is None or current_segment['direction'] != direction:
                if current_segment is not None:
                    segments.append(current_segment)
                current_segment = {
                    'direction': direction,
                    'start_frame': row['Frame'],
                    'start_time': row['Time_sec'],
                    'end_frame': row['Frame'],
                    'end_time': row['Time_sec'],
                    'frames': 1
                }
            else:
                current_segment['end_frame'] = row['Frame']
                current_segment['end_time'] = row['Time_sec']
                current_segment['frames'] += 1
        else:
            if current_segment is not None:
                segments.append(current_segment)
                current_segment = None
    
    if current_segment is not None:
        segments.append(current_segment)
    
    # 显示前10个运动段
    print(f"   共 {len(segments)} 个连续运动段")
    print(f"\n   前10个运动段:")
    for i, seg in enumerate(segments[:10]):
        duration = seg['end_time'] - seg['start_time']
        print(f"     段 {i+1}: {seg['direction']:12s} | "
              f"帧 {seg['start_frame']:3d}-{seg['end_frame']:3d} | "
              f"时长 {duration:.2f}s | {seg['frames']} 帧")
    
    # 速度分布
    print(f"\n📉 速度分布:")
    moving_df = df[df['Direction'].isin(['Towards A', 'Towards B'])]
    if len(moving_df) > 0:
        print(f"   运动时平均速度: {moving_df['Speed_m_s'].mean():.3f} m/s")
        print(f"   运动时最大速度: {moving_df['Speed_m_s'].max():.3f} m/s")
        print(f"   运动时最小速度: {moving_df['Speed_m_s'].min():.3f} m/s")
        
        # 速度区间统计
        speed_ranges = [
            (0, 0.5, "慢速 (0-0.5 m/s)"),
            (0.5, 1.0, "中速 (0.5-1.0 m/s)"),
            (1.0, 1.5, "快速 (1.0-1.5 m/s)"),
            (1.5, float('inf'), "很快 (>1.5 m/s)")
        ]
        
        print(f"\n   速度区间分布:")
        for min_speed, max_speed, label in speed_ranges:
            count = len(moving_df[(moving_df['Speed_m_s'] >= min_speed) & 
                                 (moving_df['Speed_m_s'] < max_speed)])
            if count > 0:
                percentage = count / len(moving_df) * 100
                print(f"     {label:20s}: {count:3d} 帧 ({percentage:5.1f}%)")
    
    # 方向统计
    print(f"\n🧭 方向统计:")
    direction_stats = df['Direction'].value_counts()
    for direction, count in direction_stats.items():
        percentage = count / len(df) * 100
        avg_speed = df[df['Direction'] == direction]['Speed_m_s'].mean()
        print(f"   {direction:20s}: {count:3d} 帧 ({percentage:5.1f}%) | "
              f"平均速度: {avg_speed:.3f} m/s")
    
    print(f"\n✅ 分析完成！")
    print(f"\n💡 提示:")
    print(f"   - 如果方向判断不准确，可能需要调整 TARGET_DIRECTION")
    print(f"   - 查看 CSV 文件中的 Dot_Product 列，正值表示朝向A，负值表示朝向B")
    print(f"   - Velocity_X, Y, Z 列显示了速度向量的各个分量")


if __name__ == "__main__":
    main()

