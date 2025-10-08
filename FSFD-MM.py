# 导入必要的Python库
import random  # 用于生成随机数和随机抽样
import itertools  # 提供迭代工具，用于生成组合和排列
import networkx as nx  # 用于创建和操作图结构
import time  # 用于测量运行时间
import pandas as pd  # 用于数据处理和Excel文件操作
import os  # 用于操作系统相关功能，如文件路径操作
from tqdm import tqdm  # 用于在控制台显示进度条


# 定义颜色输出类，用于在控制台显示彩色文本
class bcolors:
    HEADER = '\033[95m'  # 紫色，用于标题
    OKBLUE = '\033[94m'   # 蓝色，用于信息性消息
    OKCYAN = '\033[96m'   # 青色，用于过程性消息
    OKGREEN = '\033[92m'  # 绿色，用于成功消息
    WARNING = '\033[93m'  # 黄色，用于警告消息
    FAIL = '\033[91m'     # 红色，用于错误消息
    ENDC = '\033[0m'      # 重置颜色
    BOLD = '\033[1m'      # 粗体文本
    UNDERLINE = '\033[4m' # 下划线文本


# 生成n维超立方体的所有节点
def generate_nodes(n):
    """生成所有可能的二进制序列节点"""
    # 使用itertools.product生成所有可能的0和1的组合
    return list(itertools.product([0, 1], repeat=n))


# 生成每个节点的邻居列表（海明距离为1）
def generate_neighbors(nodes, n):
    """为每个节点生成邻居列表"""
    neighbors = {}  # 创建一个空字典来存储邻居关系
    for node in nodes:  # 遍历所有节点
        neighbor_list = []  # 为当前节点创建空邻居列表
        for i in range(n):  # 遍历每个维度
            # 创建邻居节点：翻转当前维度的值
            neighbor = list(node)  # 将元组转换为列表以便修改
            neighbor[i] = 1 - neighbor[i]  # 翻转当前维度的值
            neighbor_list.append(tuple(neighbor))  # 添加邻居节点
        neighbors[node] = neighbor_list  # 将邻居列表添加到字典
    return neighbors  # 返回邻居字典


# 随机生成初始故障节点
def generate_initial_faulty(nodes, m):
    """从所有节点中随机选择m个作为故障节点"""
    return random.sample(nodes, m)  # 使用random.sample进行随机抽样


# 执行MM*模型测试
def mm_star_test(nodes, neighbors, node_status):
    """对每个节点执行MM*测试模型"""
    test_results = {}  # 创建空字典存储测试结果
    for x in nodes:  # 遍历所有节点
        # 生成当前节点所有邻居对的组合
        pairs = list(itertools.combinations(neighbors[x], 2))
        test_results[x] = {}  # 为当前节点创建空字典存储测试结果
        for (y, z) in pairs:  # 遍历所有邻居对
            if node_status[x] == 0:  # 如果测试点正常
                # 当且仅当y和z都正常时结果为0，否则为1
                result = 0 if (node_status[y] == 0 and node_status[z] == 0) else 1
                test_results[x][(y, z)] = result  # 存储测试结果
            else:  # 如果测试点故障
                # 随机生成0或1的结果
                test_results[x][(y, z)] = random.randint(0, 1)
    return test_results  # 返回完整的测试结果


