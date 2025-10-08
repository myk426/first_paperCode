# 导入所需库
import random  # 用于生成随机数和随机抽样
import itertools  # 用于高效生成组合和排列
import networkx as nx  # 用于创建和操作图结构
import time  # 用于测量程序执行时间
import pandas as pd  # 用于数据处理和Excel文件操作
import os  # 用于操作系统功能，如文件路径检查
import math  # 提供数学函数
from tqdm import tqdm  # 添加进度条支持，用于显示长时间运行的进度


# 生成所有n维二进制序列节点
def generate_nodes(n):
    """生成n维超立方体的所有节点"""
    # 使用itertools.product生成所有可能的0/1组合
    # 例如n=2时: [(0,0), (0,1), (1,0), (1,1)]
    return list(itertools.product([0, 1], repeat=n))


# 生成每个节点的邻居列表
def generate_neighbors(nodes, n):
    """为每个节点生成邻居列表"""
    neighbors = {}  # 创建空字典存储邻居关系

    # 遍历所有节点
    for node in nodes:
        neighbor_list = []  # 存储当前节点的邻居

        # 遍历每个维度
        for i in range(n):
            neighbor = list(node)  # 将节点元组转换为列表以便修改
            neighbor[i] = 1 - neighbor[i]  # 翻转当前维度的值(0变1,1变0)
            neighbor_list.append(tuple(neighbor))  # 转换回元组并添加到邻居列表

        # 将节点与其邻居列表关联
        neighbors[node] = neighbor_list

    return neighbors  # 返回邻居字典


# 随机生成初始故障节点
def generate_initial_faulty(nodes, m):
    """从所有节点中随机选择m个作为故障节点"""
    # 使用random.sample进行无放回随机抽样
    return random.sample(nodes, m)


# PMC测试模型
def pmc_test(nodes, neighbors, node_status):
    """执行PMC测试模型"""
    test_results = {}  # 存储测试结果

    # 遍历所有节点
    for x in nodes:
        test_results[x] = []  # 为当前节点初始化空测试结果列表

        # 遍历当前节点的所有邻居
        for y in neighbors[x]:
            # 如果当前节点是正常的
            if node_status[x] == 0:
                # 测试结果等于邻居的真实状态
                test_results[x].append(node_status[y])
            # 如果当前节点是故障的
            else:
                # 随机返回0或1（模拟不可靠测试）
                test_results[x].append(random.randint(0, 1))

    return test_results  # 返回测试结果字典


# 分析测试结果
def analyze_results(nodes, neighbors, test_results, n):
    """分析测试结果以诊断故障节点"""
    direct_diagnosed = []  # 存储直接诊断出的故障节点
    counters = {node: 0 for node in nodes}  # 为每个节点初始化计数器（初始值为0）

    # 第一阶段：直接诊断
    # 遍历所有节点
    for x in nodes:
        # 遍历当前节点的所有邻居（i是索引，y是邻居节点）
        for i, y in enumerate(neighbors[x]):
            # 如果测试结果为0（正常）
            if test_results[x][i] == 0:
                # 找到x和y不同的维度位置
                diff_pos = next(pos for pos in range(n) if x[pos] != y[pos])

                # 获取y节点在diff_pos位置的测试结果
                y_test_result = test_results[y][diff_pos]

                # 如果y的测试结果是1（故障）
                if y_test_result == 1:
                    # 将x标记为故障节点（如果尚未标记）
                    if x not in direct_diagnosed:
                        direct_diagnosed.append(x)
            # 如果测试结果为1（故障）
            else:
                # 增加x节点的计数器
                counters[x] += 1
                # 增加y节点的计数器
                counters[y] += 1

    # 第二阶段：计数器补充诊断
    counter_diagnosed = []  # 存储通过计数器补充诊断的故障节点

    # 计算需要补充诊断的节点数 = 直接诊断节点数的一半（向下取整）
    supplement_count = len(direct_diagnosed) // 2

    # 如果需要补充诊断
    if supplement_count > 0:
        # 对所有节点按计数器值降序排序（计数器值相同则按节点本身排序）
        sorted_nodes = sorted(nodes, key=lambda node: (-counters[node], node))

        # 选取前supplement_count个节点作为候选
        candidate_nodes = sorted_nodes[:supplement_count]

        # 过滤掉已经被直接诊断的节点
        counter_diagnosed = [node for node in candidate_nodes if node not in direct_diagnosed]

    # 合并直接诊断和计数器诊断的结果
    diagnosed_faulty = direct_diagnosed + counter_diagnosed

    # 返回诊断结果
    return diagnosed_faulty, direct_diagnosed, counter_diagnosed, counters


