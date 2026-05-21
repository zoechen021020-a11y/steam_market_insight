import streamlit as st
import pandas as pd
import numpy as np

# 定義要剔除的「非遊戲」關鍵字 (黑名單)
# 這些類型通常代表軟體、影片或素材包
NON_GAME_GENRES = [
    'Utilities', 'Design & Illustration', 'Web Publishing', 'Software Training', 
    'Audio Production', 'Video Production', 'Photo Editing', 'Animation & Modeling', 
    'Game Development', 'Accounting', 'Movie', 'Documentary', '360 Video'
]

# 1. 處理類型的函式
def get_primary_genre(x):
    if isinstance(x, str):
        return x.split(',')[0].strip()
    return "Unknown"

# 2. Boxleiter 動態乘數邏輯
def get_boxleiter_multiplier(reviews):
    if reviews < 50:
        return 20
    elif reviews < 300:
        return 35
    elif reviews < 1000:
        return 50
    else:
        return 60

# 切割逗號資料
def separate_comma_data(df: pd.DataFrame, column: str):
    all_data = set()
    for data_str in df[column].dropna():
        # 依逗號切割，去除前後空白
        for d in data_str.split(','):
            clean_data = d.strip()
            # 當分割Genres欄位資料，只有不在黑名單裡的，才加入選項
            if column == 'Genres':
                if clean_data and clean_data not in NON_GAME_GENRES:
                    all_data.add(clean_data)
            elif clean_data:
                all_data.add(clean_data)
    # 排序
    sorted_data = sorted(list(all_data))
    return sorted_data

# 3. 讀取與處理資料的主函式 (包含 Cache)
@st.cache_data
def load_data(file_path):
    # 讀取資料
    # df = pd.read_csv('games.csv')
    df = pd.read_csv(file_path)
    df = df.copy()
    
    keep_cols = [
    'AppID', 'Name', 'Release date', 'Estimated owners', 
    'Price', 'Positive', 'Negative', 
    'Tags', 'Genres', 'Categories',
    'Average playtime forever',
    ]
    df = df[keep_cols]
    
    # 1. --- 關鍵修正：源頭過濾非遊戲資料 ---
    # 確保 Genres 欄位是字串，處理 NaN
    df['Genres'] = df['Genres'].fillna('').astype(str)
    
    # 建立過濾遮罩 (Mask)：只要 Genre 字串中包含黑名單任一關鍵字，就標記為 True
    # 使用 '|'.join 來建立 Regex，例如 "Utilities|Accounting|Movie"
    pattern = '|'.join(NON_GAME_GENRES)
    
    # 取反向 (~)：只保留「不包含」黑名單關鍵字的資料
    df = df[~df['Genres'].str.contains(pattern, case=False, regex=True)]
    
    # 處理時間
    df['Release date'] = pd.to_datetime(df['Release date'], errors='coerce')
    df['Year'] = df['Release date'].dt.year
    df['YearMonth'] = df['Release date'].dt.strftime('%Y-%m')
    df = df.sort_values(by='YearMonth', ascending=False)
    
    # 處理價格過濾
    df = df[df['Price'] < 100]
    
    # 處理類型和標籤
    df['Genres'] = df['Genres'].fillna('')
    df['Primary_Genre'] = df['Genres'].apply(get_primary_genre)
    df['Tags'] = df['Tags'].fillna('')
    
    # 處理銷量與營收 (Boxleiter Method)
    df['total_reviews'] = df['Positive'] + df['Negative']
    df['multiplier'] = df['total_reviews'].apply(get_boxleiter_multiplier)
    df['sales_volume'] = df['total_reviews'] * df['multiplier']
    df['estimated_revenue'] = df['sales_volume'] * df['Price']
    
    # 處理好評率 (Rating) = 正評 / 總評
    # 避免除以 0
    df['rating'] = np.where(df['total_reviews'] > 0, 
                        df['Positive'] / df['total_reviews'], 
                        0)
    
    # 處理氣泡大小
    df['size_proxy'] = np.power(df['estimated_revenue'], 0.3)
    
    # 除去預估下載量為0的遊戲
    df = df[df['Estimated owners'] != '0 - 0']
    df = df[df['sales_volume'] > 0]
    
    return df

# --- 1. 資料加工：定義「主類型」與「子題材」 ---
# 我們需要從 Tags 裡面，找出一個「不是主類型」的最重要標籤，當作子題材
def get_sub_niche(row):
    primary = row['Primary_Genre']
    # 確保 tags 是字串
    tags_str = str(row['Tags'])
    
    # 簡單清洗
    if pd.isna(tags_str) or tags_str == '':
        return 'General'
        
    # 分割 tags
    tags_list = [t.strip() for t in tags_str.split(',')]
    
    # 尋找第一個「不等於」主類型的 Tag，當作子題材
    # 因為通常第一個 Tag 是最相關的
    for t in tags_list:
        if t != primary and t not in ['Indie', 'Singleplayer', 'Multiplayer']: # 排除掉太廢話的標籤
            return t
            
    return 'General' # 如果找不到其他標籤

def get_aprirori(df):
    df = df[df['Tags'].notnull()]
    all_tags = separate_comma_data(df, 'Tags')
    base_tag = st.sidebar.selectbox(
            "🏷️ 選擇遊戲標籤:",
            options=all_tags, 
        )
    
    target_df = df[df['Tags'].str.contains(base_tag, na=False)]
    
    for tag in all_tags:
        if tag == base_tag: continue
        combo_df = target_df[target_df['Tags'].str.contains(tag, na=False)]
        
    support = len(target_df) / len(df)
    confidence = len(combo_df) / len(target_df)
    lift = confidence / support
    # all_tags = separate_comma_data(df, 'Tags')
    # base_tag = st.sidebar.selectbox(
    #         "🏷️ 選擇遊戲標籤:",
    #         options=all_tags, 
    #     )
    
    # target_df = df[df['Tags'].str.contains(base_tag, na=False)]
    # st.sidebar.write("擁有此標籤的遊戲數:"+str(len(target_df)))

    # # 計算基礎指標
    # avg_revenue_base = target_df['estimated_revenue'].mean()

    # # 遍歷其他所有標籤，看誰能帶來「正向化學反應」
    # results = []

    # for tag in all_tags:
    #     if tag == base_tag: continue
        
    #     # 找出同時包含 所選標籤 + 該標籤 的遊戲
    #     combo_df = target_df[target_df['Tags'].str.contains(tag, na=False)]
        
    #     if len(combo_df) > 5: # 樣本數要夠才有意義
    #         combo_revenue = combo_df['estimated_revenue'].mean()
    #         uplift = (combo_revenue - avg_revenue_base) / avg_revenue_base
            
    #         if uplift > 0.2: # 只推薦營收提升超過 20% 的組合
    #             results.append({
    #                 'Tag': tag,
    #                 'Uplift': f"+{uplift*100:.1f}%",
    #                 'Avg_Revenue': combo_revenue,
    #                 'Len': len(combo_df)
    #             })
    # return results
    # # 將 results 排序後顯示給使用者