# 分析测试结果（三阶段诊断法）
def analyze_results(test_results, nodes, node_status, n, loop_idx, verbose=True):
    """
    参数:
    test_results: 测试结果字典
    nodes: 所有节点列表
    node_status: 节点状态字典 (0=正常, 1=故障)
    n: 超立方体维度
    loop_idx: 当前循环索引
    verbose: 是否显示详细输出 (默认True)
    """
    total_nodes = len(nodes)  # 计算总节点数

    # 初始化阶段诊断结果列表
    stage2_non_faulty = []  # 第二阶段诊断出的正常节点
    stage2_faulty = []      # 第二阶段诊断出的故障节点
    stage3_faulty = []      # 第三阶段诊断出的故障节点

    # 第一阶段：计算计数器值（每个节点被报告为故障的次数）
    max_counter = n * (n - 1)  # 计算最大可能计数器值
    threshold = max_counter // 2  # 设置阈值为最大值的一半

    counters = {node: 0 for node in test_results.keys()}  # 初始化计数器字典
    for x in test_results:  # 遍历所有测试点
        for (y, z), result in test_results[x].items():  # 遍历所有测试结果
            if result == 1:  # 如果测试结果为1（表示故障）
                counters[y] += 1  # y节点计数器加1
                counters[z] += 1  # z节点计数器加1

    # 详细模式：输出排序后的计数器值
    if verbose:
        print(f"{bcolors.HEADER}\n===== 循环 {loop_idx + 1}: 排序后的计数器值（带真实状态） =====")
        print(f"阈值 = {threshold} (n*(n-1)/2 = {n}*{n - 1}/2)")
        # 按计数器值降序排序节点
        sorted_counters = sorted(counters.items(), key=lambda x: (-x[1], x[0]))
        for node, count in sorted_counters:  # 遍历排序后的节点
            # 确定节点真实状态
            status = "故障" if node_status[node] == 1 else "正常"
            # 根据状态选择颜色
            color = bcolors.FAIL if node_status[node] == 1 else bcolors.OKGREEN
            # 输出节点信息
            print(f"节点 {node}: 计数器值 = {count} [真实状态: {color}{status}{bcolors.ENDC}]")
        print("=" * 60 + bcolors.ENDC)  # 输出分隔线

    # 第一阶段诊断：收集计数器值小于等于阈值的节点（初始正常节点）
    stage1_non_faulty = [node for node, count in counters.items() if count <= threshold]
    non_faulty = stage1_non_faulty.copy()  # 创建正常节点列表副本
    faulty = []  # 初始化故障节点列表

    # 计算实际状态
    actual_non_faulty = [node for node in nodes if node_status[node] == 0]  # 实际正常节点
    actual_faulty = [node for node in nodes if node_status[node] == 1]      # 实际故障节点

    # 第一阶段诊断统计
    stage1_correct_non_faulty = [node for node in stage1_non_faulty if node_status[node] == 0]  # 正确诊断的正常节点
    stage1_incorrect_non_faulty = [node for node in stage1_non_faulty if node_status[node] == 1]  # 错误诊断的正常节点（实际是故障）

    # 第一阶段候选故障节点（计数器值大于阈值的节点）
    stage1_candidate_faulty = [node for node in nodes if node not in stage1_non_faulty]
    stage1_correct_faulty = [node for node in stage1_candidate_faulty if node_status[node] == 1]  # 正确诊断的候选故障节点
    stage1_incorrect_faulty = [node for node in stage1_candidate_faulty if node_status[node] == 0]  # 错误诊断的候选故障节点（实际正常）

    # 详细模式：输出第一阶段诊断结果
    if verbose:
        print(f"{bcolors.OKBLUE}\n===== 循环 {loop_idx + 1}: 第一阶段诊断结果 =====")
        print(f"诊断无故障节点数: {len(stage1_non_faulty)}")
        print(f"  正确诊断的无故障节点数: {len(stage1_correct_non_faulty)}")
        print(f"  错误诊断的无故障节点数: {len(stage1_incorrect_non_faulty)} (将故障节点诊断为无故障)")
        print(f"诊断候选故障节点数: {len(stage1_candidate_faulty)}")
        print(f"  实际故障节点数: {len(stage1_correct_faulty)}")
        print(f"  错误候选故障节点数: {len(stage1_incorrect_faulty)} (将无故障节点列为候选故障)")
        print("=" * 60 + bcolors.ENDC)

    # 第二阶段：通过可靠测试结果扩展无故障列表和故障列表
    visited_non_faulty = set(non_faulty)  # 已访问的正常节点集合
    visited_faulty = set()                # 已访问的故障节点集合
    queue = list(non_faulty)              # 使用队列进行广度优先搜索

    if verbose:  # 详细模式：输出第二阶段开始信息
        print(f"{bcolors.OKCYAN}\n===== 循环 {loop_idx + 1}: 第二阶段诊断过程 =====")

    # 使用队列处理所有已知正常节点
    while queue:
        current_node = queue.pop(0)  # 从队列头部取出节点

        # 处理当前节点的所有测试结果
        for (y, z), result in test_results[current_node].items():
            if result == 0:  # 如果测试结果为0（表示正常）
                # 扩展无故障节点：检查y和z
                for node in [y, z]:
                    # 如果节点尚未分类
                    if node not in visited_non_faulty and node not in visited_faulty:
                        visited_non_faulty.add(node)  # 标记为已访问正常节点
                        non_faulty.append(node)       # 添加到正常节点列表
                        stage2_non_faulty.append(node)  # 添加到第二阶段正常节点
                        queue.append(node)            # 加入队列以便进一步处理
            else:  # 如果测试结果为1（表示故障）
                # 检查是否有已知无故障节点参与
                for node_pair in [(y, z), (z, y)]:  # 考虑两种顺序
                    known_node, target = node_pair
                    # 如果已知节点是正常节点
                    if known_node in visited_non_faulty:
                        # 如果目标节点尚未分类
                        if target not in visited_faulty and target not in visited_non_faulty:
                            visited_faulty.add(target)    # 标记为已访问故障节点
                            faulty.append(target)         # 添加到故障节点列表
                            stage2_faulty.append(target)  # 添加到第二阶段故障节点

    # 第二阶段诊断统计
    stage2_correct_non_faulty = [node for node in stage2_non_faulty if node_status[node] == 0]  # 正确诊断的正常节点
    stage2_incorrect_non_faulty = [node for node in stage2_non_faulty if node_status[node] == 1]  # 错误诊断的正常节点（实际故障）
    stage2_correct_faulty = [node for node in stage2_faulty if node_status[node] == 1]  # 正确诊断的故障节点
    stage2_incorrect_faulty = [node for node in stage2_faulty if node_status[node] == 0]  # 错误诊断的故障节点（实际正常）

    # 详细模式：输出第二阶段诊断结果
    if verbose:
        print(f"\n===== 循环 {loop_idx + 1}: 第二阶段诊断结果 =====")
        print(f"新增无故障节点数: {len(stage2_non_faulty)}")
        print(f"  正确诊断的无故障节点数: {len(stage2_correct_non_faulty)}")
        print(f"  错误诊断的无故障节点数: {len(stage2_incorrect_non_faulty)} (将故障节点诊断为无故障)")
        print(f"新增故障节点数: {len(stage2_faulty)}")
        print(f"  正确诊断的故障节点数: {len(stage2_correct_faulty)}")
        print(f"  错误诊断的故障节点数: {len(stage2_incorrect_faulty)} (将无故障节点诊断为故障)")
        print("=" * 60 + bcolors.ENDC)

    # 第三阶段：将剩余未确认节点视为故障节点
    remaining_nodes = [node for node in nodes if node not in non_faulty and node not in faulty]
    stage3_faulty = remaining_nodes  # 第三阶段诊断出的故障节点
    faulty += stage3_faulty          # 添加到总故障节点列表

    # 第三阶段诊断统计
    stage3_correct_faulty = [node for node in stage3_faulty if node_status[node] == 1]  # 正确诊断的故障节点
    stage3_incorrect_faulty = [node for node in stage3_faulty if node_status[node] == 0]  # 错误诊断的故障节点（实际正常）

    # 详细模式：输出第三阶段诊断结果
    if verbose:
        print(f"{bcolors.WARNING}\n===== 循环 {loop_idx + 1}: 第三阶段诊断结果 =====")
        print(f"补充故障节点数: {len(stage3_faulty)}")
        print(f"  实际故障节点数: {len(stage3_correct_faulty)}")
        print(f"  错误诊断的故障节点数: {len(stage3_incorrect_faulty)} (将无故障节点诊断为故障)")
        print("=" * 60 + bcolors.ENDC)

    # 返回诊断结果
    return (non_faulty, faulty, stage2_non_faulty, stage2_faulty, stage3_faulty)


