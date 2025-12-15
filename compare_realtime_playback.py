"""
对比实时版本和回放版本的差异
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
    print("对比回放版本的capture对象属性...")
    
    try:
        k4abt_path = os.path.join(CURRENT_DIR, "k4abt.dll")
        pykinect.initialize_libraries(track_body=True, module_k4abt_path=k4abt_path)
        
        playback = pykinect.start_playback(VIDEO_PATH)
        playback_calibration = playback.get_calibration()
        bodyTracker = pykinect.start_body_tracker(calibration=playback_calibration)
        
        # 读取几帧并详细检查
        print("\n检查前5帧的详细信息:")
        for i in range(5):
            ret, capture = playback.update()
            if not ret:
                break
            
            depth_ret = capture.get_depth_image()
            if isinstance(depth_ret, tuple) and depth_ret[0]:
                depth_image = depth_ret[1]
                
                print(f"\n帧 {i+1}:")
                print(f"  Capture对象属性: {[a for a in dir(capture) if not a.startswith('_')]}")
                
                # 检查深度图像属性
                try:
                    depth_array = np.asarray(depth_image)
                    print(f"  深度图形状: {depth_array.shape}")
                    print(f"  深度值范围: {depth_array.min()} - {depth_array.max()}")
                    
                    # 检查时间戳
                    if hasattr(depth_image, 'timestamp_usec'):
                        timestamp = depth_image.timestamp_usec
                        print(f"  时间戳(微秒): {timestamp}")
                        print(f"  时间戳(秒): {timestamp / 1e6:.3f}")
                    
                    # 检查图像格式
                    if hasattr(depth_image, 'format'):
                        print(f"  图像格式: {depth_image.format}")
                    if hasattr(depth_image, 'width') and hasattr(depth_image, 'height'):
                        print(f"  图像尺寸: {depth_image.width}x{depth_image.height}")
                    
                    # 尝试body tracking
                    try:
                        body_frame = bodyTracker.update(capture=capture)
                        num_bodies = body_frame.get_num_bodies()
                        print(f"  检测到的人体数: {num_bodies}")
                        
                        if num_bodies > 0:
                            body = body_frame.get_body(0)
                            print(f"  *** 检测到人体！***")
                            # 打印所有关节
                            print(f"  关节数量: {len(body.joints)}")
                            for j, joint in enumerate(body.joints[:5]):  # 只打印前5个
                                pos = joint.position
                                print(f"    关节{j}: X={pos.x:.1f}, Y={pos.y:.1f}, Z={pos.z:.1f}")
                    except Exception as e:
                        print(f"  Body tracker错误: {e}")
                        
                except Exception as e:
                    print(f"  处理深度图像时出错: {e}")
                    import traceback
                    traceback.print_exc()
        
        # 检查是否需要设置temporal smoothing
        print("\n检查Temporal Smoothing:")
        try:
            bodyTracker.set_temporal_smoothing(0.0)  # 禁用平滑
            print("  已禁用temporal smoothing")
        except Exception as e:
            print(f"  无法设置temporal smoothing: {e}")
        
    except Exception as e:
        print(f"错误: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()

