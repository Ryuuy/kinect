import pandas as pd

df = pd.read_csv('pelvis_data.csv')
print(f'数据行数: {len(df)}')
print(f'列名: {list(df.columns)}')
print(f'\n前5行数据:')
print(df.head())
print(f'\n数据统计:')
print(df.describe())