# 计算性能指标
def calculate_metrics(initial_faulty, diagnosed_faulty, total_nodes, m):
    """计算诊断性能指标"""
    # 真正例（TP）：实际故障且被正确诊断的节点
    TP = len(set(initial_faulty) & set(diagnosed_faulty))
    # 假正例（FP）：被错误诊断为故障的正常节点
    FP = len(diagnosed_faulty) - TP
    # 假反例（FN）：实际故障但未被诊断出的节点
    FN = m - TP
    # 真反例（TN）：实际正常且被正确诊断为正常的节点
    TN = (total_nodes - m) - FP

    # 计算各项指标（使用条件表达式避免除以零）
    # 真正例率/召回率（TPR）
    TPR = TP / (TP + FN) if (TP + FN) != 0 else 0.0
    # 假正例率（FPR）
    FPR = FP / (FP + TN) if (FP + TN) != 0 else 0.0
    # 精确率（Precision）
    Precision = TP / (TP + FP) if (TP + FP) != 0 else 0.0
    # 准确率（Accuracy）
    Accuracy = (TP + TN) / total_nodes
    # 真反例率（TNR）
    TNR = TN / (FP + TN) if (FP + TN) != 0 else 0.0

    # 返回指标字典
    return {
        'TPR': TPR,
        'FPR': FPR,
        'Precision': Precision,
        'Accuracy': Accuracy,
        'TNR': TNR
    }


# 统一的保存结果函数
def save_results(data, n):
    """保存结果到Excel文件，自动处理文件存在性和格式问题"""
    # 设置文件名：包含维度n
    filename = f"TSFD-PMC_results_{n}.xlsx"

    # 确保数据包含'fault_ratio'字段（故障比例）
    if 'fault_ratio' not in data:
        total_nodes = 2 ** n  # 计算总节点数
        data['fault_ratio'] = data['m'] / total_nodes  # 计算故障比例

    # 创建包含当前数据的DataFrame
    new_df = pd.DataFrame([data])

    try:
        # 检查文件是否已存在
        if os.path.exists(filename):
            # 读取现有数据
            existing_df = pd.read_excel(filename)
            # 合并新旧数据
            combined_df = pd.concat([existing_df, new_df], ignore_index=True)
            # 保存合并后的数据
            combined_df.to_excel(filename, index=False)
        else:
            # 文件不存在时创建新文件
            new_df.to_excel(filename, index=False)

        # 提示保存成功
        print(f"✓ 结果已保存到 {filename}")

    except PermissionError:
        # 文件被占用时创建备份
        timestamp = time.strftime("%Y%m%d_%H%M%S")  # 生成时间戳
        backup_name = f"TSFD-PMC_results_{n}_BACKUP_{timestamp}.xlsx"  # 备份文件名
        new_df.to_excel(backup_name, index=False)  # 保存备份
        print(f"⚠️ 主文件被占用，已创建备份: {backup_name}")

    except Exception as e:
        # 其他错误处理
        print(f"❌ 保存失败: {str(e)}")
        print("⚠️ 尝试保存为临时文件...")
        temp_name = f"PMC_TEMP_{time.time()}.xlsx"  # 临时文件名
        new_df.to_excel(temp_name, index=False)  # 保存临时文件
        print(f"临时文件已保存: {temp_name}")


