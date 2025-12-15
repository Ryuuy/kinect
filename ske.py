import sys
import os
import ctypes
import numpy as np
import pandas as pd
import pykinect_azure as pykinect

# 设置UTF-8编码以支持emoji
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# ================= 配置 =================
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
VIDEO_FILENAME = "output.mkv" 
VIDEO_PATH = os.path.join(CURRENT_DIR, VIDEO_FILENAME)

# 核心修复 1: 强制设置深度引擎路径
os.environ["K4A_DEPTHENGINE_DIR"] = CURRENT_DIR
# =======================================

def main():
    print("="*40)
    print(f"📂 工作目录: {CURRENT_DIR}")
    print(f"🎥 处理文件: {VIDEO_FILENAME}")

    print("🚀 正在初始化...")
    
    try:
        # 指向当前文件夹里的 k4abt.dll
        k4abt_path = os.path.join(CURRENT_DIR, "k4abt.dll")
        pykinect.initialize_libraries(track_body=True, module_k4abt_path=k4abt_path)
        
        playback = pykinect.start_playback(VIDEO_PATH)
        
        # 尝试启用深度数据流（如果支持）
        if hasattr(playback, 'set_depth_track_enabled'):
            try:
                playback.set_depth_track_enabled(True)
                print("   ✅ 已启用深度数据流")
            except:
                pass
        
        if hasattr(playback, 'set_color_track_enabled'):
            try:
                playback.set_color_track_enabled(True)
            except:
                pass
        
        playback_calibration = playback.get_calibration()
        bodyTracker = pykinect.start_body_tracker(calibration=playback_calibration)
        
    except Exception as e:
        print(f"\n❌ 初始化报错: {e}")
        return

    print("✅✅✅ 初始化成功，开始提取数据...")
    print("------------------------------------------------")
    
    data_list = []
    frame_count = 0
    valid_frame_count = 0
    valid_depth_count = 0
    last_pos = None
    last_time = 0
    
    while True:
        try:
            ret, capture = playback.update()
            if not ret:
                break 

            # 安检 1: 句柄
            if capture.handle() is None:
                frame_count += 1
                continue
            
            # ================= 核心修复点 =================
            # 使用与test_depth_for_body.py完全相同的逻辑
            depth_ret = capture.get_depth_image()
            if isinstance(depth_ret, tuple) and depth_ret[0]:
                depth_image = depth_ret[1]
                valid_depth_count += 1
            else:
                frame_count += 1
                continue
            
            # 只有深度图有效，才传给算法
            try:
                body_frame = bodyTracker.update(capture=capture)
                num_bodies = body_frame.get_num_bodies()
                
                # 添加调试信息
                if num_bodies > 0:
                    print(f"*** 帧 {frame_count} (有效深度帧 {valid_depth_count}): 检测到 {num_bodies} 个人体！***")
                elif valid_depth_count <= 20 and valid_depth_count % 5 == 0:
                    print(f"帧 {frame_count} (有效深度帧 {valid_depth_count}): 未检测到人体")
            except Exception as e:
                # 如果bodyTracker失败，跳过这一帧
                if valid_depth_count <= 5:
                    print(f"帧 {frame_count}: Body tracker错误: {e}")
                frame_count += 1
                continue
            
            if num_bodies > 0:
                body = body_frame.get_body(0)
                pelvis = body.joints[0].position
                
                # 时间戳
                try:
                    current_time = depth_image.timestamp_usec / 1e6
                except:
                    current_time = frame_count * 0.033  # 假设30fps
                
                velocity = 0.0
                if last_pos is not None:
                    dist = np.sqrt((pelvis.x - last_pos[0])**2 + 
                                   (pelvis.y - last_pos[1])**2 + 
                                   (pelvis.z - last_pos[2])**2)
                    dt = current_time - last_time
                    if dt > 0:
                        velocity = dist / dt 

                if valid_frame_count % 30 == 0:
                    print(f"Frame {frame_count} | 时间: {current_time:.2f}s | 速度: {velocity:.2f} mm/s")

                data_list.append({
                    "Frame": frame_count,
                    "Time_sec": current_time,
                    "Pelvis_X": pelvis.x,
                    "Pelvis_Y": pelvis.y,
                    "Pelvis_Z": pelvis.z,
                    "Velocity_mm_s": velocity
                })

                last_pos = (pelvis.x, pelvis.y, pelvis.z)
                last_time = current_time
                valid_frame_count += 1
        
        except Exception as e:
            # 打印异常以便调试
            if frame_count < 20:
                print(f"帧 {frame_count} 处理异常: {e}")
            import traceback
            if frame_count < 5:
                traceback.print_exc()

        frame_count += 1

    print(f"\n处理统计:")
    print(f"  总帧数: {frame_count}")
    print(f"  有效深度帧数: {valid_depth_count}")
    print(f"  检测到人体的帧数: {valid_frame_count}")
    print(f"  提取的数据点数: {len(data_list)}")
    
    if data_list:
        output_csv = "pelvis_data.csv"
        pd.DataFrame(data_list).to_csv(output_csv, index=False)
        print(f"\n🎉 成功！共提取 {len(data_list)} 帧数据。")
        print(f"📂 结果已保存为: {os.path.join(CURRENT_DIR, output_csv)}")
    else:
        print("\n⚠️ 跑完了但没数据。")
        if valid_depth_count == 0:
            print("   原因: 没有找到有效的深度数据帧")
        elif valid_frame_count == 0:
            print("   原因: 有深度数据，但没有检测到人体")
        else:
            print("   原因: 未知")

if __name__ == "__main__":
    main()