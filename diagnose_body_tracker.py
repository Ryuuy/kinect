"""
诊断脚本：检查为什么body tracker检测不到人体
"""
import sys
import os
import numpy as np
import pykinect_azure as pykinect

# 设置UTF-8编码
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
VIDEO_FILENAME = "second.mkv"
VIDEO_PATH = os.path.join(CURRENT_DIR, VIDEO_FILENAME)

os.environ["K4A_DEPTHENGINE_DIR"] = CURRENT_DIR

def main():
    print("="*60)
    print("诊断Body Tracker配置和深度数据")
    print("="*60)
    
    try:
        k4abt_path = os.path.join(CURRENT_DIR, "k4abt.dll")
        pykinect.initialize_libraries(track_body=True, module_k4abt_path=k4abt_path)
        
        playback = pykinect.start_playback(VIDEO_PATH)
        playback_calibration = playback.get_calibration()
        
        # 检查calibration信息
        print("\n[1] 检查Calibration信息:")
        try:
            print(f"   深度相机分辨率: {playback_calibration.depth_camera_calibration.resolution_width}x{playback_calibration.depth_camera_calibration.resolution_height}")
        except Exception as e:
            print(f"   无法获取分辨率: {e}")
        
        # 检查body tracker的初始化参数
        print("\n[2] 检查Body Tracker初始化:")
        print("   尝试不同的model_type...")
        
        for model_type in [0, 1]:  # 0=LITE, 1=DEFAULT
            try:
                bodyTracker = pykinect.start_body_tracker(
                    model_type=model_type,
                    calibration=playback_calibration
                )
                print(f"   Model type {model_type}: 初始化成功")
                
                # 尝试读取几帧并检查
                print(f"\n[3] 使用Model type {model_type}测试前10帧:")
                playback.seek_timestamp(0)
                
                found_bodies = False
                for i in range(10):
                    ret, capture = playback.update()
                    if not ret:
                        break
                    
                    # 检查深度数据
                    depth_ret = capture.get_depth_image()
                    if isinstance(depth_ret, tuple):
                        has_depth = depth_ret[0] and depth_ret[1] is not None
                        depth_image = depth_ret[1] if has_depth else None
                    else:
                        depth_image = depth_ret
                        has_depth = depth_image is not None
                    
                    if not has_depth or depth_image is None:
                        continue
                    
                    # 检查深度图像的分辨率和数据
                    try:
                        depth_array = np.asarray(depth_image)
                        print(f"   帧 {i+1}: 深度图形状={depth_array.shape}, 数据类型={depth_array.dtype}")
                        print(f"           深度值范围: {depth_array.min()} - {depth_array.max()}")
                        print(f"           非零像素数: {np.count_nonzero(depth_array)}")
                        
                        # 检查是否有合理的深度值（通常在500-5000mm之间）
                        valid_depth = depth_array[(depth_array > 500) & (depth_array < 5000)]
                        print(f"           有效深度值数量(500-5000mm): {len(valid_depth)}")
                        
                    except Exception as e:
                        print(f"   帧 {i+1}: 无法读取深度数组: {e}")
                        continue
                    
                    # 尝试body tracking
                    try:
                        body_frame = bodyTracker.update(capture=capture)
                        num_bodies = body_frame.get_num_bodies()
                        if num_bodies > 0:
                            print(f"   *** 帧 {i+1}: 检测到 {num_bodies} 个人体！***")
                            found_bodies = True
                            
                            # 打印第一个人的关键点
                            body = body_frame.get_body(0)
                            pelvis = body.joints[0].position
                            print(f"      骨盆位置: X={pelvis.x:.1f}, Y={pelvis.y:.1f}, Z={pelvis.z:.1f}")
                        else:
                            print(f"   帧 {i+1}: 未检测到人体")
                    except Exception as e:
                        print(f"   帧 {i+1}: Body tracker错误: {e}")
                
                if found_bodies:
                    print(f"\n[SUCCESS] Model type {model_type} 可以检测到人体！")
                    break
                else:
                    print(f"\n[FAIL] Model type {model_type} 未能检测到人体")
                    
            except Exception as e:
                print(f"   Model type {model_type}: 初始化失败: {e}")
        
        # 检查是否有传感器方向的问题
        print("\n[4] 检查可能的配置问题:")
        print("   - 深度图像分辨率是否正确？")
        print("   - 深度值是否在合理范围内？")
        print("   - Body tracker是否需要传感器方向参数？")
        
    except Exception as e:
        print(f"\n[ERROR] 错误: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()