# 主函数：程序入口点
def main():
    # 获取用户输入：超立方体维度
    n = int(input("请输入超立方体维度n："))
    total_nodes = 2 ** n  # 计算总节点数

    # 询问运行模式
    regular_run = input("是否要常规运行：y/n ").strip().lower() == 'y'

    if regular_run:  # 常规运行模式
        # 预定义的故障比例列表
        fault_ratios = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6]
        r = 100  # 默认循环次数
        print(f"常规运行模式：故障比例={fault_ratios}，循环次数={r}")
    else:  # 自定义运行模式
        fault_ratios = None  # 不使用预定义比例
        # 获取故障点数
        m = int(input(f"请输入故障点数m（0 < m < {total_nodes}）："))
        # 获取循环次数
        r = int(input("请输入循环次数r："))

        # 参数验证
        if not 0 < m < total_nodes:
            raise ValueError("故障点数必须大于0且小于总节点数")
        if r <= 0:
            raise ValueError("循环次数必须大于0")

    # 生成图结构（只生成一次）
    nodes = generate_nodes(n)  # 生成所有节点
    neighbors = generate_neighbors(nodes, n)  # 生成邻居关系

    # 初始化结果列表
    all_results = []
    start_time = time.time()  # 记录开始时间

    # 根据运行模式处理
    if regular_run:  # 常规运行模式
        # 使用双层进度条：外层为故障比例，内层为循环次数
        for ratio_idx, ratio in enumerate(tqdm(fault_ratios, desc="总体进度", position=0)):
            # 计算当前比例的故障点数
            m = int(total_nodes * ratio)
            if m == 0:  # 确保至少有一个故障点
                m = 1
            elif m >= total_nodes:  # 确保不是所有节点都故障
                m = total_nodes - 1

            print(f"\n{bcolors.BOLD}===== 开始诊断 [n={n}, 故障比例={ratio}, m={m}, r={r}] =====")

            # 初始化性能指标累加器
            metrics_sum = {
                'TPR': 0.0, 'FPR': 0.0, 'Precision': 0.0,
                'Accuracy': 0.0, 'TNR': 0.0, 'Total_Recall': 0.0
            }

            # 内层进度条：当前比例的循环次数
            for i in tqdm(range(r), desc=f"比例 {ratio:.0%}", position=1, leave=False):
                # 生成初始故障点
                initial_faulty = generate_initial_faulty(nodes, m)
                # 创建节点状态字典 (0=正常, 1=故障)
                node_status = {node: 1 if node in initial_faulty else 0 for node in nodes}

                # 执行MM*测试
                test_results = mm_star_test(nodes, neighbors, node_status)

                # 分析结果（禁用详细输出）
                non_faulty, diagnosed_faulty, s2_non_faulty, s2_faulty, s3_faulty = analyze_results(
                    test_results, nodes, node_status, n, i, verbose=False
                )

                # 计算实际状态
                actual_non_faulty_count = total_nodes - m  # 实际正常节点数
                actual_faulty_count = m                   # 实际故障节点数

                # 计算诊断指标
                TP = len(set(initial_faulty) & set(diagnosed_faulty))  # 真阳性：正确识别的故障节点
                FP = len(diagnosed_faulty) - TP  # 假阳性：错误识别的故障节点（实际正常）
                FN = m - TP  # 假阴性：未识别的故障节点
                TN = (total_nodes - m) - FP  # 真阴性：正确识别的正常节点

                # 计算性能指标
                TPR = TP / m if m != 0 else 0.0  # 真阳性率（召回率）
                FPR = FP / actual_non_faulty_count if actual_non_faulty_count != 0 else 0.0  # 假阳性率
                Precision = TP / (TP + FP) if (TP + FP) != 0 else 0.0  # 精确率
                Accuracy = (TP + TN) / total_nodes  # 准确率
                TNR = TN / actual_non_faulty_count if actual_non_faulty_count != 0 else 0.0  # 真阴性率

                # 累加指标
                metrics_sum['TPR'] += TPR
                metrics_sum['FPR'] += FPR
                metrics_sum['Precision'] += Precision
                metrics_sum['Accuracy'] += Accuracy
                metrics_sum['TNR'] += TNR
                metrics_sum['Total_Recall'] += TPR  # 总召回率与TPR相同

            # 计算平均指标
            avg_metrics = {
                'n': n,
                'fault_ratio': ratio,  # 故障比例
                'm': m,                # 故障点数
                'r': r,                # 循环次数
                'TPR': metrics_sum['TPR'] / r,
                'FPR': metrics_sum['FPR'] / r,
                'Precision': metrics_sum['Precision'] / r,
                'Accuracy': metrics_sum['Accuracy'] / r,
                'TNR': metrics_sum['TNR'] / r,
                'Total_Recall': metrics_sum['Total_Recall'] / r
            }

            # 添加到结果列表
            all_results.append(avg_metrics)

            # 输出当前比例结果
            print(f"\n{bcolors.OKGREEN}===== 比例 {ratio} 汇总 =====")
            print(f"TPR: {avg_metrics['TPR']:.4f}")
            print(f"FPR: {avg_metrics['FPR']:.4f}")
            print(f"Precision: {avg_metrics['Precision']:.4f}")
            print(f"Accuracy: {avg_metrics['Accuracy']:.4f}")
            print(f"TNR: {avg_metrics['TNR']:.4f}")
            print(f"Total_Recall: {avg_metrics['Total_Recall']:.4f}{bcolors.ENDC}")

    else:  # 自定义运行模式
        # 初始化性能指标累加器
        metrics_sum = {
            'TPR': 0.0, 'FPR': 0.0, 'Precision': 0.0,
            'Accuracy': 0.0, 'TNR': 0.0, 'Total_Recall': 0.0
        }

        # 计算故障比例
        ratio = m / total_nodes

        # 循环运行r次
        for i in range(r):
            print(f"\n{bcolors.BOLD}===== 开始第 {i + 1} 次循环诊断 ====={bcolors.ENDC}")

            # 生成初始故障点
            initial_faulty = generate_initial_faulty(nodes, m)
            # 创建节点状态字典
            node_status = {node: 1 if node in initial_faulty else 0 for node in nodes}

            print(f"初始故障节点: {initial_faulty}")

            # 执行MM*测试
            test_results = mm_star_test(nodes, neighbors, node_status)

            # 分析结果（启用详细输出）
            non_faulty, diagnosed_faulty, s2_non_faulty, s2_faulty, s3_faulty = analyze_results(
                test_results, nodes, node_status, n, i, verbose=True
            )

            # 计算实际状态
            actual_non_faulty_count = total_nodes - m
            actual_faulty_count = m

            # 计算诊断指标
            TP = len(set(initial_faulty) & set(diagnosed_faulty))
            FP = len(diagnosed_faulty) - TP
            FN = m - TP
            TN = (total_nodes - m) - FP

            # 计算性能指标
            TPR = TP / m if m != 0 else 0.0
            FPR = FP / actual_non_faulty_count if actual_non_faulty_count != 0 else 0.0
            Precision = TP / (TP + FP) if (TP + FP) != 0 else 0.0
            Accuracy = (TP + TN) / total_nodes
            TNR = TN / actual_non_faulty_count if actual_non_faulty_count != 0 else 0.0

            # 累加指标
            metrics_sum['TPR'] += TPR
            metrics_sum['FPR'] += FPR
            metrics_sum['Precision'] += Precision
            metrics_sum['Accuracy'] += Accuracy
            metrics_sum['TNR'] += TNR
            metrics_sum['Total_Recall'] += TPR

        # 计算平均指标
        avg_metrics = {
            'n': n,
            'fault_ratio': ratio,
            'm': m,
            'r': r,
            'TPR': metrics_sum['TPR'] / r,
            'FPR': metrics_sum['FPR'] / r,
            'Precision': metrics_sum['Precision'] / r,
            'Accuracy': metrics_sum['Accuracy'] / r,
            'TNR': metrics_sum['TNR'] / r,
            'Total_Recall': metrics_sum['Total_Recall'] / r
        }

        # 添加到结果列表
        all_results.append(avg_metrics)

        # 输出汇总结果
        print("\n===== 汇总性能指标 =====")
        print(f"True Positive Rate (TPR): {avg_metrics['TPR']:.4f}")
        print(f"False Positive Rate (FPR): {avg_metrics['FPR']:.4f}")
        print(f"Precision: {avg_metrics['Precision']:.4f}")
        print(f"Accuracy: {avg_metrics['Accuracy']:.4f}")
        print(f"True Negative Rate (TNR): {avg_metrics['TNR']:.4f}")
        print(f"Total_Recall: {avg_metrics['Total_Recall']:.4f}")

    # 计算并输出总运行时间
    total_time = time.time() - start_time
    print(f"\n{bcolors.HEADER}总运行时间: {total_time:.2f}秒{bcolors.ENDC}")

    # 保存结果到Excel文件
    if all_results:
        # 将结果列表转换为DataFrame
        df = pd.DataFrame(all_results)

        # 重命名列以符合标准
        df = df.rename(columns={
            'fault_ratio': 'fault_ratio',
            'TPR': 'TPR',
            'FPR': 'FPR',
            'Precision': 'Precision',
            'Accuracy': 'Accuracy',
            'TNR': 'TNR',
            'Total_Recall': 'Total_Recall'
        })

        # 选择并排序列
        df = df[['n', 'fault_ratio', 'm', 'r', 'TPR', 'FPR', 'Precision', 'Accuracy', 'TNR', 'Total_Recall']]

        # 设置文件名
        filename = f"FSFD-MM_results_{n}.xlsx"
        try:
            # 设置浮点数格式为保留4位小数
            float_format = "%.4f"

            # 检查文件是否已存在
            if os.path.exists(filename):
                # 读取现有文件
                existing_df = pd.read_excel(filename)
                # 合并新旧数据
                combined_df = pd.concat([existing_df, df], ignore_index=True)
                # 保存到文件（保留4位小数）
                combined_df.to_excel(filename, index=False, float_format=float_format)
            else:
                # 直接保存新文件（保留4位小数）
                df.to_excel(filename, index=False, float_format=float_format)
            # 输出成功消息
            print(f"\n{bcolors.OKGREEN}结果已保存到 {filename}{bcolors.ENDC}")
        except PermissionError:  # 文件被占用错误
            print(f"{bcolors.FAIL}错误：无法写入文件，请关闭正在使用的Excel文件{bcolors.ENDC}")
        except Exception as e:  # 其他错误
            print(f"{bcolors.FAIL}保存文件时发生错误：{str(e)}{bcolors.ENDC}")


# Python程序入口点
if __name__ == "__main__":
    main()  # 调用主函数