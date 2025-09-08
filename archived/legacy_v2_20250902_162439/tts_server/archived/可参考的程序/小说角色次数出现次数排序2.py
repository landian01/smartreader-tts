import os
import jieba.posseg as psg
import pandas as pd
from openpyxl import Workbook

# 定义函数，用于处理单个文本文件
def process_file(file_path):
    with open(file_path, encoding='utf-8') as f:
        text = f.readlines()

    # 提取中文人名并统计出现次数和性别
    name_dict = {}
    for i, t in enumerate(text):
        res = psg.cut(t)
        for item in res:
            if item.flag == 'nr' and len(item.word) > 1:
                if item.word not in name_dict:
                    name_dict[item.word] = {'count': 1, 'line': i+1, 'gender': item.word[-1]}
                else:
                    name_dict[item.word]['count'] += 1

    # 将结果存入DataFrame中并按出现次数排序
    df = pd.DataFrame(name_dict).transpose()
    df = df.sort_values(by='count', ascending=False)[:30]

    # 将男性名字和女性名字分别存入列表中
    male_names = []
    female_names = []
    for index, row in df.iterrows():
        if row['gender'] == '男':
            male_names.append(index)
        elif row['gender'] == '女':
            female_names.append(index)

    # 将结果写入Excel文件
    wb = Workbook()
    ws = wb.active
    ws.append(['人名', '首次出现行数', '出现次数', '性别'])
    for index, row in df.iterrows():
        ws.append([index, row['line'], row['count'], row['gender']])
    ws.append(['男性名字', '|'.join(male_names)])
    ws.append(['女性名字', '|'.join(female_names)])
    file_name = os.path.splitext(os.path.basename(file_path))[0]
    wb.save(f'{file_name}_人名统计.xlsx')

# 遍历文件夹内所有大于1MB的txt文件，并调用process_file进行处理
folder_path = './' # 指定文件夹路径
for file_name in os.listdir(folder_path): # 遍历文件夹内的所有文件
    file_path = os.path.join(folder_path, file_name) # 获取文件路径
    if os.path.isfile(file_path) and os.path.splitext(file_name)[1] == '.txt' and os.path.getsize(file_path) > 1024*1024: # 判断是否为txt文件且文件大小是否大于1MB
        process_file(file_path) # 调用process_file函数进行处理
