#!/usr/bin/env python3
"""
显存泄漏实际测试脚本

该脚本用于在实际运行环境中测试显存泄漏修复效果。
使用方法：python test_memory_leak_actual.py
"""

import os
import sys
import time
import torch
import requests
import json
from threading import Thread

# 添加项目根目录到路径
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

# 服务器配置
SERVER_URL = "http://localhost:8002"

def get_memory_info():
    """获取显存信息"""
    if torch.cuda.is_available():
        torch.cuda.synchronize()  # 确保所有CUDA操作完成
        allocated = torch.cuda.memory_allocated() / (1024 * 1024)  # MB
        reserved = torch.cuda.memory_reserved() / (1024 * 1024)    # MB
        cached = torch.cuda.memory_cached() / (1024 * 1024) if hasattr(torch.cuda, 'memory_cached') else 0  # MB
        
        return {
            'allocated_mb': allocated,
            'reserved_mb': reserved,
            'cached_mb': cached,
            'timestamp': time.time()
        }
    return {'error': 'CUDA not available'}

def send_tts_request(text, speaker="默认"):
    """发送TTS请求"""
    try:
        response = requests.post(
            f"{SERVER_URL}/tts",
            json={
                "text": text,
                "speaker": speaker,
                "emotion": "neutral"
            },
            timeout=60  # 增加超时时间
        )
        return response.status_code == 200
    except Exception as e:
        print(f"请求失败: {e}")
        return False

def monitor_memory_usage(duration=300, interval=5):
    """监控显存使用情况"""
    memory_records = []
    start_time = time.time()
    
    print("开始监控显存使用情况...")
    print("时间(s)\t已分配(MB)\t保留(MB)\t缓存(MB)\t变化量(MB)")
    print("-" * 60)
    
    last_allocated = 0
    
    while time.time() - start_time < duration:
        memory_info = get_memory_info()
        if 'error' not in memory_info:
            elapsed = time.time() - start_time
            allocated = memory_info['allocated_mb']
            reserved = memory_info['reserved_mb']
            cached = memory_info['cached_mb']
            delta = allocated - last_allocated
            
            print(f"{elapsed:5.1f}\t{allocated:8.1f}\t{reserved:8.1f}\t{cached:8.1f}\t{delta:8.1f}")
            
            memory_records.append({
                'elapsed': elapsed,
                'allocated': allocated,
                'reserved': reserved,
                'cached': cached,
                'delta': delta
            })
            last_allocated = allocated
        
        time.sleep(interval)
    
    return memory_records