# 验证诊断结果
def validate_diagnosis(initial, diagnosed, n):
    """验证诊断结果与实际故障的一致性"""
    # 计算诊断不一致的节点（对称差集）
    mismatch = set(initial) ^ set(diagnosed)

    # 如果有不一致的节点
    if mismatch:
        # 输出不一致节点数量和比例
        print(f"❌ 诊断不一致节点: {len(mismatch)}/{2 ** n}")
        return False  # 返回验证失败

    return True  # 返回验证成功


# 运行模拟的核心函数
def run_simulation(n, m, r, verbose=True):
    """运行模拟实验的核心函数"""
    total_nodes = 2 ** n  # 计算总节点数

    # 1. 生成图结构
    nodes = generate_nodes(n)  # 生成所有节点
    neighbors = generate_neighbors(nodes, n)  # 生成邻居关系

    # 创建networkx图对象（用于可视化或其他分析）
    G = nx.Graph()
    G.add_nodes_from(nodes)  # 添加所有节点

    # 添加边（避免重复添加）
    for node in nodes:
        for neighbor in neighbors[node]:
            # 只添加node < neighbor的边，避免重复
            if node < neighbor:
                G.add_edge(node, neighbor)

    # 2. 初始化统计指标（用于累加多次实验的结果）
    metrics_sum = {
        'TPR': 0.0,  # 真正例率累加和
        'FPR': 0.0,  # 假正例率累加和
        'Precision': 0.0,  # 精确率累加和
        'Accuracy': 0.0,  # 准确率累加和
        'TNR': 0.0,  # 真反例率累加和
        'Direct_Recall': 0.0,  # 直接诊断召回率累加和
        'Total_Recall': 0.0  # 总诊断召回率累加和
    }

    # 3. 创建进度条（如果不需要详细输出且实验次数大于1）
    if not verbose and r > 1:
        # 使用tqdm创建带描述的进度条
        iter_range = tqdm(range(r), desc=f"模拟 n={n}, m={m}")
    else:
        # 否则使用普通范围
        iter_range = range(r)

    # 4. 循环运行r次实验
    for iteration in iter_range:
        # 输出当前循环信息（详细模式）
        if verbose:
            print(f"\n===== 循环 {iteration + 1}/{r} =====")

        # 4.1 生成初始故障点
        initial_faulty = generate_initial_faulty(nodes, m)
        # 创建节点状态字典：故障节点值为1，正常节点值为0
        node_status = {node: 1 if node in initial_faulty else 0 for node in nodes}

        # 4.2 执行PMC测试
        test_results = pmc_test(nodes, neighbors, node_status)

        # 4.3 分析测试结果
        diagnosed_faulty, direct_diagnosed, counter_diagnosed, counters = analyze_results(
            nodes, neighbors, test_results, n
        )

        # 4.4 计算召回率
        # 直接诊断正确数
        direct_TP = len(set(direct_diagnosed) & set(initial_faulty))
        # 直接诊断召回率（百分比）
        direct_recall = direct_TP / m * 100 if m > 0 else 0.0

        # 总诊断正确数
        total_TP = len(set(diagnosed_faulty) & set(initial_faulty))
        # 总诊断召回率（百分比）
        total_recall = total_TP / m * 100 if m > 0 else 0.0

        # 详细模式下的输出
        if verbose:
            # 输出诊断统计信息
            print(f"\n诊断统计:")
            print(f"直接诊断的故障节点数: {len(direct_diagnosed)}")
            print(f"其中正确诊断的故障节点数: {direct_TP}")
            print(f"直接诊断召回率: {direct_recall:.2f}%")
            print(
                f"计数器诊断的故障节点数: {len(counter_diagnosed)} (从排序前{len(direct_diagnosed) // 2}个节点中排除直接诊断节点后得到)")
            print(f"总诊断故障节点数: {len(diagnosed_faulty)} (预期: {m})")
            print(f"其中正确诊断的故障节点数: {total_TP}")
            print(f"总诊断召回率: {total_recall:.2f}%")

            # 输出所有节点排序后的计数器值
            print("\n===== 排序后的计数器值（带真实状态） =====")
            # 按计数器值降序排序
            sorted_counters = sorted(counters.items(), key=lambda x: x[1], reverse=True)
            for node, count in sorted_counters:
                # 确定节点真实状态
                status = "故障" if node_status[node] == 1 else "正常"
                print(f"节点 {node}: 计数器值 = {count} [真实状态: {status}]")

            # 输出带标记的计数器值
            print("\n===== 带标记的计数器值（带真实状态和诊断标记） =====")
            for node, count in sorted_counters:
                status = "故障" if node_status[node] == 1 else "正常"

                # 诊断结果标记：✓表示诊断正确，✗表示诊断错误
                if node in diagnosed_faulty:
                    diag_mark = "✓" if node_status[node] == 1 else "✗"
                else:
                    diag_mark = "✗" if node_status[node] == 1 else "✓"

                # 诊断类型标记
                if node in direct_diagnosed:
                    print(f"节点 {node}: 111:{count} (直接诊断) [真实状态: {status}] {diag_mark}")
                elif node in counter_diagnosed:
                    print(f"节点 {node}: 000:{count} (计数器诊断) [真实状态: {status}] {diag_mark}")
                else:
                    print(f"节点 {node}: {count} [真实状态: {status}] {diag_mark}")

            # 验证诊断结果
            validate_diagnosis(initial_faulty, diagnosed_faulty, n)

        # 4.5 计算核心性能指标
        metrics = calculate_metrics(initial_faulty, diagnosed_faulty, total_nodes, m)

        # 4.6 累加核心指标
        metrics_sum['TPR'] += metrics['TPR']
        metrics_sum['FPR'] += metrics['FPR']
        metrics_sum['Precision'] += metrics['Precision']
        metrics_sum['Accuracy'] += metrics['Accuracy']
        metrics_sum['TNR'] += metrics['TNR']
        metrics_sum['Direct_Recall'] += direct_recall
        metrics_sum['Total_Recall'] += total_recall

    # 5. 计算各项指标的平均值
    avg_metrics = {
        'n': n,  # 超立方体维度
        'm': m,  # 故障节点数
        'r': r,  # 实验次数
        'TPR': metrics_sum['TPR'] / r,  # 真正例率平均值
        'FPR': metrics_sum['FPR'] / r,  # 假正例率平均值
        'Precision': metrics_sum['Precision'] / r,  # 精确率平均值
        'Accuracy': metrics_sum['Accuracy'] / r,  # 准确率平均值
        'TNR': metrics_sum['TNR'] / r,  # 真反例率平均值
        'Direct_Recall': metrics_sum['Direct_Recall'] / r,  # 直接诊断召回率平均值
        'Total_Recall': metrics_sum['Total_Recall'] / r  # 总诊断召回率平均值
    }

    return avg_metrics  # 返回平均指标


