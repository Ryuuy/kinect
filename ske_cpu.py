"""
CPU模式测试脚本 - 验证是否是GPU/CUDA环境问题
"""
import sys
import os
import ctypes
import numpy as np
import pandas as pd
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
    print("CPU模式测试 - 验证是否是GPU/CUDA环境问题")
    print("="*60)
    print(f"工作目录: {CURRENT_DIR}")
    print(f"处理文件: {VIDEO_FILENAME}")
    print("\n注意: CPU模式速度较慢，请耐心等待...")
    print("-" * 60)
    
    try:
        # 预加载DLL（可能有助于稳定性）
        try:
            ctypes.CDLL(os.path.join(CURRENT_DIR, "depthengine_2_0.dll"), winmode=0)
            ctypes.CDLL(os.path.join(CURRENT_DIR, "k4a.dll"), winmode=0)
            ctypes.CDLL(os.path.join(CURRENT_DIR, "k4abt.dll"), winmode=0)
            print("DLL预加载完成")
        except Exception as e:
            print(f"DLL预加载警告: {e}")
        
        k4abt_path = os.path.join(CURRENT_DIR, "k4abt.dll")
        pykinect.initialize_libraries(track_body=True, module_k4abt_path=k4abt_path)
        
        playback = pykinect.start_playback(VIDEO_PATH)
        playback_calibration = playback.get_calibration()
        
        # 尝试通过环境变量或直接调用C API设置CPU模式
        # 注意：pykinect_azure可能不支持直接设置processing_mode
        # 但我们可以尝试通过其他方式
        
        print("\n初始化Body Tracker...")
        print("注意: pykinect_azure可能不支持直接设置CPU模式")
        print("如果默认是GPU模式且失败，可能需要检查CUDA环境")
        
        bodyTracker = pykinect.start_body_tracker(calibration=playback_calibration)
        
        # 检查tracker配置
        try:
            config = bodyTracker.get_tracker_configuration(0)  # model_type=0
            print(f"Tracker配置: {config}")
            print(f"配置属性: {[a for a in dir(config) if not a.startswith('_')]}")
            
            # 尝试读取processing_mode
            if hasattr(config, 'processing_mode'):
                current_mode = config.processing_mode
                print(f"当前processing_mode: {current_mode}")
                print(f"  0 = CPU模式")
                print(f"  1 = GPU CUDA模式（默认）")
                
                # 注意：pykinect_azure可能不支持直接修改配置
                # 但我们可以查看当前模式
        except Exception as e:
            print(f"无法获取配置: {e}")
        
        print("\n开始处理帧...")
        print("-" * 60)
        
        data_list = []
        frame_count = 0
        valid_frame_count = 0
        valid_depth_count = 0
        
        # 只测试前100帧以节省时间
        MAX_FRAMES = 100
        
        while frame_count < MAX_FRAMES:
            try:
                ret, capture = playback.update()
                if not ret:
                    break
                
                # 检查深度数据 - 完全复制test_depth_for_body.py的逻辑
                depth_ret = capture.get_depth_image()
                if isinstance(depth_ret, tuple) and depth_ret[0]:
                    depth_image = depth_ret[1]
                    valid_depth_count += 1
                else:
                    frame_count += 1
                    continue
                
                # 尝试body tracking - 完全复制test_depth_for_body.py的逻辑
                try:
                    body_frame = bodyTracker.update(capture=capture)
                    num_bodies = body_frame.get_num_bodies()
                    
                    if num_bodies > 0:
                        print(f"*** 帧 {frame_count+1} (有效深度帧 {valid_depth_count}): 检测到 {num_bodies} 个人体！***")
                        
                        body = body_frame.get_body(0)
                        pelvis = body.joints[0].position
                        
                        data_list.append({
                            "Frame": frame_count + 1,
                            "Pelvis_X": pelvis.x,
                            "Pelvis_Y": pelvis.y,
                            "Pelvis_Z": pelvis.z
                        })
                        valid_frame_count += 1
                    else:
                        # 每10帧打印一次进度
                        if valid_depth_count % 10 == 0:
                            print(f"帧 {frame_count+1} (有效深度帧 {valid_depth_count}): 深度正常，但未检测到人体")
                except Exception as e:
                    if valid_depth_count <= 5:
                        print(f"帧 {frame_count+1}: Body tracker错误: {e}")
                
            except Exception as e:
                if frame_count < 5:
                    print(f"帧 {frame_count+1} 处理异常: {e}")
            
            frame_count += 1
        
        print("-" * 60)
        print(f"\n处理统计:")
        print(f"  总帧数: {frame_count}")
        print(f"  有效深度帧数: {valid_depth_count}")
        print(f"  检测到人体的帧数: {valid_frame_count}")
        print(f"  提取的数据点数: {len(data_list)}")
        
        if valid_frame_count > 0:
            print(f"\n✅ 成功！检测到 {valid_frame_count} 帧人体数据")
            print("💡 这说明body tracker本身是工作的")
            if data_list:
                output_csv = "pelvis_data_cpu_test.csv"
                pd.DataFrame(data_list).to_csv(output_csv, index=False)
                print(f"📂 结果已保存为: {output_csv}")
        else:
            print(f"\n❌ 未检测到人体")
            print("💡 可能的原因:")
            print("   1. GPU/CUDA环境问题（但pykinect_azure可能不支持强制CPU模式）")
            print("   2. 视频中确实没有人体（但test_depth_for_body.py能检测到）")
            print("   3. 代码逻辑问题")
            
    except Exception as e:
        print(f"\n❌ 严重错误: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()

