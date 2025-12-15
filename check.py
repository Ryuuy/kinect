import sys
import os
import ctypes
import pykinect_azure as pykinect

# 设置UTF-8编码以支持emoji
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# ================= 基础配置 =================
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
VIDEO_FILENAME = "second.mkv"
VIDEO_PATH = os.path.join(CURRENT_DIR, VIDEO_FILENAME)

# 保持之前的 DLL 修复，因为这一步是通的
os.environ["K4A_DEPTHENGINE_DIR"] = CURRENT_DIR
# ===========================================

def inspect_object(name, obj):
    """暴力拆解一个对象，打印它到底是什么"""
    print(f"\n🧐 [检查] {name}:")
    print(f"   👉 类型 (Type): {type(obj)}")
    print(f"   👉 原始值 (Value): {obj}")
    
    if obj is None:
        print("   ⚠️ 警告: 这是一个空对象 (None)！")
        return

    if isinstance(obj, tuple):
        print(f"   📦 这是一个元组，长度: {len(obj)}")
        for i, item in enumerate(obj):
            print(f"      - 第 {i} 个元素: 类型={type(item)}, 值={item}")
    elif hasattr(obj, '__dict__') or hasattr(obj, 'handle'):
        # 尝试打印它的属性，看看能不能找到 handle
        try:
            print(f"   🔧 内部属性: {dir(obj)}")
            if hasattr(obj, 'handle'):
                print(f"   🗝️ .handle() 调用结果: {obj.handle()}")
        except Exception as e:
            print(f"   ❌ 无法读取属性: {e}")
    else:
        print("   📄 这是一个普通变量")

def main():
    print("="*40)
    print("🔬 正在启动反向工程探测...")
    
    try:
        # 1. 加载库
        k4abt_path = os.path.join(CURRENT_DIR, "k4abt.dll")
        pykinect.initialize_libraries(track_body=True, module_k4abt_path=k4abt_path)
        
        # 2. 打开回放
        playback = pykinect.start_playback(VIDEO_PATH)
        
        # 检查playback对象的方法
        print("\n🔍 检查playback对象的方法:")
        playback_methods = [m for m in dir(playback) if not m.startswith('_')]
        print(f"   🔧 可用方法: {playback_methods}")
        
        # 尝试启用深度数据流（如果支持）
        if hasattr(playback, 'set_depth_track_enabled'):
            print("\n💡 发现 set_depth_track_enabled 方法，尝试启用深度数据流...")
            try:
                playback.set_depth_track_enabled(True)
                print("   ✅ 成功启用深度数据流")
            except Exception as e:
                print(f"   ⚠️ 启用深度数据流失败: {e}")
        
        if hasattr(playback, 'set_color_track_enabled'):
            print("\n💡 发现 set_color_track_enabled 方法，尝试启用颜色数据流...")
            try:
                playback.set_color_track_enabled(True)
                print("   ✅ 成功启用颜色数据流")
            except Exception as e:
                print(f"   ⚠️ 启用颜色数据流失败: {e}")
        
        playback_calibration = playback.get_calibration()
        bodyTracker = pykinect.start_body_tracker(calibration=playback_calibration)
        
        print("✅ 初始化完成，开始读取帧...")
        print("-" * 40)
        
        # 3. 尝试读取多帧，看看是否有深度数据
        frames_to_check = 5
        for frame_idx in range(frames_to_check):
            ret, capture = playback.update()
            if not ret:
                print(f"❌ 第 {frame_idx + 1} 帧读取失败 (ret=False)")
                break
            
            print(f"\n📹 检查第 {frame_idx + 1} 帧:")
            depth_ret = capture.get_depth_image()
            if isinstance(depth_ret, tuple) and depth_ret[0] and depth_ret[1] is not None:
                print(f"   ✅ 第 {frame_idx + 1} 帧有深度数据！")
                break
            else:
                print(f"   ❌ 第 {frame_idx + 1} 帧无深度数据: {depth_ret}")
        
        # 重新读取第一帧进行详细检查（如果支持seek）
        try:
            if hasattr(playback, 'seek'):
                playback.seek(0)  # 回到开头
                ret, capture = playback.update()
            else:
                # 如果不支持seek，使用刚才读取的最后一帧
                pass
        except:
            # 如果seek失败，继续使用当前capture
            pass
        
        # === 核心探测区 ===
        
        # (1) 检查 capture 对象
        inspect_object("capture", capture)
        
        if not ret:
            print("❌ 读取失败 (ret=False)")
            return
        
        # 检查capture是否有效
        try:
            is_valid = capture.is_valid()
            print(f"\n✅ capture.is_valid(): {is_valid}")
        except Exception as e:
            print(f"\n⚠️ 无法检查capture有效性: {e}")
        
        # 尝试直接访问capture的handle
        try:
            capture_handle = capture.handle()
            print(f"\n🔑 capture.handle(): {capture_handle}")
            if capture_handle:
                print("   ✅ capture handle有效")
            else:
                print("   ❌ capture handle无效")
        except Exception as e:
            print(f"\n⚠️ 无法获取capture handle: {e}")

        # (2) 检查所有获取深度图的方法
        print("\n💥 正在尝试 capture.get_depth_image()...")
        raw_depth = capture.get_depth_image()
        inspect_object("get_depth_image() 返回值", raw_depth)
        
        print("\n💥 正在尝试 capture.get_depth_image_object()...")
        try:
            depth_obj = capture.get_depth_image_object()
            inspect_object("get_depth_image_object() 返回值", depth_obj)
        except Exception as e:
            print(f"   ❌ get_depth_image_object() 失败: {e}")
        
        # (3) 检查其他图像类型
        print("\n💥 检查其他图像类型...")
        try:
            color_ret = capture.get_color_image()
            print(f"   📷 get_color_image(): {color_ret}")
        except Exception as e:
            print(f"   ❌ get_color_image() 失败: {e}")
        
        try:
            ir_ret = capture.get_ir_image()
            print(f"   🔴 get_ir_image(): {ir_ret}")
        except Exception as e:
            print(f"   ❌ get_ir_image() 失败: {e}")
        
        # (4) 如果是元组，我们要看里面的图像是不是 None
        real_depth_image = None
        if isinstance(raw_depth, tuple):
            print("\n🕵️ 发现是元组，正在拆解...")
            real_depth_image = raw_depth[1] # 假设第二个是图
        else:
            real_depth_image = raw_depth
            
        inspect_object("拆解后的深度图对象", real_depth_image)

        # (4) 强行测试 Tracker
        print("\n💥 正在调用 bodyTracker.update()...")
        try:
            body_frame = bodyTracker.update(capture=capture)
            inspect_object("bodyTracker.update() 返回值", body_frame)
            
            if body_frame:
                print(f"\n👤 检测到人体数量: {body_frame.get_num_bodies()}")
        except Exception as e:
            print(f"\n❌ Body Tracker 崩溃报错: {e}")
            import traceback
            traceback.print_exc()

    except Exception as e:
        print(f"\n❌ 严重错误: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()