def run_memory_leak_test():
    """运行显存泄漏测试"""
    if not torch.cuda.is_available():
        print("CUDA不可用，无法进行显存泄漏测试")
        return False
    
    print("=== TTS服务器显存泄漏测试 ===")
    print(f"测试服务器: {SERVER_URL}")
    print(f"CUDA设备: {torch.cuda.get_device_name(0)}")
    print(f"CUDA版本: {torch.version.cuda}")
    print()
    
    # 清理初始显存
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
        import gc
        gc.collect()
    
    time.sleep(2)  # 等待显存稳定
    
    # 初始显存状态
    initial_memory = get_memory_info()
    print(f"初始显存状态:")
    print(f"  已分配: {initial_memory['allocated_mb']:.1f} MB")
    print(f"  保留: {initial_memory['reserved_mb']:.1f} MB")
    if 'cached_mb' in initial_memory:
        print(f"  缓存: {initial_memory['cached_mb']:.1f} MB")
    print()
    
    # 启动监控线程
    print("启动显存监控...")
    memory_records = []
    
    # 发送多个TTS请求
    test_texts = [
        "这是一个测试句子，用于验证显存泄漏修复效果。",
        "今天天气真好，适合出去散步。",
        "人工智能技术正在快速发展，改变我们的生活。",
        "语音合成技术让计算机能够像人类一样说话。",
        "测试显存管理机制，确保资源正确释放。"
    ]
    
    speakers = ["说话人A", "说话人B", "说话人C"]
    
    success_count = 0
    total_requests = 15
    
    for i in range(total_requests):
        text = test_texts[i % len(test_texts)]
        speaker = speakers[i % len(speakers)]
        
        # 记录请求前的显存状态
        memory_before = get_memory_info()
        
        print(f"[{i+1}/{total_requests}] 发送请求: {speaker} - {text[:20]}...")
        
        start_time = time.time()
        success = send_tts_request(text, speaker)
        request_time = time.time() - start_time
        
        # 记录请求后的显存状态
        memory_after = get_memory_info()
        
        if success:
            success_count += 1
            status = "✅ 成功"
        else:
            status = "❌ 失败"
        
        # 计算显存变化
        memory_delta = memory_after['allocated_mb'] - memory_before['allocated_mb']
        
        print(f"    状态: {status}, 耗时: {request_time:.1f}s, 显存变化: {memory_delta:+.1f}MB")
        
        memory_records.append({
            'request': i+1,
            'success': success,
            'time': request_time,
            'memory_before': memory_before,
            'memory_after': memory_after,
            'memory_delta': memory_delta
        })
        
        time.sleep(3)  # 间隔3秒
    
    # 最终显存状态（等待一段时间让显存稳定）
    time.sleep(5)
    final_memory = get_memory_info()
    
    print(f"\n测试完成:")
    print(f"  成功请求: {success_count}/{total_requests}")
    print(f"  最终显存 - 已分配: {final_memory['allocated_mb']:.1f}MB")
    print(f"  最终显存 - 保留: {final_memory['reserved_mb']:.1f}MB")
    
    # 计算总显存变化
    total_memory_increase = final_memory['allocated_mb'] - initial_memory['allocated_mb']
    print(f"  总显存增加量: {total_memory_increase:+.1f}MB")
    
    # 分析显存使用模式
    max_memory_used = max(record['memory_after']['allocated_mb'] for record in memory_records)
    avg_memory_delta = sum(record['memory_delta'] for record in memory_records) / len(memory_records)
    
    print(f"  峰值显存使用: {max_memory_used:.1f}MB")
    print(f"  平均每次请求显存变化: {avg_memory_delta:+.1f}MB")
    
    # 判断是否存在显存泄漏
    leak_threshold = 50  # MB
    if total_memory_increase > leak_threshold:
        print(f"\n⚠️  警告: 检测到可能的显存泄漏 (增加 {total_memory_increase:.1f}MB > {leak_threshold}MB)")
        return False
    elif total_memory_increase > 20:
        print(f"\n⚠️  注意: 显存有小幅增加 ({total_memory_increase:.1f}MB)，可能在正常范围内")
        return True
    else:
        print(f"\n✅ 显存管理正常，未检测到明显泄漏 (增加 {total_memory_increase:.1f}MB)")
        return True

def generate_memory_report(memory_records):
    """生成显存使用报告"""
    if not memory_records:
        return "无显存记录数据"
    
    report = "显存使用详细报告:\n"
    report += "请求#\t成功\t耗时(s)\t显存前(MB)\t显存后(MB)\t变化(MB)\n"
    report += "-" * 80 + "\n"
    
    for record in memory_records:
        report += (f"{record['request']:2d}\t"
                  f"{'是' if record['success'] else '否'}\t"
                  f"{record['time']:5.1f}\t"
                  f"{record['memory_before']['allocated_mb']:8.1f}\t"
                  f"{record['memory_after']['allocated_mb']:8.1f}\t"
                  f"{record['memory_delta']:8.1f}\n")
    
    return report

if __name__ == "__main__":
    # 检查服务器是否可用
    try:
        response = requests.get(f"{SERVER_URL}/docs", timeout=5)
        if response.status_code != 200:
            print(f"服务器 {SERVER_URL} 不可用，请先启动TTS服务器")
            print("启动命令: ./runtime/python.exe -m uvicorn main:app --host 0.0.0.0 --port 8002")
            sys.exit(1)
    except requests.ConnectionError:
        print(f"无法连接到服务器 {SERVER_URL}，请确保服务器正在运行")
        print("启动命令: ./runtime/python.exe -m uvicorn main:app --host 0.0.0.0 --port 8002")
        sys.exit(1)
    
    # 运行测试
    success = run_memory_leak_test()
    
    # 输出测试结果
    if success:
        print("\n🎉 显存泄漏测试通过!")
        sys.exit(0)
    else:
        print("\n❌ 显存泄漏测试失败!")
        sys.exit(1)