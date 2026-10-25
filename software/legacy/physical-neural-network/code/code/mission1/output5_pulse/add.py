# 读取原文件内容
with open('1.txt', 'r', encoding='utf-8') as file:
    lines = file.readlines()

# 创建新的行列表
new_lines = []
for line in lines:
    # 添加原始行
    new_lines.append(line.strip() + '\n')
    # 添加新行 {0, 1, 2, 3, 4}
    new_lines.append('{0, 1, 2, 3, 4},\n')

# 写入修改后的内容
with open('1.txt', 'w', encoding='utf-8') as file:
    file.writelines(new_lines)

print(f'文件已修改，总行数: {len(new_lines)}')
print('每一行原数据下面都添加了 {0, 1, 2, 3, 4}')