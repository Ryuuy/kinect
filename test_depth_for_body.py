"""
测试深度数据是否适合body tracking
检查深度数据的统计信息和分布
"""
import sys
import os
import numpy as np
import pykinect_azure as pykinect

if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
VIDEO_FILENAME = "second.mkv"
VIDEO_PATH = os.path.join(CURRENT_DIR, VIDEO_FILENAME)

os.environ["K4A_DEPTHENGINE_DIR"] = CURRENT_DIR

def main():
    print("检查深度数据是否适合body tracking...")
    
    try:
        k4abt_path = os.path.join(CURRENT_DIR, "k4abt.dll")
        pykinect.initialize_libraries(track_body=True, module_k4abt_path=k4abt_path)
        
        playback = pykinect.start_playback(VIDEO_PATH)
        playback_calibration = playback.get_calibration()
        bodyTracker = pykinect.start_body_tracker(calibration=playback_calibration)
        
        # 检查多帧的深度数据统计
        print("\n分析前20帧的深度数据:")
        depth_stats = []
        
        for i in range(20):
            ret, capture = playback.update()
            if not ret:
                break
            
            depth_ret = capture.get_depth_image()
            if isinstance(depth_ret, tuple) and depth_ret[0]:
                depth_image = depth_ret[1]
                depth_array = np.asarray(depth_image)
                
                # 计算统计信息
                valid_depths = depth_array[(depth_array > 500) & (depth_array < 5000)]
                if len(valid_depths) > 0:
                    stats = {
                        'frame': i+1,
                        'min': depth_array.min(),
                        'max': depth_array.max(),
                        'valid_count': len(valid_depths),
                        'valid_mean': valid_depths.mean(),
                        'valid_std': valid_depths.std(),
                        'valid_min': valid_depths.min(),
                        'valid_max': valid_depths.max(),
                    }
                    depth_stats.append(stats)
                    
                    # 尝试body tracking
                    try:
                        body_frame = bodyTracker.update(capture=capture)
                        num_bodies = body_frame.get_num_bodies()
                        stats['bodies'] = num_bodies
                        if num_bodies > 0:
                            print(f"帧 {i+1}: *** 检测到 {num_bodies} 个人体！***")
                    except:
                        stats['bodies'] = -1
                else:
                    depth_stats.append({'frame': i+1, 'valid_count': 0, 'bodies': -1})
        
        # 打印统计摘要
        print("\n深度数据统计摘要:")
        if depth_stats:
            valid_frames = [s for s in depth_stats if s.get('valid_count', 0) > 0]
            if valid_frames:
                print(f"  有效帧数: {len(valid_frames)}")
                print(f"  平均有效深度值数量: {np.mean([s['valid_count'] for s in valid_frames]):.0f}")
                print(f"  平均深度值: {np.mean([s['valid_mean'] for s in valid_frames]):.1f} mm")
                print(f"  深度值范围: {min([s['valid_min'] for s in valid_frames])} - {max([s['valid_max'] for s in valid_frames])} mm")
                
                # 检查是否有检测到人体
                bodies_detected = [s for s in valid_frames if s.get('bodies', 0) > 0]
                if bodies_detected:
                    print(f"\n  *** 在 {len(bodies_detected)} 帧中检测到人体！***")
                else:
                    print(f"\n  警告: 没有检测到人体")
                    print(f"  可能的原因:")
                    print(f"    1. 人体距离太远或太近（理想范围: 0.5-4.5米）")
                    print(f"    2. 人体不在视野中心")
                    print(f"    3. 深度数据质量问题")
                    print(f"    4. Body tracker配置问题")
        
    except Exception as e:
        print(f"错误: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()