def main():
    """主函数，程序入口"""
    # 1. 用户输入超立方体维度
    n = int(input("请输入超立方体维度n："))

    # 2. 询问是否常规运行
    mode = input("是否要常规运行：y/n ")

    # 3. 常规运行模式（测试多个故障比例）
    if mode.lower() == 'y':
        # 设置默认实验次数
        r = 100  # 默认循环次数
        total_nodes = 2 ** n  # 计算总节点数

        # 定义要测试的故障点比例 (10% 到 60%)
        percentages = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6]

        # 输出开始信息
        print(f"\n===== 开始常规运行 =====")
        print(f"维度: {n}, 总节点数: {total_nodes}, 循环次数: {r}")
        print(f"将测试故障点比例: {[f'{p * 100}%' for p in percentages]}")

        # 记录开始时间
        start_time = time.time()

        # 遍历所有故障点比例
        for percentage in percentages:
            # 计算故障点数（向下取整）
            m = math.floor(total_nodes * percentage)
            # 确保故障点数在有效范围内
            if m < 1:
                m = 1
            elif m >= total_nodes:
                m = total_nodes - 1

            # 输出当前测试信息
            print(f"\n===== 测试故障点比例: {percentage * 100:.0f}% ({m}/{total_nodes}) =====")

            # 运行模拟（不输出详细过程）
            avg_metrics = run_simulation(n, m, r, verbose=False)

            # 输出结果
            print(f"True Positive Rate (TPR/召回率): {avg_metrics['TPR']:.4f}")
            print(f"False Positive Rate (FPR/误报率): {avg_metrics['FPR']:.4f}")
            print(f"Precision (精度): {avg_metrics['Precision']:.4f}")
            print(f"Accuracy (准确率): {avg_metrics['Accuracy']:.4f}")
            print(f"True Negative Rate (TNR): {avg_metrics['TNR']:.4f}")
            print(f"直接诊断召回率平均值: {avg_metrics['Direct_Recall']:.2f}%")
            print(f"总诊断召回率平均值: {avg_metrics['Total_Recall']:.2f}%")

            # 准备保存的数据
            result_data = {
                'n': n,  # 维度
                'fault_ratio': percentage,  # 故障比例
                'm': m,  # 故障节点数
                'r': r,  # 实验次数
                'TPR': round(avg_metrics['TPR'], 4),  # 真正例率
                'FPR': round(avg_metrics['FPR'], 4),  # 假正例率
                'Precision': round(avg_metrics['Precision'], 4),  # 精确率
                'Accuracy': round(avg_metrics['Accuracy'], 4),  # 准确率
                'TNR': round(avg_metrics['TNR'], 4),  # 真反例率
                'Direct_Recall': round(avg_metrics['Direct_Recall'], 2),  # 直接诊断召回率
                'Total_Recall': round(avg_metrics['Total_Recall'], 2)  # 总诊断召回率
            }

            # 保存结果
            save_results(result_data, n)

        # 输出总运行时间
        print(f"\n总运行时间: {time.time() - start_time:.2f}秒")

    # 4. 正常输入模式（自定义参数）
    else:
        total_nodes = 2 ** n  # 计算总节点数
        # 用户输入故障点数
        m = int(input(f"请输入故障点数m（0 < m < {total_nodes}）："))
        # 用户输入实验次数
        r = int(input("请输入循环次数r："))

        # 参数验证
        if not 0 < m < total_nodes:
            raise ValueError("故障点数必须大于0且小于总节点数")
        if r <= 0:
            raise ValueError("循环次数必须大于0")

        # 记录开始时间
        start_time = time.time()

        # 运行模拟（输出详细过程）
        avg_metrics = run_simulation(n, m, r, verbose=True)

        # 控制台输出汇总性能指标
        print("\n===== 汇总性能指标 =====")
        print(f"True Positive Rate (TPR/召回率): {avg_metrics['TPR']:.4f}")
        print(f"False Positive Rate (FPR/误报率): {avg_metrics['FPR']:.4f}")
        print(f"Precision (精度): {avg_metrics['Precision']:.4f}")
        print(f"Accuracy (准确率): {avg_metrics['Accuracy']:.4f}")
        print(f"True Negative Rate (TNR): {avg_metrics['TNR']:.4f}")
        print(f"直接诊断召回率平均值: {avg_metrics['Direct_Recall']:.2f}%")
        print(f"总诊断召回率平均值: {avg_metrics['Total_Recall']:.2f}%")
        print(f"总运行时间: {time.time() - start_time:.2f}秒")

        # 准备保存的数据
        result_data = {
            'n': n,  # 维度
            'm': m,  # 故障节点数
            'r': r,  # 实验次数
            'TPR': round(avg_metrics['TPR'], 4),  # 真正例率
            'FPR': round(avg_metrics['FPR'], 4),  # 假正例率
            'Precision': round(avg_metrics['Precision'], 4),  # 精确率
            'Accuracy': round(avg_metrics['Accuracy'], 4),  # 准确率
            'TNR': round(avg_metrics['TNR'], 4),  # 真反例率
            'Direct_Recall': round(avg_metrics['Direct_Recall'], 2),  # 直接诊断召回率
            'Total_Recall': round(avg_metrics['Total_Recall'], 2)  # 总诊断召回率
        }

        # 保存结果
        save_results(result_data, n)


# 程序入口
if __name__ == "__main__":
    # 当直接运行此脚本时执行main函数
    main()